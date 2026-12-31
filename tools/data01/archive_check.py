"""python3 archive_check.py — открытый архив: M15, собранная из M1, против готовой M15, и листинг на 4 ч. Нужна сеть."""
import time

import candles as C

CASES = [('BTCUSDT', '2024-01'), ('DOGEUSDT', '2024-08'), ('SOLUSDT', '2025-10'), ('ETHUSDT', '2026-06'),
         ('ENAUSDT', '2024-04'), ('ETHFIUSDT', '2024-03')]


def main():
    bad = 0
    for symbol, month in CASES:
        window, now, listed = C.edge(month), time.time() * 1000, C.birth(symbol, month)
        minutes, _ = C.complete(C.bars(symbol, '1m', month), '1m', *window, now, listed)
        for frame in ('15m', '4h'):
            ready, report = C.complete(C.bars(symbol, frame, month), frame, *window, now, listed)
            built = C.group(minutes, '1m', frame)
            prices = sum(a[:5] != b[:5] for a, b in zip(built, ready))
            money = sum(abs(a[5] - b[5]) > 1e-6 * max(1, b[5]) for a, b in zip(built, ready))
            ok = len(built) == len(ready) and not prices and not money
            bad += not ok
            print(symbol, month, frame, 'готовых', len(ready), 'собрано', len(built), 'цены иначе', prices, 'оборот иначе', money,
                  'неполных у листинга', report['partial_listing_removed'], 'совпало' if ok else 'РАСХОЖДЕНИЕ', flush=True)
    raise SystemExit(bool(bad))


if __name__ == '__main__':
    main()
