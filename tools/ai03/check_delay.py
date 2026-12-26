"""AI03 open diagnostic: one event of delay, no wall-clock or P&L claim."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as bench


def feed(side, delta, event):
    values = [521, 546, 520, 531, 546-delta, 519, 552 if event == 'cross' else 516]
    rows = bench.bars(values, [475]*7, 2312)
    if side == 'l':
        for r in rows:
            r.update(h=1000-r['l'], l=1000-r['h'], o=1000-r['o'], c=1000-r['c'])
    if event == 'fill':
        rows[5]['received'] = 7
    if event == 'gap':
        rows[6]['received'] = 8
    return rows


def snapshot(rows, t, ep):
    # Hold memory constant: third bar was saved at 3 before delivery loss.
    visible = bench.packet(rows[:2] + rows[3:], t, 7)
    return bench.restore(ep, visible, (ep, 3, bench.encode(rows[2])))


def votes(p):
    return {'A': bench.exact(p), 'B': bench.strict(p)}


def apply(action, hints, mode):
    if action == 'mark' and not all(hints[k] for k in mode):
        return 'abstain'
    return action


def active(out):
    return {(out['version'], out['tolerance'], side, c['first'], c['second'],
             c['last'], c['known'], c['delta_ticks'])
            for side, data in out['sides'].items()
            for c in data['comparisons'] if c['state'] == 'pair'}


def main():
    counts = Counter()
    prefixes = {}
    for i, (side, delta, event) in enumerate(product(
            'hl', (0, 2), ('stable', 'cross', 'gap', 'fill'))):
        rows = feed(side, delta, event)
        p6 = snapshot(rows, 6, str(i))
        first = bench.answer(p6)
        frozen = bench.encode(dict(id=i, packet=p6, answer=first))
        print(frozen, flush=True)
        if event != 'fill':
            key = side, delta
            assert prefixes.setdefault(key, (p6, first)) == (p6, first)
        old = votes(p6)
        p7 = snapshot(rows, 7, str(i))
        delayed = bench.answer(p7)
        print(bench.encode(dict(id=i, packet=p7, answer=delayed)), flush=True)
        fresh = votes(p7)  # same-snapshot control, not another delayed request
        now = delayed['action']
        assert first['action'] == ('abstain' if event == 'fill' else 'mark')
        assert now == {'stable':'mark', 'cross':'no_match',
                       'gap':'abstain', 'fill':'mark'}[event]
        if event == 'cross':
            assert delayed['sides'][side]['comparisons'][0]['breach']['known'] == 7
        if event == 'fill':
            assert delayed['sides'][side]['comparisons'][0]['known'] == 7
        counts['first_marks'] += first['action'] == 'mark'
        counts['delayed_marks'] += now == 'mark'
        counts['obsolete_marks'] += first['action'] == 'mark' and now != 'mark'
        # A veto about an incomplete input cannot suppress a newly confirmed pair.
        # Only a single unchanged pair in this exercise.
        same = (len(active(first)) == 1 and active(first) == active(delayed)
                and bench.packet(p7['rows'], 6, 7) == p6)
        assert same == (event == 'stable')
        outcomes = {}
        for mode in ('A', 'B', 'AB'):
            outcomes[mode] = {
                'stale': apply(now, old, mode),
                'same_cut': apply(now, fresh, mode),
                'guarded': apply(now, old, mode) if same else now,
            }
            for variant, action in outcomes[mode].items():
                counts[mode + '_' + variant] += action == 'mark'
            if event == 'fill':
                assert outcomes[mode]['guarded'] == 'mark'
                assert outcomes[mode]['stale'] == ('mark' if mode == 'A' and not delta else 'abstain')
        assert frozen == bench.encode(dict(id=i, packet=p6, answer=first))
        print(bench.encode(dict(id=i, event=event, old=old, fresh=fresh, guarded_uses_old=same,
                                outcomes=outcomes)))
    assert (counts['first_marks'], counts['delayed_marks'], counts['obsolete_marks']) == (12,8,8)
    for mode, expected in [('A',(4,4,6)), ('B',(4,8,8)), ('AB',(2,4,6))]:
        assert tuple(counts[mode+'_'+v] for v in ('stale','same_cut','guarded')) == expected
    print(bench.encode(dict(marks=counts)))


if __name__ == '__main__':
    main()
