"""Paired ledger decomposition, isolating saved fees. No use of stats.py."""
import csv,gzip,json,sys
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
from statistics import mean


def net(row,key,cost):
    if row[key] in ('order_unknown','both'):
        return None
    if row[key] not in ('stop','target','end'):
        return D(0)
    level=D(row['L'])
    entry=D(row['next_open']) if key=='B' else level
    exit=D(row['exit'])/100
    return (D(row['side'])*(exit-entry)*10000-cost*(entry+exit))/level


def audit(rows):
    report={}
    for side in ('1','-1','both'):
        r=[a for a in rows if side=='both' or a['side']==side]
        g=report[side]=dict(n=len(r),triggers=len({a['T'] for a in r}))
        for k in 'ABC':
            g[k]=sum(a[k] in ('target','end','stop','both') for a in r)
        for x,y in ('BA','CB'):
            for c in (0,4):
                v=[a-b for a,b in ((net(row,x,c),net(row,y,c)) for row in r) if None not in (a,b)]
                g[x+y+str(c)]=[len(v),round(float(mean(v)),6)]
    return report

if __name__=='__main__':
    with gzip.open(sys.argv[1],'rt') as f:
        r=audit(list(csv.DictReader(f)))
    print(r)
    Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n')
