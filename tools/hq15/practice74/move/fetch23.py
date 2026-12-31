"""Открытые свечи Binance USD-M M15 для закрытой серии 02.3: 12 монет, которых не было в практике 73. Только чтение публичных файлов.

python3 -B fetch23.py ПАПКА   сырые ряды в репозиторий не класть
"""
import sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SYMBOLS = 'LINK DOT LTC ADA DOGE XRP SOL BNB TON FET RENDER ENA'.split()
JOBS = [(s + 'USDT', m) for s in SYMBOLS for m in ('2026-08', '2026-09', '2026-10', '2026-11')]


def get(job):
    s, m = job
    path = Path(sys.argv[1]) / f'{s}-15m-{m}.zip'
    if not path.exists():
        try:
            path.write_bytes(urllib.request.urlopen(f'https://data.binance.vision/data/futures/um/monthly/klines/{s}/15m/{s}-15m-{m}.zip', timeout=40).read())
        except Exception as e:
            return s, m, str(e)
    return s, m, path.stat().st_size


if __name__ == '__main__':
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        for row in pool.map(get, JOBS):
            print(*row)
