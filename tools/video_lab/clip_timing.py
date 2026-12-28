"""Local, post-review MP4 evidence only. Never writes a journal or media."""
import argparse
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


def decode(path, info):
    clock = info["edit_clock"]
    require(clock and clock["state"] in ("aligned", "shift"), "Не проверено время MP4")
    require(not set(info["flags"]).difference({
        "av_offset", "av_end_difference", "mp4_clock_shift", "possible_video_hold",
        "frame_count_mismatch", "unknown_bounds", "unknown_frame_duration",
        "possible_short_hold", "start_mismatch", "duration_mismatch", "container_end_discrepancy"
    }), "Есть дополнительные предупреждения при чтении")
    streams = {s["kind"]: s for s in info["streams"]}
    require(len(info["streams"]) == 2 and set(streams) == {"audio", "video"}
            and streams["audio"]["channels"] in (1, 2), "Нужны видео и одна моно- или стереодорожка")
    tracks = {}
    for s in streams.values():
        tick = Fraction(s["time_base"])
        tracks[s["index"]] = SimpleNamespace(audio=s["kind"] == "audio", tick=tick,
                                             info=dict(s, sample_rate=1/tick))
    table = media._clock_tables(path, tracks)
    v, a = streams["video"], streams["audio"]
    vr, ar = table[v["index"]], table[a["index"]]
    vt, at = tracks[v["index"]].tick, tracks[a["index"]].tick
    require(all(x[2]+x[3] == y[2] for x, y in zip(ar, ar[1:])), "Разрыв звука")
    duration = sum(x[3] for x in ar)*at
    times = np.array([float(x[2]*vt) for x in vr])
    end = max(float((ar[-1][2]+ar[-1][3])*at), times[-1]+float(vr[-1][3]*vt))
    require(end <= LIMIT and len(vr) <= 1800, "Пилот до 60 с и 1800 кадров на файл")
    video = raw(path, ["-map", "0:v:0", "-vf", "scale=32:18:flags=area,format=gray",
                       "-fps_mode", "passthrough", "-frames:v", str(len(vr)+1),
                       "-f", "rawvideo"], PIXELS*len(vr))
    require(len(video) == len(vr)*PIXELS, "Число кадров изменилось")
    frames = np.frombuffer(video, np.uint8).reshape(-1, PIXELS).astype(np.float32)
    audio = raw(path, ["-map", "0:a:0", "-ar", str(RATE), "-t", str(LIMIT+1),
                       "-f", "s16le"], 2*a["channels"]*RATE*(LIMIT+1))
    pcm = np.frombuffer(audio, "<i2").astype(float).reshape(-1, a["channels"])/32768
    count = int(duration*RATE)
    pad = 1 + (int(2048*at*RATE) if a["codec"] == "aac" else 0)
    require(count <= len(pcm) <= count+pad, "Число отсчётов изменилось")
    return SimpleNamespace(frames=frames, times=times, pcm=pcm[:count],
                           rate=int(1/at), samples=int(duration/at),
                           padding=2048 if a["codec"] == "aac" else 0,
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


def image_offset(clip, original, begin, stop):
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
            intervals[-1][1] = stop
        else:
            intervals.append([start, stop])
    return intervals


def evidence(clip, original):
    count = clip.pcm.shape[1]
    require(count == original.pcm.shape[1], "Разное число каналов")
    searches = [audio_candidates(x) for x in original.pcm.T]
    channels = [[] for _ in searches]
    for k in range(0, len(clip.pcm)-STEP+1, STEP):
        start = clip.start+k/RATE
        stop = clip.start+(k+STEP)/RATE
        matches = list(assignments(clip.pcm[k:k+STEP], searches))
        image = image_offset(clip, original, start, stop) if any(matches) else None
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


def spectra(data, rate, offset, channel):
    """23 overlapping spectra strictly inside this accepted 480 ms block."""
    hop = rate//50
    start = round(offset*rate)
    if start < 0 or start+24*hop > len(data):
        return None
    samples = data[start:start+24*hop, channel]
    frames = np.lib.stride_tricks.sliding_window_view(samples, 2*hop)[::hop]
    taper = np.hanning(2*hop)
    return np.fft.rfft(frames*taper) / np.sqrt(hop*(taper@taper))


def levels(spectrum):
    power = abs(spectrum)**2
    # 25 Hz bins, upper bound exclusive.
    return np.stack([power[:, lo//25:hi//25].sum(axis=1)
                     for lo, hi in ((200, 3400),)+BANDS], axis=1)


def shape_block(a, b, start):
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
    clock_ok = (valid.sum() >= 6 and
                np.median(similarity(0, low)[valid]) >= .8)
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
        if active.sum() < 6:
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
        hit = active & (score < threshold)
        spans = []
        for i in np.flatnonzero(hit[:-1] & hit[1:]).tolist():
            left = round(start+.02*i, 6)
            right = round(left+.06, 6)
            if spans and left <= spans[-1][1]:
                spans[-1][1] = right
            else:
                spans.append([left, right])
        item.update(state="local_only", changes_s=spans)
    return pa, pb, items


def band_report(blocks, rates, end):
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
        item["shape_blocks"] = shapes
        item["shape_replay_s"] = listen_first(
            [dict(start_s=a, end_s=b, listen="first") for shape in shapes
             for a, b in shape.get("changes_s", [])], end)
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
        groups = []
        for index, (rows, _) in enumerate(results):
            for label in sorted({row["source_channel"] for row in rows}):
                blocks, skipped = [], []
                for row in rows:
                    if row["source_channel"] != label:
                        continue
                    start = row["start_s"]
                    a = spectra(c, rates[0], start-pair[0].start, index)
                    b = spectra(o, rates[1], row["original_audio_s"]-pair[1].start, int(label == "R"))
                    if a is None or b is None:
                        skipped.append([start, row["end_s"]])
                    else:
                        blocks.append((start, *shape_block(a, b, start)))
                groups.append(dict(clip_channel="LR"[index] if len(results)==2 else "mono",
                                   original_channel=label, skipped_s=skipped,
                                   bands=band_report(blocks, rates, pair[0].end) if blocks else []))
        return dict(state="local_only", rates_hz=rates, pairs=groups)
    except (OSError, ValueError, ArithmeticError, subprocess.SubprocessError, AttributeError):
        return dict(state="unavailable", rates_hz=rates)


def compare(clip, original):
    out = dict(method="V47", upper_bands=dict(state="unavailable"), state="unknown", windows=[], review_credit=False,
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
                    "В local_only проверены только активные окна, при менее чем 23 возможны пробелы. "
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
        try:
            pair = [decode(p, r) for p, r in zip(paths, reports)]
            results = evidence(*pair)
            upper = upper_bands(paths, pair, results)
        finally:
            if before != [media.fingerprint(p) for p in paths]:
                out.pop("inputs", None)
                raise media.IntakeError("Файлы изменились")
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
    args = parser.parse_args()
    report = compare(args.clip, args.original)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(int(report["state"] == "unknown"))
