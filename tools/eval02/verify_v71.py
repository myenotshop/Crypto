"""Replay from the old fixture, pricing independently on a rational grid."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from scipy.stats import binom

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from v5 import fixture
from v7 import Budget, precheck, survival
from fractions import Fraction


def price(x, mask, b, mode, extra, compensation):
    # In units of 1/(4B). Compute the worst path directly from v5.
    hit = x < -50
    all_bad = (hit | mask).astype('i8')
    gross = np.rint(4*(x+extra+100*hit)).astype('i8')
    if mode=='repeat':
        worst = b*(gross-400*all_bad)
    elif mode=='scale':
        worst = gross+8-8*b-400*all_bad
    else:
        worst = b*gross-4*compensation*(b-1)-400*all_bad-4*b*(mode=='fee')
    return worst, worst+(400*b if mode=='repeat' else 400)*mask


def replay(j):
    world,b,alt = list(product(('review','combined'),(6,12,24,60),(0,1)))[j]
    records = json.loads((ROOT/'v71.json').read_text())
    assert records['seed']==719063 and records['reps']==5000
    rows = {(r['form'],r['n']):r for r in records['rows']
            if (r['world'],r['b'],r['alt'])==(world,b,alt)}
    assert len(rows)==8
    tr,ts = [np.random.default_rng([719063,j,i]) for i in range(2)]
    compensation = 4 if world=='review' else 1
    effects = (np.arange(20)>=16)*4*alt
    digests = {key:hashlib.sha256() for key in rows}
    for _ in range(100):
        d, g = fixture(tr,world,b,(50,20,360))
        picks = {}
        for mode in ('repeat','shared','fee','scale'):
            low,_ = price(d,g,b,mode,effects[None,:,None],compensation)
            picks[mode] = low.sum(-1).argmax(1)
        x,m = fixture(ts,world,b,(50,120*b))
        for mode, pick in picks.items():
            low, high = price(x,m,b,mode,effects[pick,None],compensation)
            noise = 2 if world=='review' else 18
            L = noise+(100 if mode=='repeat' else 100/b)+int(mode=='fee')+2*int(mode=='scale')
            U = noise+8
            for n in (240,120*b):
                cost = low[:,:n]
                cut = np.arange(60,n+1,60)
                halt = ((cost.cumsum(1)[:,59::60] < -16*b*cut) |
                        (20*m[:,:n].cumsum(1)[:,59::60]>cut)).any(1)
                clean = cost.sum(1)-cost.max(1)
                a = cost.reshape(50,-1,b).sum(2)/(4*b*b)
                a[np.arange(50),a.argmin(1)] -= 5/b
                z = high[:,:n].reshape(50,-1,b).sum(2)/(4*b*b)
                up = (1+.96*(a-.1)/(L+.1+5/b)).prod(1)
                down = (1-.96*(z+.1)/(U+.1)).prod(1)
                win = (up>40) & (10*clean>4*b*(n-1))
                result = np.where(halt,3,np.where(win,1,np.where(down>40,2,0)))
                digests[mode,n].update(np.c_[pick,result].astype('u1').tobytes())
    for key,r in rows.items():
        assert digests[key].hexdigest()==r['trace'], (j,key)
        k,p = r['event'],r['bound']
        assert r['power']==bool(alt and key[0]!='scale')
        if r['power'] and k:
            assert abs(binom.sf(k-1,5000,p)-.05/128)<1e-10
        if not r['power'] and k<5000:
            assert abs(binom.cdf(k,5000,p)-.05/128)<1e-10
        assert sum(r['counts'])==5000
        assert r['passed']==(p>=.8 if r['power'] else p<=.05)
    return len(rows)


def guards():
    s=Budget(24,2,'repeat')
    for flag in ('aligned','admissible','bounded'):
        for bad in (None,False,1,'yes'):
            args=dict(aligned=True,admissible=True,bounded=True)
            args[flag]=bad
            assert precheck(s,240,**args)['status']=='unsupported'
    assert precheck(None,240)['status']=='unsupported'
    for n in (0,60,239,241,-240,240.0):
        assert precheck(s,n,aligned=True,admissible=True,bounded=True)['status']=='unsupported'
    for b in (6,12,24,60):
        # Exhaust all binary shock patterns through the first 120 H
        # on a shorter 60-H prefix for B=6 and B=12.
        n=60 if b<=12 else 120
        paths=np.array(list(product((0,1),repeat=n//b)))
        cash=(10-100*np.repeat(paths,b,1)).cumsum(1)
        good=(cash[:,59::60]>=-4*np.arange(60,n+1,60)).all(1)
        freq=np.where(paths,.04,.96).prod(1)[good].sum()
        assert abs(survival(Budget(b,2,'repeat'),n,Fraction(1,25))-freq)<1.e-12


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    guards()
    with ProcessPoolExecutor(max_workers=5) as pool:
        assert sum(pool.map(replay,range(16)))==128
    print('128 rows, 640000 decisions, guards and 4 exhaustive survival checks OK')
