"""Build private ETHUSDT playback from bounded Tardis CSV prefixes. Python 3.10+."""
from bisect import bisect_left, insort
from decimal import Decimal
from itertools import groupby
from pathlib import Path
import csv
import json
import gzip
import sys

SECOND = 1_000_000
START = 1746057605 * SECOND
END = START + 600 * SECOND
VENUES = ('binance', 'binance-futures')


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Book:
    def __init__(self):
        self.reset()

    def reset(self):
        self.levels = {'bid': {}, 'ask': {}}
        self.keys = {'bid': [], 'ask': []}

    def update(self, side, p, qty):
        levels, keys = self.levels[side], self.keys[side]
        require(p > 0 and qty >= 0, 'invalid order book level')
        if qty:
            if p not in levels:
                insort(keys, p)
            levels[p] = qty
        elif p in levels:
            del levels[p]
            keys.pop(bisect_left(keys, p))

    def clone(self):
        out = Book()
        out.levels = {s: x.copy() for s, x in self.levels.items()}
        out.keys = {s: x.copy() for s, x in self.keys.items()}
        return out

    def top(self):
        a, b = self.keys['ask'], self.keys['bid']
        require(min(len(a), len(b)) >= 100 and b[-1] < a[0], 'crossed or shallow')
        return tuple(v for x, y in zip(a[:5], reversed(b[-5:]))
                     for v in (x, self.levels['ask'][x], y, self.levels['bid'][y]))

    def frame(self, age):
        a, b = self.keys['ask'], self.keys['bid']
        mid = (a[0]+b[-1])/2
        # Derived 10-cent intervals from inside quotes outwards. Do not
        # publish event rows or claim these five bands are the entire book.
        def bands(side, prices, sign):
            result = [Decimal(0)]*5
            for p in prices:
                idx = int((p-prices[0])*sign*10)
                if idx >= 5:
                    break
                result[idx] += self.levels[side][p]
            return [float(round(q, 4)) for q in result]
        return dict(age=age, bid=float(b[-1]), ask=float(a[0]),
                    bids=bands('bid', b[::-1], -1), asks=bands('ask', a, 1),
                    down=round(float((mid-b[-100])*100/mid), 4),
                    up=round(float((a[99]-mid)*100/mid), 4))


class Replica:
    """Local replay sequence only. Never substitute it for exchange update IDs."""
    def __init__(self):
        self.book = None
        self.seq = None

    def checkpoint(self, seq, source):
        require(self.seq is None or seq >= self.seq, 'stale checkpoint')
        source.top()
        self.book, self.seq = source.clone(), seq

    def apply(self, seq, changes):
        if self.book is None or self.seq + 1 != seq:
            self.book = None
            self.seq = seq if self.seq is None else max(self.seq, seq)
            return
        for level in changes:
            self.book.update(*level)
        self.seq = seq


def rows(path, venue):
    with path.open(encoding='utf8', newline='') as f:
        reader = csv.reader(f)
        require(next(reader)[:4] == ['exchange','symbol','timestamp','local_timestamp'], 'header')
        for r in reader:
            require(r[:2] == [venue, 'ETHUSDT'], 'venue or pair')
            yield r


def build(root, venue):
    def data(kind):
        return rows(root / f'{venue}-{kind}.csv', venue)
    refs = {}
    for r in data('book_snapshot_5'):
        ts = int(r[3])
        if ts > END:
            break
        require(ts not in refs and len(r)==24, 'duplicate reference')
        refs[ts] = tuple(map(Decimal, r[4:]))
    else:
        raise ValueError('short reference')
    book, replica = Book(), Replica()
    frames, missing, verified = [], [], 0
    snap = False
    last = prev = None
    count = resets = size = 0
    dropped = restored = False
    tick = START
    for seq, (ts, block) in enumerate(groupby(data('incremental_book_L2'), lambda r:int(r[3]))):
        require(last is None or ts > last, 'out of order')
        while tick < ts and tick <= END:
            require(prev is not None, 'missing seed')
            if tick == START+310*SECOND:
                require(replica.book is None, 'gap not detected')
                replica.checkpoint(seq-1, book)
                restored = True
            age = tick-last
            if age >= SECOND:
                missing.append(len(frames))
                frames.append(None)
            else:
                frames.append(book.frame(age))
            if replica.book is None:
                require(dropped and not restored, 'unexpected outage')
                if age < SECOND:
                    frames[-1]['gap'] = True
            else:
                require(replica.book.levels == book.levels, 'replica diverged')
            tick += SECOND
        if ts > END:
            break  # next timestamp proves the last used batch ended
        changes = []
        reset = False
        for r in block:
            require(r[4] in ('true','false') and r[5] in ('bid','ask'), 'invalid row')
            if r[4]=='true' and not snap:
                book.reset()
                resets += 1
                reset = True
            snap = r[4]=='true'
            if not resets:
                continue
            level = (r[5], Decimal(r[6]), Decimal(r[7]))
            book.update(*level)
            changes.append(level)
            count += 1
            size += sum(map(len,r))+len(r)
        last = ts
        if not resets:
            continue
        top = book.top()
        if top != prev:
            require(refs.pop(ts,None)==top, f'reference mismatch {ts}')
            verified += 1
        prev = top
        if reset:
            replica.checkpoint(seq, book)
        elif ts > START+299*SECOND and not dropped:
            dropped = True
        else:
            replica.apply(seq, changes)
    require(not refs and verified > 0 and len(frames)==601 and restored, 'short or incomplete data')
    gaps = [i for i,f in enumerate(frames) if f and f.get('gap')]
    require(gaps==list(range(300,310)), f'gap timing {gaps}')
    print(venue, dict(rows=count, checked=verified, resets=resets, missing=missing,
                      bytes_csv_lf=size, gap_frames=len(gaps), max_age_us=max(f['age'] for f in frames if f)))
    return frames


if __name__ == '__main__':
    result = [build(Path(sys.argv[1]), v) for v in VENUES]
    payload = json.dumps(result, separators=(',', ':'), allow_nan=False).encode()
    Path(sys.argv[2]).write_bytes(payload)
    print('bytes JSON / gzip',len(payload),len(gzip.compress(payload,mtime=0)))
