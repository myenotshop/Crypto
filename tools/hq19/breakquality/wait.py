import numpy as np,pandas as pd,sys,run
from pathlib import Path
from multiprocessing import Pool
def calc(pair):
    (sym,month),chunk=pair
    p=Path(sys.argv[1 if month<'2026-10' else 2])/(sym+'-15m-'+month+'.zip')
    r=run.read(p);records=[]
    for z in chunk.itertuples():
        i=(z.t-r[0][0])//900-1
        assert r[i][0]+900==z.t
        if i+17>=len(r):continue
        assert abs(run.trade(r,i,z.side,z.atr20sum)['net']-z.net)<1e-7
        assert (z.body<1)
        level=max(z.side*z.level,z.side*r[i][2 if z.side==1 else 3])
        ok=z.side*r[i+1][4]>level
        trade=run.trade(r,i+1,z.side,z.atr20sum)
        records.append(dict(period=z.period,kind=z.kind,ok=ok,align=z.side==z.h1dir,flat=z.er<.30,immediate=z.net,later=trade['net'],active=chunk.active.iloc[0]))
    return records
if __name__=='__main__':
    d=pd.read_csv('events.csv');f=pd.read_csv('inputs.csv')
    active=set(f.loc[f.zeros==0,'name'])
    d['active']=(d.sym+'-15m-'+d.month+'.zip').isin(active)
    with Pool(5) as p:
        r=pd.DataFrame([e for l in p.imap(calc,d[d.body<1].groupby(['sym','month']),chunksize=5) for e in l])
    rows=[]
    for period,x in r.groupby('period'):
        for cohort,v in [('weak',x),('weak_active',x[x.active]),('weak_flat',x[x.flat]),('weak_BOS',x[x.kind=='BOS']),('weak_CONF',x[x.kind=='CONF'])]:
            for mode,col,k in [('immediate','immediate',v.index==v.index),('skip','later',v.index!=v.index),('delay','later',v.index==v.index),('confirm','later',v.ok),('confirm_h1','later',v.ok&v['align'])]:
                u=v.loc[k,col]
                rows.append(dict(period=period,group=cohort,mode=mode,total=len(v),n=len(u),net_trade=u.mean(),net_opp=u.sum()/len(v)))
    z=pd.DataFrame(rows)
    z.to_csv('wait.csv',index=False,float_format='%.6f')
    print(z.round(3).to_string(index=False))
