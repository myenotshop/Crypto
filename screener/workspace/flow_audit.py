"""Diagnostic only. Never restore an excluded event from later trades."""
import sys,json,numpy as np,pandas as pd
from pathlib import Path
root,minutes=map(Path,sys.argv[1:])
d=pd.DataFrame(json.loads((root/'events.json').read_text()))
d=d.loc[~d.overlap].copy()
d['time']=pd.to_datetime(d['T'],unit='ms',utc=True)
d['excluded']=d.tape.isna()
for coin,g in d[d.excluded].groupby('coin'):
    x=json.loads((root/(coin+'.json')).read_text())
    a=np.array(x['rows'])
    for i,t in zip(g.index,g['T']):
        j=int((t-a[0,0])/60000)
        day=pd.to_datetime(t-1,unit='ms',utc=True).strftime('%Y-%m-%d')
        with np.load(minutes/(coin+'-aggTrades-'+day+'.npz')) as z:
            k=int((t-z['start'].item())/60000)
            q=z['z']
        same=lambda u,v:np.allclose(u,v,atol=.01,rtol=1e-5)
        assert 5<=k<=1440
        assert not same(q[k-1,1:3],a[j-1,5:7]) or q[k-1,5]<=0
        d.loc[i,'why']='empty10' if same(q[k-1,1:3],a[j-1,5:7]) else 'different'
        d.loc[i,'M5_match']=int(same(q[k-5:k,1:3].sum(0),a[j-5:j,5:7].sum(0)))
        d.loc[i,'pair_match']=int(same(q[k-2:k,1:3].sum(0),a[j-2:j,5:7].sum(0)))
        if k<1440 and j<len(a):
            d.loc[i,'next_match']=int(same(q[k-1:k+1,1:3].sum(0),a[j-1:j+1,5:7].sum(0)))
print('Diagnostics of excluded windows')
print(d.groupby('why')[['M5_match','pair_match','next_match']].agg(['sum','count']).to_string())
for key,g in d.groupby('excluded'):
    print('excluded',key,'n',len(g),'outcomes',g.label.value_counts().to_dict(),'median turnover multiple',round(np.exp(g.volume).median(),2),'median width/m',round(g.width.median(),2))
print(pd.crosstab(d.coin,d.excluded))
sizes=[]
for _,r in d.loc[~d.excluded].iterrows():
    last=r.time-pd.Timedelta(minutes=1)
    with np.load(minutes/(r.coin+'-aggTrades-'+str(last.date())+'.npz')) as z:
        sizes.append(z['z'][last.hour*60+last.minute,3])
print('Full minutes with >=1000 aggTrades',int((np.array(sizes)>=1000).sum()),'of',len(sizes))
