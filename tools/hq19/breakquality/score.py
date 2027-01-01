"""Summarize fixed masks. Intervals resample whole tickers, never individual trades."""
import pandas as pd,numpy as np
from pathlib import Path
from hashlib import sha256
from collections import Counter
import sys
def masks(d):
    a=d['mask'].to_numpy()
    z={'all':np.ones(len(a),bool)}
    for k,n in enumerate(['body','share','volume','impulse','H1','noFlat']):z[n]=(a & (1<<k))!=0
    z['flat']=~z['noFlat']
    z['4of6']=np.array([int(i).bit_count()>=4 for i in a])
    z['6of6']=a==63
    for n in ['closes','color']:z[n]=d[n].to_numpy()==1
    return z
def separate(t,end,syms,k):
    out=np.zeros(len(t),bool);until={}
    for i in np.where(k)[0]:
        if t[i]>=until.get(syms[i],0):
            out[i]=True;until[syms[i]]=end[i]
    return out
def summary(d,label,sep=False,boot=False):
    if d.empty:return []
    syms=d.sym.to_numpy()
    v=d.net.to_numpy();g=d.gross.to_numpy();s=d.stress.to_numpy()
    ks=masks(d)
    if sep:ks={n:separate(d.t.to_numpy(),d.end.to_numpy(),syms,k) for n,k in ks.items()}
    base=ks['all']
    if boot:
        ids,code=np.unique(syms,return_inverse=True)
        weights=np.random.default_rng(173).multinomial(len(ids),np.repeat(1/len(ids),len(ids)),size=3000)
        samples=lambda u:weights@np.bincount(code,weights=u)
        b=samples(base);bv=samples(base*v)
    out=[]
    for n,k in ks.items():
        if not k.sum():continue
        reason=d.reason.to_numpy()[k]
        row=dict(group=label,rule=n,base=base.sum(),n=k.sum(),symbols=len(set(syms[k])),pass_pct=100*k.sum()/base.sum(),gross=g[k].mean(),net=v[k].mean(),stress=s[k].mean(),win=100*(v[k]>0).mean(),per_base=v[k].sum()/base.sum(),delta=(v[k].sum()-v[base].sum())/base.sum(),stop=np.isin(reason,['sl','both','gap']).sum(),target=(reason=='tp').sum(),timed=(reason=='time').sum())
        if boot:
            num,den=samples(k*v),samples(k)
            row['low'],row['high']=np.percentile(num[den>0]/den[den>0],[2.5,97.5])
            row['dlo'],row['dhi']=np.percentile((num-bv)/b,[2.5,97.5])
        out.append(row)
    return out
def main():
    d=pd.read_csv('events.csv').sort_values(['sym','t'])
    assert not d.duplicated(['sym','t']).any()
    f=pd.read_csv('inputs.csv')
    assert len(f)==1094 and f.used.sum()==len(d)
    print(f.reason.value_counts(),f[['bars','zeros','signals','warm','late','missing','used'] if 'missing' in f else ['bars','zeros','signals','warm','late','used']].sum())
    print(d.groupby('period').agg(symbols=('sym','nunique'),zero_before=('zero_before','sum'),inactive=('inactive','sum'),net=('net','mean')))
    print(d.groupby(['period','reason']).size())
    print('zero denominator',d.isnull().sum()[lambda x:x>0])
    overlap=set(d.loc[d.period=='early','sym'])&set(d.loc[d.period=='late','sym'])
    print('same tickers',len(overlap))
    good=set(f.loc[f.zeros==0,'name'].str.replace('-15m-','_',regex=False).str[:-4])
    d['active']=(d.sym+'_'+d.month).isin(good)
    rows=[]
    for name,x in d.groupby('period'):
        rows+=summary(x,name,boot=True)
        rows+=summary(x,name+'_separate',sep=True)
        rows+=summary(x[x.active],name+'_active')
        rows+=summary(x[x.sym.isin(overlap)],name+'_same')
        rows+=summary(x[(x.zero_before==0)&(x.inactive==0)],name+'_traded')
        for cat in ['side','kind','month']:
            for k,g in x.groupby(cat):rows+=summary(g,name+'_'+str(k))
        for k,g in x.groupby(['kind','side']):rows+=summary(g,name+'_'+k[0]+str(k[1]))
    a=pd.DataFrame(rows);a.to_csv('results.csv',index=False,float_format='%.6f')
    print(a[a.group.isin(['early','late'])].round(3).to_string(index=False))
    for p in ['run.py','score.py','inputs.csv','events.csv','results.csv']:
        print(p,sha256(Path(p).read_bytes()).hexdigest())
if __name__=='__main__':main()
