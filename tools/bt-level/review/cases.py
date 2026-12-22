"""BT-LEVEL-01. Synthetic OHLCV and expected results, independent of implementation.
Indices are zero-based M5 OPEN timestamps relative to 2025-01-17 00:00 UTC.
Bar 81 closes at open 82. Pivots on M15 indices 20 and 24. Every TR through
bar 80 is exactly 2, hence ATR=2. No exchange connection or account required.
"""
from fractions import Fraction as F
from datetime import datetime, timezone
import csv, sys

START = int(datetime(2025,1,17,tzinfo=timezone.utc).timestamp()*1000)
# Case, entry indices (None = no trade), exit reasons for the two arms.
CASES = {
    'touch':    (82,83,'goal','goal'),
    'last':     (82,94,'goal','goal'),
    'late':     (82,None,'goal',None),
    'cancel':   (82,None,'stop',None),
    'both':     (82,83,'ambiguous','ambiguous'),
    'gap':      (82,83,'gap','gap'),
    'timeout':  (82,83,'timeout','timeout'),
    'equal':    (None,None,None,None),
    'unready':  (None,None,None,None),
    'early':    (None,None,None,None),
}

def fixture(case, direction=1):
    assert case in CASES and direction in (-1,1)
    bars = [(98.5,99,97,98.5,10)]*180
    for k in (20,23 if case=='early' else 24):
        bars[3*k:3*k+3] = [(98.5,100,98,98.5,10)]*3
    if case=='unready': bars[79] = (98.5,100.7,98,100.6,10)
    if case=='equal':
        bars[81]=(98.5,100.6,98,100.4,30)
        bars[82:]=[(100,100.4,99.7,100,10)]*98
    else:
        bars[81]=(98.5,100.8,98,100.6,30)
        bars[82:]=[(100.6,100.9,100.5,100.6,10)]*98
        i = {'last':93,'late':94,'cancel':83}.get(case,82)
        bars[i]=(100.6,101,100.4,100.5,10)
        bars[i+1]=(100.5,100.9,100.5,100.6,10)
        if case=='cancel':
            bars[82]=(100.6,100.7,99.45,99.5,10)
            bars[84]=(100.5,100.6,99.3,99.4,10)
        if case=='gap': bars[84]=(99,99.1,98.7,99,10)
        if case=='both': bars[84]=(100.6,105,98,100.6,10)
        if case in ('touch','last','late','early','unready'):
            bars[i+2]=(100.6,105,100.5,104,10)
        if case=='timeout':
            bars[153]=(100.6,101.2,100.5,101,10)
            bars[154]=(101,102,100.5,101.5,10)
            bars[155]=(101.5,105,100.5,104,10)
    if direction<0:
        bars=[tuple(round(200-x,5) for x in (o,l,h,c))+(v,) for o,h,l,c,v in bars]
    return [(START+i*300000,*bar) for i,bar in enumerate(bars)]

def expected(case,d,arm,goal):
    a,b,xa,xb=CASES[case]
    i,kind=(a,xa) if arm=='A' else (b,xb)
    if i is None: return None
    e=100+d*(F('0.6') if arm=='A' else F('0.5'))
    stop=100-d*F('0.6')
    target=e+d*(e*F('0.03') if goal=='3%' else 2*abs(e-stop))
    price={'goal':target,'stop':stop,'ambiguous':stop,'gap':100-d,
           'timeout':100+d*(1 if arm=='A' else F('1.5'))}[kind]
    cost=F('0.0007')*(e+price)
    net=100*(d*(price-e)-cost)/e
    return i, float(e),float(stop),float(target),float(price),float(cost/abs(e-stop)),float(net),kind

if __name__=='__main__':
    writer=csv.writer(sys.stdout)
    writer.writerow('case side arm goal index E stop target X cost_R net_pct outcome'.split())
    for name in CASES:
        for d in (1,-1):
            data=fixture(name,d)
            assert all(l<=min(o,c)<=max(o,c)<=h and v>=0 for t,o,h,l,c,v in data)
            if name!='unready':
                assert all(max(r[2] for r in data[k:k+3])-min(r[3] for r in data[k:k+3])==2 for k in range(0,81,3))
            for arm in 'AB':
                for goal in ('3%','2R'):
                    result=expected(name,d,arm,goal)
                    writer.writerow([name,d,arm,goal,*(result or ['']*8)])
