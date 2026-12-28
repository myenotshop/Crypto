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
            and streams["audio"]["channels"] == 1, "Нужны одно видео и один моноканал")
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
                       "-f", "s16le"], 2*RATE*(LIMIT+1))
    pcm = np.frombuffer(audio, "<i2").astype(float)/32768
    count = int(duration*RATE)
    pad = 1 + (int(2048*at*RATE) if a["codec"] == "aac" else 0)
    require(count <= len(pcm) <= count+pad, "Число отсчётов изменилось")
    return SimpleNamespace(frames=frames, times=times, pcm=pcm[:count],
                           start=float(ar[0][2]*at), end=end)


def audio_positions(pcm):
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
            return None
        cross = np.fft.irfft(spectrum*np.fft.rfft(x[::-1], size), size)[STEP-1:len(pcm)]
        score = cross/(np.maximum(norm, .001*np.sqrt(STEP))*energy)
        j = int(score.argmax())
        if score[j] < .93:
            return None
        score[max(0, j-24):j+25] = 0
        return j if np.max(np.abs(score)) < .78 else None
    return locate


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
    locate = audio_positions(original.pcm)
    windows = []
    for k in range(0, len(clip.pcm)-STEP+1, STEP):
        start = clip.start+k/RATE
        stop = clip.start+(k+STEP)/RATE
        at = locate(clip.pcm[k:k+STEP])
        match = None if at is None else image_offset(clip, original, start, stop)
        if not match:
            windows.append(None)
            continue
        dv, hits = match
        da = start-(original.start+at/RATE)
        windows.append((start, stop, dv, da, hits))

    # Reject isolated hits, even if many lie on opposite sides of a gap.
    result = []
    for i, row in enumerate(windows):
        if not row:
            continue
        for left in range(max(i-2, 0), min(i+1, len(windows)-2)):
            group = windows[left:left+3]
            if all(group) and all(np.ptp([r[col] for r in group]) <= .002 for col in (2, 3)):
                start, stop, dv, da, hits = row
                result.append(dict(start_s=round(start, 6), end_s=round(stop, 6),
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
    if round(clip.end, 6) > last:
        gaps.append([last, round(clip.end, 6)])
    return result, gaps


def compare(clip, original):
    out = dict(method="V43", state="unknown", windows=[], review_credit=False,
               note="Только совпадения в отдельных окнах. Плюс означает, что картинка позже "
                    "относительно звука, чем в оригинале. Ноль не подтверждает весь монтаж.")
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
            rows, gaps = evidence(*pair)
        finally:
            if before != [media.fingerprint(p) for p in paths]:
                out.pop("inputs", None)
                raise media.IntakeError("Файлы изменились")
        out.update(windows=rows, unverified_s=gaps)
        if rows:
            out["state"] = "local_estimates"
        else:
            out["reason"] = "Нет трёх соседних однозначных совпадений обеих дорожек"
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
