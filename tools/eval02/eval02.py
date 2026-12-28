"""EVAL02. Statistical rehearsal only. No data files or network."""
import sys
import json
import hashlib
from itertools import product
from pathlib import Path
import numpy as np
from scipy.stats import beta, t

# label, magnitude per active day, common shock, regime length, tail, lost receipts
WORLDS = (
    ('days',     2.,   0., 1, False, False),
    ('linked',   1.,   8., 1, False, False),
    ('regime',   1.,  10., 6, False, False),
    ('tail',      .25, 0., 1, True,  False),
    ('missing',   .25, 0., 1, True,  True),
    ('combined', 1.,  10., 6, True,  True),
)
METHODS = ('bounded_gaps','erase_gaps')
V, D, N = 20, 60, 240
LENGTHS = (6,12)
COST = 16*.1+10*.04
FAMILY = 2*len(WORLDS)*len(METHODS)
CUTS = (60,120,180,240)
CRIT = {b:float(t.ppf(1-.05/4, N//b-1)) for b in LENGTHS}

def generate(rng, world, shape):
    """Return only settled, visible net and missing mask. No latent labels."""
    _, scale, common, length, tail, loss = world
    assert shape[-1] % length == 0
    # Exactly the sum of 8 fair daily signs, two linked fills per daily idea.
    daily = (2*rng.binomial(8,.5,size=shape)-8)*scale
    regime = np.zeros(shape)
    if common:
        z = rng.integers(0,2,size=shape[:-1]+(shape[-1]//length,))
        regime = common*np.repeat(2*z-1,length,axis=-1)
    bad = rng.random(shape)<.01 if tail else np.zeros(shape,bool)
    missing = (rng.random(shape)<np.where(bad,.80,.001)
               if loss else np.zeros(shape,bool))
    net = (2.-COST)+daily+regime+int(tail)-100*(bad & ~missing)
    return net, missing

def choose(net, missing, erase):
    low = net if erase else net-100*missing
    return low.sum(axis=-1).argmax(axis=1)

def bounds(lo, hi, b):
    """Envelope for every joint completion, not a t-interval on imputed data."""
    a = lo.reshape(len(lo),-1,b).mean(axis=2)
    z = hi.reshape(len(hi),-1,b).mean(axis=2)
    n = a.shape[1]
    mid, rad = (a+z)/2, (z-a)/2
    # Orthogonal centering does not increase Euclidean length.
    spread = mid.std(axis=1,ddof=1) + np.linalg.norm(rad,axis=1)/np.sqrt(n-1)
    half = CRIT[b]*spread/np.sqrt(n)
    # If some common constant is possible, do not certify significance.
    degenerate = a.max(axis=1)<=z.min(axis=1)
    half = np.where(degenerate,np.inf,half)
    return a.mean(axis=1)-half, z.mean(axis=1)+half

def decide(net, gaps, erase):
    if net.ndim!=2 or net.shape[1]!=N or gaps.shape!=net.shape or gaps.dtype!=bool:
        raise ValueError('incomplete schedule')
    if not np.isfinite(net).all():
        raise ValueError('unknown ordinary flow')
    lo = net if erase else net-100*gaps
    out = np.full(len(net),'open',dtype='<U12')
    stop = np.zeros(len(net),int)
    for k in CUTS:
        live = np.flatnonzero(stop==0)
        missing = gaps[live,:k].sum(axis=1)*20>k
        weak = lo[live,:k].mean(axis=1)<-4
        stop[live[missing|weak]]=k
    out[stop>0]='stop'
    ix = np.flatnonzero(stop==0)
    if ix.size:
        x,y=lo[ix],net[ix]
        # The sum of the smallest N-1 outcomes is nondecreasing in every row.
        positive = (x.sum(axis=1)-x.max(axis=1)) > .1*(N-1)
        negative = np.ones(ix.size,bool)
        for b in LENGTHS:
            lower,upper = bounds(x,y,b)
            positive &= lower>.1
            negative &= upper<-.1
        assert not np.any(positive & negative)
        out[ix[positive]]='win'
        out[ix[negative]]='reject'
    return out,stop

def cp(k,n):
    a = .05/FAMILY
    return (float(beta.ppf(a,k,n-k+1)) if k else 0.,
            float(beta.ppf(1-a,k+1,n-k)) if k<n else 1.)

def run(root, total):
    rows=[]
    for j,w in enumerate(WORLDS):
        for alt in (0,1):
            # Independent development/control streams and separate synthetic worlds.
            train,test = [np.random.Generator(np.random.PCG64(
                np.random.SeedSequence([root,j,alt,p]))) for p in (0,1)]
            effect=np.zeros(V)
            if alt:
                effect[-4:]=4.
            logs={m:[] for m in METHODS}
            for start in range(0,total,100):
                size=min(100,total-start)
                dev, dg=generate(train,w,(size,V,D))
                dev += effect[None,:,None]
                picks=[choose(dev,dg,erase) for erase in (False,True)]
                # Both procedures get the same fresh shocks. Selection is over.
                future,fg=generate(test,w,(size,N))
                for name,pick in zip(METHODS,picks):
                    useful=effect[pick]>0
                    out,st=decide(future+effect[pick,None],fg,name=='erase_gaps')
                    logs[name].append((pick,useful,out,st))
            for name in METHODS:
                pick,useful,out,st=[np.concatenate(x) for x in zip(*logs[name])]
                won=out=='win'
                event=won & useful if alt else won
                k=int(event.sum())
                low,high=cp(k,total)
                counts={label:int((out==label).sum()) for label in
                        ('win','reject','open','stop')}
                assert sum(counts.values())==total
                trace=''.join(f'{p},{v},{s}\n' for p,v,s in zip(pick,out,st))
                rows.append(dict(world=w[0],alt=alt,method=name,n=total,
                        event=k,rate=k/total,bound=low if alt else high,
                        passed=bool(low>=.80 if alt else high<=.05),
                        useful_picks=int(useful.sum()),
                        wrong_wins=int((won & ~useful).sum()),
                        stops=[int((st==c).sum()) for c in CUTS],
                        trace_sha256=hashlib.sha256(trace.encode()).hexdigest(),**counts))
    return rows

def checks():
    # Paired fills in fixed units, flat between days. Independent cash replay.
    signs=[1,-1,1,1,-1,-1,1,1]
    for _,scale,common,length,tail,lost in WORLDS:
        for edge,sg,hit in product([0.,4.],[-1,1],[False,True]):
            if hit and not tail:
                continue
            equity=10000.
            factors=[]
            i=0
            for d in range(1,11):
                pnl=-.04
                if d not in (5,10):
                    gross=(2+edge+sg*common+int(tail))/8+signs[i]*scale
                    for _ in range(2):
                        pnl+=gross/2-.1
                    i+=1
                if d==9 and hit:
                    pnl-=100.
                factors.append(1+pnl/equity)
                equity+=pnl
            expected=edge+sg*common+int(tail)+sum(signs)*scale-100*hit
            assert abs(10000*(np.prod(factors)-1)-expected)<1e-8
            assert abs(equity-10000-expected)<1e-8
    base=np.tile((np.arange(N)//12)%2*2.-1,(1,1))
    gaps=np.zeros_like(base,bool)
    for shift,verdict in [(0,'open'),(4,'win'),(-2,'reject'),(-5,'stop')]:
        assert decide(base+shift,gaps,False)[0][0]==verdict
    assert decide(np.ones_like(base)*4,gaps,False)[0][0]=='open'
    first=base.copy()
    first[:,:60]-=6
    for end in (-20,20):
        first[:,60:]=end
        assert decide(first,gaps,False)[1][0]==60
    for count,when in [(3,0),(4,60)]:
        miss=gaps.copy()
        miss[:,:count]=True
        assert decide(base+4,miss,False)[1][0]==when
    for x in (base[:,:-1],base*np.nan):
        try:
            decide(x,gaps,False)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid schedule passed')
    test=np.zeros((1,V,D))
    test[:,2,0]=99
    miss=np.zeros_like(test,bool)
    miss[:,2,0]=True
    assert choose(test,miss,False)[0]==0 and choose(test,miss,True)[0]==2
    # Enumerate all possible completions of four missing settlements.
    obs=np.arange(N,dtype=float)[None,:]%11
    at=[1,2,65,239]
    lower=obs.copy()
    lower[:,at]-=100
    for b in LENGTHS:
        left,right=bounds(lower,obs,b)
        for amounts in product((0.,100.),repeat=4):
            z=obs.copy()
            z[:,at]-=amounts
            means=z.reshape(-1,b).mean(axis=1)
            h=CRIT[b]*means.std(ddof=1)/np.sqrt(len(means))
            assert left[0]<=means.mean()-h+1e-12 and right[0]>=means.mean()+h-1e-12
    assert abs(cp(0,5000)[1]-(1-(.05/FAMILY)**(1/5000)))<1e-12

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    checks()
    mode,=sys.argv[1:]
    root,n={'dev':(281201,200),'final':(281202,5000)}[mode]
    data=run(root,n)
    assert len(data)==FAMILY
    result={'seed':root,'rows':data,'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'accepted':all(x['passed'] for x in data if x['method']==METHODS[0])}
    print(json.dumps(result,sort_keys=True,indent=2))
