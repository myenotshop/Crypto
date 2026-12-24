"""Run the independent oracle against an offline HQ-ENTRY module. Python 3.10+, Node 22+."""
import json
import subprocess
from pathlib import Path
from decimal import Decimal
from copy import deepcopy

from oracle import expected, matrix, REFERENCE, verify

ROOT = Path(__file__).resolve().parent
Z = 1_800_000_000_000
RUNNER = """
const fs = require('node:fs');
const {simulate} = require('./entry.js');
const out = JSON.parse(fs.readFileSync(0,'utf8')).map(input => {
  try { return simulate(input); }
  catch (error) { return {error: error.message, id:input.id}; }
});
process.stdout.write(JSON.stringify(out));
"""


def run(items):
    p = subprocess.run(['node', '-e', RUNNER], cwd=ROOT, text=True, check=True,
                       input=json.dumps(items), stdout=subprocess.PIPE, timeout=40)
    out = json.loads(p.stdout)
    assert len(out) == len(items)
    for x in out:
        assert 'error' not in x, x
    return out


def fixture(side=1, target=True, ahead=5, sold=15, ppm=1000):
    """Independent event stream with split volume and an ineligible print."""
    def px(delta):
        return 1000 + side*delta

    def trade(t, delta, qty, aggressor):
        return dict(type='trade', r=Z+t+10, t=Z+t, price=px(delta), qty=qty,
                    side='buy' if side*aggressor > 0 else 'sell')

    def book(t, bids, asks):
        b, a = [[px(p),q] for p,q in bids], [[px(p),q] for p,q in asks]
        return dict(type='book', r=Z+t+5, t=Z+t, bids=b if side==1 else a,
                    asks=a if side==1 else b)

    def bar(n, lo, hi, close):
        return dict(type='bar', open=Z+n*300000, ms=300000, r=Z+(n+1)*300000+25,
                    h=max(px(lo),px(hi)), l=min(px(lo),px(hi)), c=px(close))

    last = 40 if target else -20
    events = [trade(100, 8, 2, 1), trade(40000, 0, 1, -1),
              book(40050, [(-1,31)], [(1,6),(2,16)]),
              trade(299900, 7, 3, 1), bar(0,0,8,7),
              book(300070, [(8,20),(0,ahead)], [(10,13)]),
              trade(301000, 0, 40, 1)]
    for i, q in enumerate((sold//2, sold-sold//2)):
        if q:
            events.append(trade(303000+i*500, 0, q, -1))
    events += [trade(599800, 6, 1, 1), bar(1,0,7,6),
               trade(660000, last, 10, 1 if target else -1),
               book(660050, [(last,20)], [(last+1,20)]),
               bar(2,min(last,6),max(last,6),last)]
    return dict(format='entry-1', id=f'grid_{side}_{target}_{ahead}_{sold}_{ppm}',
                symbol='TEST', price_scale=10, quantity_scale=1,
                rule=dict(side=side,level=1000,confirm=px(5),limit=1000,stop=px(-20),target=px(40),qty=10),
                time=dict(start=Z,touch_until=Z+200000,confirm_until=Z+600000,end=Z+900000,
                          latency=100,exit_latency=100,limit_ttl=30000,max_age=500),
                fees=dict(taker_ppm=ppm,maker_ppm=ppm),
                segments=dict(trades=[[Z,Z+900000]],book=[[Z,Z+900000]]), events=events)


def compare(result, want):
    for arm, (q, net) in want.items():
        v = result['variants'][arm]
        got = None if v['net'] is None else Decimal(v['net'])
        status = 'unknown' if net is None else 'closed' if q else 'no_entry'
        assert (v['status'],got) == (status,net), (result['id'], arm, v, want)
        if q is not None:
            assert q == v['filled'], (result['id'], arm, v, q)


def check_prices():
    cases = [x['input'] for x in json.loads((ROOT/'examples.json').read_text(encoding='utf-8'))]
    for res, args in zip(run(cases), REFERENCE, strict=True):
        compare(res, expected(1,*args))
    params = list(matrix())
    outputs = run([fixture(*p) for p in params])
    for res, (side,target,ahead,sold,ppm) in zip(outputs,params,strict=True):
        compare(res, expected(side,True,target,sold,ahead=ahead,ppm=ppm))
        v = res['variants']
        assert v['A']['decision']['at'] == Z+40010
        assert v['B']['decision']['at'] == v['C']['decision']['at'] == Z+300025
    return dict(examples=len(cases), independent=len(outputs))


def gates():
    rows = []
    for side in (-1,1):
        for delta in (-20,40):
            for t,arms in [(40030,'A'),(300060,'BC'),(300600,'C')]:
                item = fixture(side=side)
                price = 1000+delta*side
                item['events'].append(dict(type='trade', t=Z+t, r=Z+t+10, price=price, qty=1,
                                           side='sell' if price<1000 else 'buy'))
                if t==300600 and delta==-20:
                    # A resting limit is crossed on the way to the stop.
                    # Supply an exit book to make the incurred loss testable.
                    bid = price if side==1 else price-1
                    item['events'].append(dict(type='book', t=Z+t+50,r=Z+t+55,
                                               bids=[[bid,20]], asks=[[bid+1,20]]))
                item['events'].sort(key=lambda e:e['r'])
                for e in item['events']:
                    if e['type']=='bar' and e['open']<=Z+t<e['open']+e['ms']:
                        e.update(h=max(e['h'],price),l=min(e['l'],price))
                rows.append((item,arms,delta,t))
    for res,(case,arms,d,t) in zip(run([row[0] for row in rows]),rows,strict=True):
        for arm in arms:
            v = res['variants'][arm]
            assert v['decision']['action']=='send', (case['id'],d,t,arm,v)
            if t==300600 and d==-20:
                assert v['status']=='closed' and v['filled']==10, v
                assert Decimal(v['net'])==expected(case['rule']['side'], True, False,15)['C'][1]
            else:
                assert v['status']=='no_entry' and v['filled']==0 and v['model_cancel'], v
    return len(rows)


def other_checks():
    base = fixture()
    delayed = deepcopy(base)
    missed = deepcopy(base)
    # A new adverse price after all entries cannot rewrite previous decisions.
    adverse = fixture(target=False)
    for e in delayed['events']:
        if e['type']=='bar' and e['open']==Z:
            e['r'] += 2000
    delayed['events'].sort(key=lambda e:e['r'])
    # Remove coverage of the instant of entry A, not its decision.
    missed['segments']['book'] = [[Z,Z+40070],[Z+40090,Z+900000]]
    a,b,c,d = [x['variants'] for x in run([base,adverse,delayed,missed])]
    for arm in 'ABC':
        assert a[arm]['decision'] == b[arm]['decision']
        assert a[arm]['entries'] == b[arm]['entries']
    assert a['A']['net'] != b['A']['net']
    assert c['A']['decision'] == a['A']['decision']
    for arm in 'BC':
        assert c[arm]['decision']['at'] == Z+302025
        assert c[arm]['net'] is None and c[arm]['status'] == 'unknown'
    assert d['A']['status']=='unknown' and d['A']['net'] is None
    return len([base,adverse,delayed,missed])


def sample():
    from receipt_sample import audit, SAMPLE
    data = json.loads(SAMPLE.read_bytes())
    audit(data)
    start, end = data['start'],data['end']
    events = []
    for kind, r, t, *body in data['events']:
        e = dict(type=kind, r=r, t=t)
        if kind=='book':
            e.update(bids=body[0], asks=body[1])
        else:
            e.update(price=body[0], qty=body[1], side=body[2])
        events.append(e)
    # The 10 s sample has no completed M5. No fake bars or artificial exits.
    # Use a wide interval to probe the opening mechanics only.
    x = dict(format='entry-1', id='receipt-only', symbol=data['symbol'],
             price_scale=data['price_scale'],quantity_scale=data['quantity_scale'],
             rule=dict(side=1,level=5926,confirm=5927,limit=5926,stop=5850,target=6000,qty=10),
             time=dict(start=start,touch_until=start+3000,confirm_until=start+7000,end=end,
                       latency=100,exit_latency=100,limit_ttl=2000,max_age=500),
             fees=dict(taker_ppm=1000,maker_ppm=1000),
             segments=dict(trades=[[start,end]],book=[[start,end]]), events=events)
    v = run([x])[0]['variants']
    assert v['A']['decision']['at']==1798112645605
    assert v['A']['status']=='open' and v['A']['net'] is None, v
    assert v['A']['entries']==[[5924,10,1798112645705]], v
    for arm in 'BC':
        assert v[arm]['decision']['action']=='skip' and not v[arm]['filled'], v
    return {k:r['status'] for k,r in v.items()}


def passive_checks():
    # A trade at the expiry instant cannot rescue the remainder, and
    # crossing the spread must never turn C into a market order.
    cases = []
    for side in (-1,1):
        for when in (300124, 300125, 300126, 330124, 330125, 330126):
            x = fixture(side=side, sold=0)
            x['events'].append(dict(type='trade',t=Z+when,r=Z+when+10,
                                    price=1000,qty=15,side='sell' if side==1 else 'buy'))
            x['events'].sort(key=lambda e:e['r'])
            cases.append((x, None if when in (300125,330125) else 10 if 300125<when<330125 else 0))
        x = fixture(side=side)
        b = next(e for e in x['events'] if e['type']=='book' and e['t']==Z+300070)
        b['bids'] = [[999 if side==1 else 1000, 30]]
        b['asks'] = [[1000 if side==1 else 1001, 30]]
        cases.append((x,0))
    for result, (_,qty) in zip(run([x for x,_ in cases]), cases, strict=True):
        v = result['variants']['C']
        assert v['filled']==qty, (result['id'],qty,v)
        if qty is None:
            assert v['status']=='unknown' and v['net'] is None and v['reason']=='same_ms', v
        elif not qty:
            assert v['status']=='no_entry' and Decimal(v['net'])==0, v
    return len(cases)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    verify()
    print(json.dumps(check_prices()))
    print(json.dumps(dict(late_entry=gates())))
    print(json.dumps(dict(timing_cases=other_checks(), strk=sample())))
    print(json.dumps(dict(passive=passive_checks())))
