"""Разбор после проверки. Разведочный: критерии и пороги по нему не меняются.

python3 explore07.py fail   воспроизводимые примеры, где метод ошибается
python3 explore07.py after  калибровка после смены, цена ошибки, причина пропусков
"""
from collections import Counter
import json
from multiprocessing import Pool
import sys

from drift07 import DAY, DEFAULTS, Monitor, explain
from lab07 import CHANGE, CHECK, HORIZON, SCENES, calibration, grade, series, simulate


def hidden_loss(n=160):
    """Из каждых восьми исходов два неверных, и именно они не доставляются."""
    m, pairs = Monitor(), []
    for i in range(n):
        y = int(i % 8 not in (3, 7))
        c = m.decide(str(i), 'A', i * DAY, i * DAY + HORIZON)
        if y:
            m.observe(str(i), i * DAY + HORIZON, y)
        if c['answer'] is not None:
            pairs.append((c['confidence'], int(c['answer'] == y)))
    m.close()
    return calibration(pairs[-80:]), c


def silent_flip():
    """Первый проверочный seed, где перелом 0.9 -> 0.1 прошёл без тревоги."""
    for seed in CHECK:
        rows = series('flip', seed)
        cards = simulate(rows, DEFAULTS, ('drift07',))['drift07']
        if grade('flip', rows, cards)['detect'] is None:
            break
    m, trace = Monitor(), []
    for id, ctx, j, at, due, _, y, _ in rows:
        c = m.decide(id, ctx, at, due)
        m.observe(id, due, y)
        if ctx == 'A' and 58 <= j < 78:
            trace.append((j, c['guess'], c['confidence'], c['wealth'], c['answer'], y))
    m.close()
    return seed, trace


def one(args):
    scene, seed = args
    rows, out = series(scene, seed), {}
    for m, cards in simulate(rows, DEFAULTS, ('drift07', 'window', 'guard06')).items():
        g = grade(scene, rows, cards)
        c = CHANGE.get(scene)
        post = [(cards[k][1], int(cards[k][0] == r[6])) for k, r in enumerate(rows)
                if c is not None and r[1] == 'A' and c <= r[2] < c + 30 and cards[k][0] is not None]
        out[m] = (g['right_all'], g['wrong_all'], post, g.get('detect', 0) is None)
    return out


def after():
    total = {m: Counter() for m in ('drift07', 'window', 'guard06')}
    with Pool() as pool:
        for scene in SCENES:
            rs = pool.map(one, [(scene, s) for s in CHECK])
            for m, t in total.items():
                t['right'] += sum(r[m][0] for r in rs)
                t['wrong'] += sum(r[m][1] for r in rs)
            if scene in CHANGE:
                line = {}
                for m in total:
                    post = sum((r[m][2] for r in rs), [])
                    line[m] = (calibration(post) if m != 'guard06' else
                               dict(n=len(post), hit=round(sum(k for _, k in post) / len(post), 4)))
                print(scene, 'первые 30 эпизодов A после смены, оглашённые:', json.dumps(line))
    print('итого по 8 рядам, A и B:', {m: dict(t) for m, t in total.items()})
    d = total['drift07']
    for m in ('window', 'guard06'):
        dr, dw = d['right'] - total[m]['right'], d['wrong'] - total[m]['wrong']
        print(f'против {m}: верных {dr:+d}, ошибок {dw:+d}',
              f'равенство при цене ошибки {dr/dw:.2f}' if dw > 0 and dr > 0 else '')


if __name__ == '__main__':
    if sys.argv[1:] == ['after']:
        after()
    elif sys.argv[1:] == ['fail']:
        cal, card = hidden_loss()
        print('1. Скрытая потеря ошибок:', json.dumps(cal), 'тревог', card['alarms'],
              'пропало', card['missing'], 'из 8.', explain(card))
        seed, trace = silent_flip()
        print(f'2. Перелом без тревоги, flip seed {seed}: эпизод, прогноз, уверенность, счёт, ответ, исход')
        for row in trace:
            print('  ', *row)
    else:
        raise SystemExit(__doc__)
