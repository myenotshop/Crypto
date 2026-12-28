"""Integer tie and safety checks for the paired synthetic experiment."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import sys
import numpy as np
from scipy.stats import beta, binom

sys.path.insert(0,str(Path(__file__).resolve().parent))
from v7 import (Budget, FORMS, JOBS, TAIL, Fraction, precheck, settle, shocks,
                survival)


def units(x,b):
    value = x*(4*b)
    exact = np.rint(value)
    if not np.isfinite(value).all() or np.max(abs(exact-value))>1.e-7:
        raise ValueError('not on fixture grid')
    return exact.astype(np.int64)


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
    integer = units(lo,b)
    cum = integer.reshape(len(x),-1,60).sum(2).cumsum(1)
    gaps = g.reshape(len(x),-1,60).sum(2).cumsum(1)
    stop = ((cum < -4*k*(4*b)) | (20*gaps>k)).any(1)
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
    win = (score>math.log(40)) & (10*(integer.sum(1)-integer.max(1))>(n-1)*(4*b))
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
    changed = {s:0 for s in specs}
    switched = {s:0 for s in specs}
    for _ in range(reps//50):
        dev = shocks(tr,name,b,(50,20,360))
        picks = {}
        for spec in specs:
            x,g = settle(dev,edge[None,:,None],spec)
            worst = x-spec.charge*g
            old = worst.sum(2).argmax(1)
            key = units(worst,b).sum(2)
            pick = key.argmax(1)
            assert (key[np.arange(50),old]==key.max(1)).all()
            changed[spec] += int((old!=pick).sum())
            switched[spec] += int((edge[old]!=edge[pick]).sum())
            picks[spec] = pick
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
                         ties_fixed=changed[spec],effect_changed=switched[spec],selected=int(useful.sum()),event=k,bound=limit,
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
    print(json.dumps(run(*{'dev':(719061,300),'original':(719062,5000),'final':(719063,5000)}[sys.argv[1]]),indent=1))
