"""EVAL02 conditional certificate. For the frozen synthetic generator only."""
import hashlib
import json
import math
from pathlib import Path
import sys
from functools import lru_cache
import numpy as np
from scipy.stats import beta, binom
ROOT=Path(__file__).resolve().parent
if hashlib.sha256((ROOT/'eval02.py').read_bytes()).hexdigest()!='9e392a5d3a3aa5e41e5862fa0731d13dedda25b2fd8e90d905bfb741d648f050':
    raise ValueError('generator changed')
sys.path.insert(0,str(ROOT))
import eval02 as old

# A fixture description, not an inference from a realised path.
LAW=('SIM-v1',6,True,True)
D,N=300,1440

def interval(k,n,q):
    return (float(beta.ppf(q,k,n-k+1)) if k else 0.,
            float(beta.isf(q,k+1,n-k)) if k<n else 1.)

@lru_cache(None)
def limits(n):
    hits=np.arange(n+1)
    left=np.zeros(n+1)
    right=np.ones(n+1)
    left[1:]=beta.ppf(1/80,hits[1:],n-hits[1:]+1)
    right[:-1]=beta.isf(1/80,hits[:-1]+1,n-hits[:-1])
    assert np.all(np.diff(left)>=0) and np.all(np.diff(right)>=0)
    return left,right

def split(net,miss,law):
    if law!=LAW:
        raise ValueError('unsupported or unproven law')
    if (net.ndim!=2 or net.shape!=miss.shape or net.shape[1] not in (60,240,D,N)
        or miss.dtype!=bool or not np.isfinite(net).all()):
        raise ValueError('schedule or flow')
    loss=net < -50
    regular=net+100*loss
    if np.any(loss & miss) or np.min(regular)<-26 or np.max(regular)>31:
        raise ValueError('unidentified settlement')
    return regular,loss

def decide(net,miss,law=None):
    regular,loss=split(net,miss,law)
    n=net.shape[1]
    if n not in (240,N):
        raise ValueError('wrong test length')
    worst=net-100*miss
    stops=np.zeros(len(net),int)
    exposure=worst.reshape(len(net),-1,60).sum(2).cumsum(1)
    gaps=miss.reshape(len(net),-1,60).sum(2).cumsum(1)
    for j,k in enumerate(range(60,n+1,60)):
        halt=(exposure[:,j]<-4*k)|(20*gaps[:,j]>k)
        stops[halt & (stops==0)]=k
    mid=regular.mean(1)
    width=math.sqrt(2*632*math.log(80)/n)
    left,right=limits(n)
    count=loss.sum(1)
    low=mid-width-100*right[count+miss.sum(1)]-.1-5/n
    high=mid+width-100*left[count]+.1
    assert np.all(low<=high)
    ok=(low>0)&(worst.sum(1)-worst.max(1)>.1*(n-1))
    verdict=np.where(stops>0,'stop',np.where(ok,'win',np.where(high<0,'reject','open')))
    return verdict,stops

def tests():
    if not __debug__:
        raise RuntimeError('assertions required')
    a=np.zeros((1,N))
    m=np.zeros_like(a,bool)
    for bad in [None,('SIM-v1',12,True,True),('SIM-v1',6,False,True),
                ('SIM-v1',6,True,False),('unknown',6,True,True)]:
        try: decide(a,m,bad)
        except ValueError: pass
        else: raise AssertionError(bad)
    for dirty in (a+32,a-60,a-127,a[:,:-1],a+np.nan):
        try: decide(dirty,m[:,:dirty.shape[1]],LAW)
        except ValueError: pass
        else: raise AssertionError('out of domain')
    for x,v in [(0,'open'),(1,'open'),(4,'win'),(-3,'reject'),(-5,'stop')]:
        assert decide(a+x,m,LAW)[0][0]==v
    for n in (240,N):
        left,right=limits(n)
        assert np.max(abs(binom.cdf(np.arange(n),n,right[:-1])-1/80))<1e-10
        assert np.max(abs(binom.sf(np.arange(n),n,left[1:])-1/80))<1e-10
        assert left[0]==0. and right[n]==1.
    # Hiding a realised loss cannot increase the worst-case cash flow.
    x=a+4
    x[0,100]=-96
    y=a+4
    hidden=m.copy()
    hidden[0,100]=True
    assert (y-100*hidden==x).all()
    assert decide(y,hidden,LAW)[0][0]==decide(x,m,LAW)[0][0]
    assert decide(a[:,:240]+4,m[:,:240],LAW)[0][0]=='open'

def run(seed,reps):
    rows=[]
    for j,w in enumerate(old.WORLDS):
        assert w[1]<=2 and w[2]<=10 and w[3] in (1,6)
        for alt in (0,1):
            tr,ts=(np.random.default_rng([seed,j,alt,z]) for z in (0,1))
            edge=np.zeros(20)
            if alt: edge[-4:]=4.
            cases={(60,240):[],(D,N):[]}
            for it in range(0,reps,100):
                batch=min(100,reps-it)
                x,m=old.generate(tr,w,(batch,20,D))
                x+=edge[None,:,None]
                split(x.reshape(-1,D),m.reshape(-1,D),LAW)
                chosen={d:old.choose(x[:,:,:d],m[:,:,:d],False) for d,n in cases}
                y,g=old.generate(ts,w,(batch,N))
                for d,n in cases:
                    who=chosen[d]
                    outcome,st=decide(y[:,:n]+edge[who,None],g[:,:n],LAW)
                    cases[d,n].append((who,outcome,st))
            for (d,n),results in cases.items():
                who,out,st=[np.concatenate(a) for a in zip(*results)]
                wins=out=='win'
                useful=edge[who]>0
                k=int((wins & useful if alt else wins).sum())
                l,h=interval(k,reps,.05/24)
                trace=''.join(f'{p},{v},{s}\n' for p,v,s in zip(who,out,st))
                counts={v:int((out==v).sum()) for v in ('win','reject','open','stop')}
                assert sum(counts.values())==reps
                rows.append(dict(world=w[0],alt=alt,D=d,N=n,n=reps,event=k,
                    useful_picks=int(useful.sum()),wrong_wins=int((wins & ~useful).sum()),
                    rate=k/reps,bound=l if alt else h,passed=bool(l>=.8 if alt else h<=.05),
                    trace_sha256=hashlib.sha256(trace.encode()).hexdigest(),
                    stops={str(k):int((st==k).sum()) for k in np.unique(st) if k},**counts))
    return rows

if __name__=='__main__':
    tests()
    mode,=sys.argv[1:]
    seed,reps={'dev':(817311,300),'final':(817312,5000)}[mode]
    rows=run(seed,reps)
    assert len(rows)==24
    print(json.dumps(dict(seed=seed,code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          passed=all(r['passed'] for r in rows if r['N']==N),rows=rows),sort_keys=True,indent=2))
