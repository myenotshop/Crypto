"""Fixed-sample extension of v5, generated inputs only."""
import hashlib
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import beta, binom

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import v5


def _score(x, gaps, b):
    n = b*(1440 if b==6 else 720)
    v5.v2.validate(x, gaps, (n,))
    lo = x-100*gaps
    counts = gaps.reshape(len(x),-1,60).sum(2).cumsum(1)
    sums = lo.reshape(len(x),-1,60).sum(2).cumsum(1)
    best = np.maximum.accumulate(lo.reshape(len(x),-1,60).max(2),1)
    k = np.arange(60,n+1,60)
    fail = (counts*20 > k) | (sums < -4*k)
    halted = np.logical_or.accumulate(fail,1)
    cut = np.where(fail.any(1), k[fail.argmax(1)], 0)
    a = 1+.005*(lo.reshape(len(x),-1,b).mean(-1)-.1)
    c = 1-.005*(x.reshape(len(x),-1,b).mean(-1)+.1)
    correction = .025/b
    logwin = np.log(a).cumsum(1)+np.log1p(-correction/np.minimum.accumulate(a,1))
    logneg = np.log(c).sum(1)
    # Prefix crossings are diagnostic only. Never exit early with a win.
    keep = (k%b)==0
    valid = (sums-best > .1*(k-1)) & ~halted
    crossed = valid[:,keep] & (logwin[:,k[keep]//b-1] > math.log(40))
    first = np.where(crossed.any(1),k[keep][crossed.argmax(1)]//b,n//b)
    yes = crossed[:,-1]
    no = (logneg > math.log(40)) & ~halted[:,-1]
    assert not (yes & no).any()
    a[np.arange(len(x)),a.argmin(1)] -= correction
    assert np.allclose(np.log(a.prod(1)),logwin[:,-1],rtol=0,atol=1.e-9)
    assert np.allclose(np.log(c.prod(1)),logneg,rtol=0,atol=1.e-9)
    assert np.array_equal(yes, (a.prod(1)>40) & valid[:,-1])
    assert np.array_equal(no, (c.prod(1)>40) & (cut==0))
    return np.select([cut>0,yes,no],[3,1,2],0),cut,first


def one(args):
    seed, total, j = args
    name, b, alt = v5.CLUSTERS[j]
    n = b*(1440 if b==6 else 720)
    tr, ts = [np.random.default_rng([seed,j,alt,i]) for i in range(2)]
    edge = np.r_[np.zeros(16), np.full(4,4*alt)]
    logs = []
    for _ in range(total//50):
        x, g = v5.fixture(tr,name,b,(50,20,360))
        ix = v5.sim.choose(x+edge[None,:,None],g,False)
        y, gap = v5.fixture(ts,name,b,(50,n))
        y += edge[ix,None]
        result, cut, first = _score(y,gap,b)
        logs.append(np.c_[ix,result,cut,first])
    raw = np.vstack(logs).astype('<u2')
    good = edge[raw[:,0]] > 0
    win = raw[:,1] == 1
    k = int((good & win).sum() if alt else win.sum())
    a = .05/24
    if alt:
        bound = float(beta.ppf(a,k,total-k+1)) if k else 0.
        assert not k or abs(binom.sf(k-1,total,bound)-a) < 1.e-10
    else:
        bound = float(beta.isf(a,k+1,total-k)) if k<total else 1.
        assert k==total or abs(binom.cdf(k,total,bound)-a) < 1.e-10
    return dict(world=name,b=b,n=n,alt=alt,useful=int(good.sum()),
                counts=np.bincount(raw[:,1],minlength=4).tolist(),
                false_win=int((win & ~good).sum()),
                reject_useful=int(((raw[:,1]==2) & good).sum()),
                mean_first_groups=float(raw[:,3].mean()),
                lost_after_crossing=int(((raw[:,3]<n//b) & ~win).sum()),
                event=k,bound=bound,passed=bound>=.8 if alt else bound<=.05,
                digest=hashlib.sha256(raw.tobytes()).hexdigest())


def run(seed,total):
    if not __debug__:
        raise ValueError('assertions required')
    assert hashlib.sha256((ROOT/'v5.py').read_bytes()).hexdigest() == (
        '6b5fc75145ce8493a8ed9761b9023de17c451a24b98892531d9b7c50648c28d3')
    assert len(v5.CLUSTERS)==24 and total%50==0
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(one,[(seed,total,i) for i in range(24)]))
    return dict(seed=seed,total=total,counts=['open','win','reject','stop'],rows=rows)


if __name__=='__main__':
    print(json.dumps(run(*{'dev':(719051,100),'final':(719052,5000)}[sys.argv[1]]),indent=1))
