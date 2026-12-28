"""Read-only local MP4/WebM intake. Python 3.9+, installed FFmpeg and ffprobe."""
import argparse
from contextlib import contextmanager
import struct
from collections import Counter
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import subprocess
import threading
import tempfile
import sys

LIMITS = ["-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm"]
META = ("stream=index,codec_type,codec_name,time_base,sample_rate,channels,start_time,duration,nb_frames,sample_aspect_ratio"
        ":stream_side_data=rotation,displaymatrix,side_data_type:stream_disposition=attached_pic,default:stream_tags=title,language,handler_name:format=format_name,start_time,duration")


class IntakeError(ValueError):
    pass


def local_path(name):
    # Reject network syntax before filesystem access. Use a local drive, never a mapped share.
    name = str(name)
    if name.replace(chr(92), "/").startswith("//") or ":" in name[len(Path(name).drive):]:
        raise IntakeError("local_file_required")
    p = Path(name)
    if p.suffix.lower() not in (".mp4", ".webm"):
        raise IntakeError("extension")
    p = p.resolve(strict=True)
    if str(p).replace(chr(92), "/").startswith("//") or not p.is_file():
        raise IntakeError("local_file_required")
    return p


def fingerprint(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def run(args, stage, consume, timeout, warnings=None):
    # No shell, no raw diagnostic text in reports, bounded memory even for long recordings.
    with tempfile.TemporaryFile() as err, subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=err) as proc:
        timer = threading.Timer(timeout, proc.kill)
        timer.start()
        try:
            while True:
                line = proc.stdout.readline(65537)
                if not line:
                    break
                if len(line) > 65536:
                    raise IntakeError(stage)
                consume(line)
            code = proc.wait()
            if not timer.is_alive():
                raise IntakeError("timeout")
            if stage == "frames" and err.tell():
                err.seek(0)
                for line in err:
                    if not (line.startswith(b"Unsupported codec with id ") or
                            b"] Using non-standard frame rate " in line):
                        raise IntakeError(stage)
            if err.tell() and warnings is not None:
                warnings.add(stage + "_diagnostic")
            if code or (err.tell() and warnings is None):
                raise IntakeError(stage)
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()


def num(value):
    return None if value in (None, "N/A") else Fraction(value)


def sec(value):
    return None if value is None else float(value)


def display_transform(stream):
    """Use fixed-point matrix entries, since angle alone loses reflections."""
    for item in stream.get("side_data_list", []):
        if "displaymatrix" not in item and item.get("side_data_type") != "Display Matrix":
            continue
        try:
            rows = [line.split(":", 1)[1].split()
                    for line in item.get("displaymatrix", "").splitlines() if line.strip()]
            if len(rows) != 3 or any(len(row) != 3 for row in rows):
                return "unknown"
            a, b, u, c, d, v, _, _, w = (int(x) for row in rows for x in row)
        except (ValueError, IndexError, AttributeError):
            return "unknown"
        if u or v or w != 1 << 30 or a*d == b*c:
            return "unknown"
        if a*d < b*c:
            return "mirror"
        if (a, b, c, d) == (65536, 0, 0, 65536):
            return "identity"
        if a == d and b == -c and item.get("rotation"):
            return "rotation"
        return "other"
    return None


def aspect(value):
    if value in (None, "N/A", "0:1"):
        return None
    try:
        a, b = map(int, value.split(":"))
        if min(a, b) > 0:
            ratio = Fraction(a, b)
            return f"{ratio.numerator}:{ratio.denominator}"
    except ValueError:
        pass
    return "?"


def matrix_key(value):
    return tuple(" ".join(row.partition(":")[2].split())
                 for row in value.replace(r"\n", "\n").splitlines() if row.strip())


IDENTITY = ("65536 0 0", "0 65536 0", "0 0 1073741824")


def video_tolerance(duration, tick):
    """Allow one rounding tick only when it is shorter than the last display."""
    return tick if duration > tick else 0


class Track:
    def __init__(self, info):
        self.info = info
        self.tick = Fraction(info["time_base"])
        self.audio = info["codec_type"] == "audio"
        self.first = self.last = self.end = None
        self.count = self.gaps = self.overlaps = 0
        self.max_gap = Fraction(0)
        self.samples_duration = Fraction(0)
        self.max_skew = Fraction(0)
        self.flags = set()
        self.intervals = []
        self.video_ticks = Counter()
        self.padding = Fraction(0)
        self.geometry = {}
        self.previous_sar = None
        self.frame_size = None
        self.variable_size = False
        self.container_matrices = {matrix_key(i["displaymatrix"])
                                   for i in info.get("side_data_list", []) if "displaymatrix" in i}
        if not self.audio:
            self.note_aspect(aspect(info.get("sample_aspect_ratio")))

    def note_aspect(self, sar):
        if sar not in (None, "1:1"):
            values = self.geometry.setdefault("pixel_ratios", [])
            if sar not in values:
                if len(values) < 8:
                    values.append(sar)
                else:
                    self.geometry["more_ratios"] = True

    def note_matrix(self, value):
        matrix = matrix_key(value)
        if matrix != IDENTITY and matrix not in self.container_matrices:
            self.geometry.setdefault("matrix_frame", self.count - 1)


    def add(self, frame):
        self.count += 1
        pts = num(frame.get("pts"))
        if not self.audio:
            size = tuple(int(frame[k]) if frame.get(k) not in (None, "N/A") else None
                         for k in ("width", "height"))
            if self.frame_size is None:
                self.frame_size = size
            elif self.frame_size != size:
                self.variable_size = True
            sar = aspect(frame.get("sample_aspect_ratio"))
            self.note_aspect(sar)
            if (self.count > 1 and sar != self.previous_sar and
                    (sar not in (None, "1:1") or self.previous_sar not in (None, "1:1"))):
                self.geometry.setdefault("change_frame", self.count - 1)
                if self.count - 1 == self.geometry["change_frame"] and pts is not None:
                    self.geometry["change_pts_s"] = sec(pts * self.tick)
            self.previous_sar = sar
        if pts is None:
            self.flags.add("missing_pts")
            self.end = None
            return
        t = pts * self.tick
        duration = num(frame.get("duration", frame.get("pkt_duration")))
        if self.audio and frame.get("nb_samples"):
            length = Fraction(int(frame["nb_samples"]), int(self.info["sample_rate"]))
        else:
            length = duration * self.tick if duration else None
        if not self.audio and duration and duration > 0:
            self.video_ticks[duration] += 1
        if self.audio and length:
            if self.first is not None:
                self.max_skew = max(self.max_skew, abs(t-self.first-self.samples_duration))
            self.samples_duration += length
        if self.audio and length and self.info.get("codec_name") in ("aac", "opus"):
            self.padding = max(self.padding, min(length, Fraction(1, 20)))
        if self.count == 1:
            self.first = t
        if self.last is not None and t <= self.last:
            self.flags.add("non_increasing_pts")
        if self.end is not None:
            delta = t - self.end
            tolerance = self.tick if self.audio else video_tolerance(self.end-self.last, self.tick)
            if abs(delta) > tolerance:
                self.intervals.append(dict(kind="gap" if delta > 0 else "overlap",
                                           from_s=sec(min(t, self.end)), to_s=sec(max(t, self.end))))
            if delta > tolerance:
                self.gaps += 1
                self.max_gap = max(self.max_gap, delta)
                self.flags.add("timestamp_gap")
            if delta < -tolerance:
                self.overlaps += 1
                self.flags.add("timestamp_overlap")
        self.last = t
        self.end = t + length if length and length > 0 else None
        if self.end is None:
            self.flags.add("unknown_frame_duration")

    def report(self):
        i = self.info
        start, duration = num(i.get("start_time")), num(i.get("duration"))
        if not self.count:
            raise IntakeError("empty_stream")
        declared = None if self.audio else num(i.get("nb_frames"))
        if declared not in (None, self.count):
            self.flags.add("frame_count_mismatch")
        if start is not None and self.first is not None and abs(start-self.first) > max(self.tick, self.padding):
            self.flags.add("start_mismatch")
        if None not in (self.end, start, duration) and abs(self.end-start-duration) > max(self.tick, self.padding, Fraction(1, 1000)):
            self.flags.add("duration_mismatch")
        # A muxer may extend one sample over lost frames. A hold is not proof of a gap.
        threshold = advisory = None
        if self.video_ticks:
            middle = (sum(self.video_ticks.values()) + 1) // 2
            for ticks, count in sorted(self.video_ticks.items()):
                middle -= count
                if middle <= 0:
                    threshold = min(Fraction(1), ticks * self.tick * 3)
                    advisory = ticks * self.tick * Fraction(3, 2)
                    break
            # A global median can hide a long sample in a faster section.
            # Adjacent tick counts alone are consistent with CFR rounding.
            if max(self.video_ticks) - min(self.video_ticks) > 1:
                self.flags.add("variable_frame_duration")
            if max(self.video_ticks) * self.tick > threshold:
                self.flags.add("possible_video_hold")
            elif max(self.video_ticks) * self.tick > advisory:
                self.flags.add("possible_short_hold")
        rotation = next((item["rotation"] for item in i.get("side_data_list", [])
                         if "rotation" in item), 0)
        if self.audio and self.max_skew > self.tick:
            self.flags.add("sample_clock_drift")
        tags = i.get("tags", {})
        return dict(geometry=self.geometry, title=tags.get("title") or tags.get("handler_name"),
                    language=tags.get("language"), default=bool(i.get("disposition", {}).get("default")),
                    stretch_threshold_s=sec(advisory), display_transform=display_transform(i),
                    channels=i.get('channels'), hold_threshold_s=sec(threshold), index=i["index"], rotation=rotation, max_sample_skew_s=sec(self.max_skew), kind=i["codec_type"], codec=i.get("codec_name"),
                    time_base=i["time_base"], declared_start_s=sec(start),
                    declared_duration_s=sec(duration), frames=self.count,
                    decoded_samples=(int(self.samples_duration*int(i["sample_rate"]))
                                     if self.audio and i.get("sample_rate") else None),
                    declared_frames=(int(declared) if declared and declared > 0
                                     and declared.denominator == 1 else None),
                    first_pts_s=sec(self.first), last_pts_s=sec(self.last),
                    last_end_s=sec(self.end), gaps=self.gaps, max_gap_s=sec(self.max_gap),
                    overlaps=self.overlaps, intervals=self.intervals,
                    padding_tolerance_s=sec(self.padding), flags=sorted(self.flags))


@contextmanager
def _mp4_reader(path):
    with Path(path).open("rb") as src:
        remaining = 32768

        def read(pos, end, n):
            if pos + n > end:
                raise ValueError
            src.seek(pos)
            data = src.read(n)
            if len(data) != n:
                raise ValueError
            return data

        def boxes(bounds, names):
            nonlocal remaining
            pos, end = bounds
            while pos < end:
                remaining -= 1
                if remaining < 0:
                    raise ValueError
                size, name = struct.unpack(">I4s", read(pos, end, 8))
                body = pos + 8
                if size == 1:
                    size, = struct.unpack(">Q", read(body, end, 8))
                    body += 8
                elif not size:
                    size = end - pos
                pos += size
                if pos < body or pos > end:
                    raise ValueError
                if name in names:
                    yield body, pos

        def single(bounds, name):
            item, = boxes(bounds, (name,))
            return item

        yield (0, src.seek(0, 2)), read, boxes, single


# A read-only comparison with the MP4 presentation clock. No seek, second
# decode, media copy or timestamp correction. Limit the extra sample index.
CLOCK_LIMIT = 131072


class _ClockIssue(ValueError):
    """Only internally generated explanations may reach the intake report."""
    def __init__(self, reason, note):
        super().__init__(note)
        self.reason = reason


def _require_clock(ok):
    if not ok:
        raise ValueError("unsupported or ambiguous MP4 clock")


VIDEO_BOUNDS_ERROR = "Нельзя подтвердить длительности показа кадров MP4. Возможны пропуски."


def _check_video_steps(durations, offsets):
    # stts advances decoding time. Sorting by PTS does not convert its
    # variable steps into display durations, including the final sample.
    if not all(durations) or (any(offsets) and min(durations) != max(durations)):
        raise IntakeError(VIDEO_BOUNDS_ERROR)


def _clock_tables(path, tracks, *, require_video_bounds=False, video_edit=None, audio_edit=None):
    """Expected samples in presentation order, identified by local byte ranges."""
    with _mp4_reader(path) as (bounds, read, boxes, single):
        movie = single(bounds, b"moov")
        if any(boxes(bounds, (b"moof",))) or any(boxes(movie, (b"mvex",))):
            raise _ClockIssue("fragmented", "Время фрагментированного MP4 не проверено.")
        low, high = single(bounds, b"mdat")

        def scale(parent, tag):
            pos, end = single(parent, tag)
            version = read(pos, end, 1)[0]
            _require_clock(version in (0, 1))
            tick, = struct.unpack(">I", read(pos + (12, 20)[version], end, 4))
            _require_clock(tick)
            return tick

        def rows(parent, tag, fmt, limit=CLOCK_LIMIT):
            pos, end = single(parent, tag)
            header, n = struct.unpack(">II", read(pos, end, 8))
            size = n * struct.calcsize(fmt)
            _require_clock(not header and 0 < n <= limit and pos+8+size == end)
            return struct.iter_unpack(fmt, read(pos+8, end, size))

        def runs(table, tag):
            values = []
            for count, value in rows(table, tag, ">II"):
                _require_clock(0 < count <= CLOCK_LIMIT-len(values))
                _require_clock(value < 2**31)
                values.extend([value]*count)
            return values

        movie_rate = scale(movie, b"mvhd")
        result, ranges = {}, []
        by_kind = {t.audio: t for t in tracks.values()}
        parts = list(boxes(movie, (b"trak",)))
        _require_clock(len(parts) == len(tracks) == len(by_kind))
        for part in parts:
            mdia = single(part, b"mdia")
            pos, end = single(mdia, b"hdlr")
            kind = read(pos+8, end, 4)
            _require_clock(kind in (b"vide", b"soun"))
            audio = kind == b"soun"
            track = by_kind.pop(audio)
            rate = scale(mdia, b"mdhd")
            _require_clock(track.tick == Fraction(1, rate))
            if audio:
                _require_clock(rate == int(track.info["sample_rate"]))
            lead = origin = 0
            limit = None
            if any(boxes(part, (b"edts",))):
                edits = list(rows(single(part, b"edts"), b"elst", ">IiI", 2))
                if any(speed != 65536 for _, _, speed in edits):
                    raise _ClockIssue("edit_rate", "Скорость монтажной правки отличается от 1×.")
                _require_clock(all(n for n, _, _ in edits))
                if len(edits) == 2:
                    _require_clock(edits[0][1] == -1)
                    lead, remainder = divmod(edits[0][0]*rate, movie_rate)
                    if remainder:
                        units = "отсчётов звука" if audio else "тиков видеодорожки"
                        raise _ClockIssue(
                            "fractional_empty_edit",
                            f"Начальная пауза MP4 составляет {lead} + "
                            f"{Fraction(remainder, movie_rate)} {units}. "
                            "Точная привязка без округления не подтверждена.")
                length, origin, _ = edits[-1]
                _require_clock(origin >= 0)
                limit = Fraction(length*rate, movie_rate)
            table = single(single(mdia, b"minf"), b"stbl")
            pos, end = single(table, b"stsd")
            _require_clock(read(pos, end, 8) == struct.pack(">II", 0, 1))
            durations = runs(table, b"stts")
            # A zero duration on the final picture does not change any PTS.
            # The separate duration check still owns the unknown tail.
            _require_clock(all(durations if audio else durations[:-1]))
            n = len(durations)
            offsets = runs(table, b"ctts") if any(boxes(table, (b"ctts",))) else [0]*n
            _require_clock(len(offsets) == n and not (audio and any(offsets)))
            pos, end = single(table, b"stsz")
            header, fixed, count = struct.unpack(">III", read(pos, end, 12))
            _require_clock(not header and count == n and end-pos == 12+(0 if fixed else n*4))
            sizes = [fixed]*n if fixed else struct.unpack(">%dI" % n, read(pos+12, end, 4*n))
            _require_clock(all(sizes) and not any(boxes(table, (b"stz2",))))
            mapping = list(rows(table, b"stsc", ">III"))
            _require_clock(mapping[0][0] == 1 and all(k and desc == 1 for _, k, desc in mapping))
            _require_clock(all(a[0] < b[0] for a, b in zip(mapping, mapping[1:])))
            use64 = any(boxes(table, (b"co64",)))
            _require_clock(not use64 or not any(boxes(table, (b"stco",))))
            chunks = rows(table, b"co64" if use64 else b"stco", ">Q" if use64 else ">I")
            index = dts = group = 0
            samples = []
            for j, (pos,) in enumerate(chunks, 1):
                if group+1 < len(mapping) and mapping[group+1][0] == j:
                    group += 1
                amount = mapping[group][1]
                _require_clock(index+amount <= n)
                first = pos
                for i in range(index, index+amount):
                    samples.append((dts+offsets[i]-origin, pos, sizes[i], durations[i]))
                    pos += sizes[i]
                    dts += durations[i]
                _require_clock(low <= first < pos <= high)
                ranges.append((first, pos))
                index += amount
            _require_clock(index == n and group == len(mapping)-1)
            samples.sort()
            _require_clock(all(a[0] < b[0] for a, b in zip(samples, samples[1:])))
            visible = []
            for pts, pos, size, duration in samples:
                if limit is not None and pts >= limit:
                    break
                if pts < 0 and (not audio or pts+duration <= 0):
                    continue
                # First audio packet may be trimmed, not silently discarded.
                visible.append((pos, size, lead+max(pts, 0), duration+min(pts, 0)))
            _require_clock(visible)
            if audio and audio_edit is not None:
                # Keep packet lengths intact for EditClock.observe. Clip only
                # the comparison interval, in whole native sample periods.
                packet_end = visible[-1][2]+visible[-1][3]
                stop = packet_end if limit is None else min(packet_end, lead+limit)
                # dts covers ALL stts runs, even whole packets omitted by
                # the demuxer. A leading empty edit is not stored sound.
                # Count whole periods usable for comparison, not AAC padding.
                stored = dts - origin
                used = int(stop) - lead
                _require_clock(0 <= used <= stored)
                audio_edit.update(
                    movie_timescale=movie_rate, sample_rate=rate,
                    media_start_samples=origin, lead_samples=lead,
                    stored_after_start_samples=stored, comparison_samples=used,
                    excluded_stored_samples=stored-used,
                    excluded_whole_packet_samples=stored-(packet_end-lead),
                    edit_end_s=None if limit is None else float((lead+limit)*track.tick),
                    packet_end_s=float(packet_end*track.tick),
                    packet_overrun_samples=packet_end-int(stop),
                    partial_sample_excluded=stop.denominator != 1)
            if require_video_bounds and not audio:
                # A terminal zero sample strictly outside the visible interval
                # at the edit boundary contributes no displayed frame.
                if (limit is not None and len(visible) == n-1
                        and samples[-1][0] == limit and samples[-1][3] == 0):
                    durations = durations[:-1]
                _check_video_steps(durations, offsets)
                if video_edit is not None:
                    # Metadata only. Never decode excluded samples or rebase frame 0.
                    before = sum(pts < 0 for pts, *_ in samples)
                    overlap = 0
                    if before:
                        pts, _, _, step = samples[before-1]
                        overlap = max(0, pts+step)
                    video_edit.update(
                        stored_samples=n, excluded_start=before,
                        excluded_end=n-before-len(visible),
                        edit_start_s=float(lead*track.tick),
                        edit_end_s=None if limit is None else float((lead+limit)*track.tick),
                        excluded_start_overlap_s=float(overlap*track.tick),
                        last_overrun_s=(0.0 if limit is None else
                                        float(max(0, visible[-1][2]+visible[-1][3]-lead-limit)
                                              * track.tick)))
            result[track.info["index"]] = visible
        ranges.sort()
        _require_clock(all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])))
        return result


def audio_tail_note(edit):
    count = edit.get("excluded_stored_samples", 0)
    if not count:
        return ""
    ms = format(1000 * count / edit["sample_rate"], ".8g").replace(".", ",")
    return (f"Из сравнения исключён хвост звука по таблице MP4 — {count} отсч. "
            f"({ms} мс), включая неполный отсчёт, если он есть. "
            "Содержимое за границей монтажа не проверено. ")


class EditClock:
    """Never infer a relative offset from matching starts or a partial sample."""
    def __init__(self, path, tracks):
        self.tables = {}
        self.delta = {}
        self.issue = None
        try:
            self.audio_edit = {}
            self.tables = _clock_tables(path, tracks, audio_edit=self.audio_edit)
        except _ClockIssue as exc:
            self.issue = (exc.reason, str(exc))
        except (KeyError, ValueError, TypeError, OSError, struct.error, OverflowError):
            pass

    def observe(self, track, frame):
        if not self.tables:
            return
        try:
            key = track.info["index"]
            expected = self.tables[key]
            pos, size, pts, duration = expected[track.count-1]
            _require_clock(int(frame["pkt_pos"]) == pos and int(frame["pkt_size"]) == size)
            if track.audio:
                actual = int(frame["nb_samples"])
                # AAC padding at the tail does not move this packet's start.
                _require_clock(actual == duration or
                               (track.info["codec_name"] == "aac" and track.count == len(expected)
                                and duration < actual <= 2048 and track.count > 1))
            delta = int(frame["pts"])-pts
            _require_clock(self.delta.setdefault(key, delta) == delta)
        except (ValueError, KeyError, IndexError, TypeError):
            self.tables.clear()

    def report(self, tracks):
        unknown = dict(state="unknown", note="Не удалось сверить время кадров со шкалой MP4. "
                       "Возможен сдвиг. Сверьте с исходной записью.")
        if self.issue:
            reason, note = self.issue
            unknown.update(reason=reason, note=note + " " + unknown["note"])
        if not self.tables or any(t.count != len(self.tables[k]) for k, t in tracks.items()):
            return unknown
        shifts = {t.audio: self.delta[k]*t.tick for k, t in tracks.items()}
        # Do not cancel a common translation or claim a good audio reference
        # when the decoder moved audio too.
        if shifts.get(True):
            return unknown
        delta = shifts[False]
        if delta:
            amount = format(abs(float(delta))*1000, ".9g").replace(".", ",")
            when = "раньше" if delta < 0 else "позже"
            note = (f"Кадры в разборе идут на {amount} мс {when}, чем указано в MP4. "
                    + ("Метки звука совпали со шкалой файла. " if True in shifts else "")
                    + "В начале мог пропасть кадр. Сверьте с исходной записью.")
        else:
            note = ("Метки совпали со шкалой MP4. Это не подтверждает "
                    "правильность монтажа и воспроизведения.")
        result = dict(state="shift" if delta else "aligned", video_delta_s=str(delta),
                      note=audio_tail_note(self.audio_edit) + note,
                      matched={str(k): t.count for k, t in tracks.items()})
        if self.audio_edit:
            result["audio_edit"] = self.audio_edit
        return result


def mp4_description(path, *, display=False):
    """Read only bounded headers. Ambiguous video tracks/descriptions fail closed."""
    with _mp4_reader(path) as (bounds, read, boxes, single):
        movie = single(bounds, b"moov")
        video = None
        for track in boxes(movie, (b"trak",)):
            media = single(track, b"mdia")
            h, end = single(media, b"hdlr")
            if read(h + 8, end, 4) != b"vide":
                continue
            if video is not None:
                raise ValueError
            video = media
            if display:
                header, limit = single(track, b"tkhd")
                version = read(header, limit, 1)[0]
                if version not in (0, 1) or limit-header != (84, 96)[version]:
                    raise ValueError
                dimensions = struct.unpack(">II", read(limit-8, limit, 8))
                if not all(dimensions):
                    raise ValueError
        if video is None:
            raise ValueError
        stsd, end = single(single(single(video, b"minf"), b"stbl"), b"stsd")
        if read(stsd, end, 8) != struct.pack(">II", 0, 1):
            raise ValueError
        types = (b"avc1", b"avc3")
        if display:
            types += (b"vp09", b"vp08", b"hvc1", b"hev1", b"av01", b"mp4v")
        entry, = boxes((stsd + 8, end), types)
        start, entry_end = entry
        if entry_end != end or start - stsd not in (16, 24):
            raise ValueError
        header = read(start, end, 78)
        sample = struct.unpack_from(">HH", header, 24)
        children = start + 78, end
        if display:
            if any(boxes(children, (b"clap",))):
                return dimensions, "aperture", sample
        else:
            single(children, b"avcC")
        ratios = list(boxes(children, (b"pasp",)))
        if not ratios:
            return (dimensions, None, sample) if display else None
        (p, end), = ratios
        a, b = struct.unpack(">II", read(p, end, 8))
        if not a or not b or end != p + 8:
            raise ValueError
        ratio = Fraction(a, b)
        return (dimensions, ratio, sample) if display else ratio


def avc_description(path):
    return mp4_description(path)


def matches_display(dimensions, size, sar):
    """Project width at the stated height, preserving 16.16 precision."""
    w, h = dimensions
    x, y = size
    expected = Fraction(h*x, y) * sar
    unit = 1 << 16
    # Accept fixed-point truncation/rounding, or a whole-pixel rendition
    # of a fractional width. Do not round an explicit fractional header.
    error = abs(w - expected)
    return (error < 1 or
            (w % unit == h % unit == 0 and error < unit and
             expected % unit != 0 and error * 500 <= expected))


def track_display(path, track):
    if (track.variable_size or not track.frame_size or
            not all(v and v > 0 for v in track.frame_size) or
            display_transform(track.info) not in (None, "identity")):
        return "unverified"
    try:
        dimensions, ratio, sample = mp4_description(path, display=True)
        if sample != track.frame_size:
            # Only allow exact macroblock padding for AVC. The separate
            # elementary-stream pass must still confirm every visible frame.
            padded = track.info.get("codec_name") == "h264" and all(
                d in (f, (f + 15) // 16 * 16) for d, f in zip(sample, track.frame_size))
            track.geometry["sample_dimensions"] = sample
            track.geometry["decoded_dimensions"] = track.frame_size
            if padded:
                track.geometry["possible_padding"] = True
            else:
                track.geometry["sample_size"] = "conflict" if all(sample) else "unverified"
        if ratio == "aperture":
            return "aperture"
        if ratio is None:
            value = aspect(track.info.get("sample_aspect_ratio")) or "1:1"
            ratio = Fraction(value.replace(":", "/"))
        if not matches_display(dimensions, track.frame_size, ratio):
            return "conflict"
    except (OSError, ValueError, struct.error):
        return "unverified"
    return None


def compare_stream(source, probe, expected, ratio, timeout, size=None, geometry=None):
    """Drain both diagnostic streams concurrently, retaining no message bodies."""
    issue = threading.Event()
    expired = threading.Event()

    def drain(pipe):
        while pipe.read(8192):
            issue.set()

    opts = dict(stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    with subprocess.Popen(source, stdin=subprocess.DEVNULL, **opts) as writer:
        try:
            reader = subprocess.Popen(probe, stdin=writer.stdout, **opts)
        except BaseException:
            writer.kill()
            raise
        writer.stdout.close()

        def stop():
            expired.set()
            for proc in (writer, reader):
                if proc.poll() is None:
                    proc.kill()

        with reader:
            timer = threading.Timer(timeout, stop)
            timer.start()
            threads = []
            try:
                for pipe in (writer.stderr, reader.stderr):
                    thread = threading.Thread(target=drain, args=(pipe,))
                    thread.start()
                    threads.append(thread)
                count = 0
                conflict = False
                while True:
                    line = reader.stdout.readline(65537)
                    if not line:
                        break
                    if len(line) > 65536:
                        raise ValueError
                    if not line.strip() or line.startswith(b"side_data|"):
                        continue
                    kind, *fields = line.strip().split(b"|")
                    if kind != b"frame":
                        raise ValueError
                    row = dict(item.split(b"=", 1) for item in fields if b"=" in item)
                    if b"sample_aspect_ratio" not in row:
                        raise ValueError
                    if size is not None:
                        raw = int(row.get(b"width", 0)), int(row.get(b"height", 0))
                        if min(raw) <= 0 or geometry is None:
                            raise ValueError
                        if raw != size and "stream_size_frame" not in geometry:
                            geometry.pop("possible_padding", None)
                            geometry.update(sample_size="stream_mismatch", stream_size_frame=count,
                                            stream_dimensions=raw, decoded_dimensions=size)
                    count += 1
                    value = row[b"sample_aspect_ratio"]
                    if ratio is not None and value not in (b"N/A", b"0:1"):
                        a, b = map(int, value.split(b":"))
                        if min(a, b) <= 0:
                            raise ValueError
                        conflict |= Fraction(a, b) != ratio
                codes = writer.wait(), reader.wait()
            finally:
                timer.cancel()
                for proc in (writer, reader):
                    if proc.poll() is None:
                        proc.kill()
                for thread in threads:
                    thread.join()
            if any(codes) or expired.is_set() or issue.is_set() or count != expected:
                return "unverified"
            return "conflict" if conflict else None


def check_avc(path, index, count, limits, timeout, size=None, geometry=None):
    try:
        ratio = avc_description(path)
        source = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", *limits,
                  "-i", str(path), "-map", f"0:{index}", "-c:v", "copy",
                  "-bsf:v", "h264_mp4toannexb", "-f", "h264", "pipe:1"]
        probe = ["ffprobe", "-v", "error", "-protocol_whitelist", "pipe",
                 "-f", "h264", "-show_entries", "frame=width,height,sample_aspect_ratio",
                 "-of", "compact", "pipe:0"]
        return compare_stream(source, probe, count, ratio, timeout, size, geometry)
    except (OSError, ValueError, struct.error):
        return "unverified"


def inspect_media(name, *, timeout=7200, expected_sha256=None, max_end_s=None):
    path = local_path(name)
    digest = fingerprint(path)
    if expected_sha256 is not None and digest != expected_sha256.lower():
        raise IntakeError("source_mismatch")
    probe = ["ffprobe", "-v", "warning", *LIMITS]
    diagnostics = set()
    versions = {"module": "V02.1", "edit_clock": 1}
    for program in ("ffmpeg", "ffprobe"):
        lines = []
        run([program, "-version"], "version", lines.append, timeout)
        versions[program] = lines[0].decode("utf8", "replace").split()[2]
    data = bytearray()

    def collect(line):
        if len(data) + len(line) > 1024 * 1024:
            raise IntakeError("metadata_size")
        data.extend(line)

    run([*probe, "-show_entries", META, "-of", "json", str(path)], "metadata", collect, timeout, diagnostics)
    try:
        meta = json.loads(data)
    except ValueError:
        raise IntakeError("metadata") from None
    fmt = meta["format"]
    wanted = "mp4" if Path(name).suffix.lower() == ".mp4" else "webm"
    if wanted not in fmt["format_name"].split(","):
        raise IntakeError("container_family")
    tracks = {s["index"]: Track(s) for s in meta["streams"] if
              s["codec_type"] in ("audio", "video") and not s.get("disposition", {}).get("attached_pic")}
    extras = [dict(index=s["index"], kind=s["codec_type"], codec=s.get("codec_name"))
              for s in meta["streams"] if s["index"] not in tracks]
    video = [t for t in tracks.values() if not t.audio]
    audio = [t for t in tracks.values() if t.audio]
    if not video:
        raise IntakeError("video_required")

    # Optional rejection only. Metadata can never establish a successful review.
    if max_end_s is not None:
        for track in [fmt, *(t.info for t in tracks.values())]:
            length = num(track.get("duration"))
            if length is not None and (num(track.get("start_time")) or 0) + length > max_end_s:
                raise IntakeError("declared_limit")

    def decode(line):
        if line.strip():
            raise IntakeError("decode")

    run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", *LIMITS, "-i", str(path),
         *[arg for i in tracks for arg in ("-map", f"0:{i}")], "-fps_mode", "passthrough", "-enc_time_base:v", "demux", "-f", "null", "-"], "decode", decode, timeout)

    current = None
    clock = EditClock(path, tracks) if wanted == "mp4" else None

    def consume(line):
        nonlocal current
        if line.startswith(b"subtitle|"):
            current = None
            return
        if not line.strip():
            return
        fields = [part.split("=", 1) for part in line.decode("ascii").strip().split("|")
                  if "=" in part]
        if line.startswith(b"frame|"):
            row = dict(fields)
            current = tracks.get(int(row["stream_index"]))
            if current:
                current.add(row)
                if clock:
                    clock.observe(current, row)
        elif not line.startswith(b"side_data|"):
            raise IntakeError("frames")
        if current and not current.audio:
            for key, value in fields:
                if key.split(":")[-1] == "displaymatrix":
                    current.note_matrix(value)

    run([*probe, "-show_frames", "-show_entries",
         "frame=stream_index,pts,pkt_pos,pkt_size,duration,pkt_duration,nb_samples,width,height,sample_aspect_ratio:frame_side_data=displaymatrix", "-of", "compact", str(path)],
        "frames", consume, timeout, diagnostics)
    if wanted == "mp4":
        for t in video:
            result = track_display(path, t)
            if result:
                t.geometry["track_display"] = result
            if t.info.get("codec_name") == "h264":
                result = check_avc(path, t.info["index"], t.count, LIMITS, timeout,
                                   t.frame_size, t.geometry)
                if result == "unverified":
                    t.geometry.pop("possible_padding", None)
                    t.geometry.setdefault("sample_size", "unverified")
                if result:
                    t.geometry["avc_aspect"] = result
    if fingerprint(path) != digest:
        raise IntakeError("source_changed")
    if expected_sha256 is None:
        for t in audio:
            if t.info.get("codec_name") == "opus":
                t.flags.add("opus_unverified")
    reports = [t.report() for t in tracks.values()]
    flags = {flag for t in tracks.values() for flag in t.flags}
    flags.update(diagnostics)
    edit_clock = clock.report(tracks) if clock else None
    if edit_clock and edit_clock["state"] != "aligned":
        flags.add("mp4_clock_" + edit_clock["state"])
    if extras:
        flags.add("unprocessed_streams")
    padding = max(t.padding for t in tracks.values())
    if len(video) != 1 or len(audio) > 1:
        flags.add("choose_streams")
    offset = tail = None
    if len(video) == len(audio) == 1 and None not in (audio[0].first, video[0].first):
        offset = audio[0].first - video[0].first
        if offset:
            flags.add("av_offset")
    if len(video) == len(audio) == 1 and None not in (audio[0].end, video[0].end):
        tail = audio[0].end - video[0].end
        if abs(tail) > max(audio[0].tick, video[0].tick, padding):
            flags.add("av_end_difference")
    start, duration = num(fmt.get("start_time")), num(fmt.get("duration"))
    if start is None or not duration or duration < 0 or any(t.end is None for t in tracks.values()):
        flags.add("unknown_bounds")
    else:
        # Container clocks may include a leading offset or encoder padding.
        if abs(max(t.end for t in tracks.values()) - (start + duration)) > max(padding, Fraction(1, 1000)):
            flags.add("container_end_discrepancy")
    return dict(status="review" if flags else "decoded", sha256=digest,
                readable=True, edit_clock=edit_clock, end_confirmed=None, versions=versions, unprocessed=extras,
                reference_match=True if expected_sha256 is not None else None,
                timestamps="discontinuous" if any(t.intervals for t in tracks.values())
                else "unknown" if flags.intersection({"mp4_clock_unknown", "mp4_clock_shift", "missing_pts", "unknown_frame_duration",
                                                       "non_increasing_pts", "variable_frame_duration",
                                                       "possible_video_hold", "possible_short_hold"}) else "no_gap_detected",
                container_family=fmt["format_name"], start_s=sec(start), duration_s=sec(duration),
                audio="present" if audio else "absent", audio_minus_video_s=sec(offset),
                audio_end_minus_video_s=sec(tail), streams=reports, flags=sorted(flags), screen_checked=False, audio_checked=False)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description="Проверить локальную запись без изменения оригинала")
    parser.add_argument("file")
    parser.add_argument("--sha256")
    args = parser.parse_args()
    try:
        report = inspect_media(args.file, expected_sha256=args.sha256)
    except (ValueError, OSError, KeyError, ArithmeticError) as exc:
        print(json.dumps(dict(status="incomplete", reason=str(exc) if isinstance(exc, IntakeError)
                              else "file_tools_or_metadata")))
        raise SystemExit(2)
    print(json.dumps(report, indent=2))
