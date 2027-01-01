import csv,zipfile,sys,run
from decimal import Decimal
import pandas as pd
from pathlib import Path
def read(p):
    with zipfile.ZipFile(p) as z: data=z.read(z.namelist()[0]).decode().splitlines()[1:]
    return {int(r[0])//1000:tuple(Decimal(x) for x in r[1:6]) for r in csv.reader(data)}
run.setup(sys.argv[1]);d=pd.read_csv('events.csv');diff=[];checked=wrong=flip=0
for p in sorted(Path(sys.argv[2]).glob('*-1h-*.zip')):
    q=p.with_name(p.name.replace('-1h-','-15m-'))
    if not q.exists():continue
    m=read(q);h=read(p);sym,month=p.name[:-4].split('-1h-')
    z=d[(d.sym==sym)&(d.month==month)]
    learner=run.Mover();dirs={}
    for t,bar in sorted(h.items()):
        learner.add([t,*[int(v*10**10) for v in bar[:4]]]);dirs[t+3600]=learner.direction()
        if not all(t+900*k in m for k in range(4)):continue
        a=[m[t+900*k] for k in range(4)]
        combined=(a[0][0],max(x[1] for x in a),min(x[2] for x in a),a[-1][3])
        if combined!=bar[:4]:diff.append(dict(sym=sym,t=t,agg=str(tuple(map(str,combined))),native=str(tuple(map(str,bar[:4]))),inactive=sum(x[4]==0 for x in a),n=len(z)))
    for item in z.itertuples():
        cur=dirs[item.t//3600*3600]
        checked+=1;wrong+=int(item.h1dir!=cur);flip+=int((cur==item.side)!=(item.h1dir==item.side))
pd.DataFrame(diff).to_csv('hour_diff.csv',index=False)
print(pd.DataFrame(diff).groupby('sym').agg({'t':'size','inactive':'sum','n':'max'}))
print('events, different direction, changed eligibility',checked,wrong,flip)
