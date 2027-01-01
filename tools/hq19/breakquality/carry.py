"""Sensitivity to history length. Replay matched Oct-Nov archives without reset."""
import run
from pathlib import Path
import pandas as pd
import sys
from multiprocessing import Pool
def pair(o):
    r=run.read(o)+run.read(o.with_name(o.name.replace('2026-10','2026-11')))
    assert all(b[0]==a[0]+900 for a,b in zip(r,r[1:]))
    start=31*96
    out=[];h=run.h1(r)
    for ev in run.detect(r):
        i,_,d,*_=ev
        if i<start+200 or i+16>=len(r):continue
        z=run.features(r,h,ev)
        if z is None:continue
        z.update(run.trade(r,i,d,z['atr20sum']))
        z['sym']=o.name.split('-15m-')[0];out.append(z)
    return out
if __name__=='__main__':
    from score import summary
    f=pd.read_csv('inputs.csv');valid=set(f.loc[(f.reason=='ok')&(f.zeros==0),'name'])
    paths=[Path(sys.argv[2])/s for s in sorted(valid) if '2026-10' in s and s.replace('2026-10','2026-11') in valid]
    with Pool(5,initializer=run.setup,initargs=(sys.argv[1],)) as pool:
        d=pd.DataFrame([v for g in pool.imap(pair,paths) for v in g])
    c=pd.read_csv('events.csv')
    b=c[(c.month=='2026-11')&c.sym.isin({p.name.split('-15m-')[0] for p in paths})]
    z=d.merge(b,on=['sym','t','kind','level','side'])
    print(len(paths),'pairs',len(b),'cold',len(d),'carried',len(z),'common same signal',sum(z.mask_x!=z.mask_y),'changed masks')
    print('before Nov filter M15',sum(d.ts1<1793491200))
    a=pd.DataFrame(summary(b,'reset')+summary(d,'carry'))
    a.to_csv('carry.csv',index=False,float_format='%.6f')
    print(a[['group','rule','n','net']].round(2).to_string(index=False))
