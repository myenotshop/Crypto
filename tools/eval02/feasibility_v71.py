"""Exact binomial recursions up to floating point rounding. Diagnostic only."""
import json
import math
from pathlib import Path
import sys
import numpy as np
from scipy.stats import binom

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from v7 import BLOCKS, Budget, precheck


def gap_survival(n,b,hit=.01,missing=.8,ordinary=.001):
    if b not in BLOCKS or type(n) is not int or n<=0 or n%b or n%60:
        raise ValueError('partial schedule')
    # Keep the same loss indicator on both sides of a 60-H checkpoint.
    kernels = {}
    mass = np.ones(1)
    for start in range(0,n,b):
        updated = []
        for w,p in ((hit,missing),(1-hit,ordinary)):
            part = w*mass
            t = start
            while t < start+b:
                end = min(start+b,60*(t//60+1))
                key = end-t,p
                if key not in kernels:
                    kernels[key] = binom.pmf(np.arange(end-t+1),end-t,p)
                part = np.convolve(part,kernels[key])
                if end%60==0:
                    part = part[:end//20+1]
                t = end
            updated.append(part)
        mass = sum(updated)
    return float(mass.sum())


def check():
    # Independent analytic check on two 60-H checkpoints, including
    # the split in the middle of the third 24-H shock.
    for b in BLOCKS:
        p = gap_survival(120,b,missing=1.,ordinary=0.)
        if b==6:
            expected=.99**20+10*.01*.99**19
        else:
            expected=.99**(120//b)
        assert abs(p-expected)<1e-12
        prob = .031
        first = binom.pmf(np.arange(4),60,prob)
        expected = first@binom.cdf(6-np.arange(4),60,prob)
        assert abs(gap_survival(120,b,missing=prob,ordinary=prob)-expected)<1.e-12


def summarize():
    check()
    cases=json.loads((ROOT/'v71.json').read_text())['rows']
    passed=[r for r in cases if r['power'] and r['passed']]
    assert all(r['wide_class']['status']=='needs_experiment' for r in passed)
    print('B N wide_mean_loss_ceiling shared_L gap_survival lower_bound_power')
    for b in BLOCKS:
        for n in (240,120*b):
            r,=[r for r in cases if r['b']==b and r['n']==n and r['power']
                and r['form']=='shared' and r['world']=='combined']
            spec=Budget(b,18,'shared')
            limit=4/math.expm1(math.log(.8/.025)/(n/b))
            s=gap_survival(n,b)
            assert (limit>=spec.loss)==(r['wide_class']['status']=='needs_experiment')
            assert r['bound'] <= s+1e-12
            print(b,n,*(round(x,6) for x in (limit,spec.loss,s,r['bound'])))
    print('status: diagnostic only, no economic admission')


if __name__=='__main__':
    summarize()
