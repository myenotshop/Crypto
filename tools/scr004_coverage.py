"""Read-only coverage audit. No return calculations or changes to live filters."""
import collections
import datetime as dt
from decimal import Decimal
import json
from pathlib import Path
import sys

STEP = 300_000
LIVE = {p + 'USDT' for p in ('BTC', 'ETH', 'SOL', 'XRP', 'DOGE', 'LINK')}


def iso(t):
    return dt.datetime.fromtimestamp(t/1000, dt.timezone.utc).isoformat(timespec='minutes')


def load(folder):
    groups = collections.defaultdict(list)
    errors = []
    for p in sorted(folder.glob('scr-slices-*-kyiv.ndjson')):
        for line in p.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip():
                continue
            s = json.loads(line)
            t = s['T']
            if not 1797879000000 <= t <= 1797895200000:
                continue  # fixed SCR-004 sample, 2026-12-21 18:50 to 23:20 UTC
            if s['kind'] == 'error':
                errors.append(iso(t))
                continue
            if (s['kind'] != 'ok' or s['v'] != 'SLICE/0.1' or t % STEP or
                    s['thresholds'] != dict(min24='10000000', min5='100000', minRatio='2',
                                            minRange='1', maxSpread='0.1', maxQuoteAgeS='5')):
                raise ValueError('Unexpected data or thresholds')
            groups[t].append(s)
    if sorted(groups) != list(range(1797879000000, 1797895200000+STEP, STEP)):
        raise ValueError('Incomplete coverage of the selected window')
    return groups, errors


def audit(groups, pick=0):
    rows = {}
    for t, items in sorted(groups.items()):
        s = sorted(items, key=lambda x: x['asOf'])[pick]
        for data in s['rows']:
            r = dict(zip(s['cols'], data, strict=True))
            key = t, r['symbol']
            if key in rows or r['missingMin'] or r['problems']:
                raise ValueError(('Incomplete or duplicate OHLC', key))
            rows[key] = r
    narrow = [k for k, r in rows.items() if r['status'] == 'narrow_range']
    history, bottom = [], []
    for t, sym in narrow:
        hour = [rows.get((t-i*STEP, sym)) for i in range(12)]
        if None in hour:
            continue
        history.append((t,sym))
        lo = min(Decimal(r['low']) for r in hour)
        hi = max(Decimal(r['high']) for r in hour)
        if hi > lo and 4*(Decimal(hour[0]['close'])-lo) <= hi-lo:
            bottom.append((t,sym))
    def events(keys):
        last = {}
        for t,sym in sorted(keys):
            if sym not in last or t-last[sym] >= 12*STEP:
                last[sym] = t
                yield t,sym
    def summary(keys):
        return dict(n=len(keys), symbols=len({s for t,s in keys}),
                    live=sum(s in LIVE for t,s in keys), per_live=dict(collections.Counter(
                        s for t,s in keys if s in LIVE)))
    signals = list(events(bottom))
    def future(minutes):
        return [(t,s) for t,s in signals if all((t+i*STEP,s) in rows for i in range(1,minutes//5+1))]
    stats = {name:summary(keys) for name,keys in [
        ('all', rows),('narrow', narrow),('history', history),('bottom', bottom),
        ('signals', signals),('30m', future(30)),('60m', future(60)),('360m', future(360)),
        ('late', [(t,s) for t,s in signals if t+12*STEP>max(groups)])]}
    return stats, [(iso(t),s) for t,s in signals]


if __name__ == '__main__':
    groups, errors = load(Path(sys.argv[1]))
    first, signals = audit(groups)
    last, alternate = audit(groups, -1)
    print(json.dumps(dict(start=iso(min(groups)), end=iso(max(groups)), times=len(groups),
                          repeats=[iso(k) for k,v in groups.items() if len(v)>1],
                          errors=errors, same_signals=signals==alternate, same_counts=first==last,
                          stats=first, signals=signals), indent=2))
