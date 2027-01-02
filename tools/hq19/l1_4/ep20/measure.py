"""python3 -B measure.py f00074919.png ПАПКА_ЦЕН [cards.tsv trace.tsv] — эпизод 20, №426–441. ПАПКА_ЦЕН: BTC-1d-ГГГГ-ММ.zip, Binance USD-M, BTCUSDT 1d."""
import csv, datetime as D, glob, hashlib, sys, zipfile
import numpy as np
from PIL import Image
b = open(sys.argv[1], 'rb').read()
assert hashlib.sha256(b).hexdigest() == '1dec0adde3d3c3195ad9dc1d09016b6bdd612b19f19395dd4c6575987766be07', 'другой кадр'
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int); assert a.shape[:2] == (1376, 2560)
# Шкала: подписи 60 000 … 40 000 через 1000. Строки 719 и 1226 закрыты меткой курсора и не берутся.
ink = np.flatnonzero((a[130:1215, 2425:2485].mean(2) < 170).sum(1) > 0) + 130
y = [(g[0] + g[-1]) / 2 for g in np.split(ink, np.flatnonzero(np.diff(ink) > 3) + 1) if len(g) == 12]
step = np.median(np.diff(y)); n = np.round((np.array(y) - y[0]) / step); k, c = np.polyfit(y, 60000 - 1000 * n, 1)
price = lambda v: k * v + c; fit = np.abs(price(np.array(y)) - (60000 - 1000 * n)).max()
print(f'шкала: подписей {len(y)}, 1 точка экрана = {-k:.1f} USDT, ошибка подгонки до {fit:.0f} USDT')
# Линии сетки левее рисунка кистью.
s = a[:, 1005:1130]; full = (s.mean(2) < 120).mean(1) > .9; L = [v for v in range(400, 1150) if full[v]]; assert len(L) == 6, L
top, bot = L[0], L[-1]; r = [(v - top) / (bot - top) for v in L]
print('сетка:', ', '.join(f'{round(x, 3)} → {price(v):.0f}' for x, v in zip(r, L)))
print('   погрешность доли при ±1 точке на каждом конце: ±', round(200 / (bot - top), 1), 'п.п.')
# Свечи отката: самый нижний тёмный пиксель между вершиной и выходом за линию 0.
part = a[top + 5:700, 1094:1117].mean(2) < 150; low = int(np.flatnonzero(part.any(1))[-1]) + top + 5
print(f'низ отката на кадре: {price(low):.0f} USDT, глубина {100 * (low - top) / (bot - top):.1f}%')
# План кистью: круг целиком. Левее него идёт вход галочки, поэтому столбцы 1200–1225.
red = (a[:, :, 0] - a[:, :, 1] > 70) & (a[:, :, 0] - a[:, :, 2] > 60)
ys = np.flatnonzero(red[650:900, 1200:1226].any(1)) + 650; ys = ys[(ys < 815) | (ys > 821)]
print('обведённая автором зона: от', round(100 * (ys[0] - top) / (bot - top)), 'до', round(100 * (ys[-1] - top) / (bot - top)), '% отката')
R = []
for f in sorted(glob.glob(sys.argv[2] + '/BTC-1d-*.zip')):
    z = zipfile.ZipFile(f)
    R += [(D.datetime.fromtimestamp(int(l.split(',')[0]) / 1000, D.timezone.utc).date().isoformat(), *map(float, l.split(',')[1:5])) for l in z.read(z.namelist()[0]).decode().splitlines() if l[:1].isdigit()]
at = {x[0]: i for i, x in enumerate(R)}; i0, i1 = at['2024-01-23'], at['2024-02-20']
lo, hi = R[i0][3], R[i1][2]; assert lo == min(x[3] for x in R[i0 - 15:i1 + 1]) and hi == max(x[2] for x in R[i0:i1 + 1])
out = next(i for i in range(i1 + 1, len(R)) if R[i][2] > hi); p = min(range(i1 + 1, out + 1), key=lambda i: R[i][3])
d = lambda v: 100 * (hi - v) / (hi - lo)
print(f'цены: низ {R[i0][0]} {lo:.0f}, вершина {R[i1][0]} {hi:.0f}, низ отката {R[p][0]} {R[p][3]:.1f}, глубина {d(R[p][3]):.2f}%, вершина пройдена {R[out][0]}')
print(f'   0,5 = {(hi + lo) / 2:.0f}; самый низкий край с 21.02 по {R[-1][0]}: {min(x[3] for x in R[i1 + 1:]):.1f}, то есть {d(min(x[3] for x in R[i1 + 1:])):.1f}%')
print('   откат по закрытиям:', f'{d(min(x[4] for x in R[i1:out])):.1f}%')
j = max(range(at['2023-10-01'], i0), key=lambda i: R[i][2]); m = min(range(at['2023-09-01'], j), key=lambda i: R[i][3])
print(f'   январский откат раньше сетки: {R[j][2]:.0f} ({R[j][0]}) → {lo:.0f}; от низа {R[m][0]} {R[m][3]:.0f} это {100 * (R[j][2] - lo) / (R[j][2] - R[m][3]):.0f}%')
if len(sys.argv) > 4:
    T = lambda f: list(csv.DictReader(open(f), delimiter='\t')); t = {int(x['SRT']): x for x in T(sys.argv[4])}
    for q in range(426, 442): print('  ', q, 'карточки', t[q]['карточки'], '| эпизод', t[q]['контекст'])
