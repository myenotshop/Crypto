"""Свечи для заданий пакета. Правил и ответов здесь нет, другие файлы проекта не читаются.

python3 -B prices.py get ПАПКА      скачать открытые месячные файлы Binance (М15 и Н1), без ключей и заявок
python3 -B prices.py check ПАПКА    сверить свечи каждого задания с отпечатком из tasks.jsonl

В своём коде: from prices import tasks, candles;  candles(ПАПКА, задание) -> [[время открытия в секундах UTC, o, h, l, c], ...]
Цены целые: цена × 10^n, где n — наибольшее число знаков после точки во всём файле.
"""
import hashlib, json, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent


def tasks():
    return [json.loads(l) for l in (HERE / 'tasks.jsonl').read_text(encoding='utf-8').splitlines()]


@lru_cache(None)
def load(path):
    with zipfile.ZipFile(path) as z:
        rows = [l.split(',')[:5] for l in z.read(z.namelist()[0]).decode().split('\n')[1:] if l]
    k = Decimal(10) ** max(len(p.partition('.')[2]) for r in rows for p in r[1:])
    return [[int(r[0]) // 1000] + [int(Decimal(p) * k) for p in r[1:]] for r in rows]


def candles(folder, t):
    rows = load(Path(folder) / t['файл'])
    a = next(i for i, r in enumerate(rows) if r[0] == t['с'])
    return rows[a:a + t['свечей']]


def mark(rows):
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:16]


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    names = {t['файл'] for t in tasks()} | {t['файл'].replace('-15m-', '-1h-') for t in tasks() if t['вопрос'] == '12'}

    def one(name):
        path = folder / name
        if path.exists():
            return
        coin, tf = name.split('-')[:2]
        url = f'https://data.binance.vision/data/futures/um/monthly/klines/{coin}/{tf}/{name}'
        for _ in range(3):
            try:
                return void(path.write_bytes(urllib.request.urlopen(url, timeout=40).read()))
            except Exception as e:
                error = f'{name}: {e}'
        return error
    void = lambda _: None
    with ThreadPoolExecutor(12) as pool:
        bad = [x for x in pool.map(one, sorted(names)) if x]
    print('файлов', len(names), 'не скачано', len(bad), *bad[:5])


def check(folder):
    bad = [t['id'] for t in tasks() if mark(candles(folder, t)) != t['отпечаток свечей']]
    print('заданий', len(tasks()), 'свечи не совпали', len(bad), *bad[:5])


if __name__ == '__main__':
    {'get': fetch, 'check': check}[sys.argv[1]](Path(sys.argv[2]))
