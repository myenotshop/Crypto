"""Prespecified comparisons. Day clusters: draw the same dates for both groups."""
import pandas as pd
import numpy as np
from pathlib import Path
def summarize(x):
    days=sorted(x.day.unique())
    assert len(days)==59
    rng=np.random.default_rng(23122026)
    weights=rng.multinomial(len(days),np.ones(len(days))/len(days),size=5000)
    out=[]
    def one(g):
        n=g.groupby('day').size().reindex(days,fill_value=0).values
        totals=g.groupby('day')[['net30','net60']].sum().reindex(days,fill_value=0).values
        den=(weights@n)[:,None]
        return np.divide(weights@totals,den,out=np.full((len(weights),2),np.nan),where=den>0)
    def compare(pool,label,sub,flag,valid):
        a=sub[flag & valid];b=sub[~flag & valid]
        if len(a)==0 or len(b)==0:return
        dif=one(a)-one(b)
        for j,k in enumerate(['net30','net60']):
            gain=a[k].mean()-b[k].mean()
            lo,hi=np.nanquantile(dif[:,j],[.025,.975])
            item=dict(pool=pool,group=label,horizon=k,n=len(a),other=len(b),missing=len(sub)-len(a)-len(b),
                      days=a.day.nunique(),mean=a[k].mean(),baseline=b[k].mean(),diff=gain,lo=lo,hi=hi,
                      positive=(a[k]>0).mean()*100,reps=np.isfinite(dif[:,j]).sum())
            for month in ('05','06'):
                u=a.loc[a.month.eq('2025-'+month),k];v=b.loc[b.month.eq('2025-'+month),k]
                item['n'+month]=len(u)
                item['avg'+month]=u.mean()
                item['diff'+month]=u.mean()-v.mean()
            out.append(item)
    for name,z in [('strict',x[x.strict]),('all',x)]:
        s=z[z.sell]
        compare(name,'proxy',s,s.proxy,True)
        heavy=s[s.fd<=-10+1e-10]
        compare(name,'sv',heavy,heavy.sv,True)
        h=s[s.proxy]
        compare(name,'sweep',h,h.sweep,True)
        compare(name,'spot',h,h.sd>0,h.sd.notna())
        compare(name,'oi',h,h.oi>0,h.oi.notna())
        for k in ['nok','wok']:
            compare(name,k,h,h[k]==1,h[k].notna())
            compare(name,'joint_'+k,h,(h[k]==1)&(h.sd>0)&(h.oi>0),h[[k,'sd','oi']].notna().all(axis=1))
    return pd.DataFrame(out)

if __name__=='__main__':
    x=pd.read_csv('historical.csv')
    print(x.groupby('strict')[['fd','sd','oi','nok','wok']].count())
    print(x.groupby(['strict','sell','proxy']).size())
    print(x.groupby(['strict','sell','proxy'])[['net30','net60']].mean())
    a=summarize(x)
    a.to_csv('comparisons.csv',index=False)
    print(a.loc[(a.pool=='strict')|a.group.eq('proxy')].round(4).to_string(index=False))
