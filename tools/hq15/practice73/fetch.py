"""Открытые свечи Binance USD-M с data.binance.vision, месяцами. Только чтение публичных файлов, без ключей и заявок.

python3 -B fetch.py ПАПКА a|b   сырые ряды в репозиторий не класть
"""
import sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SETS = {'a': 'NEAR APT ATOM FIL ARB OP SUI UNI AAVE INJ TIA SEI', 'b': 'CRV LDO GALA ALGO VET ICP ETC XLM HBAR RUNE STX DYDX'}
SYMBOLS = SETS[sys.argv[2]].split()
JOBS = [(s + 'USDT', tf, m) for s in SYMBOLS for tf in ('15m', '1h') for m in ('2026-08', '2026-09', '2026-10', '2026-11')]


def get(job):
    s, tf, m = job
    url = f'https://data.binance.vision/data/futures/um/monthly/klines/{s}/{tf}/{s}-{tf}-{m}.zip'
    path = Path(sys.argv[1]) / f'{s}-{tf}-{m}.zip'
    if not path.exists():
        try:
            path.write_bytes(urllib.request.urlopen(url, timeout=40).read())
        except Exception as e:
            return s, tf, str(e)
    return s, tf, path.stat().st_size


if __name__ == '__main__':
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        for row in pool.map(get, JOBS):
            print(*row)
