import json
from collections import Counter
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from fetch_open import COINS

def load():
    sources=[json.loads(Path(s+'-events.json').read_text()) for s in COINS]
    counts=sum((Counter(j['counts']) for j in sources),Counter())
    d=pd.DataFrame([row for j in sources for row in j['events']]).sort_values(['stamp','symbol']).reset_index(drop=True)
    assert not d.duplicated(['stamp','symbol']).any() and len(d)==counts['raw']-counts['cooldown']-counts['end']-counts['both']
    d['month']=d.date.str.slice(0,7)
    for s in COINS:d[s]=(d.symbol==s).astype(int)
    d['hr1']=np.sin(np.pi*d.hour/12)
    d['hr2']=np.cos(np.pi*d.hour/12)
    return d,counts

def ci(d,x,start='2025-06-01'):
    day=(pd.to_datetime(d.date)-pd.Timestamp(start)).dt.days.to_numpy()
    n=(pd.Timestamp('2025-12-01')-pd.Timestamp(start)).days
    assert day.min()>=0
    sums=np.bincount(day,weights=x,minlength=n)
    counts=np.bincount(day,minlength=n)
    rng=np.random.default_rng(2712)
    idx=((rng.integers(n,size=(4000,(n+6)//7,1))+np.arange(7))%n).reshape(4000,-1)[:,:n]
    sizes=counts[idx].sum(axis=1)
    return np.quantile(sums[idx].sum(axis=1)[sizes>0]/sizes[sizes>0],[.025,.975]).tolist()

def profit(d,choice,lag=0,fee=12):
    # positive is a forecast of reversal
    return np.where(choice>0,d['fade'+str(lag)]-fee,np.where(choice<0,d['follow'+str(lag)]-fee,0.))

def results(d,choice):
    active=choice!=0
    n=int(active.sum())
    pnl=profit(d,choice)
    delay=profit(d,choice,1)
    correct=((choice>0)&(d.outcome0=='fade'))|((choice<0)&(d.outcome0=='follow'))
    # Realized equity only. Simultaneous exits grouped.
    curve=np.r_[0,pd.Series(pnl).groupby(d.exit0.to_numpy()).sum().cumsum()]
    return dict(n=n,hit=int(correct.sum()),net_trade=pnl[active].mean(),net_idea=pnl.mean(),
                delayed_trade=delay[active].mean(),stress_trade=profit(d,choice,fee=20)[active].mean(),
                net95=ci(d[active],pnl[active]),closed_drawdown_bp=float(max(np.maximum.accumulate(curve)-curve)))

def compare(d,eligible):
    price=COINS+['side','hr1','hr2','vol','depth','close','returned','ad','md','bd']
    base=price+['av','mv','bv']
    both=base+['aq','ac','mq','mc','bq','bc']
    models={'price':price,'base':base,'flow':both,'total':base+['total']}
    if eligible:models['full']=both+['z']
    else:del models['total']  # undefined on zero-turnover windows; compare only base vs flow as planned
    target=['fade','follow','both','neither']
    pred=[]
    for m in ['2025-08','2025-09','2025-10','2025-11']:
        cut=pd.Timestamp(m+'-01',tz='UTC').value//10**6
        train=d[d.stamp+366*60000<=cut]
        val=d[d.month==m].copy()
        Y=(val.outcome0.to_numpy()[:,None]==np.array(target)).astype(float)
        for name,features in models.items():
            model=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=2000,tol=1e-8))
            model.fit(train[features],train.outcome0)
            p=pd.DataFrame(model.predict_proba(val[features]),columns=model.classes_).reindex(columns=target,fill_value=0).to_numpy()
            assert np.allclose(p.sum(axis=1),1)
            val['loss_'+name]=((Y-p)**2).sum(axis=1)
        pred.append(val)
    r=pd.concat(pred)
    score=dict(n=len(r),loss={m:r['loss_'+m].mean() for m in models})
    for left,right in [('flow','base'),('total','base'),('full','base'),('full','total'),('full','flow')]:
        if left in models:
            delta=r['loss_'+left]-r['loss_'+right]
            score[left+'-'+right]=dict(mean=delta.mean(),ci=ci(r,delta.to_numpy(),'2025-08-01'),
                month=delta.groupby(r.month).mean().to_dict(),leave_one_symbol_out={s:delta[r.symbol!=s].mean() for s in COINS})
    return score

def summary(d,counts):
    e=d[d.refusal=='eligible'].copy()
    assert e.z.notna().all()
    policies={'z':np.sign(e.z),'price':np.sign(e.price),'total':np.sign(e.total),
              'close':-np.sign(e.close),'fade':np.ones(len(e)),'follow':-np.ones(len(e))}
    s=dict(counts=dict(counts),n=len(d),eligible=len(e),
           first=pd.crosstab(d.refusal,d.outcome0).to_dict('index'),
           same={k:results(e,p) for k,p in policies.items()},
           sameZprice=int((policies['z']==policies['price']).sum()),sameZtotal=int((policies['z']==policies['total']).sum()),
           z_net_all_ideas=profit(e,policies['z']).sum()/len(d),models=compare(e,True),allmodels=compare(d,False))
    for name,sub in [('slowing',e[e.z>0]),('speeding',e[e.z<0])]:
        s[name]=dict(first=dict(Counter(sub.outcome0)),n=len(sub),signal=results(sub,np.sign(sub.z)),
            fade=results(sub,np.ones(len(sub))),follow=results(sub,-np.ones(len(sub))))
    s['by_symbol']={k:results(r,np.sign(r.z)) for k,r in e.groupby('symbol')}
    s['late']=results(e[e.month>='2025-08'],np.sign(e[e.month>='2025-08'].z))
    s['by_window']={p:results(r,np.sign(r.z)) for p,r in e.groupby(e.month<'2025-09')}
    s['by_window']={str(k):v for k,v in s['by_window'].items()}
    return s
if __name__=='__main__':
    d,c=load()
    s=summary(d,c)
    Path('flow_results.json').write_text(json.dumps(s,indent=2,allow_nan=False))
    print(s['counts'],s['same'],s['models']['loss'],s['allmodels']['loss'])
