"""Open AI03 diagnostic: can two votes refer to different sides?"""
import json
import sys
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as bench


def profile(kind):
    # E = exact, N = nearby. P = strict pivot, F = flat.
    second = 550 if kind[0] == 'E' else 548
    return [520, 550, 519, 523, second, 520 if kind[1] == 'P' else second, 515]


def matrix():
    for top, bottom in product(('EP', 'EF', 'NP', 'NF'), repeat=2):
        rows = bench.bars(profile(top), [1000-x for x in profile(bottom)], 2612)
        truth = 'mark' if 'P' in (top[1], bottom[1]) else 'candidate'
        for mode in ('full', 'drop', 'late'):
            ep = f'{top}-{bottom}-{mode}'
            memory = (ep, 3, bench.encode(rows[2]))
            visible = rows.copy()
            if mode == 'drop':
                del visible[2]
            if mode == 'late':
                if (top, bottom) not in [('EP', 'EP'), ('NF', 'NF'),
                                         ('EF', 'NP'), ('NP', 'EF')]:
                    continue
                visible[2] = dict(rows[2], received=8)
                memory = None
            yield ep, mode, bench.packet(visible, 7, 7), memory, (
                'abstain' if mode == 'late' else truth)


def main():
    # Only the input generator changes. The standard bench records first
    # answers before votes. Labels and episode names stay outside AI02.
    with TemporaryDirectory() as d, patch.object(bench, 'cases', matrix):
        summary, calls, journal = bench.run(Path(d))
    assert calls['on+AB:A'] == calls['on+AB:B'] == 36
    records = [json.loads(line) for line in journal.splitlines()]
    assert len(records) == 144
    split = set()
    joint = set()
    for item in records:
        if item['stage'] != 'on':
            continue
        ep = item['ep']
        top, bottom, mode = ep.split('-')
        out = item['answer']
        if mode == 'late':
            assert out['action'] == 'abstain'
            continue
        # Control on this matrix only: require the SAME side and anchors.
        exact, strict = set(), set()
        for field, kind in zip('hl', (top, bottom)):
            pair, = out['sides'][field]['comparisons']
            key = (field, pair['first'], pair['second'], pair['last'])
            assert key[1:] == (2, 5, 5 if kind[1] == 'P' else 6)
            assert pair['known'] == pair['last'] + 1
            assert abs(pair['delta_ticks']) == (0 if kind[0] == 'E' else 2)
            assert pair['state'] == ('pair' if kind[1] == 'P' else 'shelf_candidate')
            if pair['delta_ticks'] == 0:
                exact.add(key)
            if pair['state'] == 'pair':
                strict.add(key)
        p = item['input']
        assert (bench.exact(p), bench.strict(p)) == (bool(exact), bool(strict))
        if exact and strict:
            split.add(ep)
        if exact & strict:
            joint.add(ep)
        assert bool(exact & strict) == ('EP' in (top, bottom))
    assert len(joint) == 14 and len(split) == 18
    assert split - joint == {f'{shape}-{mode}' for shape in ('EF-NP', 'NP-EF')
                             for mode in ('full', 'drop')}
    for stage in ('off', 'swapped', 'off_again'):
        assert summary[stage]['ok'] == summary[stage]['miss'] == 16
    assert summary['on']['ok'] == 32
    assert summary['on+AB']['ok'] == len(split)
    assert all(s['refusal'] == 4 and not s.get('wrong') for s in summary.values())
    print('AB gates passed:', len(split), 'same pair:', len(joint),
          'different sides:', sorted(split - joint))


if __name__ == '__main__':
    main()
