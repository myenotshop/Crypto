"""Enot AI02. Local, deterministic candle reader. Synthetic ticks/minutes only."""
from itertools import accumulate, groupby
import json
import sys

VERSION = '1.1'
FIELDS = {'stream','end','received','final','o','h','l','c'}


def cut(rows, t, length):
    """Arrival gate. Undated packets must be quarantined outside this snapshot."""
    if not all(type(i) is int and i > 0 for i in (t, length)):
        raise ValueError('bad clock')
    return sorted((r for r in rows if type(r) is dict
                   and type(r.get('received')) is int and r['received'] <= t),
                  key=lambda r: json.dumps(r, sort_keys=True))


def validate(rows, t, length):
    slots = {}
    issues = []
    for r in rows:
        k = r.get('end')
        if set(r) != FIELDS or type(k) is not int or not 1 <= k <= length:
            issues.append(['schema', k])
        elif r['stream'] != 'SIM/M1' or type(r['final']) is not bool:
            issues.append(['source_or_flag', k])
        elif not r['final']:
            continue
        elif r['received'] < k or k > t:
            issues.append(['early_final', k])
        elif any(type(r[x]) is not int for x in 'ohlc') or not (
                0 < r['l'] <= min(r['o'], r['c']) <= max(r['o'], r['c']) <= r['h']):
            issues.append(['price', k])
        elif k in slots:
            issues.append(['duplicate', k])
        else:
            slots[k] = r
    need = range(1, min(t, length)+1)
    missing = [k for k in need if k not in slots]
    if missing:
        issues.append(['missing', missing])
    return [slots[k] for k in sorted(slots)], issues


def scan(bars, field, tol, shelf):
    # Mirror lows so both sides use the same strict inequality.
    sign = 1 if field == 'h' else -1
    x = [sign * b[field] for b in bars]
    # Only the visible prefix reaches scan. Lookup of a later breach is
    # retrospective within that prefix. Never move confirmation back in time.
    received = list(accumulate((bar['received'] for bar in bars), max))
    above = [None] * len(x)
    pending_levels = []
    for pos, value in enumerate(x):
        while pending_levels and x[pending_levels[-1]] < value:
            above[pending_levels.pop()] = pos
        pending_levels.append(pos)
    groups = []
    comparisons = []
    anchor = None
    for price, indices in groupby(range(len(x)), key=x.__getitem__):
        seq = list(indices)
        i, j = seq[0], seq[-1]
        if i == 0 or j+1 == len(x) or price <= max(x[i-1], x[j+1]):
            continue
        flat = i != j
        if flat and not shelf:
            continue
        groups.append(dict(start=i+1, end=j+1, price=price*sign,
                           kind='flat' if flat else 'pivot',
                           confirmed=max(b['received'] for b in bars[i-1:j+2])))
        if anchor is not None:
            a = anchor
            diff = price-x[a]
            breach = above[a]
            status = 'shelf_candidate' if flat else 'pair'
            if tol is None:
                status = 'unknown_tolerance'
            elif breach is not None and breach <= j+1:
                status = 'crossed'
            elif abs(diff) > tol:
                status = 'outside'
            elif breach is not None:
                status = 'breached_later'
            comparisons.append(dict(first=a+1, second=i+1, last=j+1,
                delta_ticks=sign*diff, kind='flat' if flat else 'pivot',
                known=received[j+1], state=status,
                breach=None if breach is None else dict(slot=breach+1,
                    price=sign*x[breach], known=received[breach])))
        if not flat:
            anchor = i
    # A right neighbour is needed to confirm a pivot, not to observe a breach.
    edge = None
    pending = False
    if anchor is not None:
        b = above[anchor]
        if b is not None:
            edge = dict(first=anchor+1, slot=b+1, price=sign*x[b],
                        known=received[b])
        elif x[-1] >= x[-2]:
            pending = True
    return dict(groups=groups, comparisons=comparisons, pending=pending,
                latest_anchor_breach=edge)


def decide(rows, t, length, tolerance=None, shelf=True):
    rows = cut(rows, t, length)
    if type(shelf) is not bool:
        return dict(version=VERSION, t=t, tolerance=None, sides={}, action='abstain',
                    issues=[['shelf_flag', None]])
    bars, issues = validate(rows,t,length)
    tol = tolerance if type(tolerance) is int and tolerance >= 0 else None
    out = dict(version=VERSION, t=t, tolerance=tol, issues=issues, sides={})
    if issues:
        return dict(out, action='abstain')
    out['complete_at'] = max(b['received'] for b in bars)
    for field in 'hl':
        out['sides'][field] = scan(bars,field,tol,shelf)
    states = {item['state'] for s in out['sides'].values() for item in s['comparisons']}
    if tol is None:
        out['issues'].append(['tolerance',None])
        action = 'abstain'
    elif 'pair' in states:
        action = 'mark'
    elif 'shelf_candidate' in states:
        action = 'candidate'
    elif len(bars)<3 or any(s['pending'] for s in out['sides'].values()):
        action = 'wait'
    else:
        action = 'no_match'
    return dict(out,action=action)


if __name__ == '__main__':
    # No episode ID, expected labels, history, advisor or data after T.
    print(json.dumps(decide(**json.load(sys.stdin)), sort_keys=True))
