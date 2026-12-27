"""Offline five-minute measurement only. No inference of order ownership or trading."""
from dataclasses import dataclass
from math import isfinite
from statistics import median, fmean

MINUTE = 60_000

@dataclass(frozen=True)
class Minute:
    start_ms: int
    available_ms: int
    open: float
    high: float
    low: float
    close: float
    buy_quote: float
    sell_quote: float

def measure(history, event_ms, asof_ms):
    """Single candidate, UTC epoch ms. Caller enforces spacing between distinct events."""
    if event_ms % MINUTE or asof_ms < event_ms + 5 * MINUTE:
        raise ValueError("not_yet_closed")
    bars = []
    for k in range(-1440, 5):
        stamp = event_ms + k * MINUTE
        b = history.get(stamp)
        if not b or b.start_ms != stamp:
            raise ValueError("minute_gap")
        if not (stamp + MINUTE <= b.available_ms <= asof_ms):
            raise ValueError("unavailable")
        if not all(type(v) in (int,float) and isfinite(v) for v in (
                b.open,b.high,b.low,b.close,b.buy_quote,b.sell_quote)):
            raise ValueError("bad_data")
        if not (0 < b.low <= min(b.open,b.close) <= max(b.open,b.close) <= b.high
                and min(b.buy_quote,b.sell_quote)>=0 and isfinite(b.buy_quote+b.sell_quote)):
            raise ValueError("bad_data")
        bars.append(b)
    past, seq = bars[:-5],bars[-5:]
    hi,lo=max(b.high for b in past[:-60]),min(b.low for b in past[:-60])
    up = seq[0].high > hi and all(b.high <= hi for b in past[-60:])
    down = seq[0].low < lo and all(b.low >= lo for b in past[-60:])
    if up == down:
        raise ValueError("both" if up else "no_break")
    side,level = (1,hi) if up else (-1,lo)
    volume = median(b.buy_quote+b.sell_quote for b in past)
    hours = [past[j:j+60] for j in range(0,1440,60)]
    span = fmean(max(b.high for b in h)-min(b.low for b in h) for h in hours)
    if not (span > 0 and volume > 0):
        raise ValueError("no_scale")
    def block(rows):
        d=side*(rows[-1].close-rows[0].open)/span
        buy=sum(b.buy_quote for b in rows)/volume
        sell=sum(b.sell_quote for b in rows)/volume
        q,c=(buy,sell) if up else (sell,buy)
        if not all(map(isfinite,(d,q,c))):
            raise ValueError("bad_scale")
        return dict(d=d,q=q,c=c)
    first,mid,last=block(seq[:2]),block(seq[2:3]),block(seq[3:])
    q1,q2=first['q'],last['q']
    refusal = "thin" if min(q1,q2)<1 else (
        None if .8 <= q2/q1 <= 1.25 else "different_flow")
    z = None if refusal else first["d"]/q1-last["d"]/q2
    edge=max(b.high for b in seq) if up else min(b.low for b in seq)
    return dict(event_ms=event_ms,asof_ms=asof_ms,available_ms=max(b.available_ms for b in bars),
                side=side,level=level,span=span,volume=volume,depth=side*(edge-level)/span,
                close=side*(seq[-1].close-level)/span,returned=side*(seq[-1].close-level)<0,
                first=first,mid=mid,last=last,z=z,refusal=refusal)
