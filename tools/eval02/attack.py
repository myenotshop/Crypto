"""Своя запись правила v7.1 (договор shared) и свой генератор, без кода Людочки. Истинная польза ноль, нарушаю предположения по одному.
python3 attack.py — ложные «есть» по сетке вероятности потери, около 40 с. Ноль при недостижимом пороге 40 устойчивостью не считать."""
from concurrent.futures import ProcessPoolExecutor
import sys
import numpy as np
from known import upper, lower

def score(cash, gone, b, noise):
    """cash — видимые деньги за период, gone — отчёт пропал. Ответ «есть» и накопительный счёт."""
    charge = 100 / b; n = cash.shape[1]; worst = cash - charge * gone; at = np.arange(60, n + 1, 60)
    halted = ((worst.cumsum(1)[:, at - 1] < -4 * at - 1e-9) | (gone.cumsum(1)[:, at - 1] * 20 > at)).any(1)
    stake = .96 / (noise + charge + .1 + 5 / b)
    growth = 1 + stake * (worst.reshape(len(cash), -1, b).mean(2) - .1); growth.sort(1)
    growth[:, 0] -= stake * 5 / b
    capital = np.where((growth > 0).all(1), np.exp(np.log(np.maximum(growth, 1e-300)).sum(1)), 0)
    rest = worst.sum(1) - worst.max(1)
    return ~halted & (capital > 40) & (rest > .1 * (n - 1) + 1e-9), capital

def verdict(*a): return score(*a)[0]

def world(r, reps, n, b, mixed, *, p=None, real=None, shift=0, size=1., effect=0., keep=0., hide=0., regime=0, delay=0, full=False):
    """real — настоящая длина общей причины, size — во сколько раз потеря больше обещанной, keep — память между группами,
    hide — доля потерь, скрытых без отметки, regime — длина режима ±4 в группах (без потерь), delay — убыток записан позже на столько периодов."""
    real = real or b; p = (.01 if mixed else .04) if p is None else p; k = (n + shift) // real + 2
    hit = r.random((reps, k)) < p
    if keep:
        for i in range(1, k): hit[:, i] = np.where(r.random(reps) < keep, hit[:, i - 1], hit[:, i])
    hit = hit.repeat(real, 1)[:, shift:shift + n]
    day = 2. * r.binomial(8, .5, (reps, n)) - 8
    noise = day + 10 * (2 * r.integers(0, 2, (reps, n // 6)) - 1).repeat(6, 1) if mixed else day / 4
    loss = 100 / b * size; paid = effect + p * loss
    if regime:
        hit = np.zeros_like(hit); paid = effect; g = n // b // regime + 1
        noise = noise + 4 * (2 * r.integers(0, 2, (reps, g)) - 1).repeat(regime * b, 1)[:, :n]
    gone = r.random((reps, n)) < np.where(hit, .8, .001) if mixed else np.zeros((reps, n), bool)
    silent = hit & (r.random((reps, n)) < hide) if hide else np.zeros((reps, n), bool)
    seen = loss * (hit & ~gone & ~silent)
    if delay: seen = np.concatenate([np.zeros((reps, delay)), seen[:, :-delay]], 1)
    cash = noise + paid - seen
    return (cash, gone, noise + paid - loss * hit) if full else (cash, gone)

CASES = [('как обещано', {}), ('общая причина впятеро длиннее', dict(real=5)), ('потеря помнит прошлую, 90%', dict(keep=.9)), ('сдвиг на полгруппы', dict(shift=.5)),
         ('потеря вдвое больше обещанной', dict(size=2.)), ('потеря в 5 раз больше', dict(size=5.)), ('потери не общие, в 24 раза больше', dict(size=24.)),
         ('половина потерь скрыта без отметки', dict(hide=.5)), ('80% потерь скрыто без отметки', dict(hide=.8)), ('убыток записан на две группы позже', dict(delay=2)),
         ('режим рынка ±4 на 20 групп, без потерь', dict(regime=20)), ('режим рынка ±4 на 60 групп, без потерь', dict(regime=60))]
GRID = (.005, .01, .02, .04, .1, .2, .3, .5)

def cell(job):
    i, p, b, n, reps, seed = job; kw = dict(CASES[i][1]); r = np.random.default_rng([seed, i, int(p * 1000)])
    for k in ('real', 'shift', 'delay'):
        if k in kw: kw[k] = int(kw[k] * b)
    k, top, means = 0, 0., []
    for _ in range(reps // 200):
        cash, gone, whole = world(r, 200, n, b, False, p=p, full=True, **kw); w, c = score(cash, gone, b, 2)
        k += int(w.sum()); top = max(top, float(c.max())); means.append(whole.mean(1))
    means = np.concatenate(means); assert len(means) == reps
    assert abs(means.mean()) < 5 * means.std() / reps ** .5 + 1e-9, ('истинное среднее не ноль', CASES[i][0], p)
    return i, p, k, top

def main(b=24, n=2880, reps=3000, seed=91):
    jobs = [(i, p, b, n, reps, seed) for i, (_, kw) in enumerate(CASES) for p in (GRID if 'regime' not in kw else (0.,))]
    with ProcessPoolExecutor(4) as pool: out = list(pool.map(cell, jobs))
    print(f'группа {b}, периодов {n}, повторов {reps} на клетку. Худшая вероятность потери для каждого нарушения:')
    for i, (name, _) in enumerate(CASES):
        rows = [x for x in out if x[0] == i]; _, p, k, _ = max(rows, key=lambda x: x[2]); dead = [q for _, q, _, top in rows if top <= 40]
        print(f"{'НАРУШЕНО' if lower(k, reps, .05 / len(jobs)) > .05 else 'не выше 5%' if upper(k, reps, .05 / len(jobs)) <= .05 else 'неясно'} · {name}: {k / reps:.1%} при p = {p}" + (f' · порог ни разу не достигнут при p = {dead}' if dead else ''))

if __name__ == '__main__': main(*map(int, sys.argv[1:]))
