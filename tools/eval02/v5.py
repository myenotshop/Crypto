"""Fixed-budget, synthetic-only block tests after review #1046."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np
from scipy.stats import beta, binom

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import v2
import eval02 as sim

BUDGET = {6:1200, 12:2160, 24:4320, 60:10800}
BASE = [(w[0], 0, alt) for w in sim.WORLDS for alt in (0,1)]
CLUSTERS = [(name, b, alt) for b in BUDGET
            for name in ('missing','combined','review') for alt in (0,1)]
JOBS = BASE+CLUSTERS+[('skew',6,0), ('double',12,0)]
ALPHA = .05/50


def fixture(rng, name, b, shape):
    if b == 0:
        return sim.generate(rng, next(w for w in sim.WORLDS if w[0]==name), shape)
    assert shape[-1] % b == 0
    groups = shape[:-1]+(shape[-1]//b,)
    daily = 2*rng.binomial(8, .5, shape)-8
    if name in ('skew','double'):
        p = .3 if name=='skew' else .5
        z = rng.random(groups) < p
        return daily+20*(np.repeat(z, b, -1)-p), np.zeros(shape,bool)
    review = name == 'review'
    p = .04 if review else .01
    bad = np.repeat(rng.random(groups) < p, b, -1)
    mask = (np.zeros(shape,bool) if review else
            rng.random(shape) < np.where(bad, .8, .001))
    if name == 'combined':
        signs = 2*rng.integers(0,2,shape[:-1]+(shape[-1]//6,))-1
        base = daily+10*np.repeat(signs,6,-1)
    else:
        assert name in ('missing','review')
        base = .25*daily
    return base+100*p-100*(bad & ~mask), mask


def _check(x, g, lengths):
    if lengths not in ((6,), (6,12), (12,), (24,), (60,)):
        raise ValueError('no supported grouping')
    n = BUDGET[max(lengths)]
    v2.validate(x,g,(n,))
    low = x-100*g
    k = np.arange(60,n+1,60)
    sums = low.reshape(len(x),-1,60).sum(2).cumsum(1)
    gaps = g.reshape(len(x),-1,60).sum(2).cumsum(1)
    fail = (sums < -4*k) | (gaps*20 > k)
    stopped = np.where(fail.any(1), k[fail.argmax(1)], 0)
    yes = low.sum(1)-low.max(1) > .1*(n-1)
    no = np.ones(len(x),bool)
    for b in lengths:
        up, down = v2.scores(low,x,b)
        # Recompute directly by replacing one term of the product.
        a = 1+.0075*(low.reshape(len(x),-1,b).mean(2)-.1)
        c = 1-.0075*(x.reshape(len(x),-1,b).mean(2)+.1)
        a[np.arange(len(x)),a.argmin(1)] -= .0075*5/b
        assert (a>0).all() and (c>0).all()
        assert np.allclose(np.log(a.prod(1)),up,atol=1e-11,rtol=0)
        assert np.allclose(np.log(c.prod(1)),down,atol=1e-11,rtol=0)
        assert ((up > math.log(40)) == (a.prod(1) > 40)).all()
        assert ((down > math.log(40)) == (c.prod(1) > 40)).all()
        yes &= up > math.log(40)
        no &= down > math.log(40)
    assert not (yes & no).any()
    return np.select([stopped>0, yes, no], [3,1,2], 0), stopped


def one(args):
    seed, total, j = args
    name, b, alt = JOBS[j]
    configs = [(b,)] if b else [(6,), (6,12)]
    n = BUDGET[b or 12]
    tr, ts = [np.random.default_rng([seed,j,alt,s]) for s in range(2)]
    effect = np.r_[np.zeros(16), np.full(4, alt*4)]
    logs = {c:[] for c in configs}
    for _ in range(total//100):
        x, g = fixture(tr,name,b,(100,20,360))
        pick = sim.choose(x+effect[None,:,None],g,False)
        y, h = fixture(ts,name,b,(100,n))
        y += effect[pick,None]
        for c in configs:
            cut = BUDGET[max(c)]
            verdict, stop = _check(y[:,:cut],h[:,:cut],c)
            logs[c].append(np.c_[pick,verdict,stop//60].astype('u1'))
    rows = []
    for c in configs:
        raw = np.vstack(logs[c])
        good = effect[raw[:,0]] > 0
        win = raw[:,1] == 1
        k = int((good & win).sum() if alt else win.sum())
        lo = float(beta.ppf(ALPHA,k,total-k+1)) if k else 0.
        hi = float(beta.isf(ALPHA,k+1,total-k)) if k < total else 1.
        if alt and k:
            assert abs(binom.sf(k-1,total,lo)-ALPHA) < 1.e-11
        if not alt and k < total:
            assert abs(binom.cdf(k,total,hi)-ALPHA) < 1.e-11
        rows.append(dict(world=name, cluster=b, alt=alt, lengths=c,
                         n=BUDGET[max(c)], useful=int(good.sum()),
                         counts=np.bincount(raw[:,1],minlength=4).tolist(),
                         false_win=int((win & ~good).sum()),
                         reject_useful=int((good & (raw[:,1]==2)).sum()),
                         event=k, bound=lo if alt else hi,
                         passed=lo>=.8 if alt else hi<=.05,
                         sha256=hashlib.sha256(raw.tobytes()).hexdigest()))
    return rows


def run(seed, total):
    if not __debug__:
        raise RuntimeError('assertions required')
    assert hashlib.sha256((ROOT/'v2.py').read_bytes()).hexdigest() == (
        '053235c08652554d4bc7cdfa7369d19a32289fae91ce38a341fc90bfb92810b9')
    assert len(JOBS)==38 and total%100 == 0
    for lengths in ((), (5,), (6,24), (120,)):
        try:
            _check(np.zeros((1,1200)), np.zeros((1,1200),bool), lengths)
        except ValueError:
            pass
        else:
            raise AssertionError('unregistered')
    with ProcessPoolExecutor(max_workers=5) as pool:
        batches = pool.map(one, [(seed,total,i) for i in range(len(JOBS))])
        rows = [row for batch in batches for row in batch]
    assert len(rows) == 50
    return dict(seed=seed, total=total, counts=['open','win','reject','stop'], rows=rows)


if __name__ == '__main__':
    print(json.dumps(run(*{'dev':(719041,200), 'final':(719042,5000)}[sys.argv[1]]),indent=1))
