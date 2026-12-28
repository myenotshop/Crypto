"""Synthetic group budgets. No observed data, I/O or external orders."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from fractions import Fraction
import hashlib
from itertools import product
import json
import math
from functools import lru_cache
import sys

import numpy as np
from scipy.stats import beta, binom

FORMS = ('repeat', 'shared', 'fee', 'scale')
BLOCKS = (6,12,24,60)
JOBS = list(product(('review','combined'), BLOCKS, (0,1)))
TAIL = .05/128


@dataclass(frozen=True)
class Budget:
    b: int
    noise: int
    form: str

    def __post_init__(self):
        if (type(self.b) is not int or self.b not in BLOCKS
                or self.noise not in (2,18) or self.form not in FORMS):
            raise ValueError('unknown budget')

    @property
    def charge(self):
        return 100 if self.form == 'repeat' else 100/self.b

    @property
    def loss(self):
        return self.noise+self.charge+dict(fee=1,scale=2).get(self.form,0)

    @property
    def gain(self):
        return self.noise+8

    @property
    def delta(self):
        return dict(fee=3, scale=6/self.b-2).get(self.form,4)


def precheck(spec, n, *, aligned=None, admissible=None, bounded=None):
    if (not isinstance(spec,Budget) or aligned is not True or admissible is not True
            or bounded is not True or type(n) is not int or n<=0 or n%60 or n%spec.b):
        return dict(status='unsupported')
    if spec.delta<=0:
        return dict(status='no_positive_effect')
    limit = spec.noise+Fraction(100, 1 if spec.form=='repeat' else spec.b)
    limit += int(spec.form=='fee')
    ratio = 1+Fraction(spec.delta)/limit
    groups = n//spec.b
    def bound(alpha):
        cap = min(Fraction(1),alpha*ratio**groups)
        return float(cap), cap < Fraction(4,5)
    overall, impossible = bound(Fraction(1,20))
    positive, budget_fail = bound(Fraction(1,40))
    reason = ('insufficient_even_at_5pct' if impossible else
              'insufficient_at_2.5pct' if budget_fail else 'needs_experiment')
    return dict(status=reason,upper5=overall,upper2_5=positive)


@lru_cache(None)
def survival(spec, n, rate):
    # Optimistic alternative, fixed 60-H stops, perfect selection,
    # maximum ordinary increment in every H, no extra missing receipts.
    b = spec.b
    if spec.delta <= 0 or n%60 or n%b:
        raise ValueError('only aligned positive alternatives')
    charge = Fraction(100,1 if spec.form=='repeat' else b)
    regular = spec.noise+spec.delta+charge*rate
    states = {0:1.}
    for start in range(0,n,b):
        end = 60*(start//60+1)
        next_states = {}
        limit = (regular+4)*end/charge
        allowed = limit.numerator//limit.denominator
        for past, mass in states.items():
            for hit, prob in ((0,1-float(rate)),(1,float(rate))):
                if end<=start+b and past+hit*(end-start)>allowed:
                    continue
                new = past+b*hit
                next_states[new] = next_states.get(new,0.)+mass*prob
        states = next_states
    return min(1.,sum(states.values()))


def shocks(rng, name, b, shape):
    # Same random draws as v5.fixture, before applying different contracts.
    daily = 2*rng.binomial(8,.5,shape)-8
    review = name=='review'
    p = .04 if review else .01
    token = rng.random(shape[:-1]+(shape[-1]//b,)) < p
    loss = token.repeat(b,axis=-1)
    gap = (np.zeros(shape,bool) if review else
           rng.random(shape) < np.where(loss,.8,.001))
    if review:
        noise = .25*daily
    else:
        signs = 2*rng.integers(0,2,shape[:-1]+(shape[-1]//6,))-1
        noise = daily+10*signs.repeat(6,axis=-1)
    return noise, loss, gap, p


def settle(draws, effect, spec):
    noise, hit, gap, p = draws
    # Price and obligations set by the fixture, no clipping of realised flows.
    base = noise+effect+100*p
    if spec.form == 'scale':
        base = (base+2)/spec.b-2
    elif spec.form != 'repeat':
        base = base-p*(100-spec.charge)-int(spec.form=='fee')
    return base-spec.charge*(hit & ~gap), gap


def decision(x,g,spec):
    if (not isinstance(spec,Budget) or x.ndim!=2 or g.shape!=x.shape
            or g.dtype!=bool or not np.isfinite(x).all()
            or x.shape[1] not in (240,120*spec.b)):
        raise ValueError('incomplete schedule or budget')
    b, n = spec.b, x.shape[1]
    lo = x-spec.charge*g
    if np.min(lo)<-spec.loss-1e-10 or np.max(x)>spec.gain+1e-10:
        raise ValueError('outside support')
    k = np.arange(60,n+1,60)
    cum = lo.reshape(len(x),-1,60).sum(2).cumsum(1)
    gaps = g.reshape(len(x),-1,60).sum(2).cumsum(1)
    stop = ((cum < -4*k-1e-9) | (20*gaps>k)).any(1)
    a, c = .96/(spec.loss+.1+5/b), .96/(spec.gain+.1)
    plus = 1+a*(lo.reshape(len(x),-1,b).mean(2)-.1)
    minus = 1-c*(x.reshape(len(x),-1,b).mean(2)+.1)
    least = plus.min(1)
    score = np.log(plus).sum(1)+np.log1p(-5*a/b/least)
    neg = np.log(minus).sum(1)
    plus[np.arange(len(x)),plus.argmin(1)] -= 5*a/b
    assert np.all(plus>0) and np.all(minus>0)
    assert np.array_equal(score>math.log(40),plus.prod(1)>40)
    assert np.array_equal(neg>math.log(40),minus.prod(1)>40)
    win = (score>math.log(40)) & (lo.sum(1)-lo.max(1)>.1*(n-1)+1e-9)
    assert not np.any(win & (neg>math.log(40)))
    return np.select([stop,win,neg>math.log(40)],[3,1,2],0)


def task(args):
    seed, reps, j = args
    name,b,alt = JOBS[j]
    tr, ts = [np.random.default_rng([seed,j,i]) for i in (0,1)]
    specs = [Budget(b,2 if name=='review' else 18,m) for m in FORMS]
    edge = np.r_[np.zeros(16),np.full(4,4*alt)]
    cases = list(product(specs,(240,120*b)))
    logs = {case:[] for case in cases}
    for _ in range(reps//50):
        dev = shocks(tr,name,b,(50,20,360))
        picks = {}
        for spec in specs:
            x,g = settle(dev,edge[None,:,None],spec)
            picks[spec] = (x-spec.charge*g).sum(2).argmax(1)
        control = shocks(ts,name,b,(50,120*b))
        for spec in specs:
            pick = picks[spec]
            x,g = settle(control,edge[pick,None],spec)
            for n in (240,120*b):
                verdict = decision(x[:,:n],g[:,:n],spec)
                logs[spec,n].append(np.c_[pick,verdict].astype('u1'))
    rows = []
    for spec,n in cases:
        raw = np.vstack(logs[spec,n])
        power = bool(alt and spec.delta>0)
        useful = (raw[:,0]>=16) & power
        win = raw[:,1]==1
        k = int((win & useful).sum() if power else win.sum())
        limit = (float(beta.ppf(TAIL,k,reps-k+1)) if k else 0.) if power else (
            float(beta.isf(TAIL,k+1,reps-k)) if k<reps else 1.)
        if power and k:
            assert abs(binom.sf(k-1,reps,limit)-TAIL)<1e-10
        if not power and k<reps:
            assert abs(binom.cdf(k,reps,limit)-TAIL)<1e-10
        rows.append(dict(world=name,b=b,alt=alt,form=spec.form,n=n,power=power,
                         selected=int(useful.sum()),event=k,bound=limit,
                         passed=bool(limit>=.8 if power else limit<=.05),
                         counts=np.bincount(raw[:,1],minlength=4).tolist(),
                         false_win=int((win & ~useful).sum()),
                         missed_by_rejection=int(((raw[:,1]==2) & useful).sum()),
                         wide_class=precheck(spec,n,aligned=True,admissible=True,bounded=True),
                         best_survival=(survival(spec,n,Fraction(4 if name=='review' else 1,100))
                                        if power else None),
                         trace=hashlib.sha256(raw.tobytes()).hexdigest()))
    return rows


def run(seed,reps):
    if not __debug__ or reps%50:
        raise ValueError('need assertions and whole batches')
    with ProcessPoolExecutor(max_workers=5) as pool:
        batches=pool.map(task,[(seed,reps,j) for j in range(len(JOBS))])
        rows=[x for batch in batches for x in batch]
    assert len(rows)==128
    return dict(seed=seed,reps=reps,counts=['open','win','reject','stop'],rows=rows)


if __name__=='__main__':
    print(json.dumps(run(*{'dev':(719061,300),'final':(719062,5000)}[sys.argv[1]]),indent=1))
