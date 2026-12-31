"""Conditional paper replay only for two strict closes from p. No broker access.
python3 -B pierce_exec.py DATA_DIR sources.csv > pierce_exec.csv
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from verify_bos17 import BLOCKS, COINS, TF, expect, generate, read, resample
from verify_exec import fill, run
from verify_report import describe, net
from pierce import MANIFEST, TERMS, first_pierces, end_state

RULES = ('base', 'close3', 'laterClose', 'nowOrLater2')
CAPS = (4, 6, 9, 12)
SCOPES = ('all', *TF, '15m_older', '15m_recent')
FIELDS = ('eligible','signals','tooLate','gap','overlap','filled','goal','stop','both','timeout',
          'positive6','gross_per_fill','net6_per_fill','median6_per_fill','net6_per_event',
          'net3_per_event','net10_per_event','net12_per_event','optimistic6_per_event')


def pairs(rows):
    cases = []
    for d in (-1, 1):
        _, _, h, l, c, _ = map(list, zip(*rows))
        if d < 0:
            h,l,c = ([-v for v in a] for a in (l,h,c))
        for p,A,B,stop in first_pierces(h,l,c,Counter()):
            if min(c[p:p+2]) <= B:
                continue
            end,term = end_state(h[p:p+13],l[p:p+13],A,stop)
            if end <= 1:
                continue
            cases.append(dict(j=p,dir=d,A=A,B=B,stop=stop,end=end,term=term,ts=rows[p][0]))
    # If p itself is C1, both anchors imply the same end point and levels.
    control = sorted([e for d in (-1,1) for e in generate(rows,d)[1]
                      if e['j']==e['x'] and 'two' in e['hits'] and e['end']>1],
                     key=lambda e:(e['j'],e['dir']))
    cases.sort(key=lambda e:(e['j'],e['dir']))
    expect(len(cases)==len(control),'p and C1 size')
    for e,f in zip(cases,control):
        expect(all(val==f[key] for key,val in e.items()), 'p and C1 mismatch')
    return cases,control


def triggers(rows,e,cap):
    p,d,B = e['j'],e['dir'],e['B']
    third = d*rows[p+2][4]
    lags = {'base':1}
    if third > B:
        lags['close3'] = lags['nowOrLater2'] = 2
    if third < B:  # equality is neither a return nor a close beyond B
        for j in range(3,cap):
            if d*rows[p+j][4] > B:
                lags['laterClose'] = lags['nowOrLater2'] = j
                break
    return lags


def replay(rows,cases,cap):
    # One calendar per series and rule, including the exit bar in occupied time.
    events = []
    for e in cases:
        lags = triggers(rows,e,cap)
        book = {r:fill(rows,e,lags.get(r)) for r in RULES}
        events.append(dict(**e,lags=lags,original=book,book=book))
    for rule in RULES:
        until = -1
        queue = sorted((e for e in events if e['book'][rule]['why']=='filled'),
                       key=lambda e:(e['book'][rule]['entryIndex'],e['j'],e['dir']))
        for e in queue:
            q = e['book'][rule]
            expect(e['j']+2 <= q['entryIndex'] <= q['endIndex'] <= e['j']+12,'time')
            if q['entryIndex'] <= until:
                e['book'][rule] = {'why':'busy'}
            else:
                until = q['endIndex']
    return events


def compare_live(events,rule,reference):
    # Reconcile the shape study before applying gap and overlap exclusions.
    z = Counter(n=len(events))
    for e in events:
        if rule not in e['lags']:
            continue
        j = e['lags'][rule]
        z['raw'] += 1
        if j>=e['end']:
            z['stale'+e['term'].title()] += 1
        else:
            z['live'] += 1
            z['at'+str(j+1)] += 1
            z['waitBars'] += j-1
            z[e['term']] += 1
    for key in ('n','raw','live','at2','at3','at4','at5','at6','waitBars',
                'staleTarget','staleCancel','staleBoth',*TERMS):
        expect(z[key]==int(reference[key]),'pierce.csv',reference['scope'],rule,key,z[key],reference[key])


def tests():
    def fake(closes):
        return [(i*60,x,x+1,x-1,x,1) for i,x in enumerate(closes)]
    e = dict(j=0,dir=1,A=130,B=110,stop=89,end=13,term='open')
    for cap in CAPS:
        for new in (3,cap-1,cap):
            closes = [113,115]+[105]*11
            closes[new] = 117
            bars = fake(closes)
            v = replay(bars,[e],cap)[0]['book']['laterClose']
            if new<cap:
                expect(v['entryIndex']==new+1 and v['endIndex']==12,'deadline')
            else:
                expect(v['why']=='absent','late included')
            closes[2] = 110
            expect(triggers(fake(closes),e,cap)=={'base':1},'equality')
            closes[2] = 112
            expect(triggers(fake(closes),e,cap)=={'base':1,'close3':2,'nowOrLater2':2},'third')
    bars = fake([112,113,108,115]+[108]*9)
    q = replay(bars,[e,e.copy()],6)
    expect(q[0]['book']['laterClose']['why']=='filled' and q[1]['book']['laterClose']['why']=='busy','lock')
    for term in ('target','cancel','both'):
        q = replay(bars,[dict(e,end=3,term=term)],6)
        expect(q[0]['book']['laterClose']['why']=='past_'+term,'signal bar')
    for price in (89,130):
        bars[4] = (240,price,price+1,price-1,price,1)
        expect(replay(bars,[e],6)[0]['book']['laterClose']['why']=='gap','gap')


def calculate(folder,manifest):
    text = manifest.read_bytes().replace(b'\r\n',b'\n')
    expect(sha256(text).hexdigest()==MANIFEST,'18-source manifest')
    hashes = {r['source']:r['sha256_raw_json'] for r in csv.DictReader(text.decode().splitlines())}
    seen = set()
    sets = defaultdict(list)
    for coin,tf,block in product(COINS,TF,BLOCKS):
        if block=='older' and (coin not in ('BTC','LINK','XRP') or tf!='15m'):
            continue
        src = '1m' if tf=='3m' else tf
        key = ('older' if block=='older' else '')+coin+src
        file = key+'.json'
        expect(sha256((folder/file).read_bytes()).hexdigest()==hashes[file],file)
        seen.add(file)
        rows = read(folder,key,src)
        if tf=='3m':
            rows = resample(rows)
        cases,old = pairs(rows)
        for e in cases:
            e.update(coin=coin,tf=tf,block=block)
        # Verify identical base and close3 ledgers on this restricted population.
        control = run(rows,['close2','close3'],Counter(),evs=old)
        for cap in CAPS:
            events = replay(rows,cases,cap)
            for e,f in zip(events,control):
                for a,b in [('base','close2'),('close3','close3')]:
                    expect(e['book'][a]==f['book'][b],'execution mismatch',key,tf,a)
            for scope in ['all',tf]+(['15m_'+block] if tf=='15m' else []):
                sets[scope,cap].extend(events)
    expect(len(seen)==18 and seen==hashes.keys(),'sources')
    return sets


def goals(events, writer):
    writer.writerow(('rule','goal_count','positive_goal_count','time_count','positive_time_count',
                     'later_goal_gross_and_net6'))
    for r in RULES:
        hit = []
        timed = []
        for e in events:
            q = e['book'][r]
            if q['why']!='filled':
                continue
            v = net(q,e['dir'],6)
            if q['kind'] in ('goal','goalGap'):
                hit.append((q['raw'],v))
            elif q['kind']=='time':
                timed.append(v)
        sample = ' | '.join(f'{x:.2f} -> {y:.2f}' for x,y in sorted(hit)) if r=='laterClose' else ''
        writer.writerow((r,len(hit),sum(y>0 for _,y in hit),len(timed),sum(y>0 for y in timed),sample))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--goals', action='store_true', help='M15, cap 6. Print outcome reconciliation only.')
    args = parser.parse_args()
    tests()
    sets = calculate(args.data,args.manifest)
    with Path(__file__).with_name('pierce.csv').open(encoding='utf8') as f:
        ref = {(r['scope'],r['rule']):r for r in csv.DictReader(f) if r['pair']=='two'}
    out = []
    for scope,cap,rule in product(SCOPES,CAPS,RULES):
        events = sets[scope,cap]
        if cap==6:
            compare_live(events,rule,ref[scope,rule])
        # Reuse financial summary only. Drop the two fields for delay and drawdown.
        z = describe(events,rule)[:len(FIELDS)]
        expect(z[1]==sum(z[2:6]) and z[5]==sum(z[6:10]),'ledger')
        out.append([scope,cap,rule,*('' if x is None else f'{x:.8f}' if isinstance(x,float) else x for x in z)])
    writer = csv.writer(sys.stdout,lineterminator='\n')
    if args.goals:
        goals(sets['15m',6],writer)
        return
    writer.writerow(('scope','cap','rule',*FIELDS))
    writer.writerows(out)


if __name__=='__main__':
    main()
