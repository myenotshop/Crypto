"""Recompute event times and outcomes independently on open bars. Inspect gaps."""
from flow_compare import load,compare,results
from flow_real import read,COINS,START,M
import numpy as np, pandas as pd, json
from pathlib import Path
from collections import deque

def breaks(x):
    q=deque()
    out=[]
    for i,v in enumerate(x):
        while q and q[0]<i-1440:q.popleft()
        if i>=1440 and v>x[q[0]] and q[0]<i-60:
            out.append(i)
        while q and x[q[-1]]<v:q.pop()
        q.append(i)
    return set(out)

def audit(d):
    issues={}
    d['gap']=False
    for coin in COINS:
        k,ft,fr=read(coin)
        h,l,o,c=[k[a].to_numpy() for a in ['high','low','open','close']]
        buy=k.taker_buy_quote_volume.to_numpy()
        vol=k.quote_volume.to_numpy()
        empty=k['count'].to_numpy()==0
        upper,lower=breaks(h),breaks(-l)
        expected=[]
        nextopen={1:0,-1:0}
        for i in sorted(upper|lower):
            if i+365>=len(k):continue
            if i in upper&lower:
                nextopen={1:i+720,-1:i+720}
                continue
            side=1 if i in upper else -1
            if i>=nextopen[side]:
                expected.append((i,side))
                nextopen[side]=i+720
        g=d[d.symbol==coin]
        assert list(zip((g.stamp-START)//M,g.side))==expected
        fail=[]
        for j,r in g.iterrows():
            i=(r.stamp-START)//M
            if empty[i-1440:i+366].any():
                d.at[j,'gap']=True
                fail.append([r.stamp, int(empty[i:i+5].sum()),int(empty[i+5]),int(empty[i+6]),r.refusal])
            level=max(h[i-1440:i-60]) if r.side==1 else min(l[i-1440:i-60])
            assert (r.side*(c[i+4]-level)<0)==bool(r.returned)
            pre=np.median(vol[i-1440:i])
            v=buy[i:i+5] if r.side==1 else vol[i:i+5]-buy[i:i+5]
            assert np.allclose([sum(v[:2])/pre,sum(v[3:])/pre],[r.aq,r.bq])
            span=np.mean(h[i-1440:i].reshape(24,-1).max(1)-l[i-1440:i].reshape(24,-1).min(1))
            assert abs(r.vol-span/level)<1e-10
            for delay in (0,1):
                start=i+5+delay
                side=r.side
                seq=[]
                for end in range(start,start+360):
                    if h[end]>=o[start]+span:seq.append(side)
                    if l[end]<=o[start]-span:seq.append(-side)
                    if seq:break
                label='both' if len(seq)==2 else 'neither' if not seq else 'follow' if seq[0]==1 else 'fade'
                assert r['outcome'+str(delay)]==label and r['exit'+str(delay)]==START+end*M
        issues[coin]=dict(empty_minutes=int(empty.sum()),affected=fail)
    return issues

def sensitivity(d):
    r=d[~d.gap]
    out=dict(clean_n=len(r),allmodels=compare(r,False),models=compare(r[r.z.notna()],True))
    for name,g in [('all',r),('returned',r[r.returned==1])]:
        orders=(g.bq<1).astype(int)-g.z.notna().astype(int)
        out[name]=dict(weak=int((orders==1).sum()),stable=int((orders==-1).sum()),
            skip=int((orders==0).sum()),simulation=results(g,orders))
        out[name]['leave_one_out']={coin:results(g[g.symbol!=coin],orders[g.symbol!=coin])['net_trade'] for coin in COINS}
        out[name]['month']={m:results(s,orders.loc[s.index])['net_trade'] for m,s in g.groupby('month')}
        for label,side in [('weak',1),('stable',-1)]:
            chosen=g[orders==side]
            out[name][label+'_outcomes']=chosen.outcome0.value_counts().to_dict()
            out[name][label+'_stats']=results(chosen,orders.loc[chosen.index])
    return out

if __name__=='__main__':
    d,_=load()
    output=dict(issues=audit(d),sensitivity=sensitivity(d))
    Path('flow_audit.json').write_text(json.dumps(output,indent=2,allow_nan=False))
    for coin,r in output['issues'].items():print(coin,r['empty_minutes'],len(r['affected']),[a for a in r['affected'] if sum(a[1:4])])
    for key in ('clean_n','all','returned'):print(key,output['sensitivity'][key])
