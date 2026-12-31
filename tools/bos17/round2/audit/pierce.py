"""Protected levels anchored at first pierce, no C1 screen. Descriptive counts only.
python3 -B pierce.py DATA_DIR sources.csv > pierce.csv
"""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from hashlib import sha256
import argparse
import csv
import sys

from verify_bos17 import BLOCKS, COINS, TF, expect, generate, read, resample

MANIFEST = 'ff2af7859eaaff9a9faaa928930feb1a25893dbbd5dda433a04d5c7d55f7764e'
PAIRS = ('wicks', 'openBeyond', 'one', 'two')
CONDS = ('base', 'close3', 'inside3', 'thirdTouch', 'laterClose', 'laterOrEqual',
         'thirdTouch2', 'laterClose2', 'nowOrLater2')
TERMS = ('target', 'cancel', 'both', 'open')
FIELDS = ('active','edge','noPierce','complete','early1','early2','earlyTarget',
          'earlyCancel','earlyBoth','noSecond','pairs','oldC1')
COLS = ('n','raw','staleTarget','staleCancel','staleBoth','live','at2','at3','at4','at5','at6',
        'waitBars','liveOneClose') + TERMS + ('waitingTarget','waitingCancel','waitingBoth',
        'rejectedTarget','rejectedCancel','rejectedBoth','rejectedOpen')


def first_pierces(h, l, c, flow):
    """Same pivots, protection and replacement as check.cjs at e1e908c6. Upward normalization."""
    n = len(c)
    activated = {}
    prior = -1
    for i in range(1, n-1):
        if (prior >= 1 and l[i] < min(l[i-1], l[i+1])
                and max(h[prior+1:i+1]) < h[prior]):
            k = next((j for j in range(i+1, min(n, i+49)) if c[j] < l[i]), n)
            if i+2 <= k < n-2 and max(c[k+1:k+3]) < l[i]:
                B = max(h[i+1:k])
                m = h.index(B, i+1, k)
                if B < h[prior] and h[m-1] < B and max(h[m+1:k+3]) < B:
                    activated[k+2] = (i, m, h[prior], B)
        if h[i] > max(h[i-1], h[i+1]):
            prior = i
    starts, used = [], set()
    for at, (i, m, A, B) in sorted(activated.items()):
        if m not in used:
            used.add(m)
            starts.append((at, i, A, B))
    flow['active'] += len(starts)
    for z, (at, i, A, B) in enumerate(starts):
        end = min(at+48, starts[z+1][0]) if z+1 < len(starts) else at+48
        p = next((j for j in range(at+1, min(n, end+1)) if h[j] > B), None)
        if p is None:
            flow['noPierce' if end < n else 'edge'] += 1
        elif p+12 >= n:
            flow['edge'] += 1
        else:
            stop = min(l[i:p])
            expect(stop < B < A, 'bad level order')
            flow['complete'] += 1
            yield p, A, B, stop


def end_state(h, l, A, stop):
    for j in range(13):
        good, bad = h[j] >= A, l[j] <= stop
        if good or bad:
            return j, ('both' if good and bad else 'target' if good else 'cancel')
    return 13, 'open'


def classify(o, h, c, B):
    if h[1] <= B:
        return 'noSecond'
    count = sum(x > B for x in c[:2])
    if count == 0:
        return 'wicks' if max(o[:2]) <= B else 'openBeyond'
    return 'one' if count == 1 else 'two'


def decide(h, c, B, rule):
    """Return bar index of acceptance OR rejection, and whether the shape matches.
    A bar is counted from p=0 internally. Reaching a boundary at decision takes precedence.
    """
    if rule == 'base':
        return 1, True
    if rule == 'close3':
        return 2, c[2] > B
    if rule == 'inside3':
        return 2, c[2] < B
    strict = rule.startswith('thirdTouch')
    if rule == 'nowOrLater2' and c[2] > B:
        if any(v > B for v in c[:2]):
            return 2, True
        for i in range(3,6):
            if c[i] > B:
                return i, True
        return 5, False
    if c[2] > B or (c[2] == B and rule != 'laterOrEqual') or (strict and h[2] > B):
        return 2, False
    count = sum(x > B for x in c[:2])
    for i in range(3, 6):
        if strict and h[i] > B and c[i] <= B:
            return i, False
        if c[i] > B:
            count += 1
            if not rule.endswith('2') or count >= 2:
                return i, True
            strict = False  # First later close observed. Wait for the second close.
        if i == 4 and rule.endswith('2') and not count:
            return i, False  # Only one bar left. Two closes no longer possible.
    return 5, False


def score(h, c, B, end, term, rule):
    z = Counter(n=1)
    j, match = decide(h, c, B, rule)
    if match:
        z['raw'] += 1
    if end <= j:
        z['waiting'+term.title()] += 1
        if match:
            z['stale'+term.title()] += 1
    elif not match:
        z['rejected'+term.title()] += 1
    else:
        z['live'] += 1
        z['at'+str(j+1)] += 1
        z['waitBars'] += j-1
        z[term] += 1
        count = sum(x > B for x in c[:j+1])
        if count == 1:
            z['liveOneClose'] += 1
        if rule.endswith('2'):
            expect(count >= 2, 'single close leaked into two-close subset')
    return z


def collect(rows, d, scopes, stats):
    _, o, h, l, c, _ = map(list, zip(*rows))
    if d < 0:
        o, h, l, c = ([-q for q in col] for col in (o, l, h, c))
    flow = Counter()
    seen = set()
    for p, A, B, stop in first_pierces(h, l, c, flow):
        seen.add((p, A, B, stop))
        H, L, O, C = (x[p:p+13] for x in (h, l, o, c))
        end, term = end_state(H, L, A, stop)
        if end <= 1:
            flow['early'+str(end+1)] += 1
            flow['early'+term.title()] += 1
            continue
        pair = classify(O, H, C, B)
        if pair == 'noSecond':
            flow['noSecond'] += 1
            continue
        flow['pairs'] += 1
        for rule in CONDS:
            z = score(H, C, B, end, term, rule)
            for scope in scopes:
                stats[scope, pair, rule].update(z)
    # Separate cross-check only. C1 never filters the above sample.
    reference, old = generate(rows, d)
    flow['oldC1'] = len(old)
    for event in old:
        expect((event['x'],event['A'],event['B'],event['stop']) in seen, 'pilot level absent')
    for key in ('active','noPierce'):
        expect(reference[key] == flow[key], key, reference[key], flow[key])
    expect(flow['active'] == flow['edge']+flow['noPierce']+flow['complete'], 'levels')
    expect(flow['complete'] == flow['early1']+flow['early2']+flow['noSecond']+flow['pairs'], 'flow')
    expect(flow['early1']+flow['early2'] == flow['earlyTarget']+flow['earlyCancel']+flow['earlyBoth'], 'early')
    for scope in scopes:
        stats[scope, 'all', 'flow'].update(flow)


def check_stats(stats):
    for scope in sorted(set(k[0] for k in stats)):
        flow = stats[scope, 'all', 'flow']
        expect(flow['pairs'] == sum(stats[scope, pair, 'base']['n'] for pair in PAIRS), 'pairs')
        for pair, rule in product(PAIRS, CONDS):
            z = stats[scope, pair, rule]
            base = stats[scope, pair, 'base']
            expect(z['raw'] == z['live'] + sum(z['stale'+s.title()] for s in TERMS), 'raw')
            expect(z['live'] == sum(z[s] for s in TERMS) == sum(z['at'+str(i)] for i in range(2,7)), 'live')
            expect(z['n'] == base['n'], 'base')
            for s in TERMS:
                expect(base[s] == z[s]+z['waiting'+s.title()]+z['rejected'+s.title()], 'outcomes')
            expect(not set(z).difference(COLS), 'unexpected field')
            if rule == 'nowOrLater2' and pair in ('one','two'):
                for k in ('raw','live','waitBars',*TERMS):
                    expect(z[k] == stats[scope,pair,'close3'][k]+stats[scope,pair,'laterClose2'][k],
                           'disjoint branches', k)


def tests():
    from test_bos17 import ABOVE, HIGHER, WICK, GAP, REJECT, TARGET, CANCEL, BOTH, EQ, data, mirror
    for start, cat in [([WICK,WICK], 'wicks'), ([WICK,REJECT], 'openBeyond'),
                       ([WICK,ABOVE], 'one'), ([ABOVE,HIGHER], 'two'), ([WICK,GAP], 'noSecond')]:
        o,h,l,c = zip(*start)
        expect(classify(o,h,c,110) == cat, cat)
    for bars, rule, answer in [
        ([WICK,WICK,GAP,ABOVE,GAP,GAP], 'thirdTouch', (3,True)),
        ([WICK,WICK,GAP,ABOVE,GAP,GAP], 'thirdTouch2', (5,False)),
        ([WICK,WICK,GAP,ABOVE,GAP,HIGHER], 'thirdTouch2', (5,True)),
        ([WICK,WICK,GAP,GAP,GAP,HIGHER], 'thirdTouch2', (4,False)),
        ([WICK,WICK,ABOVE,GAP,GAP,HIGHER], 'nowOrLater2', (5,True)),
        ([WICK,WICK,ABOVE,GAP,GAP,GAP], 'nowOrLater2', (5,False)),
        ([ABOVE,HIGHER,ABOVE], 'nowOrLater2', (2,True)),
        ([WICK,ABOVE,GAP,WICK,GAP,HIGHER], 'thirdTouch', (3,False)),
        ([WICK,ABOVE,GAP,WICK,GAP,HIGHER], 'laterClose2', (5,True)),
        ([ABOVE,HIGHER,REJECT,ABOVE], 'thirdTouch', (2,False)),
        ([ABOVE,HIGHER,REJECT,ABOVE], 'laterClose', (3,True)),
        ([ABOVE,HIGHER,EQ,ABOVE], 'laterClose', (2,False)),
        ([ABOVE,HIGHER,EQ,ABOVE], 'laterOrEqual', (3,True)),
        ([ABOVE,HIGHER,REJECT,GAP,GAP,GAP,ABOVE], 'laterClose', (5,False))]:
        _,h,_,c = zip(*bars)
        expect(decide(h,c,110,rule) == answer, 'timing', bars, rule)
    for bar, terminal in [(TARGET, 'target'), (CANCEL, 'cancel'), (BOTH, 'both')]:
        for j in (0,1,3,12,13):
            progress = [ABOVE,HIGHER,REJECT,ABOVE]+[GAP]*10
            progress[j] = bar
            _,h,l,c = zip(*progress)
            end, term = end_state(h,l,130,89)
            expect((end,term)==(j,terminal if j<13 else 'open'), 'boundary', j)
            if j==3 and bar!=BOTH:
                z = score(h,c,110,end,term,'laterClose')
                expect(z['live']==0 and z['stale'+term.title()]==1, 'already ended')
            raw = data(progress)
            results = []
            for d, candles in [(1,raw),(-1,mirror(raw))]:
                stats = defaultdict(Counter)
                collect([(i*60,*b,1) for i,b in enumerate(candles)], d, ['synthetic'], stats)
                results.append(stats)
            expect(results[0]==results[1], 'reflection')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    tests()
    manifest = args.manifest.read_bytes().replace(b'\r\n', b'\n')
    expect(sha256(manifest).hexdigest() == MANIFEST, 'expected the exact 18-source manifest')
    hashes = {row['source']:row['sha256_raw_json'] for row in csv.DictReader(manifest.decode().splitlines())}
    stats = defaultdict(Counter)
    sources = set()
    for coin, tf, block in product(COINS, TF, BLOCKS):
        if block=='older' and (coin not in ('BTC','LINK','XRP') or tf!='15m'):
            continue
        src = '1m' if tf=='3m' else tf
        key = ('older' if block=='older' else '')+coin+src
        file = key+'.json'
        expect(sha256((args.data/file).read_bytes()).hexdigest()==hashes[file], file)
        sources.add(file)
        rows = read(args.data,key,src)
        if tf=='3m':
            rows = resample(rows)
        scopes = ['all', tf] + (['15m_'+block] if tf=='15m' else [])
        for d in (1,-1):
            collect(rows, d, scopes, stats)
    expect(len(sources)==18 and sources==hashes.keys(), 'source list')
    check_stats(stats)
    expect(stats['all','all','flow']['oldC1']==1252, 'pilot count')
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(('scope','pair','rule')+FIELDS+COLS)
    for scope in ('all',*TF,'15m_older','15m_recent'):
        flow = stats[scope,'all','flow']
        writer.writerow((scope,'all','flow',*(flow[k] for k in FIELDS),*(['']*len(COLS))))
        for pair,rule in product(PAIRS,CONDS):
            z = stats[scope,pair,rule]
            writer.writerow((scope,pair,rule,*(['']*len(FIELDS)),*(z[k] for k in COLS)))


if __name__ == '__main__':
    main()
