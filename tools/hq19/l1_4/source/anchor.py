"""Точки автора с рисунков 02.4 и 02.5 на настоящих ценах Binance. python3 -B anchor.py рисунки.json ПАПКА_КЭША СВЕЧИ.json > points.json"""
import json, sys, zipfile
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
D = json.load(open(sys.argv[1])); C = Path(sys.argv[2])
SRC = {'02.4 рост': ('30m', 1, '2023-05-01T22:30', ['2023-04', '2023-05']), '02.4 снижение': ('8h', 1, '2023-04-10T16:00', None),
       '02.5 рост': ('6h', -1, '2023-04-10T18:00', None), '02.5 снижение': ('8h', 1, '2023-04-11T16:00', None)}
AUTHOR = {'02.4 рост': 'HL73 HH196 HL368 HH543 HL570 HH680 HL777 HH877 HL983', '02.4 снижение': 'LH1135 LL1266 LH1287 LL1488 LH1689 LL1792 LH1799 LL1898',
          '02.5 рост': 'HL81 HH232 HL262 HH498 HL742 HH868 HL875 HH994', '02.5 снижение': 'LH1165 LL1293 LH1313 LL1508 LH1704 LL1804 LH1811 LL1911'}
iso = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
out, data = {}, {}
for name, (tf, side, start, months) in SRC.items():
    rows = []
    for m in months or [f'2023-{k:02}' for k in range(1, 9)]:
        z = zipfile.ZipFile(C / f'BTC-{tf}-{m}.zip')
        rows += [[int(float(v)) if i == 0 else float(v) for i, v in enumerate(l.split(',')[:5])] for l in z.read(z.namelist()[0]).decode().split('\n') if l and l[0].isdigit()]
    if side < 0:                                             # автор показал график вверх ногами
        rows = [[t, 1e5 - o, 1e5 - l, 1e5 - h, 1e5 - c] for t, o, h, l, c in rows]
    data[name] = [[r[0]] + [round(v * 10) for v in r[1:]] for r in rows]
    R = np.array(rows); q = np.array(D[name]['rows'], float); x = D[name]['x']
    z0 = int(np.argmin(abs(R[:, 0] - datetime.fromisoformat(start + '+00:00').timestamp() * 1000)))
    def fit(k, span=12):                                     # сдвиг подбирается у каждой точки: на рисунке могла слиться пара свечей
        a, b = max(0, k - span), min(len(q), k + span + 1); best = (-2, 0)
        for d in range(-6, 7):
            s = R[z0 + a + d:z0 + b + d]
            if len(s) == b - a:
                best = max(best, (np.corrcoef(np.r_[q[a:b, 2], q[a:b, 3]], np.r_[s[:, 2], s[:, 3]])[0, 1], d))
        return best
    pts = []
    for w in AUTHOR[name].split():
        t, px = w[:2], int(w[2:]); hi = t[1] == 'H'
        near = [i for i in range(len(q)) if abs(x[i] - px) <= 7]
        k = max(near, key=lambda i: q[i][2] if hi else -q[i][3]); r, d = fit(k)
        last = z0 + len(q) - 1 if name == "02.4 рост" else len(R) - 1   # правее рисунка не смотрим
        j = max(range(z0 + k + d - 1, min(last + 1, z0 + k + d + 2)), key=lambda i: R[i][2] if hi else -R[i][3])
        p = R[j][2] if hi else R[j][3]
        pts.append([t, iso(R[j][0]), round(float(p if side > 0 else 1e5 - p), 1), round(float(r), 4)])
    out[name] = dict(инструмент='BTCUSDT.P Binance', период=tf, перевёрнут=side < 0, конец=iso(R[z0 + len(q) - 1 + fit(len(q) - 13)[1]][0]), начало=iso(R[z0][0]), точки=pts)
json.dump(data, open(sys.argv[3], 'w')); print(json.dumps(out, ensure_ascii=False, indent=1))
