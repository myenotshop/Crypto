"""Open SIM/M1. Keep capture, vote recording and replay in separate processes."""
from collections import Counter
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_anchors as a
import vote_receipt as vr
from check_vote_replay import unavailable

c = a.c
RUN = 'open-binding'
MODES = ('A', 'B', 'AB')


def capture(root):
    root.mkdir()
    with (root/'first.jsonl').open('x') as stream:
        for side in 'hl':
            for i, (peak, last) in enumerate([(563, 512), (561, 512), (554, 512), (554, 518)]):
                ep = str(4 * int(side == 'l') + i)
                values = [509, 514, 526, 563, 521, 510, 519, 531, peak, 516, last]
                p = c.packet(a.candles(values, side), 11, 11)
                if vr.SCHEMA == 'ai03.bound/1':
                    row = dict(ep=ep, packet=p, answer=c.answer(p))
                else:
                    row = vr.capture(RUN, ep, p)
                    p['rows'].clear()
                    assert len(row['packet']['rows']) == 11
                print(c.encode(row), file=stream, flush=True)
                assert row['answer']['action'] == ('mark','mark','no_match','wait')[i]


def inputs(root):
    rows = [json.loads(s) for s in (root/'first.jsonl').read_text().splitlines()]
    assert len(rows) == 8
    for i, row in enumerate(rows):
        # Same T, program and anchor positions. Replace only the decision before voting.
        other = rows[i ^ 1]
        assert row['answer'] != other['answer']
        yield row, dict(row, answer=other['answer'])


def save(root):
    old = vr.SCHEMA == 'ai03.bound/1'
    rejected = 0
    with (root/'records.jsonl').open('x') as stream:
        for row, mixed in inputs(root):
            for label in MODES:
                data, ticket = vr.record(RUN, row, label, Counter())
                print(c.encode([row, label, data, ticket, False]), file=stream)
                if old:
                    data, ticket = vr.record(RUN, mixed, label, Counter())
                    print(c.encode([mixed, label, data, ticket, True]), file=stream)
                    continue
                for run, broken in [
                        (RUN, mixed), ('old', row), (RUN, dict(row, ep='900')),
                        (RUN, dict(row, packet=mixed_packet(row))),
                        (RUN, {k:v for k,v in row.items() if k != 'binding'}),
                        (RUN, dict(row, binding=''))]:
                    calls = Counter()
                    try:
                        vr.record(run, broken, label, calls)
                    except ValueError:
                        assert not calls
                        rejected += 1
                    else:
                        raise AssertionError('consulted with an unbound first reply')
    assert rejected == (0 if old else 144)
    print(c.encode(dict(rejected_before_consult=rejected)))


def mixed_packet(row):
    p = json.loads(c.encode(row['packet']))
    p['rows'][0]['o'] += 1
    return p


def read(root):
    counts = Counter()
    rows = list(inputs(root))
    for s in (root/'records.jsonl').read_text().splitlines():
        first, label, data, ticket, swapped = json.loads(s)
        i = int(first['ep'])
        clean, mixed = rows[i]
        assert first == (mixed if swapped else clean)
        action, why = vr.restore(RUN, first, label, 11, ticket, data)
        expected = ('mark', 'mark' if label == 'B' else 'abstain', 'no_match', 'wait')[i % 4]
        assert why == 'ok'
        if swapped:
            counts['mixed_ok'] += 1
            counts['wrong_action'] += int(action != expected)
        else:
            assert action == expected
            counts['clean_ok'] += 1
            if vr.SCHEMA != 'ai03.bound/1':
                result, reason = vr.restore(RUN, mixed, label, 11, ticket, data)
                assert result == 'abstain' and reason != 'ok'
                counts['mixed_rejected'] += 1
        print(c.encode([i, label, swapped, expected, action, why]))
    print(c.encode(counts))
    if vr.SCHEMA == 'ai03.bound/1':
        assert counts == dict(clean_ok=24, mixed_ok=24, wrong_action=12)
    else:
        assert counts == dict(clean_ok=24, mixed_rejected=24)


def legacy(root):
    """Point the current reader at the untouched /1 diagnostic directory."""
    assert vr.SCHEMA == 'ai03.bound/2'
    lines = (root/'records.jsonl').read_text().splitlines()
    assert len(lines) == 48
    for s in lines:
        row, label, data, ticket, _ = json.loads(s)
        assert json.loads(data)['context']['schema'] == 'ai03.bound/1'
        action, reason = vr.restore(RUN, row, label, 11, ticket, data)
        assert action == 'abstain' and reason != 'ok'
    print('old format rejected', len(lines))
    for bad in (12, None, True):
        p = row['packet']
        p['rows'][0]['received'] = bad
        try:
            vr.capture(RUN, '2', p)
        except ValueError:
            continue
        raise AssertionError('invalid receipt time')
    print('late or missing clock blocked before first decision')


if __name__ == '__main__':
    sys.addaudithook(a.offline)
    op, path = sys.argv[1:]
    if op != 'capture':
        c.answer = unavailable
    if op in ('read', 'legacy'):
        a.ballot = a.enot.scan = c.exact = c.strict = unavailable
    {'capture':capture, 'save':save, 'read':read, 'legacy':legacy}[op](Path(path))
