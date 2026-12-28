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
    return [supported(windows, clip.end, count) for windows in channels]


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


def compare(clip, original):
    out = dict(method="V44", state="unknown", windows=[], review_credit=False,
               note="Только совпадения в отдельных окнах. Плюс означает, что картинка позже "
                    "относительно звука, чем в оригинале. Оценён только основной звук. Даже при нуле "
                    "тихие голоса могут быть сдвинуты. Прослушать каждый канал полностью.")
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
        finally:
            if before != [media.fingerprint(p) for p in paths]:
                out.pop("inputs", None)
                raise media.IntakeError("Файлы изменились")
        if len(results) == 1:
            rows, gaps = results[0]
            out.update(windows=rows, unverified_s=gaps)
            if rows:
                out["state"] = "local_estimates"
        else:
            out["channels"] = {
                label: dict(windows=rows, unverified_s=gaps,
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
