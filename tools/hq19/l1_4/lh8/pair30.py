"""python3 -B pair30.py points.json СВЕЧИ.json SUI_BTC.json — стоят ли точки автора на краю между соседними точками, и какую из равных свечей он выбрал."""
import json, sys
from datetime import datetime, timezone
P, Q, R = (json.load(open(f)) for f in sys.argv[1:4])
T = lambda s: int(datetime.fromisoformat(s.replace('Z', '+00:00')).replace(tzinfo=timezone.utc).timestamp() * 1000)
D = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).strftime('%d.%m.%y %H:%M')
S = [(n, [r for r in Q[n] if T(p['начало']) <= r[0] <= T(p['конец'])], [T(t[1]) for t in p['точки']], [t[0] for t in p['точки']]) for n, p in P.items()]
S.append(('SUI 4ч', R['SUI4h'], [T('2024-12-' + d) for d in ('06T08:00', '09T20:00', '16T00:00', '20T12:00')] + [T('2025-01-06T16:00')], ['HH', 'HL', 'HH', 'HL', 'HH']))
S.append(('BTC 1Д', R['BTC'], [T('2021-' + d) for d in ('01-08', '01-22', '02-21', '02-28', '03-13', '03-25', '04-14', '04-25', '05-10')], ['HH', 'HL', 'HH', 'HL', 'HH', 'HL', 'HH', 'LL', 'LH']))
for n, rows, pts, role in S:
    k = [next(i for i, r in enumerate(rows) if r[0] == t) for t in pts]; ok = 0; bad = []
    for j in range(1, len(k) - 1):
        hi = role[j] in ('HH', 'LH'); c = 2 if hi else 3; part = range(k[j-1], k[j+1] + 1); v = rows[k[j]][c]
        ext = (max if hi else min)(rows[i][c] for i in part); eq = [i for i in part if rows[i][c] == v]
        if ext == v: ok += 1
        else: bad.append(f'{role[j]} {D(rows[k[j]][0])}')
        if len(eq) > 1: print('   равные края:', n, role[j], v, [D(rows[i][0]) for i in eq], '| автор выбрал', D(rows[k[j]][0]))
    print(n, 'точка — край между соседними точками автора:', f'{ok} из {len(k) - 2}', bad or '')
