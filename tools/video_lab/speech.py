"""Local sound and captions. Run from this folder or as a script with Python 3.9+."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import wave

from media import LIMITS, IntakeError, fingerprint, inspect_media, local_path
from timeline import read_rows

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


def align(raw, suffix, origin, video, audio, offset_ms=0):
    """All *_pts_s fields are on the input clock. Do not clip or merge cues."""
    rows = parse(raw, suffix)
    first, last = video["first_pts_s"], video["last_end_s"]
    checks = []
    cursor = first
    seen = set()
    previous_end = None
    for row in rows:
        start = origin + (row["start_ms"] + offset_ms) / 1000
        end = None if row["end_ms"] is None else origin + (row["end_ms"] + offset_ms) / 1000
        row.update(start_pts_s=start, end_pts_s=end, video_s=start-first)
        flags = []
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
        if start > cursor:
            checks.append(dict(from_pts_s=cursor, to_pts_s=start,
                               kind="between_starts" if end is None else "no_caption"))
        if previous_end is not None and start < previous_end:
            flags.append("overlap")
        if end is not None:
            previous_end = end if previous_end is None else max(end, previous_end)
        cursor = max(cursor, start if end is None else end)
        row["flags"] = flags
    if last is None or cursor < last or rows[-1]["end_ms"] is None:
        checks.append(dict(from_pts_s=cursor, to_pts_s=last if last is None or last >= cursor else None,
                           kind="tail_unknown" if rows[-1]["end_ms"] is None or last is None else "tail"))
    return dict(sha256=hashlib.sha256(raw).hexdigest(), origin_pts_s=origin,
                offset_ms=offset_ms, rows=rows, review=checks, speech_verified=False)


def execute(args, reason):
    try:
        subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=7200, check=True)
    except (OSError, subprocess.SubprocessError):
        raise IntakeError(reason) from None


def extract(source, audio, path):
    # Keep leading delay in the explicit origin, fill internal holes on the PCM clock.
    duration = audio["last_end_s"] - audio["first_pts_s"]
    if not 0 < duration <= 12 * 3600 or audio["overlaps"] or set(audio["flags"]) & {
            "non_increasing_pts", "missing_pts", "unknown_frame_duration"}:
        raise IntakeError("audio_clock")
    execute(["ffmpeg", "-nostdin", "-n", "-v", "error", "-xerror", "-copyts", *LIMITS,
             "-i", str(source), "-map", "0:" + str(audio["index"]), "-map_metadata", "-1",
             "-af", "asetpts=PTS-STARTPTS,aresample=16000:async=1:min_hard_comp=0.002:first_pts=0",
             "-ac", "1", "-c:a", "pcm_s16le", "-t", str(duration + .1), str(path)], "extract_failed")
    with wave.open(str(path), "rb") as wav:
        length = wav.getnframes() / RATE
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (RATE, 1, 2):
            raise IntakeError("wav_format")
        if abs(length-duration) > .002 or length <= 0:
            raise IntakeError("wav_duration")
        wav.setpos(wav.getnframes()-1)
        if len(wav.readframes(1)) != 2:
            raise IntakeError("wav_truncated")
    return dict(origin_pts_s=audio["first_pts_s"], duration_s=length, sha256=fingerprint(path),
                gaps=audio["intervals"], gap_fill_requested=bool(audio["gaps"]))


def prepare(name, folder, *, captions=None, offset_ms=0, model=None, cli=None, language="auto"):
    if (captions and (model or cli)) or (offset_ms and not captions) or type(offset_ms) is not int:
        raise IntakeError("caption_options")
    if language not in ("auto", "uk", "ru", "en"):
        raise IntakeError("language")
    source = local_path(name)
    report = inspect_media(name)
    if "choose_streams" in report["flags"]:
        raise IntakeError("choose_streams")
    video = next(s for s in report["streams"] if s["kind"] == "video")
    audio = next((s for s in report["streams"] if s["kind"] == "audio"), None)
    if video["first_pts_s"] is None or (audio and None in (audio["first_pts_s"], audio["last_end_s"])):
        raise IntakeError("missing_clock")
    root = Path(tempfile.mkdtemp(dir=local(folder), prefix="lab-"))
    # Only result.json marks a complete preparation. Never reuse partial files.
    result = dict(media=report, sound=None, captions=None, asr="no_audio" if not audio else "model_missing")
    wav = root / "sound.wav"
    if audio:
        result["sound"] = extract(source, audio, wav)
    origin = video["first_pts_s"]
    sub = None
    if captions:
        sub = local(captions, (".srt", ".tsv"))
        result["asr"] = "external_captions"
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
        result["asr"] = "engine_missing"
    if sub:
        raw = sub.read_bytes()
        suffix = sub.suffix.lower()
        result["captions"] = align(raw, suffix, origin, video, audio, offset_ms)
        if captions:
            with (root / ("source" + suffix)).open("xb") as out:
                out.write(raw)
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
    parser.add_argument("--captions")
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
