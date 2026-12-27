"""Open SIM/M1 diagnostic for overlapping pairs. No provider, trade or blind score."""
from collections import Counter
from itertools import product
from pathlib import Path
from time import perf_counter
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as bench


def feed(side, d1, d2, tail):
    mid = 548 - d1
    last = mid - d2
    ninth = {'turn': 522, 'flat': last, 'cross': 554}[tail]
    rows = bench.bars([517, 548, 520, 525, mid, 521, 523, last, ninth, 516],
                      [478]*10, 679)
    if side == 'l':
        for r in rows:
            r.update(h=1000-r['l'], l=1000-r['h'], o=1000-r['o'], c=1000-r['c'])
    return rows


def main():
    totals = Counter()
    seen = {}
    for i, (side, d1, d2, tail) in enumerate(product(
            'hl', (0, 2), (0, 2), ('turn', 'flat', 'cross'))):
        ep = str(i)
        rows = feed(side, d1, d2, tail)
        memo = (ep, 3, bench.encode(rows[2]))
        for t in (6, 8, 9, 10):
            gap = bench.packet(rows[:2] + rows[3:], t, 10)
            start = perf_counter()
            p = bench.restore(ep, gap, memo)
            out = bench.answer(p)
            elapsed = perf_counter() - start
            totals['decisions'] += 1
            frozen = bench.encode(dict(ep=ep, packet=p, answer=out))
            print(frozen, flush=True)
            assert p == bench.packet(rows, t, 10)
            if t <= 8:
                # The ninth slot cannot affect the first two cuts.
                key = side, d1, d2, t
                assert seen.setdefault(key, (p, out)) == (p, out)
            pairs = out['sides'][side]['comparisons']
            active = [(c['first'], c['second'], c['last'], c['known'], c['state'])
                      for c in pairs if c['state'] in ('pair', 'shelf_candidate')]
            expected = [(2, 5, 5, 6, 'pair')]
            if t >= 9 and tail == 'cross':
                expected = []
                assert pairs[0]['breach']['known'] == 9
            elif t >= 9 and tail == 'turn':
                expected.append((5, 8, 8, 9, 'pair'))
            elif t == 10 and tail == 'flat':
                expected.append((5, 8, 9, 10, 'shelf_candidate'))
            assert active == expected
            assert out['action'] == ('mark' if active else 'no_match')
            if t != 10:
                continue

            start = perf_counter()
            a, b = bench.exact(p), bench.strict(p)
            approved = out['action'] == 'mark' and a and b
            assert elapsed + perf_counter() - start < 1
            # Open control specific to these shapes: check both requirements
            # against the same confirmed object, independently of the fixed slots.
            by = {r['end']: r[side] for r in p['rows']}
            votes = [(by[x] == by[y], y == last)
                     for x, y, last, known, state in active]
            joint = [all(v) for v in votes]
            assert approved == (tail != 'cross' and d1 == 0)
            if tail != 'cross':
                assert joint == [d1 == 0, d2 == 0 and tail == 'turn']
                totals['two_objects'] += 1
                totals['fixed'] += approved
                totals['any_shared'] += any(joint)
                totals['new_shared'] += joint[1]
                totals['missed_shared'] += any(joint) and not approved
                totals['old_only'] += approved and not joint[1]
                totals['split_only'] += (any(x for x, y in votes) and
                                         any(y for x, y in votes) and not any(joint))
            else:
                assert not approved
                totals['crossed'] += 1

            assert bench.restore(ep, gap, ('other', 3, memo[2])) == gap
            controls = []
            for packet in (gap, bench.packet(rows, 10, 10),
                           bench.restore(ep, gap, ('other', 3, memo[2])), gap):
                start = perf_counter()
                controls.append(bench.answer(packet))
                assert perf_counter() - start < 1
                totals['decisions'] += 1
            off, full, swapped, again = controls
            assert off == swapped == again and off['issues'] == [['missing', [3]]]
            assert off['action'] == 'abstain' and out == full
            assert frozen == bench.encode(dict(ep=ep, packet=p, answer=out))
            print(bench.encode(dict(ep=ep, side=side, tail=tail, active=active,
                                    fixed=[a, b], by_object=votes, off=off)))
    assert totals == dict(decisions=192, two_objects=16, fixed=8, any_shared=10,
                          new_shared=4, missed_shared=2, old_only=6,
                          split_only=2, crossed=8)
    print(bench.encode(totals))


if __name__ == '__main__':
    main()
