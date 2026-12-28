"""Те же методы на генераторе brain07_budget 213e0811, новые seed. Правило и пороги не меняются.

  python3 -B compare.py ЗАКРЕПЛЁННОЕ > compare.json
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import lab07s as lab
from slow07 import N, judge, passport

sys.path.append(str(Path(sys.argv[1]).resolve() / 'tools' / 'brain07_budget'))
import experiment as their                          # noqa: E402  генератор и метод без правок

SEEDS = range(73000, 75000)
LAST_TICK = 84                                      # их ряд закрывается здесь
TIMES = tuple((10 * j, 10 * j + 10) for j in range(N))
P0, LIM = 800, lab.LIMITS['800']
CHANGE = dict(flip=0, loss=0, soften=0, recover=0, fade=16)     # fade опускается ниже 0.8 с позиции 16
METHODS = ('MAIN', 'BUDGET', 'FROZEN07')


def frozen(scene, seed, ys, times):
    """FROZEN07 сам учит утверждение, поэтому получает их 80 разогревочных позиций, вовремя."""
    rng, p = their.Random(f'frozen07/{seed}/A'), .8 if scene == 'stable80' else .9
    warm = [int(rng.random() < p) for _ in range(N)]
    times160 = tuple((10 * j, 10 * j + 10) for j in range(2 * N))
    feed = [(10 * j + 10, j, y) for j, y in enumerate(warm)] + \
           [(10 * (N + t), N + j, y) for j, (y, t) in enumerate(zip(ys, times)) if t is not None]
    cards = lab.play_frozen(dict(times=times160), sorted(feed))[N:]
    return [dict(c, trigger=c['trigger'] - N if c['trigger'] is not None and c['trigger'] >= N else None)
            for c in cards]


def one(job):
    scene, delivery, seed = job
    ys = their.labels(scene, seed)
    times = their.deliveries(ys, seed, delivery)
    truth = dict(ys=ys, ps=[their.chance(scene, j) for j in range(N)])
    feed = sorted((10 * t, j, y) for j, (y, t) in enumerate(zip(ys, times)) if t is not None)
    cards = dict(MAIN=lab.play(passport(f'{scene}/{seed}', 1, P0, TIMES), feed, LIM),
                 FROZEN07=frozen(scene, seed, ys, times))
    tick = their.evaluate(ys, times)[0]['budget']
    said = dict(why='confident', trigger=None, answer=1, p=P0)
    cards['BUDGET'] = [said if tick is None or i < tick else
                       dict(why='weakened', trigger=tick - 5, answer=None, p=None) for i in range(N)]
    cards['ALWAYS'] = [said] * N
    # Закрытие ряда в тот же тик, что у их метода.
    arrived = {j: y for t, j, y in feed if t < 10 * LAST_TICK}
    last = judge(P0, [arrived.get(j) for j in range(N)], LIM['H'], LIM['Hw'])
    alarm = {m: next((i for i, c in enumerate(cards[m]) if c['trigger'] is not None), None) for m in METHODS}
    if alarm['MAIN'] is None and last['trigger'] is not None:
        alarm['MAIN'] = LAST_TICK
    alarm['BUDGET'] = tick
    end = 40 if scene == 'recover' else N
    res = {m: lab.score(c, truth, P0, CHANGE.get(scene), end) for m, c in cards.items()}
    return res, alarm


def main(seeds=SEEDS):
    out = {}
    with Pool(4) as pool:
        for scene in their.SCENES:
            for d in their.DELIVERIES:
                rows = pool.map(one, [(scene, d, s) for s in seeds], 25)
                rs, al, n = [r for r, _ in rows], [a for _, a in rows], len(rows)
                base = [r['ALWAYS'] for r in rs]
                box = {m: lab.total([r[m] for r in rs], base, CHANGE.get(scene)) for m in rs[0]}
                for m in METHODS:
                    box[m]['alarms_to_end'] = lab.wilson(sum(a[m] is not None for a in al), n)
                    box[m]['alarms_by_30'] = lab.wilson(sum(a[m] is not None and a[m] <= 30 for a in al), n)
                for m in METHODS[1:]:
                    box[f'alarm_main_minus_{m}'] = lab.interval(
                        [(a['MAIN'] is not None) - (a[m] is not None) for a in al])
                    box[f'utility_main_minus_{m}'] = lab.interval(
                        [r['MAIN']['utility'] - r[m]['utility'] for r in rs])
                out[f'{scene}/{d}'] = box
    return dict(seeds=[seeds[0], seeds[-1]], p0=P0, limits=LIM, cells=out)


if __name__ == '__main__':
    print(json.dumps(main(), indent=1, sort_keys=True))
