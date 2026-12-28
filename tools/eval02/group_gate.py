"""Synthetic replay only. No caller-supplied arrays, B, seeds or law flags."""
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent
PINS = {
    'eval02.py':'9e392a5d3a3aa5e41e5862fa0731d13dedda25b2fd8e90d905bfb741d648f050',
    'v2.py':'053235c08652554d4bc7cdfa7369d19a32289fae91ce38a341fc90bfb92810b9',
    'v5.py':'6b5fc75145ce8493a8ed9761b9023de17c451a24b98892531d9b7c50648c28d3',
    'v6.py':'cb61d69ab2c5f8389baf270ea0eb5f54343b1bf877b1b818f4eea26f97a80825',
}
for name,pin in PINS.items():
    if sha256((ROOT/name).read_bytes()).hexdigest()!=pin:
        raise ValueError('unverified generator or method')
sys.path.insert(0,str(ROOT))
import v5
import v6


class Unverified(ValueError):
    pass


def replay(method, world, fixture):
    if type(method) is not int or method not in (5,6):
        raise Unverified('unknown test')
    if type(world) is not str or world not in ('review','missing'):
        raise Unverified('unregistered scenario')
    if type(fixture) is not str or fixture!='aligned6':
        raise Unverified('unproven six-period partition')
    # Only the known fixture can be constructed here. No independent
    # declaration of a shorter judging interval and no input path.
    size,n,seed = (100,1200,729) if method==5 else (50,8640,728)
    rng = np.random.default_rng([seed,6,len(world)])
    result = []
    for _ in range(2000//size):
        x,g=v5.fixture(rng,world,6,(size,n))
        code = v5._check(x,g,(6,))[0] if method==5 else v6._score(x,g,6)[0]
        result.append(code)
    return np.concatenate(result)


if __name__=='__main__':
    if not __debug__ or not sys.flags.isolated or len(sys.argv)!=1:
        raise SystemExit('python -I -B group_gate.py')
    for method in (5,6):
        for name in ('missing','review'):
            print(method,name,np.bincount(replay(method,name,'aligned6'),minlength=4))
