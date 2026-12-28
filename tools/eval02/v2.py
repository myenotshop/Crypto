"""EVAL02 v2. Fixed-support block tests and replay of the original rule. Offline."""
import hashlib
import json
from pathlib import Path
import sys
import math
import numpy as np
from scipy.stats import beta

ROOT = Path(__file__).resolve().parent
if hashlib.sha256((ROOT/'eval02.py').read_bytes()).hexdigest() != '9e392a5d3a3aa5e41e5862fa0731d13dedda25b2fd8e90d905bfb741d648f050':
    raise ValueError('unexpected generator or baseline')
sys.path.insert(0,str(ROOT))
import eval02 as old

D,N=360,2880
# Only primary can qualify. Other arms are paired diagnostics.
ARMS=('v1','same','more_train','more_test','primary')
ALPHA=.05
FAMILY=len(ARMS)*2*len(old.WORLDS)
BET=.0075
BLOCKS=(6,12)
LOG=math.log(4/ALPHA)
SUPPORT=(-126.,31.)
DAY_MAX=5.

def validate(x,m,allowed=(240,N)):
    if x.ndim!=2 or x.shape!=m.shape or m.dtype!=bool or x.shape[1] not in allowed:
        raise ValueError('schedule')
    if not np.isfinite(x).all() or np.min(x-100*m)<SUPPORT[0] or x.max()>SUPPORT[1]:
        raise ValueError('outside supported cash flows')

def scores(low,high,b):
    a=low.reshape(len(low),-1,b).mean(2)
    z=high.reshape(len(low),-1,b).mean(2)
    # A single favourable day can contribute at most 5 bp. Bound the
    # greatest score change over all possible days and gap completions.
    win=BET*(a-.1)
    penalty=-np.log1p(-BET*DAY_MAX/b/(1+win.min(axis=1)))
    pos=np.log1p(win).sum(axis=1)-penalty
    neg=np.log1p(-BET*(z+.1)).sum(axis=1)
    return pos,neg

def decide(x,m):
    validate(x,m)
    lo=x-100*m
    stops=np.zeros(len(x),int)
    out=np.full(len(x),'open',dtype='<U12')
    sum_lo=lo.reshape(len(x),-1,60).sum(2).cumsum(1)
    count=m.reshape(len(x),-1,60).sum(2).cumsum(1)
    k=np.arange(60,x.shape[1]+1,60)
    fail=(count*20>k)|(sum_lo < -4*k)
    stops[fail.any(1)]=k[fail.argmax(1)[fail.any(1)]]
    out[stops!=0]='stop'
    ix=np.flatnonzero(stops==0)
    if ix.size:
        a,z=lo[ix],x[ix]
        yes=(a.sum(1)-a.max(1)>.1*(a.shape[1]-1))
        no=np.ones(len(ix),bool)
        for b in BLOCKS:
            plus,minus=scores(a,z,b)
            yes &= plus>LOG
            no &= minus>LOG
        assert not (yes&no).any()
        out[ix[yes]]='win'
        out[ix[no]]='reject'
    return out,stops

def tests():
    old.checks()
    m=np.zeros((1,N),bool)
    a=np.full((1,N),4.)
    for val,label in [(4.,'win'),(0.,'open'),(-4.,'reject'),(-4.5,'stop')]:
        assert decide(np.full_like(a,val),m)[0][0]==label
    for sign in (-1,1):
        b=a.copy()
        b[:,0:60]=-5.
        b[:,60:]=sign*9.
        assert decide(b,m)[1][0]==60
    for count,when in [(3,0),(4,60)]:
        gaps=m.copy()
        gaps[:,:count]=True
        assert decide(a,gaps)[1][0]==when
    for bad in (a[:,:-1],a*np.nan,a*8,-a*32):
        try:
            decide(bad,m[:,:bad.shape[1]])
        except ValueError:
            pass
        else:
            raise AssertionError('invalid input accepted')
    # Compare the conservative score with every completion and every
    # location of a deleted positive contribution on a small example.
    x=np.arange(24,dtype=float)[None,:]%7-2.
    l=x.copy()
    loc=[0,1,7,19]
    l[:,loc]-=100
    for size in BLOCKS:
        p,n=scores(l,x,size)
        for bits in old.product([0.,100.],repeat=4):
            z=x.copy()
            z[:,loc]-=bits
            vals=z.reshape(-1,size).mean(1)
            assert n[0]<=np.log1p(-BET*(vals+.1)).sum()+1e-12
            for i in range(len(vals)):
                t=vals.copy()
                t[i]-=DAY_MAX/size
                assert p[0]<=np.log1p(BET*(t-.1)).sum()+1e-12
    # A streak of +1 without any loss no longer proves positive expectation.
    assert decide(np.ones_like(a),m)[0][0]=='open'
    # Force breakdown of the reserve if the loss support is exceeded.
    try:
        validate(np.full_like(a,-27.),~m)
    except ValueError:
        pass
    else:
        raise AssertionError('hidden downside not bounded')

def run(seed,reps):
    rows=[]
    for j,w in enumerate(old.WORLDS):
        for alt in (0,1):
            train,test=[np.random.Generator(np.random.PCG64(
                np.random.SeedSequence([seed,j,alt,p]))) for p in (0,1)]
            edge=np.zeros(20)
            if alt:
                edge[-4:]=4.
            log={arm:[] for arm in ARMS}
            for start in range(0,reps,100):
                r=min(reps-start,100)
                dev,mask=old.generate(train,w,(r,20,D))
                dev+=edge[None,:,None]
                validate(dev.reshape(-1,D),mask.reshape(-1,D),(D,))
                short=old.choose(dev[:,:,:60],mask[:,:,:60],False)
                long=old.choose(dev,mask,False)
                net,gap=old.generate(test,w,(r,N))
                for arm in ARMS:
                    pick=long if arm in ('primary','more_train') else short
                    end=N if arm in ('primary','more_test') else 240
                    pnl=net[:,:end]+edge[pick,None]
                    g=gap[:,:end]
                    out,stop=(old.decide(pnl,g,False) if arm=='v1' else decide(pnl,g))
                    log[arm].append((pick,edge[pick]>0,out,stop))
            for arm in ARMS:
                pick,useful,out,stop=[np.concatenate(x) for x in zip(*log[arm])]
                win=out=='win'
                k=int((win & useful if alt else win).sum())
                n=reps
                q=ALPHA/FAMILY
                bound=float((beta.ppf(q,k,n-k+1) if k else 0) if alt else
                            (beta.ppf(1-q,k+1,n-k) if k<n else 1))
                trace=''.join(f'{p},{v},{s}\n' for p,v,s in zip(pick,out,stop))
                counts={v:int((out==v).sum()) for v in ('open','stop','reject','win')}
                assert sum(counts.values())==n
                rows.append(dict(world=w[0],arm=arm,alt=alt,n=n,event=k,rate=k/n,bound=bound,
                        passed=bool(bound>=.80 if alt else bound<=.05),
                        useful_picks=int(useful.sum()),wrong_wins=int((win & ~useful).sum()),
                        stops={str(i):int((stop==i).sum()) for i in np.unique(stop) if i},
                        trace_sha256=hashlib.sha256(trace.encode()).hexdigest(),**counts))
    return rows

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    tests()
    mode,=sys.argv[1:]
    seed,reps={'dev':(617311,300),'final':(617312,5000)}[mode]
    rows=run(seed,reps)
    assert len(rows)==FAMILY
    print(json.dumps(dict(seed=seed,code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            passed=all(r['passed'] for r in rows if r['arm']=='primary'),rows=rows),
            sort_keys=True,indent=2))
