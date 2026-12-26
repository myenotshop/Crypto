"""Open diagnostics for c684c6cb. Reproduce limitations, never score a skill."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import answer, bars, encode, exact, packet, restore, strict


def window(high, low=None):
    n = len(high)
    return packet(bars(high, low or [470] * n, 261226), n, n)


def main():
    # Same high pair, moved by one slot, or with irrelevant lows changed.
    high = [519, 541, 518, 530, 541, 516]
    near = high[:4] + [539, 516]
    flat = high[:5] + [541, 516]
    tests = [
        (window(high), 'mark', True, True),
        (window([510] + high), 'mark', False, False),
        (window(near), 'mark', False, True),
        (window(near, [469, 472, 471, 470, 472, 473]), 'mark', True, True),
        (window(flat), 'candidate', True, False),
        (window(flat, [470, 470, 470, 470, 465, 470, 470]), 'candidate', True, True),
    ]
    # Freeze all unassisted decisions before any vote.
    first = [encode(answer(p)) for p, *_ in tests]
    for raw, (p, action, a, b) in zip(first, tests, strict=True):
        out = json.loads(raw)
        assert out['action'] == action and not out['sides']['l']['comparisons']
        assert (exact(p), strict(p)) == (a, b)
        print(action, 'A', a, 'B', b)

    # A control only for these single high setups, never sent to AI02.
    # Locate the high anchors by shape rather than using fixed offsets.
    for (p, action, _, _), expected in zip(tests, [
            (True, True), (True, True), (False, True),
            (False, True), (True, False), (True, False)], strict=True):
        highs = [r['h'] for r in sorted(p['rows'], key=lambda r: r['end'])]
        peaks = [i for i in range(1, len(highs)-1)
                 if highs[i-1] < highs[i] >= highs[i+1]]
        i, j = peaks
        assert (highs[i] == highs[j], highs[j] > highs[j+1]) == expected

    # A wrong prior can hide a real breach, even with valid schema and times.
    original = window([519, 541, 547, 530, 541, 516])
    rows = original['rows']
    third = next(r for r in rows if r['end'] == 3)
    gap = packet([r for r in rows if r['end'] != 3], 6, 6)
    good = ('open', 3, encode(third))
    bad = ('open', 3, encode(dict(third, h=518)))
    assert restore('open', gap, good) == original
    assert restore('open', original, bad) == original
    assert restore('other', gap, bad) == gap
    assert restore('open', gap, ('open', 7, bad[2])) == gap
    replay = restore('open', gap, bad)
    actions = [answer(p)['action'] for p in (original, gap, replay, gap)]
    assert actions == ['no_match', 'abstain', 'mark', 'abstain']
    # Independent copy of the first observation is a control, not a new
    # source of knowledge. If unavailable, fail closed instead of guessing.
    def checked(prior, receipt):
        if prior != receipt:
            return gap
        return restore('open', gap, prior)

    assert checked(good, good) == original
    assert checked(bad, good) == checked(good, None) == gap
    assert checked(bad, bad) == replay  # common error remains undetectable
    print('original, gap, wrong prior, off:', actions)


if __name__ == '__main__':
    main()
