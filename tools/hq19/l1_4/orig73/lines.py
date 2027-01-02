"""python3 -B lines.py points.json СВЕЧИ.json SUI_BTC.json — линии автора против открытых цен.
Пересечение: три тела за закреплённой линией, когда угодно. Событие: три тела, пока эта линия действует. Это разные вещи.
Точки взяты у автора. Срок действия посчитан по рабочим правилам: признание тремя встречными, перенос А9, новая линия слома после CONF. Это правило проекта, не слова автора."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source'))
from PIL import Image
from digitize import IMG, P as PIC, ink, read, CHARTS
T = lambda s: int(datetime.fromisoformat(s.replace('Z', '+00:00')).replace(tzinfo=timezone.utc).timestamp() * 1000)
D = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).strftime('%d.%m %H:%M')
def line(rows, k, side, price, end, since=None):
    """Пересечение закреплённой линии. side 1: вверх. since: первая свеча, которая считается."""
    wick = None; hits = []
    for i in range(k + 1, end + 1):
        _, o, h, l, c = rows[i]
        if wick is None and side * ((h if side > 0 else l) - price) > 0: wick = i
        if (since is None or i >= since) and o != c and max(side * (o - price), side * (c - price)) > 0: hits.append((i, side * (c - price) > 0))
        if len(hits) == 3: break
    return wick, hits
def tops(rows, k, side, end):
    """Признанные края хода от точки k: (свеча края, свеча признания). Три встречных закрытия, каждое дальше прежнего; новый край начинает счёт заново."""
    far = lambda i: side * rows[i][2 if side > 0 else 3]
    out, x, chain, prev = [], k, 0, None
    for i in range(k, end + 1):                                                         # свеча самого края тоже считается, если она встречная, practice76
        if far(i) >= far(x): x, chain, prev = i, 0, None
        o, c = side * rows[i][1], side * rows[i][4]
        if c < o and chain < 3:
            chain = chain + 1 if prev is None or c < prev else 1; prev = c
            if chain == 3: out.append((x, i))
    return out
def show(name, rows, pts, end, scale, drawn=None):
    tf = rows[1][0] - rows[0][0]; K = lambda i: D(rows[i][0] + tf)                     # известно при закрытии
    print('##', name, '· всё время по закрытию свечи, UTC')
    px = lambda r, k: rows[k][2] if r in ('HH', 'LH') else rows[k][3]
    lead = [n for n, (r, _) in enumerate(pts) if r in ('HH', 'LL')]; conf = {}; out = []
    sidey = {'HH': 1, 'LL': -1, 'HL': -1, 'LH': 1}
    def real(n):
        """Событие действующей линии продолжения: линия переходит на новый признанный край (А9)."""
        r, k = pts[n]; t = tops(rows, k, sidey[r], end)
        for j, (x, known) in enumerate(t):
            stop = t[j + 1][1] if j + 1 < len(t) else end
            h = line(rows, x, sidey[r], rows[x][2 if sidey[r] > 0 else 3], end, known + 1)[1]
            if len(h) == 3 and h[2][0] <= stop: return x, known, h[2][0], t[:j + 1]
        return None, None, None, t
    for n in lead:
        role, k = pts[n]; w, h = line(rows, k, sidey[role], px(role, k), end); x, known, ev, t = real(n); conf[n] = ev
        lvl = lambda p: rows[p][2 if sidey[role] > 0 else 3]
        fixed = K(h[2][0]) if len(h) == 3 else f'нет, тел {len(h)}'
        s = f' CONF от {role} {D(rows[k][0])} {px(role, k)/scale:g} | {("признана " + K(next(q for p, q in t if p == k))) if any(p == k for p, _ in t) else "тремя встречными НЕ признана"} | пересечение этой линии {fixed}'
        if ev is None: s += ' | события нет'
        elif x == k: s += ' | СОБЫТИЕ тогда же, линия действовала'
        else: s += ' | переносы: ' + ', '.join(f'{lvl(p)/scale:g} от {D(rows[p][0])} с {K(q)}' for p, q in t if p != k) + f'; событие по {lvl(x)/scale:g} {K(ev)}'
        print(s)
        if ev is not None: out.append(dict(вид='CONF', автор=px(role, k), цена=lvl(x), доступна=rows[known][0] + tf, событие=rows[ev][0] + tf))
    for n, (role, k) in enumerate(pts):
        if role in ('HH', 'LL'): continue
        before = [m for m in lead if m < n]; after = [m for m in lead if m > n]
        a = conf.get(before[-1]) if before else None; z = conf.get(after[0]) if after else None
        w, h = line(rows, k, sidey[role], px(role, k), end)
        if len(h) < 3: continue
        s = f' BOS от {role} {D(rows[k][0])} {px(role, k)/scale:g} | пересечение этой линии {K(h[2][0])}'
        if a is None: s += ' | начало действия на рисунке не видно' if not before else ' | по трём телам линия не вступила в силу'
        else:
            h2 = line(rows, k, sidey[role], px(role, k), end, a + 1)[1]; ev = h2[2][0] if len(h2) == 3 else None
            s += f' | действует с {K(a)}' + (f' до {K(z)}' if z else '')
            s += ' | СОБЫТИЕ ' + K(ev) if ev and (not z or ev < z) else ' | НЕ событие: линия уже заменена' if ev else ' | события нет'
            if ev and (not z or ev < z): out.append(dict(вид='BOS', автор=px(role, k), цена=px(role, k), доступна=rows[a][0] + tf, событие=rows[ev][0] + tf))
        print(s)
    if drawn: print('   концы нарисованных линий, начало свечи:', drawn)
    return out
# Концы линий на рисунке 02.5, x снят глазами: (вид, начало, конец).
ENDS = {'02.5 рост': [('CONF', 232, 480), ('CONF', 502, 850), ('CONF', 868, 988), ('BOS', 875, 1075)], '02.5 снижение': [('CONF', 1293, 1480), ('CONF', 1508, 1792), ('CONF', 1804, 1900), ('BOS', 1812, 1972)]}
def ends(name, pic, box, rows, start):
    _, raw = read(ink(pic), *box); xs = np.array([r[0] for r in raw]); t = lambda x: D(rows[start + int(abs(xs - x).argmin())][0])
    return '; '.join(f'{k} {t(a)} → {t(b)}' for k, a, b in ENDS[name])
if __name__ == '__main__':
    P, Q, R = (json.load(open(f)) for f in sys.argv[1:4]); res = {}
    for name, pic, *box in CHARTS:
        p = P[name]; rows = Q[name]; at = {r[0]: i for i, r in enumerate(rows)}; flip = p['перевёрнут']
        pts = [(r, at[T(t)]) for r, t, *_ in p['точки']]   # свечи 6 ч уже перевёрнуты, как у автора
        res[name] = show(name + ' ' + p['период'] + (', перевёрнут, цены условные' if flip else ''), rows, pts, at[T(p['конец'])], 10, ends(name, pic, box, rows, at[T(p['начало'])]) if pic == '02.5' else None)
    rows = R['BTC']; at = {D(r[0])[:5] + str(datetime.fromtimestamp(r[0]/1000, timezone.utc).year): i for i, r in enumerate(rows)}
    pts = [(r, at[d + '2021']) for r, d in (('HH', '08.01'), ('HL', '22.01'), ('HH', '21.02'), ('HL', '28.02'), ('HH', '13.03'), ('HL', '25.03'), ('HH', '14.04'), ('LL', '25.04'), ('LH', '10.05'))]
    # кадр 01:22:51: шаг 11 точек, 25.04 на x=1124; концы линий сняты глазами
    end = lambda x: D(rows[at['25.042021'] + round((x - 1124) / 11)][0])[:5]
    res['лекция'] = show('лекция BTC 1Д 2021, повтор до закрытия 17.05', rows, pts, at['17.052021'], 100, ', '.join(f'{n} {end(x)}' for n, x in (('CONF 21.02', 640), ('CONF 13.03', 980), ('BOS 25.03', 1080), ('CONF 25.04', 1323))))
    if len(sys.argv) > 4: json.dump(res, open(sys.argv[4], 'w'), ensure_ascii=False)
