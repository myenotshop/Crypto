"""Open single-window practice for two preapproved highs and lows."""
import json
import sys
from itertools import product
if __package__:
    from ..training.reference import enot
else:
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from training.reference import enot

SPACE = tuple(product(('body', 'wick'), ('body', 'wick'), ('h', 'l', 'both'), (-1, 1)))


def price(candle, side, rule):
    o, h, l, c = candle
    if side == 'h':
        return h if rule[0] == 'wick' else max(o, c)
    return l if rule[1] == 'wick' else min(o, c)


def trend(h, l, rule):
    if len(h) != 2 or len(l) != 2:
        return 'UNKNOWN'
    signs = {side: (b > a) - (b < a) for side, (a, b) in zip('hl', (h, l))}
    if rule[2] == 'both':
        sign = signs['h'] if signs['h'] == signs['l'] else 0
    else:
        sign = signs[rule[2]]
    return {-1: 'DOWN', 0: 'UNKNOWN', 1: 'UP'}[sign * rule[3]]


def fit(cards):
    options = list(SPACE)
    trace = [len(options)]
    for x in cards:
        if 'point' in x:
            options = [r for r in options if price(x['bar'], x['point'], r) == x['price']]
        else:
            options = [r for r in options if trend(x['h'], x['l'], r) == x['direction']]
        trace.append(len(options))
    return options[0] if len(options) == 1 else None, trace


def read(x, rule):
    empty = ['UNKNOWN', None, []]
    if (not rule or tuple(rule) not in SPACE or type(x) is not dict or
            set(x) != {'t', 'rows', 'marks'} or type(x['t']) is not int or x['t'] < 1
            or type(x['rows']) is not list or type(x['marks']) is not list):
        return empty
    t = x['t']
    bars, issues = enot.validate(enot.cut(x['rows'], t, t), t, t)
    if issues:
        return empty
    pivots = {(p['start'], side): p['confirmed'] for side in 'hl'
              for p in enot.scan(bars, side, None, True)['groups'] if p['kind'] == 'pivot'}
    prices = {'h': [], 'l': []}
    points = []
    seen = set()
    for m in x['marks']:
        if type(m) is not list or len(m) != 3 or type(m[2]) is not int:
            return empty
        i, side, when = m
        if when > t:
            continue
        if (type(i) is not int or i < 1 or i > when or side not in ('h', 'l')
                or i in seen or len(seen) >= 4):
            return empty
        seen.add(i)
        # A local pivot alone is never structural. Both confirmations are required.
        if (i, side) not in pivots:
            continue
        bar = bars[i - 1]
        value = price([bar[k] for k in 'ohlc'], side, rule)
        points.append([i, side, value, max(when, pivots[i, side])])
    points.sort()
    for _, side, value, _ in points:
        prices[side].append(value)
    if any(a[1] == b[1] for a, b in zip(points, points[1:])):
        return ['UNKNOWN', None, points]
    direction = trend(prices['h'], prices['l'], rule)
    known = max(p[3] for p in points) if direction != 'UNKNOWN' else None
    return [direction, known, points]


if __name__ == '__main__':
    rule = json.loads(sys.stdin.readline())
    for line in sys.stdin:
        print(json.dumps(read(json.loads(line), rule)))
