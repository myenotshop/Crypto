"""Independent checks of selected signal rows. Bars are (open_ms,O,H,L,C,V).
s = 0-based index of signal candle (not first entry). Only closed bars are used.
"""
from math import isclose

def atr_at(rows):
    """Return ATR on last fully closed quarter-hour at each M5 close."""
    last = prev = None
    warm = []
    out = []
    for i, (ts,o,h,l,c,v) in enumerate(rows):
        assert ts == rows[0][0]+i*300000 and rows[0][0]%900000==0
        assert 0<l<=min(o,c)<=max(o,c)<=h and v>=0
        if i%3==2:
            hi = max(r[2] for r in rows[i-2:i+1])
            lo = min(r[3] for r in rows[i-2:i+1])
            span = hi-lo if prev is None else max(hi,prev)-min(lo,prev)
            prev=c
            if last is None:
                warm.append(span)
                if len(warm)==14:
                    last=sum(warm)/14
            else:
                last += (span-last)/14
        out.append(last)
    return out

def check_level(rows, atr, p, q, s, d):
    """p, q are the first M5 indices of the two M15 pivots."""
    assert p%3==q%3==0 and p>=6 and 12<=q-p<=288
    assert q+8<s<=q+8+288 and d in (1,-1)
    extreme=lambda j:max(d*r[2 if d==1 else 3] for r in rows[j:j+3])
    for j in (p,q):
        assert all(extreme(j)>extreme(j+k) for k in (-6,-3,3,6))
    a=atr[p+8]
    center=extreme(p)
    assert a and abs(extreme(q)-center)<=a/5+1e-9
    threshold=center+a/5
    assert all(d*r[4]<=threshold+1e-9 for r in rows[p:s])
    assert d*rows[s][4]>threshold
    return d*center,a

def match(rows,atr,s,blocked):
    """blocked is a set of excluded M5 indices based only on prior signals."""
    def features(k):
        _,_,h,l,c,_=rows[k]
        return (atr[k]/c,c/rows[k-12][4]-1,(h-l)/c)
    f=features(s)
    hour=(s+1)//12
    def key(j):
        return sum(abs(x-y) for x,y in zip(features(j),f)),-j
    pool=[k for day in range(1,15) for k in range((hour-24*day)*12-1,(hour-24*day)*12+11)
          if k>=41 and k not in blocked]
    return min(pool,key=key,default=None)

def settle(rows,s,center,a,d,arm,goal,minutes=None):
    """Return None for no trade. Evaluate chronological barrier hits on a signed axis."""
    low=d*center-a/5
    high=d*center+a/5
    stop=d*center-3*a/10
    i=s+1
    if arm=='B':
        for j in range(s+1,s+13):
            _,o,h,l,c,_=rows[j]
            if d*c<low: return None
            if d*c>high and min(d*l,d*h)<=high:
                i=j+1
                break
        else: return None
    entry=rows[i][1]
    if d*entry<=stop: return None
    risk=d*entry-stop
    target=d*entry+(entry*0.03 if goal=='3%' else 2*risk)
    def hit(row):
        ts,o,h,l,c,v=row
        if d*o<=stop: return d*o,'stop'
        if d*o>=target: return target,'goal'
        down=min(d*l,d*h)<=stop
        up=max(d*l,d*h)>=target
        if down and up: return stop,'ambiguous'
        if down: return stop,'stop'
        if up: return target,'goal'
    for j in range(i,i+72):
        row=rows[j]
        r=hit(row)
        if r is None: continue
        if r[1]=='ambiguous' and minutes:
            finer=[minutes.get(row[0]+k*60000) for k in range(5)]
            if all(finer):
                r=next(hit(bar) for bar in finer if hit(bar))
        signed,why=r
        break
    else: signed,why=d*rows[i+71][4],'timeout'
    exit_price=d*signed
    fee=(entry+exit_price)*7/10000
    return i,entry,d*stop,d*target,exit_price,fee/risk,100*(signed-d*entry-fee)/entry,why

def self_test():
    from cases import CASES,fixture,expected
    n=0
    for name in CASES:
        for d in (1,-1):
            rows=fixture(name,d)
            atr=atr_at(rows)
            if CASES[name][0] is None:
                try: check_level(rows,atr,60,69 if name=='early' else 72,81,d)
                except AssertionError: pass
                else: raise AssertionError(name)
            else:
                assert check_level(rows,atr,60,72,81,d)==(100,2)
            for arm in 'AB':
                for goal in ('3%','2R'):
                    want=expected(name,d,arm,goal)
                    got=settle(rows,81,100,2,d,arm,goal) if CASES[name][0] else None
                    if want is None: assert got is None
                    else:
                        assert all(isclose(x,y,abs_tol=1e-9) for x,y in zip(want[:-1],got[:-1])),(name,want,got)
                        assert got[-1]==('stop' if name=='gap' else want[-1])
                    n+=1
    print('Independent examples:',n)


def detail_test():
    from cases import fixture
    for d in (1,-1):
        rows=fixture('both',d)
        ts=rows[84][0]
        def minute(i,o,h,l,c):
            values=[100+d*(v-100) for v in (o,h,l,c)]
            return ts+i*60000,values[0],max(values),min(values),values[-1],2
        bars={bar[0]:bar for bar in [minute(0,100.6,105,100,104),minute(1,104,104,98,99),
                                     minute(2,99,101,99,100),minute(3,100,101,100,100),
                                     minute(4,100,101,100,100.6)]}
        assert settle(rows,81,100,2,d,'A','3%',bars)[-1]=='goal'
        bars[ts]=minute(0,100.6,101,98,100)
        bars[ts+60000]=minute(1,100,105,99,100)
        assert settle(rows,81,100,2,d,'A','3%',bars)[-1]=='stop'
        del bars[ts+120000]
        assert settle(rows,81,100,2,d,'A','3%',bars)[-1]=='ambiguous'
    flat=[(k*300000,100,101,99,100,1) for k in range(17*288)]
    a=atr_at(flat)
    s=16*288-1
    latest=s-288+11
    assert match(flat,a,s,set())==latest
    assert match(flat,a,s,{latest})==latest-1
    assert match(flat,a,s,set(range(15*288-1,15*288+11)))==s-288*2+11
    assert match(flat,a,s,set(range(s))) is None
    print('Minute path, missing data and control tie checks passed')



def enumerate_zones(rows,atr,d):
    """Offline audit only. Enumerate pivot pairs then apply precedence at confirmations.
    Unlike the live scanner this assigns a validity interval to every pivot by
    looking for its first breach across the entire allowed historical window.
    Future endpoints are used only for interval membership and comparison.
    """
    size=len(rows)
    extremes=[max(d*r[2 if d==1 else 3] for r in rows[k:k+3]) for k in range(0,size-2,3)]
    pivots=[3*j for j in range(2,len(extremes)-2)
            if all(extremes[j]>extremes[j+i] for i in (-2,-1,1,2))]
    borders={}
    for p in pivots:
        a=atr[p+8]
        if not a: continue
        center=extremes[p//3]
        lo,hi=center-a/5,center+a/5
        beyond=next((k for k in range(p,min(p+585,size)) if d*rows[k][4]>hi),size)
        borders[p]=(lo,hi,beyond)
    pairs={q: [p for p,(lo,hi,end) in borders.items()
               if 12<=q-p<=288 and lo<=extremes[q//3]<=hi and end>q+8] for q in pivots}
    used=set()
    intervals=[]
    signals=[]
    for q in pivots:
        t=q+8
        alive=[(l,h) for l,h,end in intervals if t<end]
        if any(l<=extremes[q//3]<=h for l,h in alive):
            used.add(q)
            continue
        eligible=[p for p in pairs[q] if p not in used]
        used.update(eligible)
        for p in eligible:
            l,h,end=borders[p]
            if any(l<=y and h>=x for x,y in alive): continue
            used.add(q)
            intervals.append((l,h,min(t+288,end)))
            if end<=t+288 and end<size: signals.append((end,p,q))
            break
    return sorted(signals)


if __name__=='__main__':
    self_test()
    detail_test()
