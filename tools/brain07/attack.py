"""Правила BRAIN-07 в моих мирах. Синтетика.

  python3 -B attack.py ЗАКРЕПЛЁННОЕ      # папка с tools/slow07 и tools/brain07_budget, см. README.md

Оба правила написаны здесь заново, матрицами. Сначала сверка с её кодом на одних рядах, потом миры.
Строка: доля рядов с тревогой хотя бы раз и доля рядов, где к концу SLOW07 говорит «уверен».
"""
import sys
from pathlib import Path

import numpy as np

N, RUNS = 80, 4000
LIMITS = {.8: (11.477, 1.132), .9: (11.653, 1.062)}     # её calibration.json


def slow(p0, y):
    """y: 1 удача, 0 неудача, nan неизвестно. Счёт M(n) при самой доброй и самой злой подстановке."""
    def path(z):
        a, b, out = np.zeros(len(z)), np.zeros(len(z)), []
        for n in range(z.shape[1]):
            for k, s in enumerate((.15, .30)):
                f = np.where(z[:, n] == 1, (p0 - s) / p0, (1 - p0 + s) / (1 - p0))
                if k: b = (b + 1 / N) * f
                else: a = (a + 1 / N) * f
            out.append((a + b) / 2 + 1 - (n + 1) / N)
        return np.array(out).T
    H, Hw = LIMITS[p0]
    low, high = path(np.where(np.isnan(y), 1, y)), path(np.where(np.isnan(y), 0, y))
    alarm = low.max(1) >= H
    known, gaps = (~np.isnan(y)).sum(1), np.isnan(y[:, -12:]).sum(1)
    sure = ~alarm & (known >= 4) & (gaps <= 3) & (low[:, -1] < Hw) & (high.max(1) < H) & (high[:, -1] < Hw)
    return alarm, sure


def budget(p0, y, alts=(.65, .5, .1)):
    w = np.r_[.5, np.full(N - 1, .5 / (N - 1))]
    act, best = np.zeros((3, len(y))), np.zeros(len(y))
    z = np.where(np.isnan(y), 1, y)
    for n in range(N):
        for i, q in enumerate(alts):
            act[i] = (act[i] + w[n] / 3) * np.where(z[:, n] == 1, q / p0, (1 - q) / (1 - p0))
        best = np.maximum(best, act.sum(0) + w[n + 1:].sum())
    return best >= 20


def clustered(rng, p, size):
    """Одно движение рынка даёт size одинаковых исходов подряд."""
    p = np.broadcast_to(p, N)
    return np.repeat(rng.random((RUNS, -(-N // size))), size, axis=1)[:, :N] < p


def hide(rng, y, share, marked):
    """Спрятать долю неудач. marked: Енот знает о пропуске. Иначе случая для него просто не было."""
    y = y.astype(float)
    y[(y == 0) & (rng.random(y.shape) < share)] = np.nan
    if marked:
        return y
    out = np.full_like(y, np.nan)
    for r, row in enumerate(y):             # следующие случаи занимают место спрятанных
        seen = row[~np.isnan(row)]
        out[r] = np.r_[seen, rng.random(N - len(seen)) < seen.mean() if len(seen) else np.ones(N)]
    return out


def cross(pins):
    sys.path[:0] = [str(pins / 'tools' / d) for d in ('slow07', 'brain07_budget')]
    import slow07 as S
    from budget07 import Budget
    rng, bad = np.random.default_rng(1), 0
    for p0 in LIMITS:
        p = rng.uniform(.3, 1, (600, 1))
        y = (rng.random((600, N)) < p).astype(float)
        y[rng.random(y.shape) < rng.choice([0, .03, .3], (600, 1))] = np.nan
        alarm, sure, mine = *slow(p0, y), budget(p0, y)
        assert 50 < alarm.sum() < 550 and 50 < sure.sum() < 550 and 50 < mine.sum() < 550     # иначе сверять нечего
        for r, row in enumerate(y):
            seq = [None if np.isnan(v) else int(v) for v in row]
            card, b = S.judge(int(p0 * 1000), seq, *LIMITS[p0]), Budget(p0=p0)
            for i, v in enumerate(seq):
                b.append(i, v)
            bad += (card['why'] == 'weakened') != alarm[r]
            bad += (card['why'] == 'confident') != sure[r]
            bad += (b.first_alert is not None) != mine[r]
    print('сверка с её кодом: 1200 рядов, 3600 ответов, расхождений', bad)
    assert not bad


def row(name, p0, y):
    alarm, sure = slow(p0, y)
    print(f'{name:<52} {p0}  {alarm.mean():6.1%}  {sure.mean():6.1%}  {budget(p0, y).mean():6.1%}')


def main():
    cross(Path(sys.argv[1]).resolve())
    print(f"{'мир':<52} p0   SLOW тревога · уверен · BUDGET тревога")
    for p0 in (.8, .9):
        rng = np.random.default_rng(int(p0 * 10))
        for size in (1, 2, 5, 20):
            row(f'всё верно, один исход повторён {size} раз', p0, clustered(rng, p0, size))
        for size in (5, 20):
            weeks = np.repeat(rng.choice([p0 - .15, min(p0 + .15, 1)], (RUNS, -(-N // size))), size, axis=1)[:, :N]
            row(f'в среднем верно, рынок меняется каждые {size}', p0, rng.random((RUNS, N)) < weeks)
        for q in (p0 - .05, p0 - .1, p0 - .15, .5):
            row(f'с первого дня на деле {q:.2f}', p0, rng.random((RUNS, N)) < q)
        for at in (20, 40, 60):
            row(f'пропала (стало 0,50) с {at}-го случая', p0, rng.random((RUNS, N)) < np.where(np.arange(N) < at, p0, .5))
        for share in (.3, .5, .7, .9):
            for marked in (True, False):
                y = hide(rng, rng.random((RUNS, N)) < .5, share, marked)
                row(f"пропала с начала, скрыто {share:.0%} неудач, {'с отметкой' if marked else 'без отметки'}", p0, y)


if __name__ == '__main__':
    main()
