"""python3 volume.py trades.csv — сколько данных нужно Еноту, чтобы заметить заданную пользу. Условия в CONDITIONS.md. Около 30 с."""
import csv, sys
import numpy as np
from scipy.stats import norm, t

ALPHA, POWER, FLOOR, WEEKS4, YEAR = .05, .8, 1.5, 28 * 864e5, 365.25 / 28
REPS = 4000

def blocks(path):
    rows = [(float(r['opened']), float(r['netR'])) for r in csv.DictReader(open(path, encoding='utf8'))]
    first = min(a for a, _ in rows); n = int((max(a for a, _ in rows) - first) // WEEKS4)      # неполный последний блок не берём
    s, k = np.zeros(n), np.zeros(n)
    for a, r in rows:
        i = int((a - first) // WEEKS4)
        if i < n: s[i] += r; k[i] += 1
    return s, k, min(r for _, r in rows)

def t_wins(x): return x.mean(1) > t.isf(ALPHA, x.shape[1] - 1) * x.std(1, ddof=1) / x.shape[1] ** .5
def bet_wins(x, stake): return np.log1p(stake * x).sum(1) > np.log(1 / ALPHA)

def rate(x, m, wins, seed): return wins(x[np.random.default_rng([seed, m]).integers(0, len(x), (REPS, m))]).mean()

def shortest(x, wins, top=int(100 * YEAR)):
    lo, hi = 1, 2
    while rate(x, hi, wins, 5) < POWER:
        if hi >= top: return None
        lo, hi = hi, min(hi * 2, top)      # последний шаг — сам предел, а не мимо него
    while hi - lo > 1:
        mid = (lo + hi) // 2; lo, hi = (lo, mid) if rate(x, mid, wins, 5) >= POWER else (mid, hi)
    return hi

def unseen(x, n):
    """Польза ноль, но раз в 50 блоков случается −1,5 R на каждую сделку, чего в истории не было. Как часто обычный метод скажет «есть»."""
    y = x - x.mean() + FLOOR * .02 / .98; r = np.random.default_rng([7, n])
    return t_wins(np.where(r.random((REPS, n)) < .02, -FLOOR, y[r.integers(0, len(y), (REPS, n))])).mean()

def main(path):
    s, k, worst = blocks(path); mean = s.sum() / k.sum(); r = np.random.default_rng(8)
    print(f'блоков {len(s)}, сделок в блоке {k.min():.0f} … {k.max():.0f}, среднее {mean:+.3f} R, худшая сделка {worst:.2f} R')
    show = lambda n: 'больше 100 лет' if n is None else f'{n / YEAR:.1f} г.'
    for edge in (.02, .05, .1, .2):
        total = s + (edge - mean) * k                              # среднее по сделкам ровно edge
        a = total / k.mean(); d, sd = a.mean(), a.std(ddof=1); assert abs(total.sum() / k.sum() - edge) < 1e-12
        rule = lambda sd: ((norm.isf(ALPHA) + norm.isf(1 - POWER)) * sd / d) ** 2 / YEAR
        spread = np.quantile([rule(a[r.integers(0, len(a), len(a))].std(ddof=1)) for _ in range(REPS)], (.025, .975))
        b = total / k.max(); e = b.mean(); stake = min(.96 / FLOOR, e / (b.var() + e * e))
        assert b.min() > -FLOOR
        floor = int(np.ceil(np.log(POWER / ALPHA) / np.log1p(e / FLOOR)))
        n, m = shortest(a, t_wins), shortest(b, lambda x: bet_wins(x, stake))
        zero_a, zero_b = a - a.mean(), b - b.mean()
        errs = rate(zero_a, n, t_wins, 6), rate(zero_b, m, lambda x: bet_wins(x, stake), 6)
        print(f'польза +{edge:.2f} R: обычный {show(n)}, по формуле {rule(sd):.1f}, разброс {spread[0]:.1f} … {spread[1]:.1f} · с пределом убытка {show(m)}, '
              f'минимум с защитой {show(floor)} · ложных при нуле {errs[0]:.1%} и {errs[1]:.1%}, обычный при невстреченном убытке {unseen(a, n):.0%}')
        assert abs(n / YEAR - rule(sd)) < max(.25, .1 * rule(sd)) and errs[1] < ALPHA and errs[0] < .075      # Стьюдент на пяти блоках сам даёт 6–7%

if __name__ == '__main__': main(sys.argv[1])
