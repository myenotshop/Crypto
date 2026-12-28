"""V13. Local action window. Only the single/ directory is for the reviewer."""
import argparse
from contextlib import contextmanager
from fractions import Fraction as F
import json
from math import ceil
from pathlib import Path
import subprocess
import tempfile
import wave

from media import LIMITS, IntakeError, fingerprint, inspect_media, local_path, run
from review import manifest
from screen import png
from speech import local, parse
from verify import ordinary


def check_aspect(row):
    # N/A means no explicit stretch (common in otherwise ordinary clips).
    if row.get("sample_aspect_ratio") not in ("1:1", "N/A", "0:1"):
        raise IntakeError("pixel_aspect")


def plan(source, media, start, stop):
    """Use decoder indices, never seek by keyframe or resample the picture."""
    tracks = {t["kind"]: t for t in media["streams"]}
    if len(tracks) != len(media["streams"]) or "choose_streams" in media["flags"]:
        raise IntakeError("choose_streams")
    video, audio = tracks["video"], tracks.get("audio")
    geometry_issue = any(video.get("geometry", {}).get(k)
                         for k in ("avc_aspect", "track_display", "sample_size"))
    clock = media.get("edit_clock")
    if clock and clock["state"] != "aligned":
        also = " · pixel_aspect" if geometry_issue else ""
        raise IntakeError("mp4_clock_" + clock["state"] + also + " · " + clock["note"])
    # Lossy audio can carry information from *after* T into earlier samples.
    # No fixed guard is sufficient. Leave it in the full review only.
    if audio and audio["codec"] not in ("alac", "flac"):
        del tracks["audio"]
        audio = None
    if video["rotation"] or video["display_transform"] not in (None, "identity"):
        raise IntakeError("display_transform")
    if geometry_issue:
        raise IntakeError("pixel_aspect")
    if any(t["gaps"] or t["overlaps"] or
            set(t["flags"]) & {"non_increasing_pts", "missing_pts", "frame_count_mismatch"}
            for t in tracks.values()):
        raise IntakeError("unconfirmed_timeline")
    if audio and audio["channels"] not in (1, 2):
        raise IntakeError("unsupported_channels")
    # Exact decoder sample rate. The rounded stream start and container
    # duration are deliberately not used to decide what may be exported.
    rates = []
    if audio:
        run(["ffprobe", "-v", "error", *LIMITS, "-select_streams", str(audio["index"]),
             "-show_entries", "stream=sample_rate", "-of", "csv=p=0", str(source)],
            "rate", rates.append, 120)
    rate = int(rates[0]) if audio else None
    by_id = {t["index"]: t for t in tracks.values()}
    first = {}
    pictures = []
    count = samples = 0
    size = last_end = None

    # PNGs have square pixels and raw() disables autorotation. Check both
    # container and decoder metadata, including later keyframes and repeated
    # side data. An angle of zero does not rule out a reflection.
    checked_stream = False

    def collect(line):
        nonlocal count, samples, size, last_end, checked_stream
        fields = [x.split("=", 1) for x in line.decode().strip().split("|") if "=" in x]
        for key, value in fields:
            if key.split(":")[-1] == "displaymatrix":
                rows = [r.partition(":")[2].split() for r in value.split(r"\n") if r.strip()]
                if rows != [["65536", "0", "0"], ["0", "65536", "0"], ["0", "0", "1073741824"]]:
                    raise IntakeError("display_transform")
        row = dict(fields)
        if line.startswith(b"stream|") and int(row["index"]) == video["index"]:
            check_aspect(row)
            checked_stream = True
        if not line.startswith(b"frame|"):
            return
        t = by_id.get(int(row["stream_index"]))
        if not t:
            return
        tick = F(t["time_base"])
        pts = int(row["pts"]) * tick
        origin = first.setdefault(t["kind"], pts)
        if t is audio:
            if pts != origin + F(samples, rate):
                raise IntakeError("audio_clock_uncertain")
            samples += int(row["nb_samples"])
            return
        check_aspect(row)
        wh = int(row["width"]), int(row["height"])
        if size and size != wh:
            raise IntakeError("size_change")
        size = wh
        if last_end is not None and last_end != pts:
            raise IntakeError("uncertain_frame_end")
        last_end = pts + int(row.get("duration", row.get("pkt_duration", 0))) * tick
        if start <= pts-origin < stop:
            pictures.append((count, pts-origin-start))
        count += 1

    run(["ffprobe", "-v", "error", *LIMITS, "-show_frames", "-show_entries",
         "frame=stream_index,pts,duration,pkt_duration,nb_samples,width,height,sample_aspect_ratio"
         ":frame_side_data=displaymatrix:stream=index,sample_aspect_ratio:stream_side_data=displaymatrix",
         "-of", "compact", str(source)], "action_clock", collect, 7200)
    if not checked_stream:
        raise IntakeError("pixel_aspect")
    if not pictures or count != video["frames"] or last_end < first["video"] + stop:
        raise IntakeError("outside_video")
    sound = None
    if audio:
        delta = first["audio"] - first["video"]
        lo = max(0, ceil((start-delta)*rate))
        hi = min(samples, int((stop-delta)*rate))
        if hi > lo:
            sound = (lo, hi, rate, delta + F(lo, rate) - start)
    return video, size, pictures, audio, sound, first["video"]


@contextmanager
def raw(source, track, args, expected):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", *LIMITS,
           "-noautorotate", "-threads:a", "1", "-i", str(source), "-map", "0:"+str(track["index"]),
           *args, "pipe:1"]
    with tempfile.TemporaryFile() as buf:
        subprocess.run(cmd, stdout=buf, check=True, timeout=7200)
        if buf.tell() != expected:
            raise IntakeError("decoded_length")
        buf.seek(0)
        yield buf


def captions(path, start, stop):
    if path is None:
        return [], []
    rows, numbers = [], []
    for item in parse(path.read_bytes(), ".srt"):
        l, r = item["start_ms"], item["end_ms"]
        if start <= l < r <= stop:
            rows.append([l-start, r-start, item["text"]])
            numbers.append(item["number"])
    return rows, numbers


def verify_action(folder, trusted):
    folder = local(folder)
    ordinary(folder)
    if fingerprint(folder/"private.json") != trusted:
        raise IntakeError("receipt_changed")
    receipt = json.loads((folder/"private.json").read_bytes())
    single = folder/"single"
    if any(not p.is_file() for p in single.iterdir()) or manifest(single) != receipt["files"]:
        raise IntakeError("action_changed")
    return receipt


def export(source, folder, start, left, right, stop, srt=None, *, budget=2**30):
    """Integer milliseconds relative to the first displayed video PTS."""
    if not all(type(x) is int for x in (start, left, right, stop)) or not (
            0 <= start <= left < right <= stop and stop-start <= 120000):
        raise IntakeError("window_ms")
    source = local_path(source)
    folder = local(folder)
    sub = local(srt, (".srt",)) if srt else None
    digest = fingerprint(sub) if sub else None
    media = inspect_media(source)
    video, (w, h), pics, audio, sound, origin = plan(source, media, F(start,1000), F(stop,1000))
    stride = w*h*3
    if stride*len(pics) > budget:
        raise IntakeError("window_too_large")
    rows, ids = captions(sub, start, stop)
    data = dict(times=[float(t*1000) for _, t in pics], end=stop-start,
                action=[left-start, right-start], rows=rows, sound=None)
    root = Path(tempfile.mkdtemp(prefix="action-", dir=folder))
    stage = root/"pending"
    single = stage/"single"
    single.mkdir(parents=True)
    first = pics[0][0]
    args = ["-vf", f"trim=start_frame={first}:end_frame={first+len(pics)}",
            "-fps_mode", "passthrough", "-threads", "1", "-pix_fmt", "rgb24", "-f", "rawvideo"]
    with raw(source, video, args, stride*len(pics)) as buf:
        for j in range(len(pics)):
            (single/f"{j}.png").write_bytes(png(buf.read(stride), w, h))
    if sound:
        lo, hi, rate, delay = sound
        channels = audio["channels"]
        args = ["-af", f"atrim=start_sample={lo}:end_sample={hi}", "-f", "s16le"]
        length = 2*channels*(hi-lo)
        if length > 128*1024**2:
            raise IntakeError("audio_size")
        with raw(source, audio, args, length) as buf:
            with wave.open(str(single/"track.wav"), "wb") as out:
                out.setparams((channels, 2, rate, 0, "NONE", ""))
                out.writeframes(buf.read())
        data["sound"] = [float(delay*1000), float((delay+F(hi-lo,rate))*1000)]
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    payload = json.dumps(data, allow_nan=False).replace("<", r"\u003c")
    (single/"index.html").write_text(template.replace("@@DATA@@", payload), encoding="utf8")
    if fingerprint(source) != media["sha256"] or (sub and fingerprint(sub) != digest):
        raise IntakeError("source_changed")
    receipt = dict(version=1, purpose="action", video_sha256=media["sha256"], srt_sha256=digest,
                   video_zero_pts_s=str(origin), window_ms=[start,left,right,stop],
                   first_frame=first, frames=len(pics), samples=sound[:3] if sound else None,
                   source_rows=ids, flags=media["flags"], tools=media["versions"],
                   audio_status="pcm16" if sound else "unavailable_in_exercise",
                   source_codecs=[t["codec"] for t in media["streams"]],
                   hints_checked=False, files=manifest(single))
    ticket = stage/"private.json"
    ticket.write_text(json.dumps(receipt, indent=2), encoding="utf8")
    trusted = fingerprint(ticket)
    verify_action(stage, trusted)
    stage.rename(root/"ready")
    return root/"ready", trusted


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Отдельное действие · миллисекунды от первого кадра")
    p.add_argument("source")
    p.add_argument("folder")
    for name in ("start", "left", "right", "stop"):
        p.add_argument(name, type=int)
    p.add_argument("--srt")
    try:
        path, sha = export(**vars(p.parse_args()))
        print("Проверяющему:", path, "SHA256 private.json", sha)
        if not (path/"single/track.wav").exists():
            print("В окне нет подтверждённого звука. Сверьте оригинал отдельно.")
        print("Проверьте подсказки. Для задания копируйте только single.")
    except (ValueError, OSError, KeyError, ArithmeticError, subprocess.SubprocessError) as e:
        reasons = {
            "display_transform": "Ориентация кадра не подтверждена. Сверьте показ оригинала.",
            "pixel_aspect": "Не подтверждены пропорции пикселя. Сверьте показ оригинала.",
        }
        p.exit(2, "Подготовка остановлена. Не выдавайте pending. "+
               (reasons.get(str(e), str(e)) if isinstance(e, IntakeError) else "Проверьте запись и программы.")+"\n")
