"""Offline paper book. One fully paid notional per signal, no borrowing."""
import heapq
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from decimal import Decimal as D, getcontext
from pathlib import Path
from replay import (BASE, HISTORY, PINS, M, START, MID, END, SYMBOLS, Trial, check,
                    enc, ledger, minutes, pinned, report, sha, stats, utc)

getcontext().prec = 56
INITIAL, SIZE, FEE = D('11000'), D('1000'), D('0.70')
EPS = D('1e-40')

def equal(x, y, reason):
    check(abs(x-y) < EPS, reason)

def load_trials(path):
    data = path.read_bytes()
    signed = json.loads((BASE/'results.json').read_bytes())
    check(sha(data) == signed['ledger_sha256'], 'different trials')
    xs = [Trial(**json.loads(row)) for row in data.splitlines()]
    check(ledger(xs) == data and report(xs) == signed, 'not reproduced')
    return xs

def one(job):
    root, sym, xs = job
    bars, faults = minutes(root, sym)
    check(not any(faults.values()), 'missing input')
    subset = {}
    for x in xs:
        for t in range(x.t+M,x.u+2*M,M):
            subset[sym,t] = bars[t][0],bars[t][3]
        check(subset[sym,x.t+M][0] == x.entry and subset[sym,x.u+M][0] == x.late,
              'entry or delayed price')
    return subset

def marks(root, xs):
    pinned(root/'manifest.json', PINS['manifest.json'])
    jobs = [(root,s,[x for x in xs if x.symbol == s]) for s in SYMBOLS]
    result = {}
    with ProcessPoolExecutor(3) as pool:
        for part in pool.map(one,jobs):
            result.update(part)
    return result

def decimal(x):
    return format(x,'.8f')

def price_value(x, quote):
    check(type(quote) is int and quote > 0, 'bad price')
    return SIZE * quote / x.entry

def simulate(xs, quotes, delay):
    check(type(delay) is int and delay >= 0, 'invalid delay')
    buys = {}
    timeline = set()
    for x in xs:
        start = x.t + M
        buys.setdefault(start, []).append(x)
        timeline.update(range(start, x.u+2*M, M))
        timeline.add(x.u + (delay+2)*M)
    # Scheduled sale proceeds retain their source (sale time, symbol).
    free = minimum = high = INITIAL
    fees = realized = due = peak_due = max_dd = max_abs = D(0)
    held, debt, closed, accepted, rejected = {}, [], [], [], []
    peak_at = 'initial'
    worst = None
    maximum = samples = 0
    traces = []
    def sample(at, phase, level):
        nonlocal high, peak_at, max_dd, max_abs, worst, samples
        value = D(0)
        pnl = D(0)
        for sym,x in held.items():
            point = at-M if level == 1 else at
            check((sym,point) in quotes, 'no current mark')
            q = quotes[sym,point][level]
            value += price_value(x,q)
            pnl += SIZE * (q-x.entry) / x.entry
        equity = free + due + value
        equal(due, sum((d[2] for d in debt), D(0)), 'unpaid credit')
        equal(free+due+SIZE*len(held), INITIAL+realized-fees, 'funds')
        equal(equity, INITIAL+realized-fees+pnl, 'mark')
        equal(fees, FEE*(len(accepted)+len(closed)), 'fees')
        check(free >= 0 and due >= 0, 'debt financing')
        samples += 1
        if equity > high:
            high,peak_at = equity,(utc(at),phase)
        max_abs = max(max_abs, high-equity)
        if (high-equity)/high > max_dd:
            max_dd = (high-equity)/high
            worst = dict(peak=peak_at, bottom=(utc(at),phase), high=decimal(high),
                         low=decimal(equity), symbols=sorted(held))
        traces.append([at,phase,decimal(free),decimal(due),decimal(value),decimal(fees),decimal(equity)])

    for at in sorted(timeline):
        if held:
            sample(at, 'previous_close', 1)
        while debt and debt[0][0] < at:
            _,_,credit = heapq.heappop(debt)
            free += credit
            due -= credit
        if not debt:
            equal(due,D(0),'residual')
            due = D(0)
        exiting = {s for s,x in held.items() if x.u+M == at}
        for sym in sorted(exiting):
            x = held.pop(sym)
            check(quotes[sym,at][0] == x.late, 'incorrect exit')
            value = price_value(x,x.late)
            credit = value - FEE
            check(credit > 0, 'nonpositive credit')
            heapq.heappush(debt,(at+delay*M,sym,credit))
            due += credit
            realized += value - SIZE
            fees += FEE
            closed.append(x)
        peak_due = max(peak_due, due)
        sample(at, 'sales_open', 0)
        for x in sorted(buys.get(at,[]),key=lambda r:r.symbol):
            if x.symbol in held or x.symbol in exiting:
                rejected.append([x.symbol,x.t,'occupied'])
            elif free < SIZE+FEE:
                rejected.append([x.symbol,x.t,'unavailable'])
            else:
                check(quotes[x.symbol,at][0] == x.entry,'incorrect purchase')
                held[x.symbol] = x
                free -= SIZE + FEE
                minimum = min(minimum,free)
                fees += FEE
                accepted.append(x)
        maximum = max(maximum,len(held))
        sample(at, 'buys_open', 0)
    check(not held and not debt and due == 0, 'not settled')
    check(Counter(accepted) == Counter(closed) and len(accepted)+len(rejected) == len(xs), 'attempts')
    reference = INITIAL + sum((SIZE*(x.late-x.entry)/x.entry - 2*FEE for x in accepted),D(0))
    equal(free, reference, 'independent ending cash')
    return dict(delay=delay, entries=len(accepted), skipped=len(rejected), fees=decimal(fees),
                skip_reasons=dict(Counter(z[2] for z in rejected)), first_skip=rejected[:1],
                skip_sha256=sha(enc(rejected).encode()), final=decimal(free),
                max_dd_pct=decimal(100*max_dd), max_dd_units=decimal(max_abs), worst=worst,
                max_concurrent=maximum, min_available=decimal(minimum), max_unpaid=decimal(peak_due),
                samples=samples, trace_sha256=sha(enc(traces).encode()), open_at_end=len(held),
                outstanding_at_end=decimal(due))

def run(xs, quotes):
    output = []
    for start,end in ((START,MID),(MID,END)):
        part = [x for x in xs if start <= x.t < end]
        hybrid = [x if x.first else replace(x,touch=x.close) for x in part]
        output.append(dict(start=utc(start), end_exclusive=utc(end),
                           touch_else_close=stats(hybrid,'touch'),
                           touch_below_threshold=sum(bool(x.first) and 1000*x.touch < 997*x.entry for x in part),
                           book=[simulate(part,quotes,delay) for delay in (0,60)]))
    return dict(periods=output, entry_allowed=False, actual_delivery_observed=False)

if __name__ == '__main__':
    source = load_trials(Path(sys.argv[2]))
    prices = marks(Path(sys.argv[1]), source)
    if len(sys.argv) == 4:
        with Path(sys.argv[3]).open('x') as f:
            for (s,t),(o,c) in sorted(prices.items()):
                f.write(f'{s},{t},{o},{c}\n')
    print(json.dumps(run(source,prices), indent=2, sort_keys=True, allow_nan=False))

