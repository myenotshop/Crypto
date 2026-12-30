"""Independent liquidity check. Bound each receivable with integer rounding in both directions."""
import csv
import io
import json
from bisect import insort
from fractions import Fraction as F
from replay import BASE, M, START, MID, END, check, enc, pinned, sha, utc
from fixture import unpack
from review import EVIDENCE

UNIT = 10**12
BUY = 1000*UNIT + 7*UNIT//10

def bounds(xs, delay):
    # Invariant: initial - all accepted costs + all proceeds due strictly before now.
    lower = upper = low_min = hi_min = 11000*UNIT
    receipts = []
    skip = []
    detail = []
    last_due = {}
    accepted = 0
    pending_lower = pending_upper = 0
    for x in sorted(xs,key=lambda x:(x.t,x.symbol)):
        at = x.t+M
        while receipts and receipts[0][0] < at:
            _,a,b = receipts.pop(0)
            lower += a
            upper += b
            pending_lower -= a
            pending_upper -= b
        check(lower <= upper and not lower < BUY <= upper, 'precision insufficient for reservation')
        if last_due.get(x.symbol,-1) >= at:
            skip.append([x.symbol,x.t,'occupied'])
        elif upper < BUY:
            skip.append([x.symbol,x.t,'unavailable'])
            # Receivables only for sales which have occurred by this opening.
            earned = sum(a for u,a,_ in receipts if u-delay*M <= at)
            detail.append([utc(x.t),utc(at),x.symbol,units(lower),units(upper),
                           units(BUY-upper),units(earned),len(receipts)])
        else:
            lower -= BUY
            upper -= BUY
            low_min,hi_min = min(low_min,lower),min(hi_min,upper)
            accepted += 1
            due = x.u+M
            last_due[x.symbol] = due
            a,remainder = divmod(1000*UNIT*x.late,x.entry)
            a -= 7*UNIT//10
            b = a + int(bool(remainder))
            insort(receipts,(due+delay*M,a,b))
            pending_lower += a
            pending_upper += b
    return dict(final=(lower+pending_lower,upper+pending_upper),minimum=(low_min,hi_min),
                entries=accepted,skip=skip,detail=detail)

def units(n):
    return f'{n//UNIT}.{n%UNIT:012d}'

def inside(span, rounded):
    # Decimal reference is rounded once to 8 decimal places.
    a,b = span
    return a-5000 <= F(rounded)*UNIT <= b+5000

def verify():
    cases = json.loads(pinned(BASE/'cases/checks.json',EVIDENCE['cases/checks.json']))
    items,_ = unpack(BASE/'cases',cases)
    reference = json.loads(pinned(BASE/'account.json',EVIDENCE['account.json']))
    csvfile = io.StringIO()
    writer = csv.writer(csvfile,lineterminator='\n')
    writer.writerow(['signal_utc','entry_utc','symbol','free_lower','free_upper',
                     'shortfall_lower','uncredited_lower','open_or_receivable_count'])
    for i,(start,end) in enumerate(((START,MID),(MID,END))):
        xs = [x for x in items if start <= x.t < end]
        for j,delay in enumerate((0,60)):
            book = reference['periods'][i]['book'][j]
            alt = bounds(xs,delay)
            check(book['entries']==alt['entries'] and book['skipped']==len(alt['skip']), 'count mismatch')
            check(sha(enc(alt['skip']).encode())==book['skip_sha256'], 'rejected attempts mismatch')
            check(inside(alt['final'],book['final']) and inside(alt['minimum'],book['min_available']),
                  'decimal outside independent bounds')
            check(len(alt['detail']) == (0 if delay==0 else (45,27)[i]),'skip reasons')
            writer.writerows(alt['detail'])
    return csvfile.getvalue()

if __name__=='__main__':
    print(verify(),end='')

