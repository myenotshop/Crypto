"""HYP01. Offline SIM only. Run with the pinned SCR-005 path6h.py as argument."""
import hashlib
import json
from pathlib import Path
import sys
import types

def load_core(path):
    data = Path(path).read_bytes()
    blob = b'blob %d\0' % len(data) + data
    if hashlib.sha1(blob).hexdigest() != '302ab2a4a377a3fa8e3c7b9cf657e0aa7709aba7':
        raise ValueError('wrong SCR-005 revision')
    mod = types.ModuleType('scr005')
    exec(compile(data, 'path6h.py', 'exec'), mod.__dict__)
    return mod

def classify(core, stream, T):
    # One synthetic instrument. Opening minute, available time, exact OHLCQ.
    m, step = core.MIN, core.M5
    if T % step:
        raise ValueError('unaligned decision')
    left = T - core.REPEAT + step - core.DAY
    rows = {}
    for t, available, row in stream:
        if t < left or t >= T or available > T:
            continue
        if t % m or t in rows or available < t+m:
            return ('UNKNOWN', 'clock_or_duplicate')
        if (not isinstance(row,tuple) or len(row)!=5 or
                any(type(v) is not int for v in row)):
            return ('UNKNOWN','invalid_minute')
        o,h,l,c,q = row
        if not (0 < l <= min(o,c) <= max(o,c) <= h and q >= 0):
            return ('UNKNOWN','invalid_price_or_turnover')
        rows[t] = row
    bars = core.Bars(rows)
    def status(t):
        return core.status_at(bars,t)[0]
    current = status(T)
    if current in core.NO_DATA:
        return ('UNKNOWN',current)
    if current not in core.SIGNALS:
        return ('NONE',current)
    # Never discard prior signals inside the cooldown.
    prev = [(t,status(t)) for t in range(left+core.DAY,T,step)]
    if any(s in core.NO_DATA for _,s in prev):
        return ('UNKNOWN','incomplete_history')
    previous = [t for t,s in prev if s in core.SIGNALS]
    if not previous:
        return ('FIRST','no_raw_signal_in_open_6h')
    p = previous[-1]
    if p == T-step:
        return ('CLUSTER','adjacent_spikes')
    # Extra hypothesis: strict past break, a lull, renewed turnover and direction.
    ref = [rows[t] for t in range(p-13*step,p-step,m)]
    high, low = max(r[1] for r in ref), min(r[2] for r in ref)
    close = rows[p-m][3]
    now, last = rows[T-m][3], rows[T-step-m][3]
    if bars.turnover(T-step,T) <= bars.turnover(T-2*step,T-step):
        return ('REPEAT','no_reacceleration')
    if close > high and now > max(last,high):
        return ('REPEAT','up_after_break')
    if close < low and now < min(last,low):
        return ('REPEAT','down_after_break')
    return ('REPEAT','break_unconfirmed')

def check(core):
    if not __debug__:
        raise RuntimeError('run without -O')
    k, m, u = core, core.MIN, core.UNIT
    T = 2*k.DAY
    def bar(o,c,q):
        return (o*u,max(o,c)*u+u//10,min(o,c)*u-u//10,c*u,q*u)
    def series(pulses=(),side=0,amount=20000):
        # Values are in integer tenths of price units before conversion.
        result = []
        for j in range(-1810,0):
            p = 1000-side*10 if j < -31 else 1000
            q = amount if j>=-5 or any(t-5<=j<t for t in pulses) else 10000
            o = p
            c = 1000 if j==-31 else (1000+side if j==-1 else p)
            if j == -1 and not side:
                c = 1001
            row = bar(o,c,q)
            result.append((T+j*m,T+(j+1)*m,tuple(v//10 for v in row[:4])+(row[4],)))
        return result
    def call(s):
        return classify(k,s,T)
    quiet, repeat = series(), series([-30],1)
    assert quiet[-30:] == repeat[-30:]
    def raw(s):
        return k.status_at(k.Bars({t:r for t,_,r in s}),T)
    assert raw(quiet) == raw(repeat) and raw(quiet)[0]=='narrow_range'
    assert raw(repeat[-1440:]) == raw(quiet)
    assert call(quiet)==('FIRST','no_raw_signal_in_open_6h')
    assert call(repeat)==('REPEAT','up_after_break')
    assert call(series([-30],-1))==('REPEAT','down_after_break')
    assert call(series([-30]))==('REPEAT','break_unconfirmed')
    assert call(series([-5]))[0]=='CLUSTER'
    assert call(series(amount=19999))[0]=='NONE'
    assert call(series([-360]))[0]=='FIRST'
    assert call(series([-355]))[0]=='REPEAT'
    # Earlier retained signal suppresses a raw signal inside the last six hours.
    stamps = [(T+j*m,'narrow_range') for j in (-380,-30,0)]
    assert k.without_repeats(stamps)==[stamps[0],stamps[-1]]
    assert call(series([-380,-30],1))[0]=='REPEAT'
    assert call(quiet[-1795:])[0]=='FIRST'
    assert call(quiet[-1794:])[0]=='UNKNOWN'
    assert call(repeat[-1440:])[0]=='UNKNOWN'
    assert call(quiet[-5:])[0]=='UNKNOWN'
    assert call([])[0]=='UNKNOWN'
    assert call(quiet+[quiet[-80]])[0]=='UNKNOWN'
    for j in (-1795,-355,-31,-1):
        late=repeat.copy()
        t,_,r=late[j]
        late[j]=(t,T+1,r)
        assert call(late)[0]=='UNKNOWN'
        late[j]=(t,t+m,None)
        assert call(late)[0]=='UNKNOWN'
    # Blind perturbations: future minutes cannot affect any branch.
    for s in (quiet,repeat,repeat[-1440:]):
        before=call(s)
        for sign in (-1,1):
            tail=[(T+i*m,T+(i+1)*m,bar(100,100+sign*50,10**8)) for i in range(60)]
            assert call(s+tail)==before
    # Same turnover over 24 h and same last 6 h of price. Only one prior
    # volume pulse moves from outside to inside the six-hour window.
    outside, inside = series([-380]), series([-30])
    assert sum(x[2][4] for x in outside[-1440:])==sum(x[2][4] for x in inside[-1440:])
    assert outside[-30:]==inside[-30:]
    assert all(x[2][:4]==y[2][:4] for x,y in zip(outside,inside))
    assert call(outside)[0]=='FIRST' and call(inside)==('REPEAT','break_unconfirmed')
    # Unavailable and invalid past observations are neither negative nor zero.
    empty=quiet.copy()
    for j in range(-150,-90):
        t,a,r=empty[j]
        empty[j]=(t,a,r[:4]+(0,))
    assert call(empty)[0]=='UNKNOWN'
    assert call(list(reversed(repeat)))==call(repeat)
    # Every previous time individually; drop its last minute as a negative control.
    for j in range(-355,0,5):
        s=series([j])
        assert call(s)[0]==('CLUSTER' if j==-5 else 'REPEAT')
        del s[j-1]
        assert call(s)[0]=='UNKNOWN'
    print(json.dumps(dict(raw=raw(quiet)[0],first=call(quiet),again=call(repeat),
                          no_prehistory=call(repeat[-1440:]),slots=71,gaps=71,
                          changed_futures=6),sort_keys=True))

if __name__=='__main__':
    check(load_core(sys.argv[1]))
