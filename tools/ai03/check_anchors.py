"""Open AI03 experiment only. Run each suite separately with python3 -I -B."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
from time import perf_counter
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as c
import enot


def offline(event, args):
    if event.startswith('socket.'):
        raise RuntimeError(event)


def digest(value):
    return sha256(c.encode(value).encode()).hexdigest()


def snapshot(p):
    rows, issues = enot.validate(enot.cut(p['rows'], p['t'], p['length']),
                                  p['t'], p['length'])
    if issues or type(p['tolerance']) is not int or p['tolerance'] < 0:
        return None
    return dict(p, rows=rows)


def keys(sides, version):
    for side, data in sides.items():
        for item in data['comparisons']:
            if item['state'] in ('pair', 'shelf_candidate'):
                yield (version, side, item['first'], item['second'],
                       item['last'], item['known'], item['state'])


def ballot(view, label):
    # Share the frozen geometry, not the primary response or the expected label.
    by = {r['end']: r for r in view['rows']}
    sides = {s: enot.scan(view['rows'], s, view['tolerance'], view['shelf'])
             for s in 'hl'}
    result = []
    for k in keys(sides, digest(view)):
        _, s, a, b, end, _, _ = k
        sign = 1 if s == 'h' else -1
        if label == 'A':
            passed = by[a][s] == by[b][s]
        else:
            assert label == 'B'
            passed = b == end and all(sign*by[b][s] > sign*by[i][s]
                                       for i in (b-1, b+1))
        result.append((k, passed))
    return result


def combine(view, out, votes):
    if out['action'] not in ('mark', 'candidate'):
        return out['action']
    state = 'pair' if out['action'] == 'mark' else 'shelf_candidate'
    active = {k for k in keys(out['sides'], digest(view)) if k[-1] == state}
    for records in votes:
        active &= {k for k, passed in records if passed}
    return out['action'] if active else 'abstain'


def consult(p, out, mode, calls):
    if mode == 'off':
        return out['action'], []
    view = snapshot(p)
    if view is None:
        return 'abstain', None
    policy, labels = mode.split('/')
    votes = []
    for label in labels:
        calls[mode + '/' + label] += 1
        if policy == 'bound':
            votes.append(ballot(view, label))
        else:
            votes.append((c.exact if label == 'A' else c.strict)(view))
    if policy == 'bound':
        return combine(view, out, votes), votes
    action = out['action']
    if action in ('mark', 'candidate') and not all(votes):
        action = 'abstain'
    return action, votes


def candles(values, side, shift=0):
    rows = [dict(stream='SIM/M1', end=i, received=i, final=True,
                 o=500, c=500, h=v, l=475) for i, v in enumerate(values, 1)]
    for r in rows:
        if side == 'l':
            r.update(h=525, l=1000-r['h'])
        for k in 'ohlc':
            r[k] += shift
    return rows


def deliveries(i, rows, expected):
    n = len(rows)
    for mode in ('full', 'drop', 'late'):
        ep = f'{i}-{mode}'
        visible = [dict(r) for r in rows]
        memo = (ep, 3, c.encode(rows[2]))
        if mode == 'drop':
            del visible[2]
        if mode == 'late':
            visible[2]['received'] = n+1
            memo = None
        yield ep, mode, c.packet(visible, n, n), memo, (
            'abstain' if mode == 'late' else expected)


def shifted():
    for i, (a, side, delta, flat) in enumerate(product((4, 6), 'hl', (0, 2), (0, 1))):
        v = ([511, 515, 519, 554, 517, 514, 520, 554-delta, 521, 519, 517, 515]
             if a == 4 else
             [510, 514, 516, 518, 520, 554, 521, 518, 522, 554-delta, 519, 515])
        if flat:
            v[a+4] = 554-delta
        yield from deliveries(i, candles(v, side), 'candidate' if flat else 'mark')


def headquarters():
    # Open cases published in the HQ report, not independent evidence here.
    shapes = [[11,13,17,14,12,14,17,13,11],
              [11,13,17,14,12,14,14,13,11], list(range(11,20))]
    for i, side, offset in product(range(3), 'hl', (0, 73)):
        rows = candles([500+x for x in shapes[i]], side, offset)
        yield from deliveries(f'{i}-{side}-{offset}', rows, 'mark' if i == 0 else 'no_match')


def matrix(name):
    dataset = list({'base': c.cases, 'hq': headquarters, 'shift': shifted}[name]())
    assert 4*len(dataset) <= 200
    modes = ['off'] + [p+'/'+m for p in ('fixed','bound') for m in ('A','B','AB')]
    scores, calls, saved = {}, Counter(), {}
    maxima = Counter()
    baseline = []
    for stage in ('off', 'on', 'swapped', 'off_again'):
        for i, (ep, delivery, packet, memo, truth) in enumerate(dataset):
            start = perf_counter()
            p = packet
            if stage == 'on':
                p = c.restore(ep, p, memo)
            if stage == 'swapped':
                p = c.restore(ep, p, dataset[(i+1) % len(dataset)][3])
            out = c.answer(p)
            delay = perf_counter()-start
            record = c.encode(dict(stage=stage, ep=ep, input=p, answer=out))
            print(record, flush=True)
            baseline.append(record)
            saved[stage, ep] = (p, out)
            if stage in ('swapped', 'off_again'):
                assert saved['off', ep] == (p, out)
            if stage == 'on':
                assert out['action'] == truth
                if delivery == 'drop':
                    assert saved['on', ep.replace('drop','full')] == (p, out)
            if delivery == 'late':
                assert out['issues'] == [['missing', [3]]]
            for mode in modes if stage == 'on' else ['off']:
                key = stage if mode == 'off' else mode
                start = perf_counter()
                action, votes = consult(p, out, mode, calls)
                elapsed = delay + perf_counter()-start
                assert elapsed < 1
                maxima[key] = max(maxima[key], round(elapsed*1000, 3))
                if mode != 'off':
                    print(c.encode(dict(ep=ep, mode=mode, action=action, votes=votes)))
                if truth == 'abstain':
                    assert action == truth and votes in (None, [])
                    result = 'refusal'
                elif action == 'abstain':
                    result = 'lost_' + truth
                else:
                    assert action == truth
                    result = 'ok'
                scores.setdefault(key, Counter())[result] += 1
                if name == 'shift' and stage == 'on' and truth != 'abstain':
                    a, side, delta, flat = list(product((4,6), 'hl', (0,2), (0,1)))[i//3]
                    obj, = keys(out['sides'], digest(snapshot(p)))
                    assert obj[1:6] == (side,a,a+4,a+4+flat,a+5+flat)
                    if mode.startswith('bound'):
                        veto = ('A' in mode and delta) or ('B' in mode and flat)
                        assert action == ('abstain' if veto else truth)
            assert record == c.encode(dict(stage=stage, ep=ep, input=p, answer=out))
    assert len(calls) == 8 and set(calls.values()) == {len(dataset)*2//3}
    assert scores['off'] == scores['swapped'] == scores['off_again']
    raw = ('\n'.join(baseline)+'\n').encode()
    if name == 'hq':
        assert sha256(raw).hexdigest() == 'c829542bf02ec8283b52b631583e960f56271204fd014743886681f4cf27bf27'
    expected = {'base': [16,16,12,16,16,12], 'hq': [16,16,16,24,24,24],
                'shift': [0,0,0,16,16,8]}
    assert [scores[m]['ok'] for m in modes[1:]] == expected[name]
    print(c.encode(dict(suite=name, calls=calls, scores=scores, primary=sha256(raw).hexdigest())))
    print(c.encode(maxima), file=sys.stderr)


def edges():
    calls = Counter()
    decisions = 0

    def inspect(p):
        nonlocal decisions
        start = perf_counter()
        out = c.answer(p)
        decisions += 1
        elapsed = perf_counter()-start
        print(c.encode(dict(input=p, answer=out)), flush=True)
        start = perf_counter()
        action, votes = consult(p, out, 'bound/AB', calls)
        assert elapsed + perf_counter()-start < 1
        print(c.encode(dict(action=action, votes=votes)))
        return out, action, votes

    for side in 'hl':
        v = [511,515,519,554,517,514,520,554,521,519,517,515]
        rows = candles(v, side)
        for t in (7, 8, 9, 12):
            p = c.packet(rows, t, 14)
            first = inspect(p)
            assert (first[1] == 'mark') == (t >= 9)
            for tail in ([580, 582], [510, 509]):
                q = c.packet(candles(v[:t]+tail, side), t, 14)
                assert q == p and inspect(q) == first
        p = c.packet(rows, 12, 12)
        out, action, votes = inspect(p)
        assert action == 'mark'
        for slot in range(12):
            missing = rows[:slot]+rows[slot+1:]
            q = c.packet(missing, 12, 12)
            before = calls.copy()
            refusal, decision, missing_votes = inspect(q)
            assert (refusal['action'], decision, missing_votes) == ('abstain','abstain',None)
            assert calls == before
            assert consult(q, refusal, 'fixed/AB', calls)[1] is None
            assert calls == before
        draft = dict(rows[7], final=False, h=514, l=486)
        assert inspect(c.packet(rows+[draft], 12, 12)) == (out, action, votes)
        assert inspect(c.packet(rows+[dict(draft, final=True)], 12, 12))[1:] == ('abstain', None)
        late = [dict(r) for r in rows]
        late[8]['received'] = 12
        assert inspect(c.packet(late, 11, 12))[1:] == ('abstain', None)
        newer = c.packet(late, 12, 12)
        new_out, new_action, fresh = inspect(newer)
        assert new_action == 'mark' and fresh[0][0][0][5] == 12
        assert combine(snapshot(newer), new_out, votes) == 'abstain'
        # Same geometry and confirmation but different final data version.
        changed = [dict(r) for r in rows]
        changed[0]['c'] += 1
        altered = c.packet(changed, 12, 12)
        after, now, _ = inspect(altered)
        assert now == 'mark' and combine(snapshot(altered), after, votes) == 'abstain'
        # Two simultaneous objects on one side. No shared approval.
        split = candles([518,552,519,522,550,517,520,550,550,519], side)
        primary, result, voices = inspect(c.packet(split, 10, 10))
        assert primary['action'] == 'mark' and result == 'abstain'
        assert [[yes for _, yes in vote] for vote in voices] == [[False,True],[True,False]]
        # Exact shelf above and near strict pivot below (or vice versa).
        both = candles([510,550,513,519,550,550,518], side)
        for r, low in zip(both, [486,450,483,480,452,482,485], strict=True):
            r['l' if side == 'h' else 'h'] = low if side == 'h' else 1000-low
        primary, result, voices = inspect(c.packet(both, 7, 7))
        assert primary['action'] == 'mark' and result == 'abstain'
        assert all(any(yes for _, yes in vote) for vote in voices)
        assert not set(k for k, yes in voices[0] if yes) & set(k for k, yes in voices[1] if yes)
    assert decisions <= 200
    print(c.encode(dict(decisions=decisions, calls=calls)))


if __name__ == '__main__':
    sys.addaudithook(offline)
    if sys.argv[1] == 'edges':
        edges()
    else:
        matrix(sys.argv[1])
