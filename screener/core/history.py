"""Открытая история Binance USDT-M из data.binance.vision.

python3 history.py archive 2026-06-30 history.json       учебный архив BTC внутри программы
python3 history.py months BTCUSDT,ETHUSDT 2024-01 2026-06 ПАПКА    M15 и финансирование для бэктеста

Каждый файл сверяется с его контрольной суммой SHA256. Ключи не нужны.
Строка: [начало UTC мс, open, high, low, close, оборот USDT].
Июль–декабрь 2026 закреплены за однократной итоговой проверкой (BT-LEVEL-01), отсюда они не скачиваются.
"""
import concurrent.futures as futures
import datetime as dt
import hashlib
import io
import json
import os
import sys
import urllib.request
import zipfile

ROOT = 'https://data.binance.vision/data/futures/um/'
KEEP = 500
CLOSED_FROM = '2026-07'
DAY = 86400000
# Сколько свечей интервала помещается в сутки.
FRAMES = {'1m': 1440, '3m': 480, '5m': 288, '15m': 96, '1h': 24, '4h': 6}


def allowed(period):
    if period[:7] >= CLOSED_FROM:
        raise SystemExit('Период с июля 2026 закрыт для разработки: ' + period)


def read(path):
    with urllib.request.urlopen(ROOT + path, timeout=60) as r:
        return r.read()


def table(path):
    raw = read(path)
    if hashlib.sha256(raw).hexdigest() != read(path + '.CHECKSUM').decode().split()[0]:
        raise SystemExit('Контрольная сумма не совпала: ' + path)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        lines = z.read(z.namelist()[0]).decode().splitlines()
    return [r for r in (line.split(',') for line in lines) if r[0].isdigit()]


def bars(path):
    return [[int(r[0]), *map(float, r[1:5]), round(float(r[7]))] for r in table(path)]


def daily(frame, day):
    return bars(f'daily/klines/BTCUSDT/{frame}/BTCUSDT-{frame}-{day}.zip')


def group(rows, key):
    out = {}
    for r in rows:
        out.setdefault(key(dt.datetime.fromtimestamp(r[0] / 1000, dt.timezone.utc)), []).append(r)
    return [[g[0][0], g[0][1], max(r[2] for r in g), min(r[3] for r in g), g[-1][4], sum(r[5] for r in g)]
            for g in out.values()]


def archive(last, target):
    allowed(last)
    last = dt.date.fromisoformat(last)
    back = lambda n: [last - dt.timedelta(i) for i in range(n)][::-1]
    out = {}
    with futures.ThreadPoolExecutor(12) as pool:
        flat = lambda parts: [r for part in parts for r in part]
        for frame, per_day in FRAMES.items():
            days = back(-(-KEEP // per_day))
            out[frame] = flat(pool.map(lambda d: daily(frame, d), days))[-KEEP:]
        months = [f'{y}-{m:02d}' for y in range(2020, last.year + 1) for m in range(1, 13)
                  if (y, m) < (last.year, last.month)]
        one = flat(pool.map(lambda m: bars(f'monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{m}.zip'), months))
        one += flat(pool.map(lambda d: daily('1d', d), back(last.day)))
    for a, b in zip(one, one[1:]):
        if b[0] - a[0] != DAY:
            raise SystemExit('Разрыв дневных свечей')
    end = one[-1][0] + DAY
    out['1d'] = one[-KEEP:]
    # Неделя с понедельника, месяц с первого числа. Незавершённый край отбрасываем.
    weeks = group(one, lambda t: tuple(t.isocalendar())[:2])
    out['1w'] = [w for w in weeks if (w[0] // DAY + 3) % 7 == 0 and w[0] + 7 * DAY <= end]
    month_end = lambda t: (dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc) + dt.timedelta(32)).replace(day=1).timestamp() * 1000
    out['1M'] = [m for m in group(one, lambda t: (t.year, t.month)) if month_end(m[0]) <= end]
    with open(target, 'w', encoding='utf8') as f:
        f.write(json.dumps(out, separators=(',', ':')) + '\n')
    print({k: len(v) for k, v in out.items()})


def months(symbols, first, last, folder):
    allowed(last)
    y, m = map(int, first.split('-'))
    names = []
    while f'{y}-{m:02d}' <= last:
        names.append(f'{y}-{m:02d}')
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    os.makedirs(folder, exist_ok=True)
    with futures.ThreadPoolExecutor(16) as pool:
        for s in symbols.split(','):
            rows = [r for part in pool.map(lambda n: bars(f'monthly/klines/{s}/15m/{s}-15m-{n}.zip'), names) for r in part]
            # Ставка финансирования: [время, доля номинала]. Плюс платят лонги.
            fund = [[int(r[0]), float(r[2])] for part in
                    pool.map(lambda n: table(f'monthly/fundingRate/{s}/{s}-fundingRate-{n}.zip'), names) for r in part]
            gaps = sum(b[0] - a[0] != 900000 for a, b in zip(rows, rows[1:]))
            with open(os.path.join(folder, s + '.json'), 'w', encoding='utf8') as f:
                json.dump({'symbol': s, 'rows': rows, 'funding': fund}, f, separators=(',', ':'))
            print(s, len(rows), 'свечей, разрывов', gaps, 'ставок', len(fund), flush=True)


if __name__ == '__main__':
    {'archive': archive, 'months': months}[sys.argv[1]](*sys.argv[2:])
