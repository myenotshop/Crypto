"""Single known pair of fresh levels. No chart inference or trading interface."""
from itertools import product
import json
import sys
if __package__:
    from .reference import enot
else:
    from reference import enot

SPACE = tuple(product(('wick', 'close'), range(1, 6), (1, -1)))
UNKNOWN = ('UNKNOWN', None, None)
WAIT = ('WAIT', None, None)


def read(x, rule):
    """Return first event, bar index and first possible knowledge time, or defer."""
    if type(x) is not dict or set(x) != {'direction', 'upper', 'lower', 'bars'}:
        return UNKNOWN
    direction, high, low, bars = (x[k] for k in ('direction', 'upper', 'lower', 'bars'))
    if (not all(type(i) is int for i in (direction, high, low))
            or abs(direction) != 1 or not high > low > 0
            or type(bars) not in (list, tuple) or not bars):
        return UNKNOWN
    rows = []
    for i, bar in enumerate(bars, 1):
        if type(bar) not in (list, tuple) or len(bar) != 4 or any(type(p) is not int for p in bar):
            return UNKNOWN
        rows.append(dict(stream='SIM/M1', end=i, received=i, final=True, **dict(zip('ohlc', bar))))
    return decide(rows, len(rows), direction, high, low, rule)


def decide(rows, t, direction, high, low, rule):
    """AI02 arrival gate and price checks, followed by the L1 experimental head."""
    snapshot = enot.cut(rows, t, t)
    bars, issues = enot.validate(snapshot, t, t)
    if issues or not bars or not low < bars[0]['o'] < high:
        return UNKNOWN
    if rule is None or tuple(rule) not in SPACE:
        return UNKNOWN
    field, threshold, role = rule
    side = count = known = 0
    last = bars[0]['o']
    for b in bars:
        o, h, l, c = (b[k] for k in 'ohlc')
        known = max(known, b['received'])
        if (o != last or o == c or c in (high, low) or h == high or l == low
                or (h > high and l < low)):
            return UNKNOWN
        last = c
        body = int(c > high) - int(c < low)
        # Never infer expiration, reset or how much of a returning body suffices.
        if side and body != side:
            return UNKNOWN
        side = body
        crossing = body if field == 'close' else int(h > high) - int(l < low)
        if not crossing:
            count = 0
            continue
        count += 1
        if count == threshold:
            return ('CONF' if crossing == role * direction else 'BOS', b['end'], known)
    return WAIT


def fit(cards):
    remaining = list(SPACE)
    sizes = [len(remaining)]
    for card in cards:
        x = dict(direction=card['direction'], upper=110, lower=90, bars=card['bars'])
        remaining = [r for r in remaining if read(x, r)[0] == card['expected']]
        sizes.append(len(remaining))
    return (remaining[0] if len(remaining) == 1 else None), sizes


if __name__ == '__main__':
    with open('rule.json', encoding='utf-8') as f:
        rule = json.load(f)
    for line in sys.stdin:
        print(json.dumps(read(json.loads(line), rule)))
