"""python3 -B months.py ПАПКА_ЦЕН ВЫХОД.json — непрерывные ряды М15 с оборотом из архивов Э82, [t, o, h, l, c, USDT, сделок]."""
import json, sys, zipfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
coins = defaultdict(list)
for f in sorted(Path(sys.argv[1]).glob('*.zip')):
    with zipfile.ZipFile(f) as z:
        coins[f.name.split('-')[0]] += [l.split(',') for l in z.read(z.namelist()[0]).decode().split('\n')[1:] if l]
out = []
for coin, raw in sorted(coins.items()):
    k = Decimal(10) ** max(len(p.partition('.')[2]) for r in raw for p in r[1:5])
    rows = [[int(r[0]) // 1000] + [int(Decimal(p) * k) for p in r[1:5]] + [round(float(r[7])), int(r[8])] for r in raw]
    a = 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or rows[i][0] - rows[i - 1][0] != 900:
            out.append([coin, rows[a:i]]); a = i
json.dump(out, open(sys.argv[2], 'w'))
print('рядов', len(out), 'свечей', sum(len(r) for _, r in out))
