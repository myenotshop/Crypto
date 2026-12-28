"""Local sound and captions. Run from this folder or as a script with Python 3.9+."""
import argparse
from array import array
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import wave
import uuid

from media import LIMITS, IntakeError, fingerprint, inspect_media, local_path
from timeline import read_rows, inspect_tsv

RATE = 16000
STAMP = r"([0-9]{2,}:[0-5][0-9]:[0-5][0-9],[0-9]{3})"


def local(name, extensions=()):
    path = Path(name)
    if str(path).replace("\\", "/").startswith("//") or ":" in str(path)[len(path.drive):]:
        raise IntakeError("local_only")
    path = path.resolve(strict=True)
    if str(path).replace("\\", "/").startswith("//"):
        raise IntakeError("local_only")
    if extensions:
        if not path.is_file() or path.suffix.lower() not in extensions:
            raise IntakeError("local_file_required")
    elif not path.is_dir():
        raise IntakeError("local_directory_required")
    return path


def ms(stamp):
    hours, minutes, seconds, millis = map(int, re.split("[:,]", stamp))
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def parse(raw, suffix):
    if suffix == ".tsv":
        return [dict(number=r["number"], text=r["text"], stamp=r["stamp"],
                     start_ms=r["start_s"] * 1000, end_ms=None) for r in read_rows(raw)]
    if suffix != ".srt":
        raise IntakeError("caption_format")
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").rstrip("\n")
    rows = []
    for i, block in enumerate(re.split(r"\n{2,}", text), 1):
        fields = block.split("\n", 2)
        if (len(fields) != 3 or fields[0] != str(i) or not fields[2].strip()
                or "\r" in block or "\0" in block or "-->" in fields[2]):
            raise IntakeError("srt_block")
        match = re.fullmatch(STAMP + r" +--> +" + STAMP, fields[1])
        if not match:
            raise IntakeError("srt_time")
        start, end = map(ms, match.groups())
        if end <= start or (rows and start < rows[-1]["start_ms"]):
            raise IntakeError("srt_order")
        rows.append(dict(number=i, text=fields[2], stamp=fields[1], start_ms=start, end_ms=end))
    return rows


def uncovered(rows, track):
    checks = []
    if track is None:
        return checks
    cursor, last = track["first_pts_s"], track["last_end_s"]
    points = bool(rows and rows[0]["end_pts_s"] is None)
    for row in rows:
        start, end = row["start_pts_s"], row["end_pts_s"]
        if last is not None and start >= last:
            break
        if start > cursor:
            checks.append(dict(from_pts_s=cursor, to_pts_s=start,
                               kind="between_starts" if points else "no_caption"))
        cursor = max(cursor, start if end is None else end)
    if last is None or cursor < last:
        checks.append(dict(from_pts_s=cursor, to_pts_s=last,
                           kind="tail_unknown" if points or last is None else "tail"))
    return checks


def align(raw, suffix, origin, video, audio, offset_ms=0):
    """All *_pts_s fields are on the input clock. Do not clip or merge cues."""
    rows = parse(raw, suffix)
    first, last = video["first_pts_s"], video["last_end_s"]
    seen = set()
    previous_end = None
    for row in rows:
        # Add in decimal/rational time before converting once for the JSON clock.
        base = Fraction(str(origin))
        start = float(base + Fraction(row["start_ms"] + offset_ms, 1000))
        end = None if row["end_ms"] is None else float(base + Fraction(row["end_ms"] + offset_ms, 1000))
        row.update(start_pts_s=start, end_pts_s=end, video_s=start-first)
        flags = []
        if offset_ms:
            flags.append("manual_offset_unverified")
        if end is None:
            flags.append("whole_second_start_only")
        elif end-start >= 7 and len(row["text"].split()) < end-start:
            flags.append("check_sparse_text")
        for gap in video.get("intervals", []):
            if start < gap["to_s"] and (start >= gap["from_s"] or
                                         (end is not None and end > gap["from_s"])):
                flags.append("video_discontinuity")
                break
        if start in seen:
            flags.append("same_start")
        seen.add(start)
        if start < first or (last is not None and (start >= last or (end is not None and end > last))):
            flags.append("outside_video")
        if audio is None:
            flags.append("no_audio")
        else:
            if (start < audio["first_pts_s"] or start >= audio["last_end_s"]
                    or (end is not None and end > audio["last_end_s"])):
                flags.append("outside_audio")
            for gap in audio["intervals"]:
                if start < gap["to_s"] and (start >= gap["from_s"] or
                                             (end is not None and end > gap["from_s"])):
                    flags.append("audio_discontinuity")
                    break
        if previous_end is not None and start < previous_end:
            flags.append("overlap")
        if end is not None:
            previous_end = end if previous_end is None else max(end, previous_end)
        row["flags"] = flags
    return dict(sha256=hashlib.sha256(raw).hexdigest(), origin_pts_s=origin,
                offset_ms=offset_ms, rows=rows, review=uncovered(rows, video),
                audio_review=uncovered(rows, audio), stamp_step_ms=1000 if suffix == ".tsv" else 1,
                review_scope="caption_intervals_only", speech_verified=False)


def execute(args, reason):
    try:
        subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=7200, check=True)
    except (OSError, subprocess.SubprocessError):
        raise IntakeError(reason) from None


def stereo_check(source, audio, path, duration, frames):
    """Compare the actual mono feed to each channel in 50 ms windows."""
    paths = [path.with_name(name+".wav") for name in ("left","right")]
    for index, dest in enumerate(paths):
        render(source, audio, dest, duration, f"pan=mono|c0=c{index},")
    losses, separate = [], []
    with wave.open(str(path)) as mono, wave.open(str(paths[0])) as left, wave.open(str(paths[1])) as right:
        for w in (left, right):
            if w.getparams()[:4] != mono.getparams()[:4]:
                raise IntakeError("channel_clock")
        for pos in range(0,frames,800):
            count = min(frames-pos,800)
            levels = []
            channels = []
            for w in (mono,left,right):
                samples = array("h",w.readframes(count))
                if len(samples) != count:
                    raise IntakeError("channel_truncated")
                levels.append(sum(x*x for x in samples))
                channels.append(samples)
            strong = max(levels[1:])
            # Mid energy alone hides opposite-phase detail carried over a common bed.
            # A material side component requires separate review. Not proof of speech.
            side4 = sum((l-r)**2 for l,r in zip(channels[1],channels[2]))
            severe = strong >= count*16**2 and levels[0]*16 < strong
            # Keep original ASR policy for severe dropouts only. Stereo differences
            # require evidence of both channels, even when the mono signal is usable.
            if severe or side4 >= 4*count*16**2:
                start = audio["first_pts_s"] + pos/RATE
                end = audio["first_pts_s"] + (pos+count)/RATE
                for intervals in ([separate, losses] if severe else [separate]):
                    if intervals and intervals[-1][1] == start:
                        intervals[-1][1] = end
                    else:
                        intervals.append([start,end])
    return losses, separate


def render(source, audio, path, duration, pan=""):
    execute(["ffmpeg", "-nostdin", "-n", "-v", "error", "-xerror", "-copyts", *LIMITS,
             # Frame-threaded lossless audio can lose samples after an MP4 edit.
             "-threads:a", "1", "-i", str(source), "-map", "0:" + str(audio["index"]), "-map_metadata", "-1",
             "-af", pan+"asetpts=PTS-STARTPTS,aresample=16000:async=1:min_hard_comp=0.002:first_pts=0",
             "-ac", "1", "-c:a", "pcm_s16le", "-t", str(duration + .1), str(path)], "extract_failed")


def extract(source, audio, path):
    # Keep leading delay in the explicit origin, fill internal holes on the PCM clock.
    duration = audio["last_end_s"] - audio["first_pts_s"]
    # An AAC remux through a millisecond timebase can alternate short gaps
    # and overlaps. Require both bounded individual errors and no drift
    # relative to the cumulative sample count. Keep all discrepancies.
    jitter = bool(audio["overlaps"] and audio.get("codec") == "aac"
                  and audio.get("max_sample_skew_s", 1) <= .001
                  and audio.get("intervals") and all(
                      r["to_s"] - r["from_s"] <= .001000001 for r in audio["intervals"]))
    if not 0 < duration <= 12 * 3600 or (audio["overlaps"] and not jitter) or set(audio["flags"]) & {
            "non_increasing_pts", "missing_pts", "unknown_frame_duration"}:
        raise IntakeError("audio_clock")
    channels = audio.get("channels",1)
    if channels not in (1,2):
        raise IntakeError(f"Поток №{audio['index']} · каналов {channels}. Требуется моно или стерео. Проверьте каналы оригинала.")
    render(source, audio, path, duration)
    with wave.open(str(path), "rb") as wav:
        frames = wav.getnframes()
        length = frames / RATE
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (RATE, 1, 2):
            raise IntakeError("wav_format")
        if abs(length-duration) > .002 or length <= 0:
            raise IntakeError("wav_duration")
        wav.setpos(wav.getnframes()-1)
        if len(wav.readframes(1)) != 2:
            raise IntakeError("wav_truncated")
    losses, separate = stereo_check(source,audio,path,duration,frames) if channels == 2 else ([],[])
    return dict(mix_loss=losses, separate_review=separate, origin_pts_s=audio["first_pts_s"], duration_s=length, sha256=fingerprint(path),
                timing_jitter=jitter, gaps=audio["intervals"], gap_fill_requested=bool(audio["gaps"]))


def _has_model(model):
    try:
        local(model, (".bin",))
    except FileNotFoundError:
        return False
    return True


def srt_reference(sha, count, digest=None, expected=None):
    """Check the exact input bytes and/or number of blocks, never speech coverage."""
    if digest is not None and (type(digest) is not str or
                               not re.fullmatch("[0-9a-fA-F]{64}", digest) or digest.lower() != sha):
        raise IntakeError("SRT отличается от заданного SHA256 или сумма неверна.")
    if expected is not None and (type(expected) is not int or expected < 1 or expected != count):
        raise IntakeError("Проверьте число реплик SRT.")
    if digest is not None or expected is not None:
        return dict(reference_sha256=sha if digest is not None else None, expected_count=expected)
    return None


def prepare(name, folder, *, captions=None, clock=None, offset_ms=0, model=None, cli=None, language="auto",
            tsv_sha256=None, tsv_count=None, srt_sha256=None, srt_count=None):
    if srt_sha256 is not None or srt_count is not None:
        if not captions or Path(captions).suffix.lower() != ".srt":
            raise IntakeError("Нужен внешний SRT.")
    if tsv_sha256 is not None or tsv_count is not None:
        if not captions or Path(captions).suffix.lower() != ".tsv":
            raise IntakeError("TSV required for reference")

    if (captions and (model or cli)) or (offset_ms and not captions) or type(offset_ms) is not int:
        raise IntakeError("caption_options")
    if (captions and clock not in ("video", "audio", "container", "pts")) or (clock and not captions):
        raise IntakeError("caption_origin_required")
    if language not in ("auto", "uk", "ru", "en"):
        raise IntakeError("language")
    source = local_path(name)
    report = inspect_media(name)
    videos = [s for s in report["streams"] if s["kind"] == "video"]
    tracks = [s for s in report["streams"] if s["kind"] == "audio"]
    if len(videos) != 1:
        raise IntakeError("choose_streams")
    video = videos[0]
    multi = len(tracks) > 1
    if multi and (captions or model or cli):
        raise IntakeError("Несколько дорожек. Выберите подготовку без текста.")
    if video["first_pts_s"] is None or any(
            None in (t["first_pts_s"], t["last_end_s"]) for t in tracks):
        raise IntakeError("missing_clock")
    root = Path(tempfile.mkdtemp(dir=local(folder), prefix="lab-"))
    # Only result.json marks a complete preparation. Never reuse partial files.
    result = dict(media=report, sound=None, captions=None, asr="no_audio")
    audio = None if multi else next(iter(tracks), None)
    wav = root / "sound.wav"
    if multi:
        result.update(audio_tracks=[], asr="choose_streams")
        report["status"] = "review"
    for track in tracks:
        index = track["index"]
        if type(index) is not int or index < 0:
            raise IntakeError("stream_index")
        dest = root / f"audio-{index}" if multi else root
        if multi:
            dest.mkdir()
        sound = extract(source, track, dest / "sound.wav")
        status = "mix_loss" if sound["mix_loss"] else "model_missing"
        for flag in ("separate_review", "mix_loss"):
            if sound[flag]:
                report["flags"] = sorted(set(report["flags"]) | {flag})
                report["status"] = "review"
        if multi:
            result["audio_tracks"].append(dict(
                index=index, review_id=uuid.uuid4().hex, sound=sound, asr=status,
                offset_s=track["first_pts_s"] - video["first_pts_s"],
                audio_review=uncovered([], track), audio_checked=False))
        else:
            result.update(sound=sound, asr=status)
    origin = video["first_pts_s"]
    sub = None
    if captions:
        origins = {"video": origin, "audio": audio and audio["first_pts_s"],
                   "container": report["start_s"], "pts": 0}
        origin = origins[clock]
        if origin is None:
            raise IntakeError("caption_clock_unavailable")
        sub = local(captions, (".srt", ".tsv"))
        result["asr"] = "external_captions"
    elif audio and result["sound"]["mix_loss"]:
        pass  # Never send a suspect downmix to recognition.
    elif audio and model and cli:
        try:
            weights = local(model, (".bin",))
            engine = local(cli, (".exe", ""))
        except FileNotFoundError:
            result["asr"] = "engine_or_model_missing"
        else:
            if engine.name.lower() not in ("whisper-cli", "whisper-cli.exe"):
                raise IntakeError("engine_name")
            result.update(model_sha256=fingerprint(weights), engine_sha256=fingerprint(engine),
                          language=language)
            execute([str(engine), "-m", str(weights), "-f", str(wav), "-l", language,
                     "-osrt", "-of", str(root / "speech")], "asr_failed")
            sub = root / "speech.srt"
            origin = audio["first_pts_s"]
            result["asr"] = "local_unverified"
    elif audio and model:
        result["asr"] = "engine_missing" if _has_model(model) else "engine_or_model_missing"
    if sub and not captions and not sub.is_file():
        result["asr"] = "engine_output_missing"
    elif sub:
        raw = sub.read_bytes()
        suffix = sub.suffix.lower()
        if suffix != ".srt" and (srt_sha256 is not None or srt_count is not None):
            raise IntakeError("Нужен внешний SRT.")
        if suffix == ".tsv":
            try:
                info = inspect_tsv(raw, expected=tsv_count, digest=tsv_sha256)
            except UnicodeDecodeError:
                raise IntakeError("TSV: нужен UTF-8") from None
            except ValueError as exc:
                raise IntakeError("TSV: " + str(exc)) from None
            result["tsv"] = dict(reference_sha256=info["sha256"] if tsv_sha256 is not None else None,
                                 expected_count=tsv_count, count=info["row_count"],
                                 last_stamp=info["last_start"])
        elif tsv_sha256 is not None or tsv_count is not None:
            raise IntakeError("TSV required for reference")
        result["caption_clock"] = clock if captions else "audio"
        result["caption_sha256"] = hashlib.sha256(raw).hexdigest()
        try:
            result["captions"] = align(raw, suffix, origin, video, audio, offset_ms)
        except (ValueError, ArithmeticError) as error:
            if captions:
                if isinstance(error, UnicodeDecodeError):
                    raise IntakeError("SRT требует UTF-8.") from None
                raise
            # Quarantine the complete original instead of silently skipping a cue.
            result["asr"] = "invalid_engine_output" if raw.removeprefix(b"\xef\xbb\xbf").strip() else "no_speech_reported"
        if captions:
            if suffix == ".srt":
                result["srt_reference"] = srt_reference(
                    result["caption_sha256"], len(result["captions"]["rows"]), srt_sha256, srt_count)
            # File identity cannot establish which edit or clock the author used.
            result["external_timing"] = dict(origins_pts_s=origins, verified=False)
            for row in result["captions"]["rows"]:
                row["flags"].append("external_timing_unverified")
            with (root / ("source" + suffix)).open("xb") as out:
                out.write(raw)
    data = result["captions"]
    result["review_by_track"] = dict(video=data["review"] if data else uncovered([], video),
                                     audio=data["audio_review"] if data else uncovered([], audio))
    result["review_note"] = "Проверяются только интервалы меток. Речь и экран не проверены."
    if fingerprint(source) != report["sha256"]:
        raise IntakeError("source_changed")
    pending = root / "result.tmp"
    pending.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    pending.rename(root / "result.json")
    return root, result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("folder", help="existing private local output directory")
    parser.add_argument("--srt-sha256", help="Заранее сохранённый SHA256 полного SRT")
    parser.add_argument("--srt-count", type=int, help="Ожидаемое число реплик SRT")
    parser.add_argument("--captions")
    parser.add_argument("--clock", choices=["video", "audio", "container", "pts"],
                        help="Required for external captions: first frame, WAV, container start or absolute PTS")
    parser.add_argument("--offset-ms", type=int, default=0)
    parser.add_argument("--model")
    parser.add_argument("--cli")
    parser.add_argument("--language", default="auto")
    try:
        root, result = prepare(**vars(parser.parse_args()))
        print(json.dumps(dict(folder=root.name, asr=result["asr"], audio=result["media"]["audio"],
                              review_required=True)))
    except (ValueError, OSError, KeyError, ArithmeticError, wave.Error, EOFError) as exc:
        print(json.dumps(dict(status="incomplete", reason=str(exc) if isinstance(exc, IntakeError)
                              else "input_or_tools")))
        raise SystemExit(2)
