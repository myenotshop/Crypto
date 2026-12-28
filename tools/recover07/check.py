"""Проверки после прогона, критериев не меняют. python3 -B check.py ЗАКРЕПЛЁННОЕ results.json repeat|fresh"""
import json
import sys
from math import sqrt
from multiprocessing import Pool

import lab07r as L

FRESH = range(120000, 128000)             # seed вне плана, только сверка с точным расчётом


def quick(job):
    """Сигнал и gate при полной доставке, без нового эпизода и сравнений."""
    scene, p0, seed = job
    w = L.World(scene, p0, seed)
    cards, _ = L.audit_run(w, 0, 'first', L.N - 1, True)
    return None if w.s is None else L.gate_run(w, cards[w.s][1]).state == 'opened'


if __name__ == '__main__':
    want = json.load(open(sys.argv[2]))
    with Pool(2) as pool:
        if sys.argv[3] == 'repeat':
            for scene, p0 in (('recover', 900), ('false50', 800)):
                rows = [r for r in pool.map(L.one, [(scene, p0, s, L.MODES) for s in L.SEEDS], 25) if r]
                for m in L.MODES:
                    got = json.loads(json.dumps(L.table(rows, scene, p0, m)))
                    print(sys.version.split()[0], scene, p0, m, got == want['cells'][f'{scene}{p0}/{m}'])
        else:
            for scene, p0 in (('partial', 800), ('recover', 800), ('partial', 900)):
                rs = [r for r in pool.map(quick, [(scene, p0, s) for s in FRESH], 50) if r is not None]
                e, k, n = L.exact(scene, p0), sum(rs), len(rs)
                print('fresh', scene, p0, k, n, round(k / n, 4), 'exact', e, 'z', round((k / n - e) / sqrt(e * (1 - e) / n), 2))
