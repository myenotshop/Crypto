"""Synthetic calibration only. Never infer a market contract from observations."""
import hashlib
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.stats import beta, binom

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import eval02 as sim

LAW = ('v1-only', 6, 10, .5, (-2, 7), 'separate', 'iid-independent-loss', 'aligned')
CASES = (('primary', 240), ('short', 120), ('middle', 180),
         ('long', 360), ('separate', 240))
A = .0249 / 2
SCALE = (1., .25, 1.)
PROXY = (72, .5, 8)


def check_design():
    if not __debug__:
        raise ValueError('assertions required')
    assert hashlib.sha256((ROOT/'eval02.py').read_bytes()).hexdigest() == (
        '9e392a5d3a3aa5e41e5862fa0731d13dedda25b2fd8e90d905bfb741d648f050')
    assert sim.COST == 2.
    fp = binom.sf(24, 100, 2*math.exp(-169/48))
    fn = binom.cdf(24, 100, .5*(1-math.exp(-49/(32/6))))
    # Independent signs. A difference >4 occurs with probability >=1/8
    # for each of the two non-quiet iid laws.
    quiet = (7/8)**600
    sign = 60*binom.sf(40, 48, .5)
    assert fp + fn + quiet + sign < .0001


def unpack(x, gap, law):
    if law != LAW:
        raise ValueError('unverified synthetic law')
    if gap.shape != x.shape or gap.dtype != bool or not np.isfinite(x).all():
        raise ValueError('missing ordinary flow or schedule')
    hit = x < -50
    y = x + 100*hit
    if np.any(hit & gap) or np.any((y < -20) | (y > 25)):
        raise ValueError('outside settlement contract')
    return y, hit


def centers(y, kind):
    b = y.reshape(*y.shape[:-1], -1, 6).mean(-1)
    adjustment = np.where(b > 2.5, 10, -10).mean(-1)
    long = (kind == 2).reshape((len(y),)+(1,)*(y.ndim-2))
    return y.mean(-1) - long*adjustment


def select(x, gap, law=None):
    if x.ndim != 3 or x.shape[1:] != (20, 60):
        raise ValueError('development schedule')
    y, hit = unpack(x, gap, law)
    pairs = y.reshape(len(y), 100, 2, 6).mean(-1)
    jumps = np.abs(pairs[:,:,0] - pairs[:,:,1]) > 13
    small = np.all(np.abs(y[:,:,::2]-y[:,:,1::2]) <= 4, axis=(1, 2))
    kind = np.where(jumps.sum(1) >= 25, 2, small.astype(int))
    score = centers(y, kind) - 100*(hit | gap).mean(-1)
    return score.argmax(1), kind


@lru_cache(None)
def cp(n, a):
    k = np.arange(n)
    return (np.r_[0., beta.ppf(a, k+1, n-k)],
            np.r_[beta.isf(a, k+1, n-k), 1.])


@lru_cache(None)
def calibrate(n, kind):
    # Upper envelope for ALL p. For p >= .07 the last right
    # endpoint for the ordinary mean is still an upper bound.
    assert kind in (0, 1, 2)
    step = .0001
    p = np.arange(700)[:, None]*step
    k = np.arange(n+1)
    masses = binom.pmf(k, n, p)
    assert np.max(abs(masses.sum(1)-1)) < 1.e-11
    threshold = 100*cp(n, .024)[1]
    assert (np.diff(threshold) > 0).all()
    diff = threshold[None,:]-100*(p+step)
    # Include ties and an outward buffer at discrete cutoffs.
    tails = binom.sf(np.arange(-1, 8*n+1), 8*n, .5)
    for ticks in range(101):
        extra = ticks/100
        count = (diff+extra)*n/(2*SCALE[kind])+4*n
        index = np.clip(np.floor(count-1.e-8).astype(int)+1, 0, len(tails)-1)
        prob = (tails[index] if kind else
                np.exp(-n*np.maximum(0, diff+extra-1.e-8)**2/144))
        bound = float(np.max((masses*prob).sum(1)))
        if bound < .024899:
            return extra, bound
    raise ValueError('calibration failed')


def decision(x, gap, kind, separate=False, law=None):
    n = x.shape[-1]
    if (x.ndim != 2 or n not in (120, 180, 240, 360) or
            kind.shape != (len(x),) or not np.isin(kind, (0, 1, 2)).all()):
        raise ValueError('control schedule')
    y, hit = unpack(x, gap, law)
    worst = x-100*gap
    stop = np.zeros(len(x), int)
    for end in range(60, n+1, 60):
        halt = ((worst[:,:end].sum(1) < -4*end) |
                (gap[:,:end].sum(1)*20 > end))
        stop[(stop == 0) & halt] = end
    mid = centers(y, kind)
    count = (hit | gap).sum(1)
    width = np.sqrt(2*np.take(PROXY, kind)*math.log(1/A)/n)
    hi = mid+width-100*cp(n, A)[0][hit.sum(1)]+.1
    threshold = 100*cp(n, A)[1][count]+width
    if not separate:
        for t in (0, 1, 2):
            idx = kind == t
            threshold[idx] = 100*cp(n, .024)[1][count[idx]]+calibrate(n, t)[0]
    lo = mid-threshold-.1-5/n
    if np.any(lo > hi):
        raise ValueError('inconsistent bounds')
    passed = (lo > 0) & (worst.sum(1)-worst.max(1) > .1*(n-1))
    verdict = np.where(stop, 'stop', np.where(passed, 'win',
                       np.where(hi < 0, 'reject', 'open')))
    return verdict, stop


def guards():
    check_design()
    x = np.zeros((1, 240))
    m = np.zeros_like(x, bool)
    kind = np.array([1])
    for law in (None, *[LAW[:i]+(None,)+LAW[i+1:] for i in range(len(LAW))]):
        try:
            decision(x, m, kind, law=law)
        except ValueError:
            pass
        else:
            raise AssertionError(law)
    for z, mask in [(x+np.nan, m), (x-100, ~m), (x+26, m),
                    (x[:,:239], m), (x, m.astype(int))]:
        try:
            decision(z, mask, kind, law=LAW)
        except ValueError:
            pass
        else:
            raise AssertionError('unsafe input')
    v = x+5
    v[0, 65] -= 100
    hidden = m.copy()
    hidden[0, 65] = True
    assert decision(v, m, kind, law=LAW)[0] == decision(x+5, hidden, kind, law=LAW)[0]
    halt = x+5
    halt[:,:60] -= 11
    assert decision(halt, m, kind, law=LAW)[1][0] == 60


def run(seed, total):
    guards()
    rows = []
    for j, world in enumerate(sim.WORLDS):
        for alt in (0, 1):
            tr, ts = [np.random.default_rng([seed, j, alt, i]) for i in range(2)]
            effect = np.r_[np.zeros(16), np.full(4, alt*4)]
            logs = {label: [] for label, _ in CASES}
            for _ in range(total//100):
                x, g = sim.generate(tr, world, (100, 20, 60))
                pick, kind = select(x+effect[None,:,None], g, LAW)
                y, h = sim.generate(ts, world, (100, 360))
                y += effect[pick, None]
                for label, n in CASES:
                    v, st = decision(y[:,:n], h[:,:n], kind, label=='separate', LAW)
                    code = np.select([v=='win', v=='reject', v=='stop'], [1, 2, 3], 0)
                    logs[label].append(np.stack((pick, kind, code, st//60), axis=1))
            for label, n in CASES:
                raw = np.concatenate(logs[label]).astype('u1')
                pick, kind, code, stop = raw.T
                good = effect[pick] > 0
                won = code == 1
                k = int((won & good).sum() if alt else won.sum())
                lower, upper = cp(total, .05/60)
                bound = float(lower[k] if alt else upper[k])
                rows.append(dict(world=world[0], alt=alt, case=label, n=n,
                    useful=int(good.sum()), counts=np.bincount(code, minlength=4).tolist(),
                    kinds=np.bincount(kind, minlength=3).tolist(),
                    false_win=int((won & ~good).sum()),
                    rejected_useful=int(((code==2) & good).sum()), event=k,
                    bound=bound, passed=bool(bound >= .8 if alt else bound <= .05),
                    digest=hashlib.sha256(raw.tobytes()).hexdigest()))
    return dict(seed=seed, total=total, counts=['open','win','reject','stop'],
                calibration={str(n):[calibrate(n, t) for t in (0, 1, 2)]
                             for n in (120, 180, 240, 360)}, rows=rows)


if __name__ == '__main__':
    params = {'dev': (719031, 500), 'final': (719032, 5000)}
    print(json.dumps(run(*params[sys.argv[1]]), indent=1))
