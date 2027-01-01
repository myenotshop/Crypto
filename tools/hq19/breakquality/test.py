import csv,sys,zipfile,hashlib
from pathlib import Path
from decimal import Decimal
import run
from collections import Counter
from itertools import groupby
import numpy as np
import pandas as pd
import score
run.setup(sys.argv[1])
d=pd.read_csv('events.csv')
assert (d.t<d.end).all() and ((d.end-d.t)<=16*900).all()
assert (d.ts1<d.ts2).all() and (d.ts2<d.t-900).all()
assert (d.gross-10000*d.side*(d.exit20/(20*d.entry)-1)).abs().max()<1e-8
assert (d.net-(d.gross-7*(1+d.exit20/(20*d.entry)))).abs().max()<1e-8
for name,rule in zip(['body','share','volume','impulse','H1','noFlat'],[d.body>=1.25,d.share>=.5,d.vol>=1.5,d.imp>=1,d.h1dir==d.side,d.er>=.3]):
    assert (rule==score.masks(d)[name]).all(), name
print('time, turnover, gross returns and 6 masks:',len(d))
# Check exact 1h bars against independently archived exchange OHLC prices.
def load(p):
    with zipfile.ZipFile(p) as z:lines=z.read(z.namelist()[0]).decode().splitlines()[1:]
    return {int(a):tuple(map(Decimal,(o,h,l,c))) for a,o,h,l,c,*v in map(lambda t:t.split(','),lines)}
count=bad=0
for p in sorted(Path(sys.argv[3]).glob('*-1h-*.zip')):
    q=p.with_name(p.name.replace('-1h-','-15m-'))
    if not q.exists():continue
    rows=load(q)
    for t,ref in load(p).items():
        if not all(t+k*900000 in rows for k in range(4)):continue
        m=[rows[t+k*900000] for k in range(4)]
        count+=1
        if (m[0][0],max(u[1] for u in m),min(u[2] for u in m),m[-1][-1])!=ref:bad+=1
print('Archived H1, checked vs M15, mismatches:',count,bad)
for s in (1,-1):
    def case(o,h,l,c):
        return [0,*([o,h,l,c] if s==1 else [200-o,200-l,200-h,200-c]),1,1]
    for q,expected,price in [((100,105,98,101),'both',99),((97,101,96,100),'gap',97),((104,106,99,102),'tp',102),((100,101,99,100),'sl',99),((100,101,100,101),'time',101)]:
        res=run.trade([case(100,100,100,100)]*2+[case(*q)]*15,0,s,20)
        assert res['reason']==expected and res['exit20']==20*(price if s==1 else 200-price)
print('intrabar both, gap, target, stop, time exits, long and short: 10/10')
samples=0
for keys,g in d.groupby(['period','kind','side','reason']):
    item=g.iloc[len(g)//2]
    source=Path(sys.argv[2 if item.period=='early' else 3])/(item.sym+'-15m-'+item.month+'.zip')
    rows=run.read(source)
    n=(item.t-rows[0][0])//900
    a=rows[:n]
    ev=list(run.detect(a))[-1]
    assert ev[0]==n-1
    h1=run.h1(a)
    z=run.features(a,h1,ev)
    for name in 't level side kind mask h1dir ts1 ts2'.split():assert item[name]==z[name]
    if n%4:assert h1[-1]==h1[-1-n%4]
    # Replace entire final candle with one that closes on the line and has no body.
    a[-1]=[a[-1][0],*[ev[3]]*4,0.,0]
    assert not any(v[0]==n-1 for v in run.detect(a))
    samples+=1
print('truncated inputs, remove third body; cases:',samples)
