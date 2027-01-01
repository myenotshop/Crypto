"""After results. Equal-count random thinning conditional expectation, paired calendar blocks."""
import pandas as pd,numpy as np
from score import masks
x=pd.read_csv('events.csv')
out=[]
for period,d in x.groupby('period'):
    h=d.groupby(['sym','month','kind','side']).net.transform('mean').to_numpy()
    y=d.net.to_numpy()
    # Nonoverlapping 7-day UTC buckets. Samples include all instruments on the same dates.
    _,code=np.unique(d.t.to_numpy()//604800,return_inverse=True)
    n=int(code.max())+1
    weights=np.random.default_rng(1001).multinomial(n,np.ones(n)/n,4000)
    tab=lambda v:weights@np.bincount(code,weights=v)
    base=tab(y)/tab(np.ones_like(y))
    for rule,k in masks(d).items():
        num,den=tab(y*k),tab(k)
        valid=den>0
        lo,hi=np.quantile(num[valid]/den[valid]-base[valid],[.025,.975])
        out.append(dict(period=period,rule=rule,weeks=n,n=k.sum(),net=y[k].mean(),base=y.mean(),difference=y[k].mean()-y.mean(),dlo=lo,dhi=hi,matched_random=h[k].mean(),excess_over_matched=(y[k]-h[k]).mean()))
    print(period,'corr body/imp',d.body.rank().corr(d.imp.rank()))
    print(d.groupby(np.where(d.h1dir==0,'unclear',np.where(d.h1dir==d.side,'same','opposite'))).net.agg(['size','mean']))
a=pd.DataFrame(out)
a.to_csv('extra.csv',index=False,float_format='%.6f')
print(a.round(2).to_string(index=False))
