"""python3 idle_scan.py 2026-05 — все монеты архива за месяц: самый долгий простой без сделок, M15. Нужна сеть, меньше минуты."""
import concurrent.futures as futures
import sys
from collections import Counter

import candles as C
import payments_scan


def idle(rows):
    best = run = 0
    for r in rows:
        run = 0 if r[5] else run + 1
        best = max(best, run)
    return best / 4


def main(month):
    C.span(month, month)

    def one(symbol):
        try:
            return idle(C.bars(symbol, '15m', month)), symbol
        except C.Refused as e:
            if e.code != 'file':
                raise

    with futures.ThreadPoolExecutor(24) as pool:
        found = sorted(filter(None, pool.map(one, payments_scan.symbols())))
    steps = (0, 1, 4, 12, 24, 72, 1e9)
    print(len(found), 'монет, простой в часах до', dict(sorted(Counter(next(s for s in steps if h <= s) for h, _ in found).items())))
    print('от часа:', *[f'{s}:{h:g}' for h, s in found if h > 1])


if __name__ == '__main__':
    main(sys.argv[1])
