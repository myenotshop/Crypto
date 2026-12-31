"""Independent necessary conditions, no access to pupil, teacher key or outputs."""
from collections import defaultdict
from decimal import Decimal
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import csv
import json
import sys


def need(value, label):
    if not value:
        raise ValueError(label)


@lru_cache(maxsize=50)
def month(folder, name):
    path = folder / name
    stamp, original = (folder / (name + '.CHECKSUM')).read_text().split()
    need(original == name and sha256(path.read_bytes()).hexdigest() == stamp, name)
    with ZipFile(path) as z:
        need(z.namelist() == [name[:-3] + 'csv'], name)
        source = list(csv.DictReader(z.read(z.namelist()[0]).decode().splitlines()))
    places = max(-Decimal(r[k]).as_tuple().exponent for r in source for k in ('open','high','low','close'))
    result = []
    for r in source:
        ms = int(r['open_time'])
        need(ms % 900000 == 0 and int(r['close_time']) == ms + 899999, 'UTC')
        need(not result or result[-1][0] + 900 == ms//1000, 'gap')
        o,h,l,c = (int(Decimal(r[k]).scaleb(places)) for k in ('open','high','low','close'))
        need(0 < l <= min(o,c) <= max(o,c) <= h, 'ohlc')
        result.append((ms//1000,o,h,l,c))
    return result


def sample(root):
    path = root/'tasks.jsonl'
    need(sha256(path.read_bytes()).hexdigest() ==
         '3e2223e9a5d21c06efdc5ca80836a4b1adbc6a7d3c1a3cd40404ad8d055aec1a', 'version')
    seen = set()
    intervals = defaultdict(list)
    for t in map(json.loads, path.read_bytes().splitlines()):
        name, start, cut = t['файл'], t['с'], t['срез']
        need(t['id'] not in seen and type(cut) is int and cut > 0, 'id/cut')
        seen.add(t['id'])
        prices = month(root/'raw', name)
        offset = (start-prices[0][0])//900
        rows = prices[offset:offset+cut+1]
        need(len(rows) == cut+1 and rows[0][0] == start, t['id'])
        end = rows[-1][0] + 900
        same = intervals[name.split('-')[0]]
        need(all(start >= right or end <= left for left,right in same), 'overlap')
        same.append((start, end))
        yield t, rows
    need(len(seen) == 221, 'count')


def counter(rows, side):
    # A possible third consecutive counter-candle at the cutoff.
    a,b,c = rows[-3:]
    edge = 3 if side == 1 else 2
    return (all(side*(r[4]-r[1]) < 0 for r in (a,b,c)) and
            all(side*(x[k]-y[k]) > 0 for x,y in ((a,b),(b,c)) for k in (edge,4)))


def possible(rows, side):
    # Superset: allow any previous high or low as line. No selected anchors.
    # Three closes at most six bars apart. The line may only activate after its origin.
    idx = 2 if side == 1 else 3
    for j in range(len(rows)-3):
        p = rows[j][idx]
        recent = rows[max(j+1,len(rows)-6):]
        closes = [i for i,r in enumerate(recent) if r[4] != r[1] and side*(r[4]-p) > 0]
        if len(closes)<3 or closes[-1] != len(recent)-1:
            continue
        if any(r[4] == p or (r[4] == r[1] and side*(r[4]-p)>0) for r in recent[closes[-3]:]):
            continue
        yield j


def independent(root):
    yield 'id\tbars\tend_excl_utc\tHH_shape\tLL_shape\tup_candidates\tdown_candidates\ttied_high_21\ttied_low_21'
    for t, rows in sample(root):
        tails = [[r[k] for r in rows[-21:]] for k in (2,3)]
        yield '\t'.join(map(str, (t['id'],len(rows),rows[-1][0]+900,
                    *(int(counter(rows,d)) for d in (1,-1)),
                    *(len(list(possible(rows,d))) for d in (1,-1)),
                    tails[0].count(max(tails[0])), tails[1].count(min(tails[1])))))


if __name__ == '__main__':
    print('\n'.join(independent(Path(sys.argv[1]))))
