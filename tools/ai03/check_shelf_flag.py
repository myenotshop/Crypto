"""Open SIM/M1 regression for a serialized ablation switch. Separate processes."""
from collections import Counter
from pathlib import Path
from time import perf_counter
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vote_receipt as vr
from check_vote_replay import unavailable

a, strict = vr.a, vr.strict
c = a.c
RUN = 'shelf-flag'


def packet(side, flag, flat=True):
    rows = a.candles([513,527,591,538,519,531,550,591,
                      591 if flat else 547,535,522,514], side)
    return c.packet(rows, 12, 12, shelf=flag)


def write(root, before):
    root.mkdir()
    with (root/'first').open('x') as first, (root/'votes').open('x') as votes:
        for side in 'hl':
            for flag in ([True, False, 'false', '0', 0, 1, None] if before else [True, False]):
                start = perf_counter()
                row = vr.capture(RUN, side, packet(side, flag))
                elapsed = perf_counter()-start
                print(c.encode(row), file=first, flush=True)
                out = row['answer']
                expected = 'candidate' if flag else 'no_match'
                assert out['action'] == expected
                calls = Counter()
                for mode in ('A', 'B', 'AB'):
                    start = perf_counter()
                    body, ticket = vr.record(RUN, row, mode, calls)
                    assert elapsed + perf_counter()-start < 1
                    print(c.encode([mode, body, ticket]), file=votes)
                assert sum(calls.values()) == 4
                assert strict.consult(row['packet'], out, 'off', calls) == (expected, [])
                assert sum(calls.values()) == 4
                print(c.encode([side, flag, expected]))


def read(root, before):
    rows = [json.loads(s) for s in (root/'first').read_text().splitlines()]
    votes = [json.loads(s) for s in (root/'votes').read_text().splitlines()]
    assert len(rows) in (4,14) and len(votes) == 3*len(rows)
    counts = Counter()
    for i, (label, data, receipt) in enumerate(votes):
        row = rows[i//3]
        flag = row['packet']['shelf']
        action, reason = vr.restore(RUN, row, label, 12, receipt, data)
        if type(flag) is not bool and not before:
            assert action == 'abstain' and reason != 'ok'
            counts['rejected_old'] += 1
            continue
        expected = ('candidate' if label == 'A' else 'abstain') if flag else 'no_match'
        assert (action, reason) == (expected, 'ok')
        counts['valid' if type(flag) is bool else 'invalid_accepted'] += 1
    assert counts['valid'] == 12
    if len(rows) == 14:
        assert counts['invalid_accepted' if before else 'rejected_old'] == 30
    print(c.encode(counts))


def block(root):
    # Previously written, unmodified /2 first replies carry matching bindings.
    rows = [json.loads(s) for s in (root/'first').read_text().splitlines()]
    counts = Counter()
    calls = Counter()
    for row in rows:
        p, out = row['packet'], row['answer']
        if type(p['shelf']) is bool:
            continue
        try:
            strict.combine(a.snapshot(p), out, [])
        except strict.ConfigError:
            counts['combine'] += 1
        else:
            raise AssertionError('invalid flag reached combination')
        for label in ('A','B','AB'):
            try:
                vr.record(RUN, row, label, calls)
            except strict.ConfigError:
                counts['record'] += 1
            else:
                raise AssertionError(label)
        for mode in ('off', *strict.MODES):
            try:
                strict.consult(p, out, mode, calls)
            except strict.ConfigError:
                counts['mode'] += 1
            else:
                raise AssertionError(mode)
    for side in 'hl':
        for bad in ('false','0','true',0,1,None,[],{},[False],0.0):
            try:
                vr.capture(RUN, side, packet(side, bad))
            except strict.ConfigError:
                counts['capture'] += 1
            else:
                raise AssertionError(bad)
    assert not calls and counts == dict(record=30, mode=70, capture=20, combine=10)
    print(c.encode(counts))


def fresh(root):
    # A strict pivot on the same side must survive removal of shelf detection.
    with (root/'strict').open('x') as primary:
        for side in 'hl':
            for flag in (True, False):
                for state in ('full', 'unknown', 'gap'):
                    p = packet(side, flag, flat=False)
                    if state == 'unknown':
                        p['tolerance'] = None
                    if state == 'gap':
                        p['rows'] = [r for r in p['rows'] if r['end'] != 9]
                    ep = side+'-'+state
                    start = perf_counter()
                    row = vr.capture(RUN, ep, p)
                    elapsed = perf_counter()-start
                    print(c.encode(row), file=primary, flush=True)
                    expected = 'mark' if state == 'full' else 'abstain'
                    assert row['answer']['action'] == expected
                    calls = Counter()
                    start = perf_counter()
                    body, ticket = vr.record(RUN, row, 'AB', calls)
                    assert elapsed + perf_counter()-start < 1
                    assert sum(calls.values()) == (2 if state == 'full' else 0)
                    assert strict.consult(p, row['answer'], 'off', calls) == (expected, [])
                    assert sum(calls.values()) == (2 if state == 'full' else 0)
                    key = vr.storage_key(RUN, row, 'AB', 12)
                    (root/key).write_text(c.encode([body, ticket]))


def repeat(root):
    rows = [json.loads(s) for s in (root/'strict').read_text().splitlines()]
    assert len(rows) == 12
    counts = Counter()
    for i, row in enumerate(rows):
        key = vr.storage_key(RUN, row, 'AB', 12)
        body, ticket = json.loads((root/key).read_text())
        expected = 'mark' if row['ep'].endswith('-full') else 'abstain'
        assert vr.restore(RUN, row, 'AB', 12, ticket, body) == (expected, 'ok')
        counts[expected] += 1
        other = rows[i+3 if row['packet']['shelf'] else i-3]
        assert other['ep'] == row['ep'] and other['answer'] == row['answer']
        assert other['packet']['shelf'] != row['packet']['shelf']
        assert vr.restore(RUN, other, 'AB', 12, ticket, body) == ('abstain','context')
        counts['crossed'] += 1
    assert counts == dict(mark=4, abstain=8, crossed=12)
    print(c.encode(counts))


if __name__ == '__main__':
    sys.addaudithook(a.offline)
    op, version, path = sys.argv[1:]
    assert version in ('before','after')
    if op == 'write':
        write(Path(path), version == 'before')
    elif op == 'fresh':
        assert version == 'after'
        fresh(Path(path))
    else:
        c.answer = a.ballot = a.enot.scan = c.exact = c.strict = unavailable
        if op == 'read':
            read(Path(path), version == 'before')
        else:
            assert version == 'after'
            {'block': block, 'repeat': repeat}[op](Path(path))
