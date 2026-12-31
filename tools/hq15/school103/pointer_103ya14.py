"""Проверка показа №2166–2168. Передать папку распакованного 11-video-v2. Только чтение."""
import hashlib
from pathlib import Path
import subprocess
import sys
import numpy as np


CLIPS = [
    ("clip-10-6414517-6415933.mkv", 6414517, 84, 1400,
     "71ca7eb04c61aa0f57cd20766a93a2f62aeeb1300b69d9d3f9517aacab113442"),
    ("clip-11-6418517-6420717.mkv", 6418517, 131, 2183,
     "992df6ece7c1020da35fc7444cd1a8b9112730d04ec3399ae70f1cf6d3beae8e"),
]


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def locate(g):
    # Координаты области 230 × 656 отсчитываются от (1420, 180).
    cols = np.flatnonzero((g[20:248, 110:200] < 50).sum(0) >= 73)
    require(len(cols) == 1, "вертикаль")
    v = int(cols[0]) + 1530
    area = g[306:646, 90:218]
    # Тёмный левый край, диагональ и белая полоса внутри стрелки.
    # Расширенный порог угла 90 учитывает сглаживание после перекодирования.
    y, x = np.where(area[:329, :118] < 90)
    scores = sum((area[y+i, x] < 65).astype(int) for i in range(12))
    scores += sum((area[y+i, x+i] < 120).astype(int) for i in range(11))
    scores += sum((area[y+i, x+1] > 225).astype(int) for i in range(3, 11))
    ix = np.flatnonzero(scores >= 29)
    require(len(ix) == 1, "остриё")
    k = ix[0]
    require(g[532, 10:95].max() < 138 and
            g[531, 10:95].max() > 200 and g[533, 10:95].max() > 200, "линия")
    require(g[365, 158:169].max() < 150 and
            (g[598, 158:169] < 138).sum() >= 5 and
            np.median(g[366:598, 160:163]) > 213, "светлое тело")
    return v, int(x[k])+1510, int(y[k])+486, int(scores[k])


def positions(folder):
    rows = []
    for file, start, count, last, digest in CLIPS:
        path = folder / file
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, "версия окна")
        out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                      "-show_entries", "packet=pts_time", "-of", "csv=p=0", path])
        ts = sorted(round(float(s)*1000) for s in out.splitlines())
        require(len(ts) == count and (ts[0], ts[-1]) == (17, last)
                and set(np.diff(ts)) == {16, 17}, "метки времени")
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-threads", "4", "-i", path,
                                       "-an", "-vf", "crop=230:656:1420:180,format=gray",
                                       "-fps_mode", "passthrough", "-f", "rawvideo", "-"])
        frames = np.frombuffer(raw, dtype="u1").reshape(count, 656, 230)
        for i, (ms, frame) in enumerate(zip(ts, frames)):
            rows.append((int(file[5:7]), i, start + ms, *locate(frame)))
    return rows


def check(rows):
    for lo, hi in [(6414950, 6415500), (6418780, 6419690), (6419690, 6420450)]:
        for delta in range(-250, 251):
            use = [r for r in rows if lo + delta <= r[2] < hi + delta]
            require(use and all((r[5] < 712) == (lo == 6414950) and r[5] != 712
                                for r in use), "сторона линии")
            if not delta:
                print(lo, hi, len(use), [(min(c), max(c)) for c in list(zip(*use))[3:6]])
                require(all(r[3] == 1583 for r in use), "другая свеча")
    data = "окно\tиндекс_с_нуля\tмс\tвертикаль_x\tуказатель_x\tуказатель_y\tоценка_из_31\n"
    return data + "".join("\t".join(map(str, r)) + "\n" for r in rows)


if __name__ == "__main__":
    result = check(positions(Path(sys.argv[1])))
    require(result == Path(__file__).with_name("pointer-103ya14.tsv").read_text(encoding="utf-8"),
            "расхождение с ведомостью")
    print("OK")
