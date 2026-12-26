"""Local visual change log. No audio, subtitles or assumed constant frame rate."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import threading
import zlib

from media import LIMITS, IntakeError, fingerprint, inspect_media, local_path, run
from speech import local

try:
    import numpy as np
except ImportError:
    np = None


def png(rgb, width, height):
    def chunk(tag, data):
        return struct.pack(">I", len(data))+tag+data+struct.pack(">I", zlib.crc32(tag+data))

    stride = width*3
    pixels = b"".join(b"\0"+rgb[i:i+stride] for i in range(0, len(rgb), stride))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(pixels, 3)) + chunk(b"IEND", b""))


def peak(before, after):
    if len(before) != len(after):
        raise IntakeError("size_change")
    if before == after:
        return 0
    if np is None:
        return max(abs(a-b) for a, b in zip(before, after))
    return int(np.abs(np.frombuffer(before, np.uint8).astype(np.int16)
                      - np.frombuffer(after, np.uint8)).max())


def clock(source, track, table):
    # Spool timestamps locally, bounded RAM even for long recordings.
    size = None
    count = 0

    def consume(line):
        nonlocal size, count
        if not line.startswith(b"frame|"):
            if line.strip() and not line.startswith(b"side_data|"):
                raise IntakeError("frame_clock")
            return
        fields = dict(x.split("=", 1) for x in line.decode("ascii").strip().split("|") if "=" in x)
        current = int(fields["width"]), int(fields["height"])
        if size and size != current:
            raise IntakeError("size_change")
        if min(current) < 1 or current[0]*current[1] > 4096*2160:
            raise IntakeError("frame_size")
        size = current
        duration = fields.get("duration", fields.get("pkt_duration", "N/A"))
        ticks = 0 if duration == "N/A" else int(duration)
        table.write(f'{int(fields["pts"])} {ticks}\n')
        count += 1

    run(["ffprobe", "-v", "error", *LIMITS, "-select_streams", str(track["index"]),
         "-show_frames", "-show_entries", "frame=pts,duration,pkt_duration,width,height",
         "-of", "compact", str(source)], "frame_clock", consume, 7200)
    if not size or count != track["frames"]:
        raise IntakeError("frame_count")
    table.seek(0)
    return size


def analyse(name, folder, *, threshold=1, budget=512*1024**2):
    if not 1 <= threshold <= 255 or budget < 0:
        raise IntakeError("screen_options")
    source = local_path(name)
    report = inspect_media(name)
    tracks = [s for s in report["streams"] if s["kind"] == "video"]
    if len(tracks) != 1 or {"missing_pts", "non_increasing_pts"} & set(tracks[0]["flags"]):
        raise IntakeError("video_clock")
    track = tracks[0]
    tick = Fraction(track["time_base"])
    root = Path(tempfile.mkdtemp(dir=local(folder), prefix="screen-"))
    used = changes = missing_pairs = small = 0
    previous = saved = prior_pts = prior_end = None

    def save(index, rgb):
        nonlocal saved, used
        if saved and saved[0] == index:
            return saved[1]
        if used >= budget:
            return None
        data = png(rgb, width, height)
        if used + len(data) > budget:
            return None
        filename = f"frame-{index:09d}.png"
        with (root / filename).open("xb") as out:
            out.write(data)
        used += len(data)
        saved = index, filename
        return filename

    with tempfile.TemporaryFile(mode="w+t", encoding="ascii") as table, (root / "frames.jsonl").open(
            "x", encoding="utf8") as log:
        width, height = clock(source, track, table)
        stride = width * height * 3
        args = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-copyts", "-noautorotate",
                *LIMITS, "-i", str(source), "-map", "0:"+str(track["index"]),
                "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
        with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as proc:
            timer = threading.Timer(7200, proc.kill)
            timer.start()
            try:
                for i, line in enumerate(table):
                    pts, length = map(int, line.split())
                    rgb = proc.stdout.read(stride)
                    if len(rgb) != stride:
                        raise IntakeError("short_frame")
                    delta = None if previous is None else peak(previous, rgb)
                    row = dict(index=i, pts=pts, from_s=float(pts*tick),
                               to_s=float((pts+length)*tick) if length > 0 else None,
                               peak_rgb=delta, before=None, after=None, status="first")
                    if prior_pts is not None:
                        row["since_previous_s"] = float((pts-prior_pts)*tick)
                        row["prior_end_delta_ticks"] = None if prior_end is None else pts-prior_end
                        row["boundary"] = ("unknown" if prior_end is None else
                                           "gap" if pts > prior_end else
                                           "overlap" if pts < prior_end else "continuous")
                    prior_pts = pts
                    prior_end = pts+length if length > 0 else None
                    if delta is not None and delta >= threshold:
                        changes += 1
                        row.update(status="candidate", before=save(i-1, previous), after=save(i, rgb))
                        if not row["before"] or not row["after"]:
                            missing_pairs += 1
                            row["status"] = "incomplete_pair"
                    elif delta is not None:
                        row["status"] = "below_threshold" if delta else "identical"
                        small += int(delta > 0)
                    log.write(json.dumps(row)+"\n")
                    previous = rgb
                if proc.stdout.read(1) or proc.wait() or not timer.is_alive():
                    raise IntakeError("decode_count")
            finally:
                timer.cancel()
                if proc.poll() is None:
                    proc.kill()
    if fingerprint(source) != report["sha256"]:
        raise IntakeError("source_changed")
    result = dict(media=report, width=width, height=height, frames=track["frames"],
                  time_base=track["time_base"], threshold=threshold, candidates=changes,
                  below_threshold=small, incomplete_pairs=missing_pairs, png_bytes=used,
                  png_budget=budget, log_sha256=fingerprint(root / "frames.jsonl"),
                  screen_checked=False, review_required=True, rotation_applied=False)
    pending = root / "screen.tmp"
    pending.write_text(json.dumps(result, indent=2), encoding="utf8")
    pending.rename(root / "screen.json")
    return root, result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("folder")
    parser.add_argument("--threshold", type=int, default=1)
    parser.add_argument("--budget", type=int, default=512*1024**2, help="PNG bytes")
    try:
        directory, summary = analyse(**vars(parser.parse_args()))
        print(json.dumps(dict(folder=directory.name, candidates=summary["candidates"],
                              incomplete_pairs=summary["incomplete_pairs"], review_required=True)))
    except (OSError, ValueError, ArithmeticError, KeyError) as exc:
        print(json.dumps(dict(status="incomplete", reason=str(exc) if isinstance(exc, IntakeError)
                              else "input_or_tools")))
        raise SystemExit(2)
