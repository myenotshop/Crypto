"""Enot. Standalone synthetic checks, no market data, I/O, orders or API calls."""
from functools import cache
from itertools import permutations
from math import comb
from random import Random
import json

N, SIZE, SEED = 2000, 64, 29122026
WORLDS = {"drift": (3, 0, 0), "timing": (3, 16, 0),
          "adverse": (3, -16, 0), "reversal": (3, 16, -16), "noise": (0, 0, 0)}

@cache
def sign(pos, neg):
    """Exact two-sided sign test at 0.005. Ties excluded, all ties inconclusive."""
    n = pos + neg
    tail = sum(comb(n, k) for k in range(min(pos, neg)+1))
    if n == 0 or 400 * tail > 2**n:
        return 0
    return 1 if pos > neg else -1

def verdict(rows):
    # One independent family must have one entry. Missing pairs remain open.
    ids = [i for i, _ in rows]
    if len(ids) != SIZE or len(set(ids)) != SIZE or any(x is None for _, x in rows):
        return None
    return sign(sum(x > 0 for _, x in rows), sum(x < 0 for _, x in rows))

def net2(x, offset, side):
    # Twice the result for full and half exits. Prices are additive integer ticks.
    early = x[offset] + x[offset+1]
    late = x[offset+2] + x[offset+3]
    return 2 * side * (early + late) - 8, side * (2 * early + late) - 10

def schedule():
    rng = Random(SEED)
    return [[(rng.choice((1, 2)), rng.choice((-1, 1))) for _ in range(SIZE)]
            for _ in range(N)]

def run():
    plan = schedule()
    rng = Random(SEED+1)
    keys = ("vs_zero", "timing", "exit", "interaction", "direction")
    out = {w:{k:[0,0,0] for k in keys} for w in WORLDS}
    for trial in plan:
        noise = [[rng.choice((-4, 4)) for _ in range(8)] for _ in trial]
        for w, (mu, first, third) in WORLDS.items():
            data = []
            for (lag, direction), shocks in zip(trial, noise):
                x = [v+mu for v in shocks]
                x[0] += first
                x[2] += third
                f,p = net2(x,0,1)
                g,q = net2(x,lag,1)
                h,_ = net2(x,0,direction)
                data.append((f, f-g, p-f, (p-f)-(q-g), f-h))
            for k,values in zip(keys,zip(*data)):
                s = verdict(list(enumerate(values)))
                out[w][k][s+1] += 1
    return out

def replay(order, confirmed=False):
    # A specification model of durable intent before send. No exchange assumed.
    log = [('intent','K1'),('sent','K1')]
    if confirmed:
        log.append(('confirmed','K1'))
    log.append(('lost_link',None))
    # Frozen view before later information. Do not infer fills from prices.
    view = tuple(log)
    for kind in order:
        if kind == 'restart':
            log = json.loads(json.dumps(log))
            log = [tuple(r) for r in log]
        elif kind == 'repeat':
            if ('intent','K1') not in log:
                log.append(('sent','K1'))
            else:
                log.append(('already_recorded','K1'))
        elif kind == 'late':
            log.append(('price_touched', '97.9'))
        else:
            raise ValueError(kind)
    return view, tuple(log), 'unreconciled'

def checks():
    assert sign(0,0)==0 and sign(8,0)==0 and sign(9,0)==1 and sign(0,9)==-1
    known = list(enumerate([1]*SIZE))
    assert verdict(known)==1 and verdict(known[:-1]) is None
    assert verdict(known[:-1]+[(63,None)]) is None
    assert verdict(known[:-1]+[(0,1)]) is None
    for p in range(7):
        for a in [0,1,2]:
            if a+4 <= p:
                assert net2([1]*p+[999]*(8-p),a,1) == net2([1]*8,a,1)
    assert net2([3]*8,0,1)==(16,8)
    assert net2([3]*8,0,-1)==(-32,-28)
    num = 0
    for confirmed in (False,True):
        for perm in permutations(('restart','repeat','late')):
            baseline = replay([k for k in perm if k!='late'],confirmed)
            v,l,s = replay(perm,confirmed)
            assert v == baseline[0] == l[:len(v)]
            assert l.count(('sent','K1'))==1 and l.count(('already_recorded','K1'))==1
            assert s == baseline[2] == 'unreconciled'
            assert ('price_touched','97.9') in l and ('price_touched','97.9') not in v
            assert not any(k in ('stop_fill','target_fill') for k,_ in l)
            num += 1
    return num

if __name__ == "__main__":
    assert __debug__, "Run without -O"
    num = checks()
    results = run()
    print(json.dumps(dict(seed=SEED,series=N,episodes=SIZE,order=['negative','inconclusive','positive'],
                          restart_permutations=num,worlds=results),indent=2))
