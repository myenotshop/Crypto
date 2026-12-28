"""Opt-in diagnostic for short AVC/FLAC MP4. Never supplies an input to review."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
import os
import shutil
import struct
import subprocess
import tempfile
import threading
from pathlib import Path
from zipfile import ZipFile

from media import IntakeError, LIMITS, fingerprint, inspect_media, local_path
from screen import png
from speech import local

MIB = 1 << 20
MAX_ROWS = 4096


def require(condition, reason="ambiguous_mp4"):
    if not condition:
        raise IntakeError(reason)


def boxes(data, start, end):
    """Only ordinary 32-bit boxes, with absolute offsets into the snapshot."""
    result = {}
    for _ in range(MAX_ROWS):
        if start == end:
            return result
        require(start + 8 <= end)
        length, tag = struct.unpack_from(">I4s", data, start)
        require(8 <= length <= end - start)
        result.setdefault(tag, []).append((start + 8, start + length))
        start += length
    raise IntakeError("box_limit")


def one(group, tag):
    require(len(group.get(tag, ())) == 1)
    return group[tag][0]


def body(data, group, tag):
    start, end = one(group, tag)
    return memoryview(data)[start:end]


def scale(header):
    require(len(header) >= 20 and header[0] == 0)
    value = int.from_bytes(header[12:16], "big")
    require(value > 0)
    return value


def expand(table, signed=False):
    require(len(table) >= 8 and bytes(table[:4]) == bytes(4))
    rows = int.from_bytes(table[4:8], "big")
    require(0 < rows <= MAX_ROWS and len(table) == 8 + rows * 8)
    values = []
    for count, value in struct.iter_unpack(">II", table[8:]):
        require(0 < count <= MAX_ROWS - len(values))
        require(value < 2**31 if signed else value > 0)
        values.extend([value] * count)
    return values


def track_clock(data, track, table, timescale, movie_scale):
    durations = expand(body(data, table, b"stts"))
    offsets = (expand(body(data, table, b"ctts"), True)
               if b"ctts" in table else [0] * len(durations))
    require(len(offsets) == len(durations))
    start = origin = 0
    limit = None
    if b"edts" in track:
        edits = boxes(data, *one(track, b"edts"))
        raw = body(data, edits, b"elst")
        require(len(raw) in (20, 32) and bytes(raw[:4]) == bytes(4))
        rows = list(struct.iter_unpack(">IiI", raw[8:]))
        require(len(rows) == int.from_bytes(raw[4:8], "big"))
        require(all(n > 0 and rate == 65536 for n, _, rate in rows))
        if len(rows) == 2:
            require(rows[0][1] == -1)
            start = Fraction(rows[0][0] * timescale, movie_scale)
            require(start.denominator == 1)
            start = int(start)
        length, origin, _ = rows[-1]
        require(origin >= 0)
        limit = Fraction(length * timescale, movie_scale)
    pts = []
    dts = 0
    for duration, offset in zip(durations, offsets):
        pts.append(dts + offset - origin)
        dts += duration
    pts.sort()
    require(pts[0] == 0 and len(set(pts)) == len(pts), "edit_or_duplicate")
    if limit is not None:
        require(pts[-1] < limit and abs(limit - dts) < Fraction(timescale, movie_scale),
                "edit_boundary")
    return [start + t for t in pts], durations


def layout(data):
    root = boxes(data, 0, len(data))
    movie = boxes(data, *one(root, b"moov"))
    require(b"moof" not in root and b"mvex" not in movie, "fragmented")
    movie_scale = scale(body(data, movie, b"mvhd"))
    require(len(movie.get(b"trak", [])) == 2, "track_count")
    clocks = []
    for span, kind, codec in zip(movie[b"trak"], (b"vide", b"soun"), (b"avc1", b"fLaC")):
        track = boxes(data, *span)
        mdia = boxes(data, *one(track, b"mdia"))
        require(body(data, mdia, b"hdlr")[8:12] == kind, "track_order")
        unit = scale(body(data, mdia, b"mdhd"))
        info = boxes(data, *one(mdia, b"minf"))
        table = boxes(data, *one(info, b"stbl"))
        a, b = one(table, b"stsd")
        require(data[a:a+8] == struct.pack(">II", 0, 1))
        entries = boxes(data, a+8, b)
        require(len(entries) == 1)
        p, end = one(entries, codec)
        if kind == b"vide":
            require(end >= p+78)
            children = boxes(data, p+78, end)
            one(children, b"avcC")
            require(b"clap" not in children)
            position = p+24
        else:
            require(b"ctts" not in table)
        pts, durations = track_clock(data, track, table, unit, movie_scale)
        clocks.append((unit, pts, durations))
    return position, clocks


def capture(args, cap):
    """Stop on diagnostics, output overrun or timeout. No shell or input prompts."""
    with tempfile.TemporaryFile() as err, subprocess.Popen(
            args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err) as proc:
        timer = threading.Timer(90, proc.kill)
        timer.start()
        try:
            data = proc.stdout.read(cap + 1)
            require(len(data) <= cap, "output_limit")
            require(proc.wait() == 0 and not err.tell() and timer.is_alive(), "decode")
            return data
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()


def probe(path, clocks, size, raw=False):
    opts = ["-f", "h264", "-protocol_whitelist", "file"] if raw else LIMITS
    fields = ("frame=stream_index,pts,duration,pkt_duration,width,height,pix_fmt,"
              "nb_samples,interlaced_frame:stream=time_base,sample_rate,channels")
    result = json.loads(capture(["ffprobe", "-v", "warning", *opts,
                                 "-show_entries", fields, "-of", "json", str(path)], 8*MIB))
    frames = result["frames"]
    require(len(result["streams"]) == (1 if raw else 2))
    video = [r for r in frames if r["stream_index"] == 0]
    require(len(video) == len(clocks[0][1]) and all(
        (r["width"], r["height"]) == size and r["pix_fmt"] == "yuv420p"
        and r["interlaced_frame"] == 0 for r in video), "video_shape")
    if raw:
        return
    timing = []
    for index, (unit, pts, durations) in enumerate(clocks):
        stream = result["streams"][index]
        require(stream["time_base"] == f"1/{unit}")
        rows = [r for r in frames if r["stream_index"] == index]
        require([r["pts"] for r in rows] == pts, "clock_disagreement")
        lengths = [r.get("duration", r.get("pkt_duration")) for r in rows]
        require(all(n and n > 0 for n in lengths), "duration")
        if index:
            require(int(stream["sample_rate"]) == unit and stream["channels"] in (1, 2))
            require([r["nb_samples"] for r in rows] == durations == lengths, "audio_clock")
        timing.append(lengths)
    return timing


def decode(path, args, cap, raw=False):
    opts = ["-f", "h264", "-protocol_whitelist", "file"] if raw else LIMITS
    return capture(["ffmpeg", "-nostdin", "-v", "warning", "-xerror", *opts,
                    *(["-apply_cropping", "0"] if raw else []),
                    "-noautorotate", "-i", str(path), *args, "-"], cap)


def compare_planes(small, large, visible, full, count):
    a = b = 0
    for _ in range(count):
        for divisor in (1, 2, 2):
            w, h = [(v + divisor - 1)//divisor for v in visible]
            width, height = [v//divisor for v in full]
            for row in range(h):
                k = b + row * width
                require(small[a:a+w] == large[k:k+w], "visible_pixels")
                a += w
            b += width * height
    require(a == len(small) and b == len(large), "pixel_count")


def recover(name, folder, *, budget=256*MIB):
    src, dest = local_path(name), local(folder)
    require(src.suffix.lower() == ".mp4" and src.stat().st_size <= 32*MIB, "short_mp4_only")
    with src.open("rb") as f:
        data = bytearray(f.read(32*MIB+1))
    require(len(data) <= 32*MIB)
    digest = sha256(data).hexdigest()
    pos, clocks = layout(data)
    visible = struct.unpack_from(">HH", data, pos)
    report = inspect_media(src, timeout=90)
    require(report["sha256"] == digest and not report["unprocessed"], "source_changed")
    video, audio = report["streams"]
    geo = video["geometry"]
    require(geo.get("sample_size") == "stream_mismatch" and not video["display_transform"]
            and "matrix_frame" not in geo and geo.get("avc_aspect") != "unverified"
            and tuple(geo["decoded_dimensions"]) == visible, "no_clear_crop")
    full = w, h = tuple(geo["stream_dimensions"])
    require(w % 16 == h % 16 == 0 and w >= visible[0] > 0 and h >= visible[1] > 0
            and visible != full, "unsupported_crop")
    count = len(clocks[0][1])
    volume = count * w * h * 3
    pcm_size = sum(clocks[1][2]) * audio["channels"] * 4
    require(volume <= 64*MIB and pcm_size <= 16*MIB, "short_clip_only")
    need = 3*len(data) + 2*volume + 8*MIB
    require(need <= min(budget, shutil.disk_usage(dest).free), "space")
    video_args = ["-map", "0:v:0", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt"]
    pcm = ["-map", "0:a:0", "-f", "s32le"]
    with tempfile.TemporaryDirectory(dir=dest, prefix=".edges-") as tmp:
        root = Path(tmp)
        raw, copy = root/"stream.264", root/"working.bin"
        raw.write_bytes(decode(src, ["-map", "0:v:0", "-c:v", "copy", "-bsf:v",
                                    "h264_mp4toannexb", "-f", "h264"], 2*len(data)))
        probe(raw, clocks, full, True)
        original = probe(src, clocks, visible)
        struct.pack_into(">HH", data, pos, w, h)
        copy.write_bytes(data)
        require(probe(copy, clocks, full) == original, "timing_changed")
        audio_bytes = decode(src, pcm, pcm_size)
        require(len(audio_bytes) == pcm_size and audio_bytes == decode(copy, pcm, pcm_size),
                "audio_changed")
        yuv = video_args + ["yuv420p"]
        pixels = decode(copy, yuv, volume//2)
        require(pixels == decode(raw, yuv, volume//2, True), "stream_pixels")
        compare_planes(decode(src, yuv, volume//2), pixels, visible, full, count)
        rgb = decode(copy, video_args + ["rgb24"], volume)
        require(len(rgb) == volume, "rgb_count")
        raw.unlink()
        copy.unlink()
        output = root/"pending"
        rows = []
        with ZipFile(output, "x") as archive:
            for i, t in enumerate(clocks[0][1]):
                file = f"{i:06}.png"
                frame = png(rgb[i*w*h*3:(i+1)*w*h*3], w, h)
                archive.writestr(file, frame)
                rows.append(dict(file=file, pts=t, duration=original[0][i],
                                 sha256=sha256(frame).hexdigest()))
            info = dict(status="recovered_unreviewed", original=report, visible=visible,
                        full=full, time_base=video["time_base"], frames=rows,
                        audio_pts=clocks[1][1], audio_samples=clocks[1][2],
                        audio_time_base=audio["time_base"], pcm_s32le_sha256=sha256(audio_bytes).hexdigest(),
                        warning="Край может быть выравниванием. Звук в оригинале. Просмотр не засчитан.")
            archive.writestr("index.json", json.dumps(info, ensure_ascii=False, indent=2))
        with ZipFile(output) as check:
            require(check.testzip() is None and output.stat().st_size <= budget, "archive")
        require(fingerprint(src) == digest, "source_changed")
        # Publish atomically without replacing an existing file. Requires hard links.
        target = dest / ("edges-" + digest + ".zip")
        os.link(output, target)
        return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Вернуть край короткого MP4 для отдельной проверки")
    parser.add_argument("file")
    parser.add_argument("folder")
    args = parser.parse_args()
    try:
        print(recover(args.file, args.folder))
    except (ValueError, KeyError, OSError, TypeError, struct.error, ArithmeticError) as exc:
        raise SystemExit("Нет подтверждения: " + (str(exc) if isinstance(exc, IntakeError)
                                                  else "файл, каталог, инструменты или формат"))
