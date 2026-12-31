"""Свой генератор и своя запись правила v7.1 (договор shared), без кода Людочки. Нарушаю по одному предположению.
Во всех строках истинная польза ноль, поэтому любое «есть» ложное. Кроме строки «польза +4»."""
import sys
import numpy as np
from known import upper, lower

def verdict(cash, gone, b, noise):
    """cash — видимые деньги за период, gone — отчёт пропал. 1 — «польза есть»."""
    charge = 100 / b; n = cash.shape[1]; worst = cash - charge * gone; at = np.arange(60, n + 1, 60)
    halted = ((worst.cumsum(1)[:, at - 1] < -4 * at - 1e-9) | (gone.cumsum(1)[:, at - 1] * 20 > at)).any(1)
    stake = .96 / (noise + charge + .1 + 5 / b)
    growth = 1 + stake * (worst.reshape(len(cash), -1, b).mean(2) - .1); growth.sort(1)
    growth[:, 0] -= stake * 5 / b
    capital = np.where((growth > 0).all(1), np.exp(np.log(np.maximum(growth, 1e-300)).sum(1)), 0)
    rest = worst.sum(1) - worst.max(1)
    return ~halted & (capital > 40) & (rest > .1 * (n - 1) + 1e-9)

def world(r, reps, n, b, mixed, *, real=None, shift=0, size=1., effect=0., keep=0., late=0.):
    """real — настоящая длина общей причины, size — во сколько раз потеря больше обещанной, keep — память между группами."""
    real = real or b; p = .01 if mixed else .04; k = (n + shift) // real + 2
    hit = r.random((reps, k)) < p
    if keep:
        for i in range(1, k): hit[:, i] = np.where(r.random(reps) < keep, hit[:, i - 1], r.random(reps) < p)
    hit = hit.repeat(real, 1)[:, shift:shift + n]
    day = 2. * r.binomial(8, .5, (reps, n)) - 8
    noise = day + 10 * (2 * r.integers(0, 2, (reps, n // 6)) - 1).repeat(6, 1) if mixed else day / 4
    loss = 100 / b * size
    gone = r.random((reps, n)) < np.where(hit, .8, .001) if mixed else np.zeros((reps, n), bool)
    drift = np.where(np.arange(n) < n / 2, late, -late)          # польза в первой половине, вред во второй
    return noise + effect + p * loss - loss * (hit & ~gone) + drift, gone      # среднее ровно effect

CASES = [('как обещано', {}), ('польза +4', dict(effect=4.)), ('потеря вдвое больше обещанной', dict(size=2.)), ('потеря в 5 раз больше', dict(size=5.)),
         ('потеря в 24 раза больше, обязательства не общие', dict(size=24.)), ('общая причина впятеро длиннее', dict(real=5)), ('сдвиг на полгруппы', dict(shift=.5)),
         ('потеря помнит прошлую, 90%', dict(keep=.9)), ('сначала польза 3, потом вред 3', dict(late=3.))]

def main(b=24, reps=20000, seed=91, only=None):
    for mixed, n in ((False, 240), (True, 2880)):
        size = reps if n == 240 else reps // 5; assert size >= 200 and size % 200 == 0, 'повторы не кратны 200'
        for i, (name, kw) in enumerate(CASES):
            if only and name not in only: continue
            kw = dict(kw); r = np.random.default_rng([seed, mixed, i])
            if 'real' in kw: kw['real'] *= b
            if 'shift' in kw: kw['shift'] = int(kw['shift'] * b)
            done = [verdict(*world(r, 200, n, b, mixed, **kw), b, 18 if mixed else 2) for _ in range(size // 200)]
            k, m = int(np.concatenate(done).sum()), sum(map(len, done)); assert m == size
            print(f"{'смешанный' if mixed else 'простой'} · {n} периодов · {name}: {k}/{size} = {k / size:.2%}, границы {lower(k, size, .025):.2%} … {upper(k, size, .025):.2%}", flush=True)

if __name__ == '__main__': main(*map(int, sys.argv[1:]))
