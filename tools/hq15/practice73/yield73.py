"""Сколько независимых бесспорных мест даёт месяц цен по каждому вопросу. Окна не пересекаются. Ученик не участвует."""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import agree
from survey import load


def one(job):
    path, size, step = job
    rows, _ = load(path)
    c = Counter()
    for a in range(0, len(rows) - size, size):
        w = rows[a:a + size]
        best = {}
        for cut in range(size // 2, size, step):
            for q, v in agree.expected(w[:cut + 1], cut - 20).items():
                best.setdefault(q, set()).add('есть' if v not in ('нет', None, 0) else 'нет')
        for q, kinds in best.items():
            for k in kinds:
                c[q, k] += 1
        c['окна', ''] += 1
    return c


if __name__ == '__main__':
    tf = sys.argv[2]
    jobs = [(p, 160, 1 if tf != '5m' else 2) for p in sorted(Path(sys.argv[1]).glob(f'*-{tf}-*.zip'))]
    total = Counter()
    with ProcessPoolExecutor() as pool:
        for c in pool.map(one, jobs):
            total += c
    print(tf, {' '.join(k): v for k, v in sorted(total.items())})
