"""Непрерывные ряды из месячных архивов Э82: python3 -B series.py ПАПКА_practice80 ПАПКА_ЦЕН ВЫХОД.json. М15 и Н1, цены целые."""
import json, sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import zipfile
coins = defaultdict(list)
for f in sorted(Path(sys.argv[2]).glob('*.zip')):
    with zipfile.ZipFile(f) as z:
        coins[f.name.split('-')[0]] += [l.split(',')[:5] for l in z.read(z.namelist()[0]).decode().split('\n')[1:] if l]
out = []
def put(name, step, rows):
    a = 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or rows[i][0] - rows[i - 1][0] != step:
            if i - a >= 1500:
                out.append([f'{name} {step // 60}м {rows[a][0]}', step, rows[a:i]])
            a = i
for coin, raw in sorted(coins.items()):
    k = Decimal(10) ** max(len(p.partition('.')[2]) for r in raw for p in r[1:])
    rows = [[int(r[0]) // 1000] + [int(Decimal(p) * k) for p in r[1:]] for r in raw]
    put(coin, 900, rows)
    hours = defaultdict(list)
    for r in rows:
        hours[r[0] // 3600 * 3600].append(r)
    put(coin, 3600, [[t, q[0][1], max(r[2] for r in q), min(r[3] for r in q), q[3][4]] for t, q in sorted(hours.items()) if len(q) == 4])
json.dump(out, open(sys.argv[3], 'w'))
print('рядов', len(out), 'свечей', sum(len(r) for *_, r in out))
