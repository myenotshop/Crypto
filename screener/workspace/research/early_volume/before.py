"""Descriptive follow-up after the original comparison, no new cutoffs.
Separate prior location from what happened during the burst. No new market period.
"""
import numpy as np
import pandas as pd
from study_early import ALTS,MONTHS,blocks,bars,features,spaced
from report import load


def main():
    x=load()
    regimes=[]
    previous=[]
    for m in MONTHS:
        btc=blocks(bars('um','BTC',m))
        for s in ALTS:
            a=bars('um',s,m)
            f=features(a,btc,None)
            f['pre']=f.pos.shift()
            f['prerange']=f.width.shift()
            f['rested']=(f.pre<=.25)&(f.r5.shift().abs()<=.2)&(f.prerange<1)
            k=f.iloc[spaced(f)].copy()
            k['symbol']=s
            previous.append(k[['symbol','pre','rested']])
            # Common flat last M5, distinguish prior location, no restriction on final location.
            for low in [True,False]:
                for spike in [True,False]:
                    r=f.copy()
                    ordinary=(r.ratio>=.75)&(r.ratio<=1.5)
                    r['candidate']=r.eligible & r.quiet & r.pre.notna() & ((r.pre<=.25)==low) & (r.narrow if spike else ordinary)
                    rows=r.iloc[spaced(r)]
                    ii=rows.minute.to_numpy()+1
                    d=pd.DataFrame(dict(low=low,spike=spike,time=rows.index))
                    for n in [30,60]:
                        ratio=a.o.values[ii+n]/a.o.values[ii]
                        d['net'+str(n)]=100*(ratio-1)-.04*(ratio+1)
                    regimes.append(d)
    r=x.merge(pd.concat(previous).rename_axis('time').reset_index(),on=['symbol','time'],validate='one_to_one')
    assert len(r)==len(x)
    r['strict']=r.rested&r.quiet
    r[['symbol','time','pre','strict']].to_csv('prior.csv',index=False)
    print('pre low',sum(r.pre<=.25),'pre low and quiet now',sum((r.pre<=.25)&r.quiet))
    h=r[r.strict]
    print('strict',len(h),h.cat30.value_counts().to_dict(),h.cat60.value_counts().to_dict())
    print(h.groupby(['month','upflow'])[['g30','net30','g60','net60']].agg(['mean','size']).round(4))
    print(h[['g30','net30','g60','net60']].mean().round(5))
    print(pd.concat(regimes).groupby(['low','spike'])[['net30','net60']].agg(['size','mean']).round(5))


if __name__=='__main__':
    main()
