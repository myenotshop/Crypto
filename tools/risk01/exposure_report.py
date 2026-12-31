"""Table for S6. Usage: python3 exposure_report.py exposure.csv"""
import csv
from statistics import median
import sys
from stress_report import NAMES, pct, table

with open(sys.argv[1], newline='') as f:
    rows = list(csv.DictReader(f))
out = []
for m in ('fair', 'edge', 'gaps', 'crowd'):
    for size in ('none', '500', '200', '100'):
        for trade in ('0.5', '1', '2', '5'):
            x = [r for r in rows if (r['market'], r['trade'], r['exposure']) == (m, trade, size)]
            total = lambda k: sum(float(r[k]) for r in x)
            net = [float(r['net']) for r in x]
            out.append([NAMES[m], 'нет' if size == 'none' else size + '%', trade + '%', f"{total('trades'):.0f}",
                        pct(median(net)), pct(min(net)), pct(max(float(r['max_dd']) for r in x)),
                        f"{total('ruined'):.0f}", f"{total('debt'):.0f}"])
table('Рынок,Размер,Риск на сделку,Сделок,Итог в середине,Худший,Просадка макс.,Разорений,С долгом'.split(','), out)
