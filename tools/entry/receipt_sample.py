"""Export a short, already captured, verified STRK segment. No network.

Rebuild from the sealed capture using tools/strk-l2/replay.py on PYTHONPATH.
The committed JSON is sufficient for the standalone audit and smoke tests.
"""
import json
from pathlib import Path
from bisect import bisect_right
from collections import Counter
from hashlib import sha256

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / 'receipt_sample.json'
CAPTURE = '4ce9233e9f057350b37a6f7f0a0dfb245cc8f3d5240084fc0415640a43c39979'


def extract(path):
    import replay
    info = replay.replay(path)
    if (info['segment']['id'] != CAPTURE or not info['matching_checks']
            or not info['top20_matches']):
        raise ValueError('unexpected capture or no matching verification snapshots')
    snap, *_ = replay.inspect(path)
    book = replay.Book(snap)
    # Initial sync finished before the sampled interval. Never use the
    # buffered pre-snapshot book as an observable price.
    start = info['segment']['start'] + 2000
    end = start + 10000
    rows = []
    ready = False
    for kind, recv, item in replay.events(path):
        if recv > end:
            break
        if kind == 'snapshot':
            ready = True
        if kind == 'depth' and book.apply(item) and recv >= start:
            if not ready:
                raise ValueError('snapshot not yet received')
            frame, _, _ = book.frame(3)
            rows.append(['book', recv, *frame])
        if kind == 'trade' and recv >= start:
            row, src = replay.trade(item)
            if src != 'nq' or not row[2]:
                raise ValueError('unqualified volume')
            rows.append(['trade', recv, *row])
    return dict(symbol='STRKUSDT', market='Binance USD-M', capture=CAPTURE,
                price_scale=100000, quantity_scale=10, qty_source='nq',
                start=start, end=end, events=rows)


def audit(data):
    if data['capture'] != CAPTURE:
        raise ValueError('source')
    recv = data['start']
    by_t = []
    trades = []
    recent = None
    for kind, at, t, *body in data['events']:
        if not recv <= at <= data['end']:
            raise ValueError('arrival order')
        recv = at
        if kind == 'book':
            bids, asks = body
            prices = [p for p, _ in bids[::-1]+asks]
            if (len(bids) != 3 or len(asks) != 3 or sorted(set(prices)) != prices
                    or any(min(p, q) <= 0 for p, q in bids+asks)
                    or (by_t and (by_t[-1][0] > t or at-recent[1] > 500))):
                raise ValueError('invalid book')
            recent = (t, at, bids[0][0], asks[0][0])
            by_t.append(recent)
        elif kind == 'trade':
            p, q, side = body
            if not recent or at-recent[1] > 500 or side not in ('buy','sell') or min(p,q) <= 0:
                raise ValueError('incomplete trade')
            trades.append((t, at, recent))
        else:
            raise ValueError('kind')
    if not trades or not by_t:
        raise ValueError('empty')
    # Diagnostic ONLY. Reordering by T is forbidden for the decision stream.
    ticks = [x[0] for x in by_t]
    c = Counter(books=len(ticks), trades=len(trades), later_receipt=0, changed_top=0)
    for t, at, seen in trades:
        i = bisect_right(ticks, t)-1
        if i < 0:
            raise ValueError('no prior frame')
        hindsight = by_t[i]
        c['later_receipt'] += hindsight[1] > at
        c['changed_top'] += hindsight[2:] != seen[2:]
    return dict(c)


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 2:
        data = extract(Path(sys.argv[1]))
        audit(data)
        with SAMPLE.open('x') as file:
            json.dump(data, file, separators=(',', ':'))
            file.write('\n')
    raw = SAMPLE.read_bytes()
    print(json.dumps(dict(**audit(json.loads(raw)), sha256=sha256(raw).hexdigest())))
