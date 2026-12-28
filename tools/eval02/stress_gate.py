"""Deliberate out-of-contract diagnostics. Never a certification entry point."""
from pathlib import Path
from unittest.mock import patch
import json
import sys
import numpy as np
from scipy.stats import beta

sys.path.insert(0,str(Path(__file__).resolve().parent))
import group_gate as gate
from group_gate import v5,v6


def markov(rng,name,shape):
    p=.04 if name=='review' else .01
    # Last refresh indexes a fresh independent Bernoulli. First is stationary.
    refresh = rng.random(shape) < .1
    refresh[:,0] = True
    index=np.maximum.accumulate(np.where(refresh,np.arange(shape[1]),0),axis=1)
    event=np.take_along_axis(rng.random(shape)<p,index,axis=1)
    mask=(np.zeros(shape,bool) if name=='review' else
          rng.random(shape)<np.where(event,.8,.001))
    noise=.25*(2*rng.binomial(8,.5,shape)-8)
    return noise+100*p-100*(event & ~mask),mask


def bypass(method,name,fixture):
    n=1200 if method==5 else 8640
    size=100 if method==5 else 50
    if fixture in ('shift3','markov'):
        size=50
        seed=[719064,method,int(name=='review'),int(fixture=='markov')]
    else:
        length=int(fixture[7:])
        seed=[729 if method==5 else 728,length,len(name)]
    rng=np.random.default_rng(seed)
    logs=[]
    for _ in range(2000//size):
        if fixture=='shift3':
            d,m=v5.fixture(rng,name,6,(size,n+6))
            x,g=d[:,3:3+n],m[:,3:3+n]
        elif fixture=='markov':
            x,g=markov(rng,name,(size,n))
        else:
            x,g=v5.fixture(rng,name,length,(size,n))
        result=v5._check(x,g,(6,))[0] if method==5 else v6._score(x,g,6)[0]
        logs.append(result)
    return np.concatenate(logs)


def rejected(args):
    with patch.object(v5,'fixture',side_effect=AssertionError('generation')), \
         patch.object(v5,'_check',side_effect=AssertionError('v5 called')), \
         patch.object(v6,'_score',side_effect=AssertionError('v6 called')):
        try:
            gate.replay(*args)
        except gate.Unverified:
            return
        raise AssertionError('accepted unknown')


def test():
    for args in ((True,'review','aligned6'),(5,'external','aligned6'),
                 (6,'missing',None),(6,'missing','aligned6 '),
                 (6,'missing',{'b':6}),(6,'missing','partial6')):
        rejected(args)
    rows=[]
    for method in (5,6):
        for name in ('missing','review'):
            for f in ('aligned6','aligned12','aligned60','shift3','markov'):
                valid=f=='aligned6'
                if valid:
                    ref=gate.replay(method,name,f)
                else:
                    rejected((method,name,f))
                out=bypass(method,name,f)
                if valid:
                    assert np.array_equal(ref,out)
                k=int((out==1).sum())
                rows.append(dict(method=method,world=name,fixture=f,
                                 authorized_count=2000 if valid else 0,
                                 diagnostic_wins=k,
                                 lower=float(beta.ppf(.05/20,k,2001-k)) if k else 0.))
    assert len(rows)==20
    return rows


if __name__=='__main__':
    if not __debug__ or not sys.flags.isolated or len(sys.argv)!=1:
        raise SystemExit('python -I -B stress_gate.py')
    print(json.dumps(test(),indent=1))
