"""Independent controls on registry metadata and synthetic inputs, no downloads.
Pass the tools directory containing eval01..03 at the recorded revision.
"""
import csv
import json
import math
import re
import sys
from collections import Counter
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.stats import binom

tools = Path(sys.argv[1]).resolve()
folder = tools / 'eval01'
sys.path[:0] = [str(folder), str(tools / 'eval02')]
import seen
import known as known2
import volume

if not __debug__:
    raise RuntimeError('Use python3 -B, without -O')
with (folder/'registry.csv').open(encoding='utf8', newline='') as f:
    table = list(csv.DictReader(f))
lists = json.loads((folder/'lists.json').read_text(encoding='utf8'))
assert len(table) == len({r['id'] for r in table}) == 84
print('EVAL01',len(table),dict(Counter(r['level'] for r in table)))
assert all(x['source'] for x in table)
rows = seen.load()
assert len(rows) == len(table)
for key in ['used','p81','p82','l2_study','l2_exam','l2_retake']:
    print(key,'raw',len(lists[key]),'canonical',len(set(map(seen.plain,lists[key]))))
for key,expect in [('p81',['LUNC','POL']),('p82',['BOB','RENDER'])]:
    assert not set(lists[key]) & set(lists['used'])
    hit = sorted(set(map(seen.plain,lists[key])) & set(map(seen.plain,lists['used'])))
    assert hit == expect
    print('used x',key,'intersection after normalization',hit)
for a,b in [('L1-USED','L1-81'),('L1-KNOWN25','L1-82'),('HQ-ZEC-DEV','BT-LEVEL-02'),('HQ-ZEC-TEST','BT-LEVEL-02')]:
    print(a,b,seen.overlap(rows,a,b))

# The wildcard entry is deliberately conservative. It is not proof of candle use.
for month in range(1,13):
    left = f'2026-{month:02}-01'
    right = f'2026-{month+1:02}-01' if month<12 else '2027-01-01'
    assert any(x['symbols']=='*' and x['level']=='исход' and x['start'] and x['end']
               and x['start'] < right and x['end'] > left for x in table)
print('All 12 months in 2026 overlap wildcard outcomes')

def record(base):
    return [dict(id='sample',coins={seen.plain(base)},level='цена',
                 a=seen.when('2024-01-01'),b=seen.when('2024-01-02'))]

def ask(base,sym,day='2024-01-01'):
    d = date.fromisoformat(day)
    out = seen.ask(record(base),sym,day,str(d+timedelta(days=1)),now='2027-01-04')
    assert not out['clean']
    return out['verdict']

count = 0
for a,b in [('MATIC','POL'),('RNDR','RENDER'),('LUNA','LUNC'),('1000PEPE','PEPE'),('1INCH','1INCH')]:
    for u,v in [(a,b),(b,a)]:
        for quote in ['','usdt','/usdc','-usdt.p']:
            assert ask(u,' '+v.lower()+quote+' ') == 'видели'
            count += 1
assert [ask('BTC','BTC',x) for x in ('2023-12-31','2024-01-02','2024-01-31','2024-02-01')] == ['видели соседнее']*3+['нет записи']
assert seen.ask([dict(record('BTC')[0],a=None)],'BTC','2024-01-01','2024-01-02')['verdict'].startswith('возможно')
assert seen.ask(rows,'BTC','2027-01-01','2027-01-02',now='2027-01-02')['verdict']=='реестр устарел'
for r in rows:
    if r['a'] and r['b'] and r['coins']:
        for sym in r['coins']:
            out = seen.ask(rows,sym+'USDT',r['start'],r['end'])
            assert not out['clean'] and r in [x for x,_ in out['seen']]
print('Alias checks',count,'gap boundaries, vague date, stale registry and named records OK')
for ticker in ('/USDT','B/T/C/USDT','ETHBTC','1M1INCHUSDT'):
    print('Parser accepts',ticker,'as',seen.coin(ticker))
print('Synthetic 1M1INCH vs 1INCH',ask('1INCH','1M1INCHUSDT'),'clean=False')

for n in (58,59):
    exact = 1-.05**(1/n)
    assert math.isclose(known2.upper(0,n),exact)
    print('EVAL02 zero in',n,'upper',round(exact,7))
print('9 versions',1-.95**9,'no rare loss',.99**100,'Azuma',math.ceil(2*math.log(20)/.01))
# Deterministic wins for m >= 1100. This lies within the search's default limit.
sample = np.array([math.expm1(math.log(20)/1099.5)])
def wins(x):
    return volume.bet_wins(x,1)
assert not wins(np.repeat(sample,1099)[None,:])[0]
assert wins(np.repeat(sample,1100)[None,:])[0]
cap = int(100*volume.YEAR)
got = volume.shortest(sample,wins)
assert got is None and cap>=1100
print('OBSERVED shortest returned',got,'instead of 1100, cap',cap)

# Reconstruct the two monotone thresholds by direct products in extended range,
# then evaluate exact binomial tails without calling EVAL03's answers() or pmf().
from decimal import Decimal as D, localcontext
def threshold(n,positive):
    with localcontext() as c:
        c.prec=42
        def reaches(k):
            w=D(0)
            for s in map(D,('.005','.01','.02','.05','.1','.2')):
                win,lose=(1+2*s,1-s) if positive else (1-D('1.9')*s,1+D('1.1')*s)
                w+=win**k*lose**(n-k)
            return w>=6*(40 if positive else 20)
        low,high=0,n
        while high-low>1:
            m=(low+high)//2
            if reaches(m)==positive: high=m
            else: low=m
        return high if positive else low

lines=(tools/'eval03'/'known.txt').read_text(encoding='utf8').splitlines()
tested=0
for n in (500,2000,5000):
    lo,hi=threshold(n,True),threshold(n,False)
    print('EVAL03 n',n,'yes from',lo,'below through',hi)
    for mu in (-.1,0,.05,.1,.2):
        p=(1+mu)/3
        answer=[f'{x:.2%}' for x in (binom.sf(lo-1,n,p),binom.cdf(hi,n,p))]
        assert re.findall(r'[0-9]+\.[0-9]+%',lines[tested])==answer
        tested+=1
for i in (1,2,3,10):
    need=20*i*(i+1)
    assert sum(Fraction(1,20*j*(j+1)) for j in range(1,i+1))==Fraction(i,20*(i+1))
    assert f'экзамен {i}: порог {need},' in '\n'.join(lines)
print('EVAL03 matched',tested*2,'rounded tails and 4 thresholds')
