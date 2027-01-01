"""Найти, с какого инструмента и времени снят рисунок автора. python3 -B find.py рисунки.json ПАПКА_КЭША МОНЕТЫ ПЕРИОДЫ ГОДЫ-МЕСЯЦЫ(от..до)"""
import io, json, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
D = json.load(open(sys.argv[1]))
if len(sys.argv) > 6:                                       # кусок рисунка: от..до номера свечи
    u, v = map(int, sys.argv[6].split('..')); D = {k: dict(rows=d['rows'][u:v]) for k, d in D.items()}
C = Path(sys.argv[2]); C.mkdir(exist_ok=True)
coins, tfs = sys.argv[3].split(','), sys.argv[4].split(',')
a, b = [int(x[:4]) * 12 + int(x[5:]) - 1 for x in sys.argv[5].split('..')]
def get(k):
    s, tf, m = k; f = C / f'{s}-{tf}-{m}.zip'
    if not f.exists():
        try: f.write_bytes(urllib.request.urlopen(f'https://data.binance.vision/data/futures/um/monthly/klines/{s}USDT/{tf}/{s}USDT-{tf}-{m}.zip', timeout=40).read())
        except Exception: return []
    z = zipfile.ZipFile(f)
    return [tuple(map(float, l.split(',')[:5])) for l in z.read(z.namelist()[0]).decode().split('\n') if l and l[0].isdigit()]
def work(k):
    s, tf = k; rows = []
    for v in range(a, b + 1): rows += get((s, tf, f'{v // 12}-{v % 12 + 1:02}'))
    if len(rows) < 400: return []
    R = np.array(rows); out = []
    for name, d in D.items():
        q = np.array(d['rows'], float); n = len(q)
        H, L = R[:, 2], R[:, 3]
        for what, x, y in (('', H, L), ('перевёрнут', -L, -H)):
            best = []
            p = np.concatenate([q[:, 2], q[:, 3]]); p = (p - p.mean()) / p.std()
            X = np.lib.stride_tricks.sliding_window_view(x, n); Y = np.lib.stride_tricks.sliding_window_view(y, n)
            m = (X.mean(1) + Y.mean(1)) / 2; sd = np.sqrt(((X ** 2).mean(1) + (Y ** 2).mean(1)) / 2 - m ** 2) + 1e-12
            r = ((X @ p[:n]) + (Y @ p[n:])) / (2 * n) / sd
            i = int(np.argmax(r)); out.append((round(float(r[i]), 4), name, s, tf, what, datetime.fromtimestamp(R[i, 0] / 1000, timezone.utc).isoformat()[:16]))
    return out
if __name__ == '__main__':
    keys = [(s, tf, f'{v // 12}-{v % 12 + 1:02}') for s in coins for tf in tfs for v in range(a, b + 1)]
    with ThreadPoolExecutor(16) as p: list(p.map(get, keys))
    with ProcessPoolExecutor(4) as p: res = [x for r in p.map(work, [(s, tf) for s in coins for tf in tfs]) for x in r]
    for name in D: print(name, sorted([x for x in res if x[1] == name], reverse=True)[:3])
