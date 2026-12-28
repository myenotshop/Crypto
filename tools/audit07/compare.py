"""Тот же метод на генераторе brain07_budget 213e0811. Правило и пороги не меняются.

  python3 -B compare.py ЗАКРЕПЛЁННОЕ > compare.json
"""
import json
import sys
from multiprocessing import Pool

import lab07a as L
from slow07 import N, passport

sys.path.append(str(L.PINS / 'brain07_budget'))
import experiment as their                          # noqa: E402  генератор и метод без правок

SEEDS, P0, LIM = range(98000, 100000), 800, L.LIMITS['800']
TIMES = tuple((10 * j, 10 * j + 10) for j in range(N))
CELLS = [(s, d) for s in ('stable80', 'soften', 'loss', 'fade', 'recover') for d in ('time', 'late', 'hidden')]
RUNS = [('fill', 10), ('audit', 5), ('audit', 10), ('audit', 20)]


def one(job):
    """Номер решения, на котором есть тревога, для каждого метода; учитываются только решения 0–79."""
    scene, delivery, seed = job
    ys = their.labels(scene, seed)
    times = their.deliveries(ys, seed, delivery)
    feed = sorted((10 * t, j, y) for j, (y, t) in enumerate(zip(ys, times)) if t is not None)
    claim, answers = passport(f'{scene}/{seed}', 1, P0, TIMES), L.channel('clean', ys, f'compare/{seed}/{delivery}')
    due = [(d, i, y) for (i, y), (_, d) in zip(enumerate(ys), TIMES)]
    first = lambda cards: next((i for i, c in enumerate(cards) if c['why'] == 'weakened'), None)
    out = dict(ZERO=first(L.lab.play(claim, feed, LIM)), KNOWN=first(L.lab.play(claim, due, LIM)))
    for m, b in RUNS:
        out[f'{m.upper()}{b}'] = first(L.play(claim, feed, answers, b, f'audit07/lottery/{seed}', LIM, m)[0])
    tick = their.evaluate(ys, times)[0]['budget']
    out['BUDGET'] = tick if tick is not None and tick < N else None
    return out


def main(seeds=SEEDS):
    out = {}
    with Pool(4) as pool:
        for scene, d in CELLS:
            rs = pool.map(one, [(scene, d, s) for s in seeds], 25)
            out[f'{scene}/{d}'] = {m: dict(alarms=L.lab.wilson(sum(r[m] is not None for r in rs), len(rs)),
                                           by_30=sum(r[m] is not None and r[m] <= 30 for r in rs)) for m in rs[0]}
    return dict(seeds=[seeds[0], seeds[-1]], p0=P0, cells=out)


if __name__ == '__main__':
    print(json.dumps(main(), indent=1, sort_keys=True))
