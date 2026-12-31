"""Свой счёт ошибок на примерах из CONDITIONS.md, где ответ известен до прогона. numpy и scipy, около 10 с."""
import numpy as np
from scipy.stats import beta, norm, t

def upper(k, n, tail=.05): return 1. if k == n else float(beta.isf(tail, k + 1, n - k))
def lower(k, n, tail=.05): return 0. if k == 0 else float(beta.ppf(tail, k, n - k + 1))

def close(name, got, want, width):
    print(f'{name}: {got:.4f}, должно быть {want:.4f}'); assert abs(got - want) <= width, name

def main(reps=40000):
    r = np.random.default_rng(20261231); se = lambda p: 4 * (p * (1 - p) / reps) ** .5
    close('0 ошибок из 58', upper(0, 58), 1 - .05 ** (1 / 58), 1e-9); close('0 ошибок из 59', upper(0, 59), .0495, 1e-4)
    assert upper(0, 58) > .05 > upper(0, 59)
    x = r.standard_normal((reps, 9)); p = 1 - .95 ** 9
    close('лучшая из девяти на тех же данных', (x.max(1) > norm.isf(.05)).mean(), p, se(p))
    for looks, want in ((5, .1417), (10, .1933)):              # Армитидж, Макферсон, Роу, 1969
        s = r.standard_normal((reps, looks)).cumsum(1) / np.arange(1, looks + 1) ** .5
        close(f'{looks} подглядываний', (abs(s) > norm.isf(.025)).any(1).mean(), want, se(want) + .002)
    bad = r.random((reps, 100)) < .01; y = np.where(bad, -99., 1.); m, s = y.mean(1), y.std(1, ddof=1)
    p = .99 ** 100; close('редкий убыток не встретился', (~bad.any(1)).mean(), p, se(p))
    # Нулевой разброс при положительном среднем обычная формула читает как бесконечную уверенность.
    win = (m > 0) & (m > t.isf(.05, 99) * s / 10); close('обычный метод видит пользу, которой нет', win.mean(), p, se(p))
    seen = ~(bad & (r.random(bad.shape) < .8)); lost = np.array([(q[k] > 0).all() for q, k in zip(y[:4000], seen)]).mean()
    p = .998 ** 100; close('то же, плохие дни выпали и выброшены', lost, p, 4 * (p * (1 - p) / 4000) ** .5)
    n = int(np.ceil(2 * np.log(20) / .1 ** 2)); print('Азума, c=1, точность 0,1:', n); assert n == 600
    # Связанные дни: режим по 20 дней, обычный метод по дням против метода по блокам.
    z = (r.standard_normal((8000, 25)).repeat(20, 1) + r.standard_normal((8000, 500))); f = lambda q: (q.mean(1) > t.isf(.05, q.shape[1] - 1) * q.std(1, ddof=1) / q.shape[1] ** .5).mean()
    print(f'связанные дни: по дням {f(z):.3f}, по блокам {f(z.reshape(8000, 25, 20).mean(2)):.3f}'); assert f(z) > .2 and f(z.reshape(8000, 25, 20).mean(2)) < .06

if __name__ == '__main__': main()
