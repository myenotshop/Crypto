"""Independent decimal check of the fixed archive stress grid (no JS calls)."""
import csv, io, json, sys, zipfile
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

report = json.loads(Path(__file__).with_name('archive-results.json').read_text())
missing = []
for coin, expected in report['bySymbol'].items():
    p = Path(sys.argv[1]) / (coin + 'USDT-1m-2025-10.zip')
    with zipfile.ZipFile(p) as z, z.open(z.namelist()[0]) as f:
        it = csv.reader(io.TextIOWrapper(f))
        next(it)
        data = [(int(r[0]), *map(D, r[1:5])) for r in it]
    counts = Counter()
    for i in range(0, len(data), 60):
        base = data[i][1]
        for d in (1, -1):
            counts['plans'] += 1
            hit, entered, result = None, False, 'none'
            for k, (t, o, h, l, c) in enumerate(data[i:i+60]):
                if not entered and k >= 30:
                    break
                # Distances in thousandths of the opening quote, without division.
                a, b = sorted((d * (v-base)*1000 for v in (l,h)))
                op = d*(o-base)*1000
                if hit is None:
                    if a < -3*base or b >= 6*base:
                        break
                    if k%5 == 4 and k<29 and d*(c-base)*1000>base:
                        hit = k
                        counts['confirmed'] += 1
                    continue
                if not entered:
                    if k == hit+1:
                        if a <= 0 or b >= 6*base:
                            break
                        continue
                    if op >= 6*base or (a > 0 and b >= 6*base):
                        break
                    if a > 0:
                        continue
                    assert op > -3*base and (b < 6*base or op <= 0)
                    entered, result = True, 'open'
                    tag = 'cancel' if a < -3*base else ('jump' if op < 0 else 'touch')
                    first = t
                if a <= -3*base or b >= 6*base:
                    assert not (a <= -3*base and b >= 6*base)
                    result = 'closed'
                    if a <= -3*base:
                        counts['stops'] += 1
                        counts['stop_'+tag] += 1
                        if tag != 'touch':
                            missing.append([coin,data[i][0],d,tag,data[i+hit+1][0],first,t])
                    break
            counts[result] += 1
    print(coin, {k:(counts[k],expected.get(k)) for k in counts.keys()|expected.keys() if counts[k]!=expected.get(k)})
    assert counts == Counter(expected)
assert missing == [r[:7] for r in report['stops']]
print('Decimal verification OK, omitted stops:', len(missing))
