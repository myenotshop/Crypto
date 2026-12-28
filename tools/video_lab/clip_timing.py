"""Local, post-review MP4 evidence only. Never writes a journal or media."""
import argparse
from contextlib import contextmanager
import tempfile
import threading
from fractions import Fraction
import json
import subprocess
from types import SimpleNamespace

import media

try:
    import numpy as np
except ImportError:
    np = None

RATE = 8000
STEP = 3840  # 480 ms
PIXELS = 32 * 18
LIMIT = 60


def require(ok, message):
    if not ok:
        raise media.IntakeError(message)


def raw(path, args, bound):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", *media.LIMITS,
           "-threads", "1", "-noautorotate", "-i", str(path), *args, "-"]
    result = subprocess.run(cmd, capture_output=True, timeout=120)
    require(not result.returncode and not result.stderr and len(result.stdout) <= bound,
            "Не удалось проверить объём декодированных данных")
    return result.stdout


# Keep one output tick per input tick in both raw passes. Nominal FPS
# can round distinct presentation timestamps to the same output DTS.
_VIDEO_CLOCK = ("-fps_mode", "passthrough", "-enc_time_base:v", "demux")


def decode(path, info):
    clock = info["edit_clock"]
    if not clock or clock["state"] not in ("aligned", "shift"):
        detail = (clock or {}).get("note", "")
        raise media.IntakeError(("Не проверено время MP4. " + detail).strip())
    require(not set(info["flags"]).difference({
        "av_offset", "av_end_difference", "mp4_clock_shift", "possible_video_hold",
        "frame_count_mismatch", "unknown_bounds", "unknown_frame_duration",
        "variable_frame_duration", "possible_short_hold", "start_mismatch", "duration_mismatch", "container_end_discrepancy"
    }), "Есть дополнительные предупреждения при чтении")
    streams = {s["kind"]: s for s in info["streams"]}
    require(len(info["streams"]) == 2 and set(streams) == {"audio", "video"}
            and streams["audio"]["channels"] in (1, 2), "Нужны видео и одна моно- или стереодорожка")
    tracks = {}
    for s in streams.values():
        tick = Fraction(s["time_base"])
        tracks[s["index"]] = SimpleNamespace(audio=s["kind"] == "audio", tick=tick,
                                             info=dict(s, sample_rate=1/tick))
    video_edit, audio_edit = {}, {}
    table = media._clock_tables(path, tracks, require_video_bounds=True,
                                video_edit=video_edit, audio_edit=audio_edit)
    v, a = streams["video"], streams["audio"]
    vr, ar = table[v["index"]], table[a["index"]]
    vt, at = tracks[v["index"]].tick, tracks[a["index"]].tick
    require(all(x[2]+x[3] == y[2] for x, y in zip(vr, vr[1:])),
            media.VIDEO_BOUNDS_ERROR)
    require(all(x[2]+x[3] == y[2] for x, y in zip(ar, ar[1:])), "Разрыв звука")
    packet_samples = sum(x[3] for x in ar)
    samples = packet_samples-audio_edit["packet_overrun_samples"]
    padding = 2048 if a["codec"] == "aac" else 0
    observed = a["decoded_samples"]
    require(samples > 0 and observed is not None and samples <= observed <= packet_samples+padding,
            "Не проверена граница звука")
    audio_edit.update(decoded_samples=observed, excluded_decoded_samples=observed-samples,
                      sample_rate=int(1/at))
    duration = samples*at
    times = np.array([float(x[2]*vt) for x in vr])
    end = max(float(ar[0][2]*at+duration), times[-1]+float(vr[-1][3]*vt))
    require(end <= LIMIT and len(vr) <= 1800, "Пилот до 60 с и 1800 кадров на файл")
    video = raw(path, ["-map", "0:v:0", "-vf", "scale=32:18:flags=area,format=gray",
                       *_VIDEO_CLOCK, "-frames:v", str(len(vr)+1),
                       "-f", "rawvideo"], PIXELS*len(vr))
    require(len(video) == len(vr)*PIXELS, "Число кадров изменилось")
    frames = np.frombuffer(video, np.uint8).reshape(-1, PIXELS).astype(np.float32)
    # Trim BEFORE rate conversion. Otherwise the filter can mix excluded
    # samples into the last audible milliseconds of the comparison.
    audio = raw(path, ["-map", "0:a:0", "-af", f"atrim=end_sample={samples}",
                       "-ar", str(RATE), "-t", str(LIMIT+1),
                       "-f", "s16le"], 2*a["channels"]*RATE*(LIMIT+1))
    pcm = np.frombuffer(audio, "<i2").astype(float).reshape(-1, a["channels"])/32768
    count = int(duration*RATE)
    require(0 < count <= len(pcm) <= count+1, "Число отсчётов изменилось")
    # MP4 samples in presentation order. Never fill a gap with a hold
    # inferred from the next timestamp or the audio duration.
    bounds = [(pts*vt, (pts+length)*vt) for _, _, pts, length in vr]
    return SimpleNamespace(frames=frames, times=times, pcm=pcm[:count],
                           video_bounds=bounds, video_edit=video_edit, audio_begin=ar[0][2]*at,
                           rate=int(1/at), samples=samples, audio_edit=audio_edit,
                           padding=padding,
                           start=float(ar[0][2]*at), end=end)


# Interpolate only near the best absolute peak. A half-sample cut can
# otherwise lose the entire match at 8 kHz. Never extrapolate past the ends.
if np is not None:
    _TAPS = np.arange(-24, 25)
    _PHASE = np.arange(-4, 5)/8
    _KERNEL = np.sinc(_PHASE[:, None]-_TAPS)*np.hanning(len(_TAPS))


def audio_candidates(pcm):
    # Sliding normalized correlation against every possible source start.
    n = len(pcm)-STEP+1
    require(n > 0, "Слишком короткий оригинал")
    size = 1 << (len(pcm)+STEP-2).bit_length()
    spectrum = np.fft.rfft(pcm, size)

    def sums(x):
        prefix = np.r_[0., np.cumsum(x)]
        return prefix[STEP:]-prefix[:-STEP]

    norm = np.sqrt(np.maximum(0, sums(pcm*pcm)-sums(pcm)**2/STEP))

    def locate(block):
        x = block-block.mean()
        energy = np.sqrt(x @ x)
        if energy < .002*np.sqrt(STEP):
            return None, False
        cross = np.fft.irfft(spectrum*np.fft.rfft(x[::-1], size), size)[STEP-1:len(pcm)]
        score = cross/(np.maximum(norm, .001*np.sqrt(STEP))*energy)
        j = int(np.abs(score).argmax())
        peak, at = score[j], j
        if 24 <= j < n-24 and abs(peak) >= .5:
            refined = _KERNEL @ score[j-24:j+25]
            best = int(np.abs(refined).argmax())
            peak, at = refined[best], j+float(_PHASE[best])
        # Even an inverted, delayed or repeated copy in another channel
        # is competition for this assignment.
        competing = abs(peak) >= .50
        if not .93 <= peak <= 1.01:
            return None, competing
        score[max(0, j-24):j+25] = 0
        return (at if np.max(np.abs(score)) < .55 else None), competing
    return locate


def audio_positions(pcm):
    locate = audio_candidates(pcm)
    return lambda block: locate(block)[0]


def assignments(block, searches):
    pairs = [[search(x) for search in searches] for x in block.T]
    for row in pairs:
        for j, (at, _) in enumerate(row):
            if (at is not None and sum(hit for _, hit in row) == 1
                    and sum(other[j][1] for other in pairs) == 1):
                yield (j, at)
                break
        else:
            yield None


def image_offset(clip, original, begin, stop, anchors=None):
    indexes = np.flatnonzero((clip.times >= begin) & (clip.times < stop))
    offsets = []
    for i in indexes:
        if not i or np.mean(np.abs(clip.frames[i]-clip.frames[i-1])) < .6:
            continue
        errors = np.mean(np.abs(original.frames-clip.frames[i]), axis=1)
        j = int(errors.argmin())
        best = errors[j]
        errors[j] = np.inf
        if best > 3 or errors.min() < max(1.5, best*1.5+.45):
            continue
        if anchors is not None and np.max(np.abs(original.frames[j]-clip.frames[i])) <= 20:
            anchors.append((int(i), j))
        offsets.append((clip.times[i], clip.times[i]-original.times[j]))
    if len(offsets) < 3 or offsets[-1][0]-offsets[0][0] < .24:
        return None
    shifts = [x[1] for x in offsets]
    if np.ptp(shifts) > .002 or begin-max(shifts) < -1e-6:
        return None
    return float(np.median(shifts)), len(shifts)


def listening_hints(rows, clip, original, channel):
    """Rank local discrepancies, never infer content or alter timing evidence."""
    groups = {}
    for row in rows:
        label = row["source_channel"]
        k = round((row["start_s"]-clip.start)*RATE)
        point = (row["original_audio_s"]-original.start)*RATE
        j = round(point)
        row["listen"] = "unmeasured"
        # Timestamps rounded to microseconds. Do not round fractional
        # alignment into an artificial discrepancy in broadband sound.
        if abs(point-j) > .01 or min(k, j) < 0:
            continue
        a = original.pcm[j:j+STEP, int(label == "R")]
        b = clip.pcm[k:k+STEP, channel]
        if min(len(a), len(b)) != STEP:
            continue
        a, b = a-a.mean(), b-b.mean()
        if min(a@a, b@b) < STEP*1e-6:
            continue
        error = b-a*((a@b)/(a@a))
        ratio = float(np.sqrt((error@error)/(b@b)))
        row["residual_ratio"] = round(ratio, 6)
        groups.setdefault(label, []).append((row, ratio))

    for group in groups.values():
        values = np.array([v for _, v in group])
        baseline = np.median(values)
        spread = np.median(np.abs(values-baseline))
        # Pilot heuristics for navigation only. A common difference can
        # be an encoder, filtering, or a change throughout the recording.
        threshold = baseline+max(.015, 6*spread)
        for row, value in group:
            if len(group) < 5:
                row["listen"] = "few_samples"
            elif baseline >= .12:
                row["listen"] = "high_background"
            elif value > threshold:
                row["listen"] = "first"
            else:
                row["listen"] = "full"


def listen_first(rows, end):
    """Merge padded playback intervals on the clip clock, not review spans."""
    intervals = []
    for row in rows:
        if row["listen"] != "first":
            continue
        start = max(0, round(row["start_s"]-STEP/RATE, 6))
        stop = round(min(end, row["end_s"]+STEP/RATE), 6)
        if intervals and intervals[-1][1] >= start:
            intervals[-1][1] = max(intervals[-1][1], stop)
        else:
            intervals.append([start, stop])
    return intervals


def evidence(clip, original, *, picture_anchors=None):
    count = clip.pcm.shape[1]
    require(count == original.pcm.shape[1], "Разное число каналов")
    searches = [audio_candidates(x) for x in original.pcm.T]
    channels = [[] for _ in searches]
    for k in range(0, len(clip.pcm)-STEP+1, STEP):
        start = clip.start+k/RATE
        stop = clip.start+(k+STEP)/RATE
        matches = list(assignments(clip.pcm[k:k+STEP], searches))
        pairs = [] if picture_anchors is not None else None
        image = image_offset(clip, original, start, stop, pairs) if any(matches) else None
        if image and pairs is not None:
            picture_anchors[k] = pairs
        for windows, match in zip(channels, matches):
            if not image or not match:
                windows.append(None)
                continue
            dv, hits = image
            source, at = match
            da = start-(original.start+at/RATE)
            windows.append((start, stop, dv, da, hits, source))
    results = [supported(windows, clip.end, count) for windows in channels]
    for index, (rows, _) in enumerate(results):
        listening_hints(rows, clip, original, index)
    return results


def supported(windows, end, count):
    # Reject isolated hits, even if many lie on opposite sides of a gap.
    result = []
    for i, row in enumerate(windows):
        if not row:
            continue
        for left in range(max(i-2, 0), min(i+1, len(windows)-2)):
            group = windows[left:left+3]
            if (all(group) and len({r[5] for r in group}) == 1
                    and all(np.ptp([r[col] for r in group]) <= .002 for col in (2, 3))):
                start, stop, dv, da, hits, source = row
                result.append(dict(start_s=round(start, 6), end_s=round(stop, 6),
                                   source_channel="LR"[source] if count == 2 else "mono",
                                   image_hits=hits, relative_ms=round((dv-da)*1000, 3),
                                   original_video_s=round(start-dv, 6),
                                   original_audio_s=round(start-da, 6)))
                break
    gaps = []
    last = 0
    for row in result:
        if row["start_s"] > last:
            gaps.append([last, row["start_s"]])
        last = row["end_s"]
    if round(end, 6) > last:
        gaps.append([last, round(end, 6)])
    return result, gaps


# Secondary listening guide only. The timing estimator still works at 8 kHz.
BANDS = ((4000, 6000), (6000, 8000), (8000, 11000),
         (11000, 13000), (13000, 16000), (16000, 20000))


def native(path, track):
    rate = track.rate
    require(8000 <= rate <= 96000 and rate % 50 == 0, "Частота вне пилота")
    channels = track.pcm.shape[1]
    data = raw(path, ["-map", "0:a:0", "-t", str(LIMIT+1), "-f", "f32le"],
               (LIMIT+1)*rate*channels*4)
    pcm = np.frombuffer(data, "<f4").reshape(-1, channels)
    require(track.samples <= len(pcm) <= track.samples+track.padding and
            np.isfinite(pcm).all(), "Не проверены исходные отсчёты")
    return pcm[:track.samples]


def spectra(data, rate, offset, channel, *, dense=False):
    """23 or 45 overlapping spectra strictly inside this accepted 480 ms block."""
    hop = rate//50
    start = round(offset*rate)
    if start < 0 or start+24*hop > len(data):
        return None
    samples = data[start:start+24*hop, channel]
    windows = np.lib.stride_tricks.sliding_window_view(samples, 2*hop)
    # At 22050 Hz a 10 ms step alternates between 220 and 221 samples.
    frames = windows[np.arange(45)*hop//2] if dense else windows[::hop]
    taper = np.hanning(2*hop)
    return np.fft.rfft(frames*taper) / np.sqrt(hop*(taper@taper))


def levels(spectrum):
    power = abs(spectrum)**2
    # 25 Hz bins, upper bound exclusive.
    return np.stack([power[:, lo//25:hi//25].sum(axis=1)
                     for lo, hi in ((200, 3400),)+BANDS], axis=1)


def masked_detail(a, b, aligned, active, start, summary=None):
    """Local outliers only. Estimate a fixed complex transfer per 250 Hz.
    Never pool baselines across blocks, channels or gaps.
    """
    if active.sum() < 36:
        return dict(state="sparse")
    def pool(values):
        return values.reshape(len(active), -1, 10).sum(axis=2)
    x, y = pool(abs(a)**2), pool(abs(b)**2)
    xy = pool(aligned)
    fit = xy[active] / np.maximum(y[active], 1e-20)
    gain = np.median(fit.real, axis=0) + 1j*np.median(fit.imag, axis=0)
    err = np.maximum(0, x + abs(gain)**2*y - 2*(xy*gain.conj()).real)
    base = np.median(x[active].sum(axis=1))
    floor = np.median(err[active], axis=0)
    mad = np.median(abs(err[active]-floor), axis=0)
    # Fixed minimum relative to total band power, plus a codec noise allowance.
    limit = np.maximum(max(base*.00025, 1e-10), np.maximum(20*floor, floor+24*mad))
    bounds = 10*np.log10(limit/base)
    out = dict(state="local_only", threshold_db_range=[round(float(v), 2)
                                                       for v in (bounds.min(), bounds.max())])
    if floor.sum() > .25*base:
        out.update(state="high_background")
        return out
    if summary is not None:
        # A partial edit can bias a narrow fit even in unchanged frames.
        # Require disagreement with a second, robust band-wide fit as well.
        broad = np.median(fit.real) + 1j*np.median(fit.imag)
        wide = x + abs(broad)**2*y - 2*(xy*broad.conjugate()).real
        residual = np.maximum(0, np.minimum(wide, err))/base
        centre = np.median(residual[active], axis=0)
        summary.update(active=active, residual=residual, floor=centre,
                       mad=np.median(abs(residual[active]-centre), axis=0), base=base)
    out["changes_s"] = residual_spans(active, err, limit, start)
    return out


def residual_spans(active, err, limit, start):
    hits = active[:, None] & (err > limit)
    spans = []
    for i in np.flatnonzero((hits[:-2] & hits[1:-1] & hits[2:]).any(axis=1)).tolist():
        left, right = round(start+.01*i, 6), round(start+.01*i+.06, 6)
        if spans and left <= spans[-1][1]:
            spans[-1][1] = right
        else:
            spans.append([left, right])
    return spans


def neighbour_extent(rows, summaries, breaks):
    """Additional, unpadded evidence. Keep even touching blocks separate."""
    result = []
    for i, row in enumerate(rows):
        start = row["start_s"]
        record = dict(start_s=start, end_s=row["end_s"])
        result.append(record)
        own = summaries.get(start)
        if not own:
            record.update(state=row.get("masked", row)["state"])
            continue
        nearby = []
        for direction in (-1, 1):
            for distance in range(1, 4):
                j = i + distance*direction
                if not 0 <= j < len(rows):
                    break
                left, right = sorted((j, j-direction))
                edge = rows[left]["end_s"]
                other = summaries.get(rows[j]["start_s"])
                if edge != rows[right]["start_s"] or edge in breaks or not other:
                    break
                nearby.append(other)
        record["neighbours"] = len(nearby)
        if len(nearby) < 3:
            record.update(state="few_neighbours")
            continue
        floor = np.median([v["floor"] for v in nearby], axis=0)
        mad = np.median([v["mad"] for v in nearby], axis=0)
        limit = np.maximum(max(.00025, 1e-10/own["base"]),
                           np.maximum(20*floor, floor+24*mad))
        bounds = 10*np.log10(limit)
        spans = residual_spans(own["active"], own["residual"], limit, start)
        # Only the supplementary long-event estimate requires a quarter block.
        # Never discard short events from the independent local replay list.
        sustained = [[a, b] for a, b in spans if round(b-a, 6) >= .12]
        record.update(state="estimate_only",
                      threshold_db_range=[round(float(v), 2) for v in (bounds.min(), bounds.max())],
                      changes_s=sustained)
    return result


def band_balance(left, right, reliable, start, original):
    """V52. One matched block, clip first. Report window support, not event edges."""
    def spans(mask, count):
        runs = []
        edges = np.diff(np.r_[0, mask, 0])
        for i, j in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
            if j-i >= count:
                runs.append([round(start+int(i)*.01, 6), round(start+(int(j)+3)*.01, 6)])
        return runs

    result = []
    for col in range(1, len(BANDS)+1):
        def stronger(x, y):
            # Power, relative to each side's own low band. No division in pauses.
            return (reliable & (x[:, col] > np.maximum(1e-8, x[:, 0]*1e-5))
                    & (x[:, col]*y[:, 0] >= 10**1.2*y[:, col]*x[:, 0]))
        result.append(dict(clip_start_s=start, original_start_s=round(original, 6),
                           clip_stronger_s=spans(stronger(left, right), 2),
                           original_stronger_s=spans(stronger(right, left), 2),
                           unmeasured_s=spans(~reliable, 1)))
    return result


def shape_block(a, b, start, *, dense=False, summaries=None, balance=None, original=None):
    """One matched block. Estimate fine delay from the common low sound only."""
    cross = a[:, :min(a.shape[1], b.shape[1])] * b[:, :min(a.shape[1], b.shape[1])].conj()
    low = slice(8, 136)
    # 25 Hz grid, zero pad to 200 kHz. Positive frequencies only.
    corr = np.zeros(8000, complex)
    corr[low] = cross[:, low].sum(axis=0)
    lags = np.arange(-200, 201)
    lag = int(lags[abs(np.fft.ifft(corr)[lags]).argmax()])
    cross *= np.exp(2j*np.pi*lag/8000*np.arange(cross.shape[1]))
    pa, pb = levels(a), levels(b)
    valid = (pa[:, 0] > 1e-6) & (pb[:, 0] > 1e-6)
    def similarity(col, bins):
        return abs(cross[:, bins].sum(axis=1))/np.sqrt(
            np.maximum(1e-30, pa[:, col]*pb[:, col]))
    minimum = 12 if dense else 6
    step = .01 if dense else .02
    clock_ok = (valid.sum() >= minimum and
                np.median(similarity(0, low)[valid]) >= .8)
    if dense and clock_ok:
        # Check independent timing at both ends before subtracting sound.
        edge = np.zeros((2, 8000), complex)
        edge[:, low] = [cross[:12, low].sum(axis=0), cross[-12:, low].sum(axis=0)]
        delays = lags[abs(np.fft.ifft(edge)[:, lags]).argmax(axis=1)]
        stable = abs(delays[0]-delays[1]) <= 3
        reliable = valid & (similarity(0, low) >= .8)
    if dense and balance is not None:
        usable = reliable if clock_ok and stable else np.zeros_like(valid)
        balance.append(band_balance(pa, pb, usable, start, original))
    items = []
    for col, (lo, hi) in enumerate(BANDS, 1):
        item = dict(start_s=start, end_s=round(start+.48, 6))
        items.append(item)
        if hi//25 >= cross.shape[1]:
            item.update(state="outside_band")
            continue
        active = (valid & (pa[:, col] > np.maximum(1e-8, pa[:, 0]*1e-6))
                  & (pb[:, col] > np.maximum(1e-8, pb[:, 0]*1e-6)))
        item["active_frames"] = int(active.sum())
        if not clock_ok:
            item.update(state="uncertain_delay")
            continue
        if active.sum() < minimum:
            item.update(state="insufficient_signal")
            continue
        score = similarity(col, slice(lo//25, hi//25))
        mid = np.median(score[active])
        spread = np.median(abs(score[active]-mid))
        item.update(median=round(float(mid), 4), correction_us=lag*5)
        threshold = mid-max(.25, 6*spread)
        if mid < .6 or threshold < .3:
            item.update(state="high_background")
            continue
        if dense:
            threshold = min(threshold, mid-.35)
            bins = slice(lo//25, hi//25)
            if stable:
                summary = {} if summaries is not None else None
                item["masked"] = masked_detail(a[:, bins], b[:, bins], cross[:, bins],
                                               active & reliable, start, summary)
                if summary:
                    summaries[col-1][start] = summary
            else:
                item["masked"] = dict(state="unstable_delay")
        hit = active & (score < threshold)
        spans = []
        for i in np.flatnonzero(hit[:-1] & hit[1:]).tolist():
            left = round(start+step*i, 6)
            right = round(left+.04+step, 6)
            if spans and left <= spans[-1][1]:
                spans[-1][1] = right
            else:
                spans.append([left, right])
        item.update(state="local_only", changes_s=spans)
    return pa, pb, items


def joint_reason(left, right, offsets):
    if left["end_s"] != right["start_s"]:
        return "gap"
    if left["source_channel"] != right["source_channel"]:
        return "channel_change"
    tolerance = 30e-6 + 1e-12
    for key in ("original_audio_s", "original_video_s"):
        if abs(right[key]-left[key]-.48) > tolerance:
            return key.removesuffix("_s")+"_jump"
    a, b = (offsets.get(row["start_s"]) for row in (left, right))
    if a is None or b is None:
        return "uncertain_delay"
    if abs(a-b) > tolerance:
        return "fine_jump"
    return None


def background_review(rows):
    """V51. One decision per original 480 ms block, never count joints twice."""
    warnings, missing = [], []
    for row in rows:
        if row["kind"] != "block":
            continue
        local = row.get("masked", {})
        span = [row["start_s"], row["end_s"]]
        if local.get("state") != "local_only" or "threshold_db_range" not in local:
            missing.append(span)
        elif local["threshold_db_range"][1] > -10:
            warnings.append(span)
    def seconds(spans):
        return round(sum(b-a for a, b in spans), 6)
    message = "Подмену исключить нельзя. Прослушайте оба файла целиком."
    if warnings:
        message = "Ненадёжный фон. Возможны сжатие, изменение громкости или замена звука. " + message
    if missing:
        message = "В части блоков фон не измерен. " + message
    return dict(message=message, unreliable_s=warnings, unreliable_seconds=seconds(warnings),
                unmeasured_s=missing, unmeasured_seconds=seconds(missing))


def band_report(blocks, rates, end, extra=(), summaries=None, breaks=(), balance=()):
    clip, source = np.concatenate([x[1] for x in blocks]), np.concatenate([x[2] for x in blocks])
    valid = (source[:, 0] > 1e-6) & (clip[:, 0] > 1e-6)
    gain = 10*np.log10((clip[:, 0]+1e-14)/(source[:, 0]+1e-14))
    bands = []
    for col, (lo, hi) in enumerate(BANDS, 1):
        item = dict(hz=[lo, hi])
        bands.append(item)
        unavailable = [name for name, rate in zip(("clip", "original"), rates)
                       if hi > rate*.49]
        if unavailable:
            item.update(state="outside_band", unavailable=unavailable)
            continue
        shapes = [block[3][col-1] for block in blocks]
        if balance:
            item["balance"] = [group[col-1] for group in balance]
        fine = [group[col-1] for group in extra]
        if fine:
            item["background_review"] = background_review(fine)
        item["shape_blocks"] = shapes
        item["shape_10ms"] = fine
        if summaries is not None:
            item["neighbour_extent"] = neighbour_extent(
                [row for row in fine if row["kind"] == "block"], summaries[col-1], breaks)
        details = sorted(span for row in fine for span in row.get("masked", {}).get("changes_s", []))
        item["masked_replay_s"] = listen_first(
            [dict(start_s=a, end_s=b, listen="first") for a, b in details], end)
        spans = sorted(span for shape in shapes+fine for span in shape.get("changes_s", []))
        item["shape_replay_s"] = listen_first(
            [dict(start_s=a, end_s=b, listen="first") for a, b in spans], end)
        active = valid & (source[:, col] > np.maximum(1e-8, source[:, 0]*1e-6))
        item["active_frames"] = int(active.sum())
        if active.sum() < 2:
            item["state"] = "insufficient_signal"
            continue
        delta = 10*np.log10((clip[:, col]+1e-14)/(source[:, col]+1e-14))-gain
        median = np.median(delta[active])
        mad = np.median(abs(delta[active]-median))
        item["median_db"] = round(float(median), 2)
        if active.sum()*2 < len(active):
            item["state"] = "sparse"
            limit = -9
        elif median < -9:
            item["state"] = "overall_drop"
            continue
        elif mad > 3:
            item["state"] = "unstable"
            continue
        else:
            item["state"] = "measured"
            limit = median-max(9, 6*mad)
        flags = (active & (delta < limit)).reshape(len(blocks), -1)
        spans = []
        for (start, _, _, _), hits in zip(blocks, flags):
            # Two consecutive hits. Never infer a match across a gap or cut.
            for i in np.flatnonzero(hits[:-1] & hits[1:]).tolist():
                a = round(start+i*.02, 6)
                b = round(a+.06, 6)
                if spans and a <= spans[-1][1]:
                    spans[-1][1] = b
                else:
                    spans.append([a, b])
        item["drops_s"] = spans
        item["replay_s"] = listen_first(
            [dict(start_s=a, end_s=b, listen="first") for a, b in spans], end)
    return bands


def upper_bands(paths, pair, results):
    """Use the actual source channel and clock of each match, never a global shift."""
    if not any(rows for rows, _ in results):
        return dict(state="no_alignment")
    rates = [track.rate for track in pair]
    try:
        c, o = [native(p, t) for p, t in zip(paths, pair)]
        groups, unchecked = [], []
        for index, (rows, _) in enumerate(results):
            channel = "LR"[index] if len(results)==2 else "mono"
            by_label = {}
            offsets = {}
            summaries = [{} for _ in BANDS]
            breaks = set()

            def frames(row, shift):
                ca = row["start_s"]+shift-pair[0].start
                ob = row["original_audio_s"]+shift-pair[1].start
                a = spectra(c, rates[0], ca, index, dense=True)
                b = spectra(o, rates[1], ob, int(row["source_channel"] == "R"), dense=True)
                return a, b, round(ob*rates[1])/rates[1]-round(ca*rates[0])/rates[0]

            for row in rows:
                blocks, skipped, extra, balance = by_label.setdefault(row["source_channel"], ([], [], [], []))
                start = row["start_s"]
                a, b, delta = frames(row, 0)
                if a is None or b is None:
                    skipped.append([start, row["end_s"]])
                    continue
                # Keep V47 energy and shape evidence independent of extra passes.
                blocks.append((start, *shape_block(a[::2], b[::2], start)))
                fine = shape_block(a, b, start, dense=True, summaries=summaries,
                                   balance=balance, original=row["original_audio_s"])[2]
                extra.append(fine)
                for item in fine:
                    item["kind"] = "block"
                    if "correction_us" in item:
                        offsets[start] = delta-item["correction_us"]/1e6

            for left, right in zip(rows, rows[1:]):
                reason = joint_reason(left, right, offsets)
                if not reason:
                    a, b, _ = frames(left, .24)
                    if a is None or b is None:
                        reason = "missing_samples"
                    else:
                        joint = shape_block(a, b, round(left["start_s"]+.24, 6), dense=True)[2]
                        for item in joint:
                            item["kind"] = "joint"
                        by_label[left["source_channel"]][2].append(joint)
                        if not any(item["state"] == "local_only" and hi <= min(rates)*.49
                                   for item, (_, hi) in zip(joint, BANDS)):
                            reason = "no_reliable_band"
                if reason:
                    breaks.add(left["end_s"])
                    unchecked.append(dict(clip_channel=channel, reason=reason,
                                          edges_s=[left["end_s"], right["start_s"]],
                                          replay_s=[left["start_s"], right["end_s"]]))
            for label, (blocks, skipped, extra, balance) in sorted(by_label.items()):
                extra.sort(key=lambda group: group[0]["start_s"])
                groups.append(dict(clip_channel=channel, original_channel=label, skipped_s=skipped,
                                   bands=band_report(blocks, rates, pair[0].end, extra,
                                                     summaries, breaks, balance) if blocks else []))
        return dict(state="local_only", rates_hz=rates,
                    balance_method="V52",
                    balance_note="balance — только сопоставленные блоки по 0,48 с. Время интервалов "
                                 "по вырезке. Для оригинала прибавьте original_start_s минус clip_start_s. "
                                 "clip_stronger_s — полоса сильнее в вырезке, original_stronger_s — в оригинале. "
                                 "Разница от 12 дБ относительно низких частот в двух окнах подряд. "
                                 "unmeasured_s — ненадёжная опора. Окна по 40 мс могут перекрываться. "
                                 "Возможны сжатие и шум. Пустые списки не исключают различий. "
                                 "Части оригинала вне совпадений здесь не видны. Слушайте оба файла полностью.",
                    background_method="V51",
                    background_note="Прослушайте оба файла полностью. Пустые списки не исключают подмену. "
                                    "Ниже 4 кГц эта проверка не работает. В каждой полосе отдельно "
                                    "unreliable_s — верхний порог masked своего блока выше −10 дБ, "
                                    "unmeasured_s — нет локальной оценки. Секунды только по доступным "
                                    "блокам вырезки. Не складывать полосы и каналы. Пропуски, стыки и "
                                    "отказы соседней оценки указаны отдельно.",
                    pairs=groups, joints_unchecked=unchecked,
                    extent_method="V50",
                    extent_note="neighbour_extent — подсказки от 120 мс внутри блока без запаса. Длина неизвестна "
                                "даже при низком пороге. Длинную замену может скрыть фон, "
                                "а изменение громкости или сжатие дать ложную отметку. "
                                "few_neighbours — мало соседей. Прослушать весь оригинал и вырезку.",
                    masked_note="Переслушать masked_replay_s. Возможны следы сжатия. "
                                "threshold_db_range — пороги остатка в дБ относительно мощности полосы. "
                                "unstable_delay — время меняется. Если masked отсутствует, проверка не выполнена. "
                                "Пустой список не подтверждает сохранность звука.")
    except (OSError, ValueError, ArithmeticError, subprocess.SubprocessError, AttributeError):
        return dict(state="unavailable", rates_hz=rates)


def original_coverage(original, results):
    """Complement of local matches on the native audio clock, per source."""
    # Use the precision of the published timestamps. Never extend a match
    # to video end, AAC padding or the next window across a splice.
    scale = 1_000_000
    begin = round(original.start * scale)
    end = round((original.start + original.samples / original.rate) * scale)
    width = round(STEP * scale / RATE)
    intervals = {key: [] for key in (("mono",) if len(results) == 1 else ("L", "R"))}
    for rows, _ in results:
        for row in rows:
            left = round(row["original_audio_s"] * scale)
            right = min(end, left + width)
            if right > max(left, begin):
                intervals[row["source_channel"]].append((max(left, begin), right))

    channels = {}
    for key, spans in intervals.items():
        gaps = []
        cursor = begin
        for left, right in sorted(spans):
            if left > cursor:
                gaps.append([cursor / scale, left / scale])
            cursor = max(cursor, right)
        if cursor < end:
            gaps.append([cursor / scale, end / scale])
        channels[key] = dict(state="local_matches" if spans else "no_alignment",
                             unmatched_s=gaps)
    return dict(state="computed", audio_s=[begin / scale, end / scale],
                window_s=width / scale, channels=channels,
                note="unmatched_s — интервалы звука оригинала без привязки к вырезке. "
                     "Границы приблизительны. Это не доказательство вырезания. "
                     "Даже при пустом списке могут пропасть тихая реплика или короткий звук. "
                     "Прослушать каждый канал оригинала целиком.")


def detail_size(path):
    probe = subprocess.run(["ffprobe", "-v", "error", *media.LIMITS,
                            "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", str(path)], capture_output=True, timeout=20)
    require(not probe.returncode and not probe.stderr, "probe")
    w, h = map(int, probe.stdout.strip().split(b",")[:2])
    require(min(w, h) >= 10 and not (w % 2 or h % 2) and w*h <= 3840*2160, "size_limit")
    return w, h


@contextmanager
def detail_reader(path, size, count):
    # Drain to EOF and check total even if the last requested pair was early.
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", *media.LIMITS,
           "-threads", "1", "-noautorotate", "-i", str(path), "-map", "0:v:0",
           *_VIDEO_CLOCK, "-pix_fmt", "yuv420p", "-frames:v", str(count+1),
           "-threads", "1", "-f", "rawvideo", "-"]
    n = size[0]*size[1]*3//2
    with tempfile.TemporaryFile() as err, subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=err, stdin=subprocess.DEVNULL) as proc:
        expired = threading.Event()

        def expire():
            expired.set()
            proc.kill()

        timer = threading.Timer(180, expire)
        index, frame = -1, None

        def at(target):
            nonlocal index, frame
            require(index <= target < count, "order")
            while index < target:
                frame = proc.stdout.read(n)
                require(len(frame) == n, "short_read")
                index += 1
            return frame

        try:
            timer.start()
            yield at
            at(count-1)
            require(not proc.stdout.read(1) and proc.wait() == 0 and not err.tell()
                    and not expired.is_set(), "decode")
        except (OSError, media.IntakeError) as exc:
            if expired.is_set():
                raise media.IntakeError("timeout") from exc
            raise
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()


def detail_scores(a, b, size):
    w, h = size
    scores = []
    pos = 0
    for width, height, length in ((w, h, 9), (w//2, h//2, 5), (w//2, h//2, 5)):
        pixels = width*height
        delta = np.subtract(np.frombuffer(a, np.uint8, pixels, pos),
                            np.frombuffer(b, np.uint8, pixels, pos),
                            dtype=np.int16).reshape(height, width)
        pos += pixels
        peak = 0
        for plane in (delta, delta.T):
            sums = np.cumsum(plane, axis=1, dtype=np.int32)
            window = sums[:, length-1:]
            window[:, 1:] -= sums[:, :-length]
            peak = max(peak, int(window.max()), -int(window.min()))
        scores.append(peak/length)
    return scores[0], max(scores[1:])


def line_strength(a, b, size):
    """Weakest signed local contrast across four consecutive 16-pixel blocks."""
    w, h = size
    diff = np.subtract(np.frombuffer(a, 'u1', w*h), np.frombuffer(b, 'u1', w*h),
                       dtype=np.int16).reshape(h, w)
    best = 0
    for plane in (diff, diff.T):
        length = plane.shape[1] // 16 * 16
        if length < 64:
            continue
        # A solid 100px segment covers >=5 whole blocks at any grid phase.
        blocks = plane[:, :length].reshape(len(plane), -1, 16).sum(2, dtype=np.int16)
        for signed in (blocks, -blocks):
            contrast = signed.copy()
            np.minimum(contrast[3:], signed[3:] - signed[:-3], out=contrast[3:])
            np.minimum(contrast[:-3], signed[:-3] - signed[3:], out=contrast[:-3])
            adjacent = np.minimum(contrast[:, 1:], contrast[:, :-1])
            best = max(best, int(np.minimum(adjacent[:, 2:], adjacent[:, :-2]).max()))
    return best / 16


def segment_hints(a, b, size):
    """Locate runs, keeping possible translations distinct from isolated changes."""
    w, h = size
    delta = np.subtract(np.frombuffer(b, 'u1', w*h), np.frombuffer(a, 'u1', w*h),
                        dtype=np.int16).reshape(h, w)
    found = []
    for axis, plane in (("row", delta), ("column", delta.T)):
        length = plane.shape[1] // 16 * 16
        if length < 64:
            continue
        blocks = plane[:, :length].reshape(len(plane), -1, 16).sum(2, dtype=np.int16)
        for sign in (1, -1):
            signed = blocks * sign
            mask = signed > 160
            mask[3:] &= signed[3:] - signed[:-3] > 160
            mask[:-3] &= signed[:-3] - signed[3:] > 160
            two = mask[:, 1:] & mask[:, :-1]
            runs = two[:, 2:] & two[:, :-2]
            borders = np.diff(runs.astype('i1'), axis=1, prepend=np.int8(0), append=np.int8(0))
            if np.count_nonzero(borders) > 2*(32-len(found)):
                return None  # mark the whole transition, never a partial shortlist
            for (pos, left), (_, right) in zip(np.argwhere(borders == 1),
                                               np.argwhere(borders == -1)):
                start, end = int(left)*16, (int(right)+3)*16
                found.append(dict(axis=axis, position=int(pos), start=start, end=end,
                                  sign=sign, long=end-start >= max(144, .6*plane.shape[1])))
    groups = dict(isolated=[], possible_motion=[], long_lines=[])
    # One disappearing segment cannot explain two new ones. Prefer close spans,
    # then the smallest displacement. This is a hint, never a tracking decision.
    matches = []
    for i, s in enumerate(found):
        for j, t in enumerate(found[:i]):
            if t['axis'] != s['axis'] or t['sign'] == s['sign']:
                continue
            displacement = abs(t['position']-s['position'])
            error = max(abs(t['start']-s['start']), abs(t['end']-s['end']))
            if displacement and error <= 16:
                matches.append((error, displacement, i, j))
    used = set()
    for _, _, i, j in sorted(matches):
        if i not in used and j not in used:
            used.update((i, j))
    for i, s in enumerate(found):
        paired = i in used
        s['paired'] = paired
        key = 'long_lines' if s['long'] else 'possible_motion' if paired else 'isolated'
        groups[key].append(s)
    return groups


def motion_context(nav, breaks):
    """Index existing isolated hints, without filtering or changing their order."""
    by_frame = {}
    for key in ('isolated', 'possible_motion', 'long_lines'):
        for event in nav[key]:
            by_frame.setdefault(event['frame'], []).extend(event['segments'])
    cuts = {b['frame'] for b in breaks}
    rows = []
    for event in nav['isolated']:
        i = event['frame']
        neighbours = []
        for direction in (-1, 1):
            for distance in (1, 2, 3):
                j = i + distance * direction
                if j in cuts:
                    break
                if j in by_frame:
                    neighbours.append((j, by_frame[j]))
        nearby = []
        for index, s in enumerate(event['segments']):
            support = []
            for j, items in neighbours:
                if not any(t['axis'] != s['axis'] for t in items):
                    continue
                if any(t['axis'] == s['axis']
                       and 0 < abs(t['position'] - s['position']) <= 5
                       and min(s['end'], t['end']) - max(s['start'], t['start']) >= 48
                       for t in items):
                    support.append(j)
            if len(support) >= 2:
                nearby.append(dict(index=index, frames=sorted(support)))
        rows.append(dict(frame=i, original_s=event['original_s'], nearby=nearby,
                         other=[k for k in range(len(event['segments']))
                                if not any(x['index'] == k for x in nearby)]))
    return dict(state='local_only', rows=rows, total=len(rows),
                other_transitions=sum(bool(r['other']) for r in rows),
                nearby_transitions=sum(bool(r['nearby']) for r in rows),
                note='Для каждой записи isolated указаны индексы от нуля в её segments. '
                     'nearby — в двух или более соседних переходах в пределах ±3 кадров '
                     'есть изменение по другой оси и похожий отрезок на расстоянии 1–5 '
                     'пикселей с перекрытием от 48. frames — номера этих переходов. '
                     'Возможны и перекрестие, и движение уровня автора. other — остальные. '
                     'В одном переходе могут быть оба вида. Проверять оба списка и весь '
                     'оригинал. Это не оценка важности и не зачёт.')


def navigation():
    return dict(state="local_only", isolated=[], possible_motion=[], long_lines=[],
                uncertain=[], boundaries=[],
                note="Секунды оригинала. Только переходы edges, не зачёт. row — строка, "
                     "column — столбец, position и отрезок [start,end) в пикселях от нуля, "
                     "по блокам 16. sign +1 — ярче, −1 — темнее. isolated — отдельные "
                     "изменения. paired — похожий отрезок обратного знака в другом месте, "
                     "возможно движение. Проверить также possible_motion и длинные long_lines, "
                     "там могут быть уровни. Наложение и полоса ±3 вокруг каждого отрезка "
                     "не оценены. uncertain — слишком много отрезков или нет локализации. "
                     "boundaries — кадры без соседа с одной стороны. Слабые, плавные или "
                     "стёртые сжатием линии могут пропасть. Пустота ничего не доказывает. "
                     "Смотреть весь оригинал.")


def source_lines(path, bounds, *, strict=False):
    """Local navigation only. Never feed these hints into pair selection."""
    report = dict(state="unavailable", checked_transitions=0, edges=[], differences=[],
                  busy=[], breaks=[], high_background=None,
                  note="Только оригинал, без привязки к вырезке. edges — переходы между "
                       "соседними кадрами. differences — серии отличий от опоры, не время "
                       "жизни линии. first_s и end_s — от начала шкалы оригинала, конец "
                       "исключён. busy — частые переходы, смотреть целиком. breaks — перед "
                       "этим кадром нет непрерывной пары. При high_background много отметок. "
                       "Порог >10 по яркости как в faint_lines. На краях, при движении, "
                       "сжатии и слабом контрасте возможны пропуски. Пустой список ничего "
                       "не подтверждает. Смотреть весь оригинал.")
    try:
        size = detail_size(path)
        require(max(size) >= 64 and len(bounds) >= 2, "insufficient_data")
        edges, differences, busy, breaks = [], [], [], []
        nav = navigation()
        streak = hits = 0

        def span(first, last):
            return dict(first=first, last=last, first_s=float(bounds[first][0]),
                        end_s=float(bounds[last][1]))

        with detail_reader(path, size, len(bounds)) as read:
            for i, (start, stop) in enumerate(bounds):
                require(start < stop and (not i or bounds[i-1][1] <= start), "clock")
                frame = read(i)
                if (not i or bounds[i-1][1] != start or i+1 == len(bounds)
                        or bounds[i+1][0] != stop):
                    nav['boundaries'].append(span(i, i))
                if not i or bounds[i-1][1] != start:
                    if i:
                        breaks.append(dict(frame=i, original_s=float(start)))
                    prev = ref = frame
                    anchor = i
                    streak = 0
                    continue
                score = line_strength(prev, frame, size)
                edge = score > 10
                if edge:
                    edges.append(dict(frame=i, original_s=float(start), strength=score))
                    if nav['state'] == 'local_only':
                        try:
                            groups = segment_hints(prev, frame, size)
                            when = dict(frame=i, original_s=float(start))
                            if not groups or not any(groups.values()):
                                nav['uncertain'].append(when)
                            else:
                                for key, items in groups.items():
                                    if items:
                                        nav[key].append(dict(**when, segments=items))
                        except (ValueError, ArithmeticError, LookupError, TypeError,
                                MemoryError, RuntimeError, OSError):
                            if strict:
                                raise
                            nav = navigation()
                            nav['state'] = 'unavailable'
                streak = streak+1 if edge else 0
                if streak >= 5:
                    # Rebase through a busy run, retaining even the boundary edges.
                    if streak == 5:
                        busy.append(span(i-streak, i))
                    else:
                        busy[-1].update(span(i-streak, i))
                    ref, anchor = frame, i
                    different = False
                else:
                    different = edge if anchor == i-1 else line_strength(ref, frame, size) > 10
                    if different:
                        if differences and differences[-1]["last"] == i-1 and differences[-1]["anchor"] == anchor:
                            differences[-1].update(span(differences[-1]["first"], i))
                        else:
                            differences.append(dict(anchor=anchor, anchor_s=float(bounds[anchor][0]),
                                                    **span(i, i)))
                hits += int(edge or different)
                prev = frame
        checked = len(bounds)-1-len(breaks)
        if not checked:
            nav['state'] = 'no_pairs'
        if nav['state'] == 'local_only':
            try:
                nav['motion_context'] = motion_context(nav, breaks)
            except (ValueError, ArithmeticError, LookupError, TypeError,
                    MemoryError, RuntimeError, OSError):
                if strict:
                    raise
                nav['motion_context'] = dict(state='unavailable')
        report['navigation'] = nav
        report.update(state="local_only" if checked else "no_pairs", checked_transitions=checked,
                      edges=edges, differences=differences, busy=busy, breaks=breaks,
                      high_background=4*hits >= checked if checked else None)
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, MemoryError,
            RuntimeError, subprocess.SubprocessError) as exc:
        if strict:
            raise
        report["reason"] = str(exc) if isinstance(exc, media.IntakeError) else "read_error"
    return report


def picture_detail(paths, pair, matches):
    report = dict(state="no_alignment", checked=0, changes=[],
                  high_background=None,
                  note="Только пары из принятых окон. Индексы с нуля, вырезка и оригинал. "
                       "Остальные кадры не проверены. Сверить changes с увеличением по clip_s "
                       "и original_s. При high_background много отличий, сжатие может пометить "
                       "всё. y и uv — пиковые средние со знаком по модулю на 9 и 5 отсчётах "
                       "YUV420p, порог >24. Бледные линии, мелкие штрихи и цвет могут исчезнуть "
                       "без отметки. Это не доказательство монтажа. Смотреть весь оригинал.")
    return scan_pairs(paths, pair, matches, report, faint=False)


def faint_lines(paths, pair, matches, detail):
    total = len(pair[1].video_bounds)
    report = dict(state="no_alignment", checked=0, changes=[], high_background=None,
                  original_frames=total, unchecked_original_frames=total,
                  detail_high_background=detail.get("high_background"),
                  note="Отдельный проход по опорным парам. changes — секунды вырезки и оригинала "
                       "(clip_s, original_s). Ищем горизонтали и вертикали по яркости, 4 блока "
                       "по 16 пикселей одного знака, отличие от нуля и соседей через 3 пикселя >10. "
                       "При high_background или detail_high_background отметки ненадёжны. "
                       "Наклон, пунктир, соседние линии, заливки, цвет и короткие штрихи можно "
                       "пропустить. Кадры без проверенной пары не оценены, в том числе паузы. "
                       "Пустой список не доказывает сохранность. Смотреть оригинал полностью.")
    scan_pairs(paths, pair, matches, report, faint=True)
    return report


def scan_pairs(paths, pair, matches, report, *, faint):
    # Independent decoder lifetimes: an optional slow pass cannot erase earlier hits.
    todo = sorted(set(matches))
    report.update(pairs=len(todo), unchecked_pairs=todo)
    if not todo:
        return report
    try:
        size, other = map(detail_size, paths)
        require(size == other, "different_sizes")
        require(not faint or max(size) >= 64, "short_axes")
        changes = []
        start = 0
        for _ in range(2):
            with detail_reader(paths[0], size, len(pair[0].video_bounds)) as left, \
                    detail_reader(paths[1], size, len(pair[1].video_bounds)) as right:
                previous = -1
                while start < len(todo):
                    i, j = todo[start]
                    if j < previous:
                        break
                    a, b = left(i), right(j)
                    if faint:
                        score = line_strength(a, b, size)
                        hit = dict(strength=score) if score > 10 else None
                    else:
                        y, uv = detail_scores(a, b, size)
                        hit = dict(y=round(y, 2), uv=round(uv, 2)) if max(y, uv) > 24 else None
                    if hit:
                        changes.append(dict(clip_frame=i, original_frame=j, **hit,
                                            clip_s=float(pair[0].video_bounds[i][0]),
                                            original_s=float(pair[1].video_bounds[j][0])))
                    start += 1
                    previous = j
            if start == len(todo):
                break
        if faint:
            report["unchecked_original_frames"] = report["original_frames"] - len({j for _, j in todo[:start]})
        report.update(state="partial" if start < len(todo) else "local_only",
                      changes=changes, checked=start, unchecked_pairs=todo[start:],
                      high_background=4*len(changes) >= start)
        if start < len(todo):
            report["reason"] = "pass_limit"
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, MemoryError,
            RuntimeError, subprocess.SubprocessError) as exc:
        report.update(state="unavailable",
                      reason=str(exc) if isinstance(exc, media.IntakeError) else "read_error")
    return report


def original_picture(clip, original, anchors, results, matches=None):
    """Only individual anchors within accepted windows, on the video clock."""
    accepted = {row["start_s"] for rows, _ in results for row in rows}
    # Join adjacent windows before bounding a hold. A later isolated match
    # must never bridge a rejected window. Keys use supported() precision.
    ends = {}
    for k in sorted(anchors, reverse=True):
        if round(clip.start+k/RATE, 6) in accepted:
            ends[k] = ends.get(k+STEP, (clip.audio_begin + Fraction(k+STEP, RATE)))
    spans = {}
    for k, stop in ends.items():
        for i, j in anchors[k]:
            left, right = original.video_bounds[j]
            begin, end = clip.video_bounds[i]
            # Align at this pair's presentation starts, not the median.
            length = min(right-left, end-begin, stop-begin)
            if length > 0:
                if matches is not None:
                    matches.append((int(i), int(j)))
                spans[j] = max(spans.get(j, left), left+length)

    start = cursor = original.video_bounds[0][0]
    last, finish = original.video_bounds[-1]
    known = finish > last
    gaps = []
    for j, right in sorted(spans.items()):
        left = original.video_bounds[j][0]
        if left > cursor:
            gaps.append([float(cursor), float(left)])
        cursor = max(cursor, right)
    if cursor < finish:
        gaps.append([float(cursor), float(finish)])
    return dict(state="local_matches" if spans else "no_alignment",
                video_s=[float(start), float(finish) if known else None], unmatched_s=gaps,
                tail="known" if known else "unknown", last_frame_s=float(last),
                frames=len(original.video_bounds), anchor_frames=len(spans),
                unanchored_frames=[j for j in range(len(original.video_bounds)) if j not in spans],
                max_cell_delta=20,
                note="unmatched_s — секунды оригинала без индивидуальной опоры по картинке. "
                     "unanchored_frames — номера кадров без опоры с нуля. Частичные совпадения "
                     "могут оставлять пробелы по времени. При tail=unknown с last_frame_s "
                     "длительность неизвестна. Статика, повторы, тишина и сжатие "
                     "тоже мешают привязке. Это не доказательство потери. На сетке 32×18 "
                     "даже вне списка можно пропустить линию, цифру или курсор. "
                     "Просмотреть оригинал целиком.")


def _mark_grid(copy, source):
    """V86 pilot: refuse the whole comparison on gaps, unequal clocks or cuts."""
    bounds = copy.video_bounds
    require(bounds == source.video_bounds and bounds[0][0] == 0
            and all(b == c for (_, b), (c, _) in zip(bounds, bounds[1:])),
            "different_frame_grids")
    require(copy.start == source.start == 0 and copy.pcm.shape == source.pcm.shape,
            "different_audio_grids")
    n = len(copy.pcm)//STEP
    require(n >= 3, "short_audio")
    locate = [audio_candidates(channel) for channel in source.pcm.T]
    for block in range(n):
        offset = STEP*block
        hits = list(assignments(copy.pcm[offset:offset+STEP], locate))
        require(all(hit and hit[0] == ch and abs(hit[1]-offset) <= 2
                    for ch, hit in enumerate(hits)), "uncertain_audio")
        motion = image_offset(copy, source, offset/RATE, (offset+STEP)/RATE)
        require(not motion or abs(motion[0]) <= .002, "picture_clock")
    count = sum(end <= Fraction(n*STEP, RATE) for _, end in bounds)
    require(count >= 8, "short_video")
    return count


def _mark_windows(path, size, total, count):
    """Window means over decoded 4:2:0, 8x8 in screen coordinates, stride 4."""
    w, h = size
    data = np.empty((count, 3, h//4-1, w//4-1), dtype=np.float32)
    with detail_reader(path, size, total) as read:
        for i in range(count):
            frame = np.frombuffer(read(i), dtype=np.uint8)
            pos = 0
            for plane, stride in enumerate((4, 2, 2)):
                length = (h//4)*(w//4)*stride**2
                cells = frame[pos:pos+length].reshape(h//4, stride, w//4, stride)
                sums = cells.sum(axis=(1, 3), dtype=np.uint16)
                vertical = sums[1:] + sums[:-1]
                data[i, plane] = (vertical[:, 1:] + vertical[:, :-1]) / (4*stride**2)
                pos += length
    return data


def _mark_edge(series, strength):
    changes = np.diff(series)
    jumps = np.flatnonzero(np.abs(changes) > strength/4)
    if len(jumps) != 1:
        return None
    k = int(jumps[0])+1
    if min(k, len(series)-k) < 3 or abs(changes[k-1]) < strength/2:
        return None
    if max(np.ptp(series[:k]), np.ptp(series[k:])) > strength/4:
        return None
    return k, float(changes[k-1])


def _mark_scan(a, b, times):
    # A transient can equally be a deletion and an unrelated insertion.
    # Only isolated persistent steps may contribute a timing candidate.
    votes = {}
    examined = 0
    concerns = {}
    for channel, y in np.ndindex(a.shape[1:3]):
        left, right = a[:, channel, y], b[:, channel, y]
        residual = left-right
        bias = np.median(residual, axis=0)
        noise = np.median(np.abs(residual-bias), axis=0)
        threshold = np.maximum(2., 8*noise)
        peaks = np.max(np.abs(residual-bias), axis=0)
        for col in np.flatnonzero((peaks > threshold) | (np.abs(bias) > 3) | (threshold > 6)):
            examined += 1
            require(examined <= 20000, "excessive_differences")
            x = int(col)
            box = [4*x, 4*y, 4*x+8, 4*y+8]
            power = float(peaks[x])
            reason = "weak_noisy_or_constant"
            if threshold[x] <= 6 and power >= 1.5*threshold[x]:
                one = _mark_edge(left[:, x], power)
                two = _mark_edge(right[:, x], power)
                reason = "missing_or_ambiguous"
                if one and two and .5 <= one[1]/two[1] <= 2:
                    i, j = one[0], two[0]
                    reason = "codec_or_close_edges"
                    if abs(i-j) >= 5:
                        vote = votes.setdefault((i, j), [])
                        vote.append((power, box, "YUV"[channel]))
                        continue
            concerns[reason] = concerns.get(reason, 0)+1
    rows = []
    if len(votes) == 1:
        (i, j), support = next(iter(votes.items()))
        power, box, plane = max(support)
        if len(support) >= 2:
            rows.append(dict(clip_s=times[i], original_s=times[j], frames=i-j,
                             shift_ms=round(1000*(times[i]-times[j]), 3),
                             box=box, plane=plane, windows=len(support)))
        else:
            concerns["single_window"] = 1
    elif votes:
        concerns["conflicting_times"] = sum(map(len, votes.values()))
    return rows, concerns


# V87. Inspect the entire duration of each difference, not just its edges.
# A missing moving pointer can occupy a different cell on every frame.
_MARK_FAILURES = (ValueError, OSError, ArithmeticError, LookupError, MemoryError,
                  subprocess.SubprocessError)


def _local_difference(left, right, size):
    """Peak mean absolute Y/U/V residual in overlapping 8x8 display cells."""
    cols, rows = (n//4 for n in size)
    peak = np.zeros((rows-1, cols-1), dtype=np.float32)
    offset = 0
    for scale in (4, 2, 2):
        length = rows*cols*scale*scale
        x = np.frombuffer(left, np.uint8, length, offset)
        y = np.frombuffer(right, np.uint8, length, offset)
        diff = np.subtract(x, y, dtype=np.int16)
        np.abs(diff, out=diff)
        tile = diff.reshape(rows, scale, cols, scale).sum((1, 3), dtype=np.int32)
        block = tile[1:] + tile[:-1]
        np.maximum(peak, (block[:, 1:] + block[:, :-1]) * (0.25/scale**2), out=peak)
        offset += length
    row, col = np.unravel_index(peak.argmax(), peak.shape)
    high = float(peak[row, col])
    # Ignore a few isolated cells when estimating compression noise.
    # Broad disagreements remain review items even with no isolated peak.
    rank = peak.size - 1 - min(160, peak.size//20)
    floor = max(4.5, 2*float(np.partition(peak.ravel(), rank)[rank]))
    widespread = np.count_nonzero(peak > 9) >= max(1, peak.size//20)
    box = [int(4*col), int(4*row), int(4*col+8), int(4*row+8)]
    return high, floor, bool(widespread), box


def _append_interval(intervals, start, stop):
    if intervals and intervals[-1][1] == start:
        intervals[-1][1] = stop
    else:
        intervals.append([start, stop])


def _isolated_marks(left, right, size):
    """V88. Average signed residuals per display tile before taking magnitude."""
    w, h = size
    rows, cols = h//4, w//4
    strength = np.zeros((rows-1, cols-1), dtype=np.float32)
    start = 0
    for side in (4, 2, 2):
        n = rows*cols*side**2
        plane = np.subtract(np.frombuffer(left, 'u1', n, start),
                            np.frombuffer(right, 'u1', n, start), dtype=np.int16)
        start += n
        cells = plane.reshape(rows, side, cols, side).sum((1, 3), dtype=np.int32)
        np.abs(cells, out=cells)
        pairs = cells[:, 1:] + cells[:, :-1]
        window = (pairs[1:] + pairs[:-1]) / (4*side**2)
        np.maximum(strength, window, out=strength)
    if strength.max() <= 6:
        return [], False

    # Prefix sums over windows, with the true sample count at borders.
    sy, sx = strength.shape
    y, x = np.ogrid[:sy, :sx]
    table = np.pad(strength.cumsum(0, dtype=np.float64).cumsum(1), ((1, 0), (1, 0)))

    def square(radius):
        top, bottom = (y-radius).clip(0), (y+radius+1).clip(max=sy)
        lo, hi = (x-radius).clip(0), (x+radius+1).clip(max=sx)
        return (table[bottom, hi] - table[top, hi] - table[bottom, lo] + table[top, lo],
                (bottom-top)*(hi-lo))

    total, area = square(9)
    core, inside = square(3)
    strength[(strength <= 6) | (strength*(area-inside) <= 3*(total-core))] = 0
    hits = []
    for _ in range(4):
        r, c = divmod(int(strength.argmax()), sx)
        power = float(strength[r, c])
        if not power:
            break
        hits.append((power, [4*c, 4*r, 4*c+8, 4*r+8]))
        strength[max(0, r-6):r+7, max(0, c-6):c+7] = 0
    return hits, bool(strength.any())


def _focus_order(events, runs, crowded, until):
    """Rank V88 first. Keep V87 intact, including simultaneous discrepancies."""
    groups = []
    active = []
    for start, end, hits in events:
        current = []
        for value, rect in hits:
            def distance(track):
                return max(abs(track[4][k]-rect[k]) for k in (0, 1))
            match = min((t for t in active if t[1] == start), key=distance, default=None)
            if match is None or distance(match) > 16:
                match = [start, end, value, rect, rect, start]
                groups.append(match)
            else:
                active.remove(match)
                match[1], match[4] = end, rect
                if value > match[2]:
                    match[2:4], match[5] = [value, rect], start
            current.append(match)
        active = current

    groups.sort(key=lambda t: -t[2])
    selected, spill = [], []

    def add(a, b, peak, box, method, at):
        if len(selected) >= 24:
            spill.append((a, b))
            return
        selected.append(dict(source=method, difference_s=[a, b], peak=peak, box=box,
                             peak_s=at, replay_s=[max(0., a-.2), min(until, b+.2)]))

    for a, b, peak, box, _, at in groups:
        add(a, b, peak, box, "V88", at)
    for a, b, peak, box in sorted(runs, key=lambda t: -t[2]):
        if b-a <= .600000001 and not any(
                a <= p["peak_s"] < b and p["box"] == box
                for p in selected if p["source"] == "V88"):
            add(a, b, peak, box, "V87", None)
    overflow = []
    for start, stop in sorted(spill):
        if overflow and overflow[-1][1] >= start:
            overflow[-1][1] = max(stop, overflow[-1][1])
        else:
            overflow.append([start, stop])
    # A short list formed by dropping overflow must not look like a time saving.
    end = seconds = 0.
    for a, b in sorted(p["replay_s"] for p in selected):
        seconds += max(0., b-max(end, a))
        end = max(end, b)
    return dict(method="V88", state="review_order", review_credit=False,
                shortlist_s=round(seconds, 6),
                overloaded=bool(spill or crowded or seconds >= .8*until),
                places=selected, overflow_s=overflow, crowded_s=crowded,
                doubts_s=[r[:2] for r in runs],
                note="Сначала места V88, затем короткие V87. replay_s для обоих видео. "
                     "Рамка V88 относится к пику peak_s. Рядом могут быть другие отличия. "
                     "overflow_s — за пределами списка, crowded_s — больше четырёх зон, "
                     "doubts_s — все сомнения V87, включая совпадающее время. Не складывать. "
                     "shortlist_s — длительность подсказок с запасом, не экономия. "
                     "При overloaded смотреть подряд из-за перегрузки списка. "
                     "Пустой список ничего не доказывает. Проверить оба видео и звук полностью.")


def _review_places(paths, bounds, size, count):
    require(size[0]*size[1] <= 1920*1080, "memory_limit")
    require(count <= 18000, "frame_limit")
    runs, noisy, broad = [], [], []
    events, crowded = [], []
    focus = dict(method="V88", state="unavailable", review_credit=False, places=[])
    with detail_reader(paths[0], size, len(bounds)) as left, detail_reader(
            paths[1], size, len(bounds)) as right:
        for i in range(count):
            a, b = map(float, bounds[i])
            one, two = left(i), right(i)
            high, floor, wide, box = _local_difference(one, two, size)
            # The signed peak cannot exceed V87's absolute peak.
            if high > 6 and events is not None:
                try:
                    hits, more = _isolated_marks(one, two, size)
                    if hits:
                        events.append((a, b, hits))
                    if more:
                        _append_interval(crowded, a, b)
                except _MARK_FAILURES:
                    events = None
                    focus["reason"] = "measurement_failed"
            if floor > 4.5 or wide:
                _append_interval(noisy, a, b)
            if wide:
                _append_interval(broad, a, b)
            if high <= floor and not wide:
                continue
            if runs and runs[-1][1] == a:
                runs[-1][1] = b
                if high > runs[-1][2]:
                    runs[-1][2:] = high, box
            else:
                runs.append([a, b, high, box])
    until = float(bounds[count-1][1])
    # Preserve clean gaps, even when the suggested playback margins overlap.
    kept = sorted(runs, key=lambda run: -run[2])[:12]
    places, unlisted, watch = [], [], []
    for a, b, high, box in runs:
        start, stop = max(0., a-.2), min(until, b+.2)
        if watch and start <= watch[-1][1]:
            watch[-1][1] = stop
        else:
            watch.append([start, stop])
        if len(places) < 12 and [a, b, high, box] in kept:
            places.append(dict(clip_s=[start, stop], original_s=[start, stop],
                               difference_s=[a, b], peak=high, box=box))
        else:
            unlisted.append([a, b])
    share = sum(b-a for a, b in watch)/until
    if events is not None:
        try:
            focus = _focus_order(events, runs, crowded, until)
        except _MARK_FAILURES:
            focus["reason"] = "measurement_failed"
    focus["unmeasured_s"] = ([[0., float(bounds[-1][1])]] if focus["state"] == "unavailable"
                             else [[until, float(bounds[-1][1])]] if count < len(bounds) else [])
    return dict(state="review_only", places=places, focus=focus, overflow=bool(unlisted),
                unlisted_s=unlisted, noisy=noisy, broad_s=broad,
                watch_share=round(share, 4), low_selectivity=share >= .8,
                unmeasured_s=[[until, float(bounds[-1][1])]] if count < len(bounds) else [])


def mark_timing(paths, pair):
    """Optional review hints, isolated from the main comparison and its verdict."""
    end = max(float(track.video_bounds[-1][1]) for track in pair)
    result = dict(method="V86", state="unavailable", review_credit=False,
                  candidates=[], unmeasured_s=[[0., end]], review_s=[[0., end]],
                  note="Только подсказка для просмотра обоих видео целиком. Плюс — в копии позже. "
                       "Рамка указывает одно окно. Причина и тождество меток неизвестны. "
                       "Сжатие может изменить время. Пустой список не подтверждает сохранность.")
    places = result["places"] = dict(
        method="V87", state="unavailable", review_credit=False, places=[], unlisted_s=[],
        overflow=False, noisy=[], broad_s=[], unmeasured_s=[[0., end]],
        note="На общей шкале обоих видео difference_s — видимое отличие, clip_s и original_s "
             "— куда перемотать с запасом. Рамка только для самого сильного окна. "
             "unlisted_s — остальные отличия на обеих шкалах. noisy — слабые детали могли "
             "потеряться, broad_s — обширные отличия. watch_share учитывает все места "
             "с запасом. low_selectivity — занято от 80%, смотреть подряд, рамку нельзя считать "
             "локализацией события. unmeasured_s не проверено. Сжатие может создать или скрыть отличие. "
             "Пустой список ничего не доказывает. Проверить оба видео и весь звук полностью.")
    try:
        w, h = size = detail_size(paths[0])
        require(size == detail_size(paths[1]) and not (w%4 or h%4), "unsupported_size")
        total = len(pair[0].video_bounds)
        require(total <= 18000, "frame_limit")
        count = _mark_grid(*pair)
        try:
            places.update(_review_places(paths, pair[0].video_bounds, size, count))
        except _MARK_FAILURES as exc:
            places["reason"] = str(exc) if isinstance(exc, media.IntakeError) else "measurement_failed"
        require(total*3*(w//4-1)*(h//4-1)*8 <= 128_000_000, "memory_limit")
        times = [float(t) for t, _ in pair[0].video_bounds[:count]]
        until = float(pair[0].video_bounds[count-1][1])
        a, b = (_mark_windows(path, size, total, count) for path in paths)
        rows, concerns = _mark_scan(a, b, times)
        result.update(state="review_only", candidates=rows, uncertain_windows=concerns,
                      unmeasured_s=[[until, end]] if until < end else [])
    except _MARK_FAILURES as exc:
        result["reason"] = str(exc) if isinstance(exc, media.IntakeError) else "measurement_failed"
        if places["state"] == "unavailable":
            places.setdefault("reason", result["reason"])
    return result


def compare(clip, original, *, marks=False):
    out = dict(faint_lines=dict(state="unavailable"),
               picture_detail=dict(state="unavailable"), original_picture=dict(state="unavailable"),
               method="V49", original_coverage=dict(state="unavailable"),
               upper_bands=dict(state="unavailable"), state="unknown", windows=[], review_credit=False,
               note="Только совпадения в отдельных окнах. Плюс означает, что картинка позже "
                    "относительно звука, чем в оригинале. Оценён только основной звук. Даже при нуле "
                    "тихие голоса могут исчезнуть или сдвинуться. Прослушать каждый канал полностью. "
                    "listen_first_s — секунды вырезки с запасом по 0,48 с. listen=first — переслушать сначала, full — в общем порядке. "
                    "high_background — большие общие различия, few_samples — мало окон, "
                    "unmeasured — остаток не измерен. В этих случаях порядок не определён. "
                    "Время и остаток оценены ниже 4 кГц. upper_bands отдельно ищет сильное ослабление "
                    "в полосах 4–20 кГц только в привязанных окнах. rates_hz — вырезка, оригинал. "
                    "drops_s — подозрительные секунды вырезки, replay_s — с запасом. "
                    "overall_drop — общее ослабление, sparse — мало активных участков, unstable — разброс, "
                    "outside_band — частоты недоступны, insufficient_signal — мало сигнала. "
                    "Пробелы, skipped_s, unavailable и no_alignment не проверены. Даже measured может "
                    "пропустить подмену, короткую потерю и деталь под шумом. Сжатие тоже меняет спектр. "
                    "shape_blocks — отдельная проверка сходства звука внутри полосы. "
                    "changes_s — различия в секундах вырезки, shape_replay_s — переслушать с запасом. "
                    "correction_us уточняет только сравнение формы. uncertain_delay — ненадёжная привязка. "
                    "В local_only проверены только активные окна, в shape_blocks их до 23. "
                    "shape_10ms — до 45 окон на блок или стык (joint), отказы видны по каждой полосе. "
                    "joints_unchecked — стыки без общей проверки, replay_s в них переслушать целиком. "
                    "Списки воспроизведения могут охватывать пробел, совпадение там не установлено. "
                    "Замены на стыках, под шумом и на большей части блока могут остаться незаметны. "
                    "Это не доказательство монтажа или сохранности реплик.")
    try:
        require(np is not None, "Для сравнения нужен NumPy")
        paths = [media.local_path(x) for x in (clip, original)]
        require(all(p.suffix.lower() == ".mp4" for p in paths), "Только локальные MP4")
        before = [media.fingerprint(p) for p in paths]
        reports = [media.inspect_media(p, expected_sha256=h, timeout=120)
                   for p, h in zip(paths, before)]
        out["inputs"] = {key: {k: r[k] for k in ("sha256", "edit_clock", "flags", "versions", "duration_s")}
                         for key, r in zip(("clip", "original"), reports)}
        if any("variable_frame_duration" in r["flags"] for r in reports):
            out["note"] = ("Длительность кадров меняется. Даже внутри совпавшего окна "
                           "может отсутствовать кадр. Проверьте original_picture.unmatched_s "
                           "и весь оригинал, включая мелкие отметки. " + out["note"])
        try:
            pair = [decode(p, r) for p, r in zip(paths, reports)]
            for key, track in zip(("clip", "original"), pair):
                out["inputs"][key]["audio_edit"] = track.audio_edit
            anchors = {}
            results = evidence(*pair, picture_anchors=anchors)
            upper = upper_bands(paths, pair, results)
            matches = []
            picture = original_picture(*pair, anchors, results, matches)
            detail = picture_detail(paths, pair, matches)
            lines = faint_lines(paths, pair, matches, detail)
            source = source_lines(paths[1], pair[1].video_bounds)
            if marks:
                hints = mark_timing(paths, pair)
        finally:
            if before != [media.fingerprint(p) for p in paths]:
                out.pop("inputs", None)
                raise media.IntakeError("Файлы изменились")
        out["original_coverage"] = original_coverage(pair[1], results)
        if marks:
            out["mark_timing"] = hints
        out["original_picture"] = picture
        out["picture_detail"] = detail
        out["faint_lines"] = lines
        out["source_lines"] = source
        out["upper_bands"] = upper
        if len(results) == 1:
            rows, gaps = results[0]
            out.update(windows=rows, unverified_s=gaps, listen_first_s=listen_first(rows, pair[0].end))
            if rows:
                out["state"] = "local_estimates"
        else:
            out["channels"] = {
                label: dict(windows=rows, unverified_s=gaps,
                            listen_first_s=listen_first(rows, pair[0].end),
                            state="local_estimates" if rows else "unknown")
                for label, (rows, gaps) in zip("LR", results)}
            seen = {r["source_channel"] for rows, _ in results for r in rows}
            out["unmatched_original_channels"] = sorted(set("LR")-seen)
            if len(seen) == 2 and all(rows for rows, _ in results):
                out["state"] = "local_estimates"
        if out["state"] == "unknown":
            out["reason"] = "Не для всех каналов найдены три соседних однозначных окна с картинкой"
    except media.IntakeError as exc:
        out["reason"] = str(exc)
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, subprocess.SubprocessError):
        out["reason"] = "Не удалось проверить данные"
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="После двух независимых разборов. Только чтение.")
    parser.add_argument("clip")
    parser.add_argument("original")
    parser.add_argument("--marks", action="store_true", help="V86/V87: проверить отдельные изменения на общей шкале")
    args = parser.parse_args()
    report = compare(args.clip, args.original, marks=args.marks)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(int(report["state"] == "unknown"))
