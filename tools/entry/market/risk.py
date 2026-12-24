"""Exploratory only. Downsize B when its planned loss incl. both fees exceeds A."""
import csv,gzip,json,sys
from decimal import Decimal as D
from collections import defaultdict
from statistics import fmean
from stats import FILLS, UNKNOWN, pnl
from pathlib import Path


def compare(file):
    out=defaultdict(list)
    with gzip.open(file,'rt') as f:
        for r in csv.DictReader(f):
            side=int(r['side'])
            if r['B'] in UNKNOWN:
                continue
            a,b=D(r['L']),D(r['next_open'])
            stop=a*(100-side)/100
            def loss(entry):
                return side*(entry-stop)+D('0.0004')*(entry+stop)
            filled=r['B'] in FILLS
            scale=min(D(1),loss(a)/loss(b)) if filled else D(0)
            if filled and not (0<scale<=1 and scale*loss(b)<=loss(a)+D('1e-12')):
                raise ValueError('bad scale')
            raw=pnl(r,'B')
            out[side].append((raw,raw*float(scale),pnl(r,'B',5)*float(scale),float(scale),r['symbol'],r['T']))
    result={}
    for k,rows in out.items():
        worst=min(rows,key=lambda x:x[0])
        result['long' if k==1 else 'short']=dict(known=len(rows),reduced=sum(0<x[3]<1 for x in rows),
            mean_bp=fmean(x[0] for x in rows),scaled_bp=fmean(x[1] for x in rows),
            scaled_stressed_bp=fmean(x[2] for x in rows),worst_bp=worst[0],
            scaled_worst_bp=min(x[1] for x in rows),original_worst_id=worst[4:],
            scaled_worst_id=min(rows,key=lambda x:x[1])[4:])
    return result

if __name__=='__main__':
    s=json.dumps(compare(sys.argv[1]),indent=2)
    Path(sys.argv[2]).write_text(s+'\n')
    print(s)
