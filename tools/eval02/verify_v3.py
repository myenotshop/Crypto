"""Standalone replay of the v3 decision through binomial tails, with original generator."""
import sys,json,hashlib,math
from pathlib import Path
import numpy as np
from scipy.stats import binom
sys.path.insert(0,str(Path(__file__).resolve().parent))
import eval02 as old

def verdict(x,g):
    n=x.shape[1]
    bad=x<=-69
    ordinary=x+100*bad
    low=x-100*g
    st=np.zeros(len(x),int)
    for k in range(n,0,-60):
        st[(low[:,:k].sum(1)<-4*k)|(g[:,:k].sum(1)>k//20)]=k
    width=(1264*math.log(80)/n)**.5
    p=(ordinary.mean(1)-.1-5/n-width)/100
    q=(ordinary.mean(1)+.1+width)/100
    more=(p>0)&(binom.cdf((bad|g).sum(1),n,np.clip(p,0,1))<.0125)
    less=(q<0)|((q<1)&(binom.sf(bad.sum(1)-1,n,np.clip(q,0,1))<.0125))
    more &= low.sum(1)-low.max(1)>.1*(n-1)
    return np.where(st,'stop',np.where(more,'win',np.where(less,'reject','open'))),st

if not __debug__:
    raise RuntimeError('assertions required')
record=json.loads(Path('v3.json').read_bytes())
assert hashlib.sha256(Path('v3.py').read_bytes()).hexdigest()==record['code']
assert record['seed']==817312 and len(record['rows'])==24
errors=[]
for j,w in enumerate(old.WORLDS):
    for alt in (0,1):
        tr,ts=[np.random.default_rng([817312,j,alt,z]) for z in [0,1]]
        traces={240:[],1440:[]}
        for _ in range(50):
            x,m=old.generate(tr,w,(100,20,300))
            x[m]-=100
            if alt:
                x[:,16:]+=4
            chosen={d:x[:,:,:d].sum(2).argmax(1) for d in [60,300]}
            y,g=old.generate(ts,w,(100,1440))
            for d,n in ((60,240),(300,1440)):
                who=chosen[d]
                out,stop=verdict(y[:,:n]+(who[:,None]>=16)*alt*4,g[:,:n])
                traces[n].extend(zip(who,out,stop))
        for n in traces:
            r,=[r for r in record['rows'] if (r['world'],r['alt'],r['N'])==(w[0],alt,n)]
            rows=traces[n]
            assert hashlib.sha256(''.join(f'{i},{v},{s}\n' for i,v,s in rows).encode()).hexdigest()==r['trace_sha256']
            assert len(rows)==r['n']==5000
            for label in ['win','stop','reject','open']:
                assert sum(v==label for i,v,s in rows)==r[label]
            assert sum(i>=16 and bool(alt) for i,v,s in rows)==r['useful_picks']
            k=sum(v=='win' and (not alt or i>=16) for i,v,s in rows)
            assert k==r['event'] and r['rate']==k/5000
            b=r['bound']
            if alt and not k:
                assert b==0
            else:
                tail=binom.sf(k-1,5000,b) if alt else binom.cdf(k,5000,b)
                errors.append(abs(tail-.05/24))
            assert r['passed']==(b>=.8 if alt else b<=.05)
assert max(errors)<1e-10
assert record['passed']==all(r['passed'] for r in record['rows'] if r['N']==1440)
print('Verified 24 traces and bounds. Maximum tail discrepancy',max(errors))
