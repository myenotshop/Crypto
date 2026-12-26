"""Open HM-W034 diagnostic. Does an expired pair decide a later vote?"""
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as bench


def candles(x, side):
    rows = bench.bars(x, [472] * len(x), 340)
    if side == 'l':
        for r in rows:
            r.update(h=1000-r['l'], l=1000-r['h'], o=1000-r['o'], c=1000-r['c'])
    return rows


def live_exact(p, side):
    # Narrow control for complete, single-side inputs with strict pivots.
    # Require equality and no later crossing of the first level by T.
    values = [r[side] if side == 'h' else -r[side]
              for r in sorted(p['rows'], key=lambda r: r['end'])]
    pivots = [i for i in range(1, len(values)-1)
              if values[i-1] < values[i] > values[i+1]]
    return {(a+1, b+1) for a, b in zip(pivots, pivots[1:])
            if values[a] == values[b] and max(values[a+1:]) <= values[a]}


def main():
    saved = {}
    for side, old_gap, new_gap in product('hl', (0, 2), (0, 2)):
        x = [517, 540, 515, 520, 540-old_gap, 514, 522, 550,
             516, 526, 550-new_gap, 518]
        rows = candles(x + [525, 523], side)
        for t in (6, 8, 11, 12):
            p = bench.packet(rows, t, 14)
            out = bench.answer(p)
            comps = out['sides'][side]['comparisons']
            assert comps[0]['known'] == 6
            if t == 6:
                assert comps[0]['state'] == 'pair' and out['action'] == 'mark'
            else:
                assert comps[0]['state'] == 'breached_later'
                assert comps[0]['breach']['known'] == 8
                assert (out['action'] == 'mark') == (t == 12)
        active = [c for c in comps if c['state'] == 'pair']
        assert [(c['first'], c['second'], c['known']) for c in active] == [(8, 11, 12)]
        for suffix in ([565, 510], [560, 575]):
            alt = bench.packet(candles(x + suffix, side), 12, 14)
            assert alt == p and bench.answer(alt) == out
        ep = f'{side}-{old_gap}-{new_gap}'
        gap = bench.packet(rows[:2] + rows[3:], 12, 14)
        off = bench.answer(gap)
        assert off['action'] == 'abstain'
        restored = bench.restore(ep, gap, (ep, 3, bench.encode(rows[2])))
        assert restored == p and bench.answer(restored) == out
        assert bench.answer(gap) == off
        saved[side, old_gap, new_gap] = p

    # All unassisted responses above precede the two simulated filters.
    passed, expected = set(), set()
    for key, p in saved.items():
        side, old_gap, new_gap = key
        assert bench.strict(p)
        if bench.exact(p):
            passed.add(key)
        assert (key in passed) == (old_gap == 0)
        if live_exact(p, side) == {(8, 11)}:
            expected.add(key)
        assert (key in expected) == (new_gap == 0)
    assert len(passed) == len(expected) == 4
    assert len(passed - expected) == len(expected - passed) == 2

    # No intermediate strict pivot. Only the two-bar shelf changes.
    for side, level in product('hl', (540, 541)):
        rows = candles([517, 540, 515, level, level, 519, 540, 518], side)
        result = bench.answer(bench.packet(rows, 8, 8))
        last = result['sides'][side]['comparisons'][-1]
        assert (last['first'], last['second']) == (2, 7)
        assert last['state'] == ('pair' if level == 540 else 'crossed')
        if level == 541:
            assert last['breach']['known'] == 4
    print('Stale approvals:', sorted(passed - expected))
    print('Lost approvals:', sorted(expected - passed))
    print('Touch vs crossing: 4/4')


if __name__ == '__main__':
    main()
