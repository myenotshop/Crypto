"""Разведка ПОСЛЕ проверки. Пороги FROZEN07 не меняет, критерии не пересматривает.

  python3 -B explore07f.py ЗАКРЕПЛЁННОЕ > explore.json
1. Равные условия для DRIFT07: его порог H выбран по тому же правилу на тех же обучающих seed.
2. Где потеря метки прячет поломку: та же истина, полная доставка против скрытой.
3. Слепая зона исходного утверждения.
"""
import json
import sys
from math import log
from multiprocessing import Pool
from statistics import mean, median

import frozen07
import lab07f as lab
from drift07 import Monitor as Drift

GRID = (5, 8, 12, 20, 30, 50)
P = json.loads(open('tuning.json').read())['params']['chosen']


def drift(job):
    H, scene, seed = job
    rows = lab.series(scene, 'time', seed, 'A')
    r = lab.measure(rows, lab.run_monitor(rows, Drift(H=H)), lab.CHANGE.get(scene), scene)
    return (r['false_half'] if scene not in lab.CHANGE else r['delay'] is None), lab.utility(r['half'], 3)


def hidden(seed):
    """Тревога при полной доставке и при потере части ошибок на одной истине."""
    out = []
    for d in ('time', 'hidden'):
        rows = lab.series('loss', d, seed, 'A')
        cards = lab.run_monitor(rows, frozen07.Monitor(**P))
        out.append(lab.measure(rows, cards, 80, 'loss')['delay'])
    lost = sum(e.got is None for e in rows[80:110])
    return seed, *out, lost, sum(e.y == 0 for e in rows[80:110])


def table(pool, seeds, grid):
    out = {}
    for H in grid:
        rs = pool.map(drift, [(H, s, x) for s in lab.TUNE for x in seeds], 20)
        k = len(seeds)
        out[H] = {s: [round(mean(a for a, _ in rs[i * k:(i + 1) * k]), 4),
                      round(mean(u for _, u in rs[i * k:(i + 1) * k]), 4)]
                  for i, s in enumerate(lab.TUNE)}
    return out


def blind_zone(p0, q=.5):
    """Доля попаданий, выше которой счёт в среднем не растёт."""
    miss, hit = log((1 - q) / (1 - p0)), log(q / p0)
    return round(miss / (miss - hit), 4)


if __name__ == '__main__':
    with Pool(4) as pool:
        train = table(pool, lab.TRAIN, GRID)
        ok = [H for H, r in train.items() if r['stable90'][0] <= .03 and r['stable80'][0] <= .07]
        best = min(ok, key=lambda H: (sum(train[H][s][0] for s in ('flip', 'loss', 'soften')), -H))
        hold = table(pool, lab.HOLD, sorted({best, 50}))
        hid = pool.map(hidden, lab.HOLD)
    lost = [h for h in hid if h[1] is not None and h[2] is None]
    print(json.dumps(dict(
        note='после проверки; [доля тревог или пропусков, польза при цене 3]',
        drift07_train=train, drift07_same_rule_H=best, drift07_holdout=hold,
        hidden=dict(found_with_all_labels=sum(h[1] is not None for h in hid),
                    of_them_missed_when_hidden=len(lost),
                    lost_errors_median=median(h[3] for h in lost), example_seed_delay_none_lost_errors=lost[0]),
        blind_zone={str(p): blind_zone(p) for p in (.75, .8, .9)}), indent=1, sort_keys=True))
