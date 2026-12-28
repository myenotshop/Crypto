"""Генератор recover 0.8 против точного расчёта без детектора, сигнал условно на 50. python3 -B fair.py ЗАКРЕПЛЁННОЕ"""
from math import sqrt
from multiprocessing import Pool

import lab07r as L


def hit(seed):
    w = L.World('recover', 800, seed, 'full', 50)
    ys = [w.y(51 + i) for i in range(100)]
    return max(sum(ys[:50]), sum(ys[50:])) >= L.need(800)


if __name__ == '__main__':
    n, e = 80000, L.exact('recover', 800)
    with Pool(4) as pool:
        k = sum(pool.map(hit, range(200000, 200000 + n), 500))
    print(k, n, round(k / n, 4), 'exact', e, 'z', round((k / n - e) / sqrt(e * (1 - e) / n), 2))
