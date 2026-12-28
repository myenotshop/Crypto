"""Пороги H и Hw только из устойчивого ряда с долей ровно p0. Ослабления здесь нет.

  python3 -B calibrate.py > calibration.json
"""
import json
import sys
from multiprocessing import Pool
from random import Random

from slow07 import N, scores

RUNS, CHUNK, SEED = 200_000, 2_000, 70000
ALPHA, QUIET = .04, .10


def chunk(job):
    p0, c = job
    rnd, tops, pool = Random(f'slow07/calibrate/{SEED}/{p0}/{c}'), [], []
    for r in range(CHUNK):
        path = list(scores(p0, (int(rnd.random() * 1000 < p0) for _ in range(N))))
        tops.append(max(path))
        if r % 10 == 0:
            pool += path
    return tops, pool


def thresholds(p0):
    with Pool(4) as workers:
        parts = workers.map(chunk, [(p0, c) for c in range(RUNS // CHUNK)])
    tops = sorted(x for t, _ in parts for x in t)
    pool = sorted(x for _, q in parts for x in q)
    # Порог округлён вверх, поэтому доля достижений не выше заданной.
    H = int(tops[len(tops) - int(ALPHA * len(tops))] * 1000 + 1) / 1000
    Hw = int(pool[len(pool) - int(QUIET * len(pool))] * 1000 + 1) / 1000
    return dict(H=H, Hw=Hw, reached=sum(x >= H for x in tops) / len(tops),
                above_warning=sum(x >= Hw for x in pool) / len(pool), runs=len(tops))


if __name__ == '__main__':
    print(json.dumps({p: thresholds(int(p)) for p in sys.argv[1:] or ('800', '900')},
                     indent=1, sort_keys=True))
