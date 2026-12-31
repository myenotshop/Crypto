"""One local extreme per side and bar at most. No structural interpretation."""
from itertools import product
from pathlib import Path
import json
import sys

if __package__:
    from ..training34 import structure
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from hq15.training34 import structure

AI = structure.enot
CHOICES = ('ignore', 'allow_equal', 'strict')
SPACE = tuple(product((-1,1), (-1,1), CHOICES, CHOICES))


def accepts(side, quotes, rule):
    a,b,c = quotes
    sign = rule[0 if side == 'h' else 1]
    for value,method in zip((a,c),rule[2:]):
        delta = (b-value)*sign
        if (method == 'strict' and delta <= 0) or (method == 'allow_equal' and delta < 0):
            return False
    return True


def fit(cards):
    pool = list(SPACE)
    trace = [len(pool)]
    for x in cards:
        pool = [r for r in pool if accepts(x['side'],x['quotes'],r) == x['pick']]
        trace.append(len(pool))
    return (pool[0] if len(pool)==1 else None), trace


def read(x, price_rule, local_rule):
    if (type(x)!=dict or set(x)!={'rows','t'} or type(x['t'])!=int or x['t']<1
            or type(x['rows'])!=list):
        return None
    t = x['t']
    rows = AI.cut(x['rows'], t, t)
    bars, issues = AI.validate(rows,t,t)
    if issues:
        return None
    if local_rule == 'old_without_marks':
        return structure.read(dict(x,marks=[]),price_rule)[2]
    if local_rule == 'ai02':
        return sorted([p['start'],s,p['price'],p['confirmed']] for s in 'hl'
                      for p in AI.scan(bars,s,None,True)['groups'] if p['kind']=='pivot')
    if not local_rule or tuple(local_rule) not in SPACE:
        return None
    points = []
    for a,b,c in zip(bars,bars[1:],bars[2:]):
        for s in 'hl':
            if accepts(s,(a[s],b[s],c[s]),local_rule):
                value = structure.price([b[k] for k in 'ohlc'],s,price_rule)
                known = max(v['received'] for v in (a,b,c))
                points.append([b['end'],s,value,known])
    return points


if __name__=='__main__':
    prices, modes = json.loads(sys.stdin.readline())
    for line in sys.stdin:
        x = json.loads(line)
        print(json.dumps([read(x,prices,mode) for mode in modes]))
