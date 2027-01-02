"""python3 -B lines.py points.json СВЕЧИ.json SUI_BTC.json — линии автора против открытых цен: первая тень, первое тело, третье тело, подряд ли, и где нарисован конец линии.
Линии взяты у автора, наш счёт структуры здесь не участвует. Тело за линией считается с первой свечи после точки."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source'))
from PIL import Image
from digitize import IMG, P as PIC, ink, read, CHARTS
P, Q, R = (json.load(open(f)) for f in sys.argv[1:4])
T = lambda s: int(datetime.fromisoformat(s.replace('Z', '+00:00')).replace(tzinfo=timezone.utc).timestamp() * 1000)
D = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).strftime('%d.%m %H:%M')
def line(rows, k, side, price, end):
    """side 1: линия пробивается вверх."""
    wick = body = None; hits = []
    for i in range(k + 1, end + 1):
        _, o, h, l, c = rows[i]
        if wick is None and side * ((h if side > 0 else l) - price) > 0: wick = i
        if o != c and max(side * (o - price), side * (c - price)) > 0: hits.append((i, side * (c - price) > 0))
        if len(hits) == 3: break
    return wick, hits
def show(name, rows, pts, end, scale, drawn=None):
    print('##', name)
    for n, (role, k) in enumerate(pts):
        for kind, side in (('CONF', 1 if role in ('HH',) else -1 if role == 'LL' else 0), ('BOS', -1 if role == 'HL' else 1 if role == 'LH' else 0)):
            if not side: continue
            price = rows[k][2] if role in ('HH', 'LH') else rows[k][3]
            w, h = line(rows, k, side, price, end)
            if kind == 'BOS' and len(h) < 3: continue
            s = [D(rows[i][0]) + ('' if c else ' (закрытие с другой стороны)') for i, c in h]
            gap = len(h) == 3 and h[2][0] - h[0][0] == 2
            nx = next((j for r, j in pts[n + 1:] if r == role), None)
            print(f' {kind} от {role} {D(rows[k][0])} {price/scale:g} | тень', D(rows[w][0]) if w else 'нет', '| тела', ', '.join(s) or 'нет', '|', ('подряд' if gap else 'НЕ подряд') if len(h) == 3 else f'тел {len(h)} из 3',
                  '| следующая', role, D(rows[nx][0]) if nx else 'нет', ('— раньше третьего тела' if nx and (len(h) < 3 or nx < h[2][0]) else ''))
    if drawn: print('   концы нарисованных линий:', drawn)
# Концы линий на рисунке 02.5, x снят глазами: (вид, начало, конец).
ENDS = {'02.5 рост': [('CONF', 232, 480), ('CONF', 502, 850), ('CONF', 868, 988), ('BOS', 875, 1075)], '02.5 снижение': [('CONF', 1293, 1480), ('CONF', 1508, 1792), ('CONF', 1804, 1900), ('BOS', 1812, 1972)]}
def ends(name, pic, box, rows, start):
    _, raw = read(ink(pic), *box); xs = np.array([r[0] for r in raw]); t = lambda x: D(rows[start + int(abs(xs - x).argmin())][0])
    return '; '.join(f'{k} {t(a)} → {t(b)}' for k, a, b in ENDS[name])
for name, pic, *box in CHARTS:
    p = P[name]; rows = Q[name]; at = {r[0]: i for i, r in enumerate(rows)}; flip = p['перевёрнут']
    pts = [(r, at[T(t)]) for r, t, *_ in p['точки']]   # свечи 6 ч уже перевёрнуты, как у автора
    show(name + ' ' + p['период'] + (', перевёрнут, цены условные' if flip else ''), rows, pts, at[T(p['конец'])], 10, ends(name, pic, box, rows, at[T(p['начало'])]) if pic == '02.5' else None)
rows = R['BTC']; at = {D(r[0])[:5] + str(datetime.fromtimestamp(r[0]/1000, timezone.utc).year): i for i, r in enumerate(rows)}
pts = [(r, at[d + '2021']) for r, d in (('HH', '08.01'), ('HL', '22.01'), ('HH', '21.02'), ('HL', '28.02'), ('HH', '13.03'), ('HL', '25.03'), ('HH', '14.04'), ('LL', '25.04'), ('LH', '10.05'))]
# кадр 01:22:51: шаг 11 точек, 25.04 на x=1124; концы линий сняты глазами
end = lambda x: D(rows[at['25.042021'] + round((x - 1124) / 11)][0])[:5]
show('лекция BTC 1Д 2021, повтор до закрытия 17.05', rows, pts, at['17.052021'], 100, ', '.join(f'{n} {end(x)}' for n, x in (('CONF 21.02', 640), ('CONF 13.03', 980), ('BOS 25.03', 1080), ('CONF 25.04', 1323))))
