"""Offline diagnostic. Integer prices, exact relative changes, no trading interface."""
import csv
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from fractions import Fraction as F
from pathlib import Path

BASE = Path(__file__).resolve().parent
HISTORY = BASE.parent / 'history'
sys.path.insert(0, str(HISTORY))
from scan import M, S, START, MID, END, SYMBOLS, sha, check, enc, minutes

PINS = {
    'manifest.json': 'bfd93fa7a990847f2a2fa54ab1ca135b3e323ca19f14d83f867f127ef23d3602',
    'outcomes.json': '6950d699daa4f75ec3b70960a6668ea83c4dc08477d1a60a9d9561e2bfac29ce',
    'pin.json': 'eb07219454ff6a2b5ad531e0ab5337c5eee2b1094972ebb152a4d8b95de8dbbb',
    'decision.json': '64985eb49716fabfdae6b37b580ecf68f7b8fe1a6bc48a04d290409521e6ac38',
    'summary.json': '7dfc0c999b5f3f24cb38fbd7c1ac0d12b34357f2ff6890384f29a73724e0303d',
    'portfolio.json': '84bd6f10a6be242665de412f9cf42290670b2d2bb356a8cc1867be21ae454358',
}
MODES = ('close', 'open', 'late', 'touch')
COST = 14

def utc(t):
    return datetime.fromtimestamp(t // 1000, timezone.utc).strftime('%Y-%m-%d %H:%M')

def pinned(path, expected):
    content = path.read_bytes()
    check(sha(content) == expected, 'changed data: ' + path.name)
    return content

@dataclass(frozen=True)
class Trial:
    symbol: str
    t: int
    entry: int
    u: int
    first: int  # end boundary of the first minute to touch, zero if none
    stop: bool
    close: int
    open: int
    late: int
    touch: int

    def due(self, mode):
        check(mode in MODES, 'mode')
        if mode == 'touch' and self.first:
            return self.first
        return self.u + M * (mode == 'late')

    def gross(self, mode):
        return F(10000 * (getattr(self, mode) - self.entry), self.entry)

def replay(bars, sym, t):
    check(sym in SYMBOLS and START <= t < END and t % S == 0, 'invalid attempt')
    def bar(at):
        b = bars.get(at)
        check(b is not None and len(b) >= 4 and all(type(x) is int and x > 0 for x in b[:4])
              and b[2] <= min(b[0], b[3]) <= max(b[0], b[3]) <= b[1], 'missing or invalid minute')
        return b
    entry = bar(t + M)[0]
    first = 0
    for j in range(1, 6):
        _, _, low, close = bar(t + j * M)[:4]
        u = t + (j + 1) * M
        if not first and 1000 * low <= 997 * entry:
            first = u
        stop = 1000 * close <= 997 * entry
        if stop:
            break
    return Trial(sym, t, entry, u, first, stop, close, bar(u)[0], bar(u + M)[0],
                 bar(first or u)[0])

def symbol_data(job):
    root, priced, sym, digest = job
    data = pinned(priced / (sym + '.csv'), digest)
    bars, missing = minutes(root, sym)
    check(not any(missing.values()), 'incomplete source')
    items = []
    for row in csv.DictReader(data.decode('ascii').splitlines()):
        if row['h'] != '1':
            continue
        check(row['known'] == '1' and row['reason'] == 'up_after_break', 'unregistered')
        x = replay(bars, sym, int(row['t']))
        check([x.entry, x.close, x.u - M, int(x.stop)] ==
              [int(row[z]) for z in ('entry1','exit1','exit_at1','stop1')], 'baseline mismatch')
        items.append(x)
    return items

def records(root, priced):
    for name, digest in PINS.items():
        pinned(HISTORY / name, digest)
    pinned(root / 'manifest.json', PINS['manifest.json'])
    pins = json.loads(pinned(priced / 'outcomes.json', PINS['outcomes.json']))
    check(sorted(pins) == sorted(SYMBOLS), 'universe')
    jobs = [(root, priced, s, pins[s]) for s in SYMBOLS]
    with ProcessPoolExecutor(3) as pool:
        return sorted([x for part in pool.map(symbol_data, jobs) for x in part], key=lambda x:(x.t,x.symbol))

def stats(xs, mode):
    check(len(xs) > 0, 'empty sample')
    gross = [x.gross(mode) for x in xs]
    loss = [x.gross('close') - v for x, v in zip(xs, gross, strict=True)]
    worst = max(loss)
    x = xs[loss.index(worst)]
    return dict(n=len(xs), mean_net_bp=round(float(sum(gross) / len(xs) - COST), 8),
                worse=sum(a > 0 for a in loss), better=sum(a < 0 for a in loss), same=loss.count(0),
                max_worse_bp=round(float(max(0, worst)), 8),
                worst_case=[x.symbol, utc(x.t)] if worst > 0 else None)

def conflicts(xs, mode):
    pending = {}
    skipped = Counter()
    for x in xs:
        at = x.t + M
        until = pending.get(x.symbol, 0)
        if until >= at:
            skipped['same_boundary' if until == at else 'still_open'] += 1
        else:
            pending[x.symbol] = x.due(mode)
    return {key:skipped[key] for key in ('same_boundary','still_open')}

def report(items):
    keys = [(x.t, x.symbol) for x in items]
    check(keys == sorted(set(keys)), 'order or duplicate')
    periods = []
    for a,b,n,st,touch in [(START,MID,1725,220,330),(MID,END,1694,165,240)]:
        xs = [x for x in items if a <= x.t < b]
        stops = [x for x in xs if x.stop]
        hits = [x for x in xs if x.first]
        check((len(xs),len(stops),len(hits)) == (n,st,touch), 'coverage')
        groups = dict(all=xs, stopped=stops, touched=hits, recovered=[x for x in hits if not x.stop])
        periods.append(dict(start=utc(a), end_exclusive=utc(b),
                            groups={g:{m:stats(v,m) for m in MODES} for g,v in groups.items()},
                            blocked={m:conflicts(xs,m) for m in MODES}))
    check(len(items) == 3419, 'extra attempt')
    return dict(periods=periods, ledger_sha256=sha(ledger(items)), entry_allowed=False,
                execution_verified=False, cost_bp=COST)

def ledger(items):
    return ''.join(enc(asdict(x)) for x in items).encode('ascii')

if __name__ == '__main__':
    rows = records(Path(sys.argv[1]), Path(sys.argv[2]))
    output = report(rows)
    if len(sys.argv) == 4:
        with Path(sys.argv[3]).open('xb') as file:
            file.write(ledger(rows))
    print(json.dumps(output, indent=2, sort_keys=True, allow_nan=False))

