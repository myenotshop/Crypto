"""Open SIM/M1. Separate size of the lookup table from size of one vote set."""
from collections import Counter
from pathlib import Path
import json
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vote_receipt as vr
from check_vote_replay import unavailable

a = vr.a
c = a.c
RUN = 'open-capacity'
LIMIT = 65536


def write(root):
    folder = root/'votes'
    folder.mkdir(parents=True)
    index = {}
    with (root/'first.jsonl').open('x') as primary:
        for ep, side, second in [('1','h',584), ('2','l',583), ('3','h',584)]:
            raw = a.candles([519,525,544,584,531,528,second,523,515], side)
            if ep == '3':
                raw[5]['received'] = 10
            start = perf_counter()
            row = vr.capture(RUN, ep, c.packet(raw, 9, 9))
            elapsed = perf_counter()-start
            print(c.encode(row), file=primary, flush=True)
            for label in ('A','B','AB'):
                start = perf_counter()
                data, ticket = vr.record(RUN, row, label, Counter())
                assert elapsed + perf_counter()-start < 1
                key = vr.storage_key(RUN, row, label, 9)
                (folder/key).write_text(data)
                index[key] = ticket
    assert len(index) == 9
    (root/'original.json').write_text(c.encode(index))


def read(root, old):
    rows = [json.loads(s) for s in (root/'first.jsonl').read_text().splitlines()]
    assert len(rows) == 3
    index = json.loads((root/'original.json').read_text())
    manifest = root/'index.json'
    # Load only the lookup table. Padding is not extra decisions or observations.
    for count in (489, 490, 492, 1025, 489):
        items = dict(index)
        for i in range(count - len(index)):
            items[a.digest(['slot',i])] = a.digest(['ticket',i])
        manifest.write_text(c.encode(items))
        size = manifest.stat().st_size
        assert size == 1 + 134*count
        stats = Counter()
        for row in rows:
            for label in ('A','B','AB'):
                expected = 'mark' if (row['ep']=='1' or
                                      (row['ep']=='2' and label=='B')) else 'abstain'
                got = vr.read_file(root, RUN, row, label, 9)
                if old and size > LIMIT:
                    assert got == ('abstain','unreadable'), got
                else:
                    assert got == (expected,'ok'), got
                stats[got[1]] += 1
        print(c.encode([count, size, stats]))


def dense(root, old):
    # More than 300 genuine comparisons on one visible prefix.
    start = perf_counter()
    raw = a.candles([515,586]*350 + [515], 'l')
    row = vr.capture(RUN, '4', c.packet(raw, len(raw), len(raw)))
    (root/'dense.json').write_text(c.encode(row))
    assert row['answer']['action'] == 'mark'
    try:
        data, ticket = vr.record(RUN, row, 'AB', Counter())
    except ValueError as exc:
        assert not old and str(exc) == 'oversize vote', exc
        print('oversize vote rejected at source')
    else:
        assert old and len(data) > LIMIT
        c.answer = a.ballot = a.enot.scan = c.exact = c.strict = unavailable
        got = vr.restore(RUN, row, 'AB', len(raw), ticket, data)
        assert got == ('abstain','invalid_record')
        print('writer returned', len(data), 'reader', got)
    assert perf_counter()-start < 1


def faults(root):
    rows = [json.loads(s) for s in (root/'first.jsonl').read_text().splitlines()]
    index = json.loads((root/'original.json').read_text())
    row = rows[0]
    key = vr.storage_key(RUN, row, 'AB', 9)
    other = vr.storage_key(RUN, rows[1], 'AB', 9)
    for i in range(500):
        index[a.digest(['extra',i])] = a.digest(['ticket',i])
    manifest = root/'index.json'
    valid = c.encode(index).encode()
    assert valid.index(key.encode()) < len(valid)-268
    last = valid[-134:]
    repeated = valid[:-1]+b','+last
    missing = dict(index)
    del missing[key]
    wrong = dict(index)
    wrong[key] = index[other]
    for name, data in [
            ('truncated_tail', valid[:-1]),
            ('duplicate_tail', repeated),
            ('two_documents', valid+b'{}'),
            ('invalid_tail', valid[:-3]+b'!'+valid[-2:]),
            ('descending', valid[:-268]+last[:-1]+b','+valid[-268:-135]+b'}'),
            ('bad_start', b'['+valid[1:]),
            ('absent', c.encode(missing).encode()),
            ('wrong_ticket', c.encode(wrong).encode())]:
        assert len(data) > LIMIT
        manifest.write_bytes(data)
        result, why = vr.read_file(root, RUN, row, 'AB', 9)
        assert result == 'abstain' and why != 'ok', name
        print(name, why)
    manifest.write_bytes(valid)
    assert vr.read_file(root, RUN, row, 'AB', 9) == ('mark','ok')
    print('recovered')


def edge(root):
    # A new low shelf. Pad only the test run ID, outside the anonymous input.
    raw = a.candles([517,526,535,562,526,515,542,562,562,532,512], 'l')
    p = c.packet(raw, 11, 11)
    for size in (0, LIMIT, LIMIT+1):
        run = RUN if not size else RUN+'x'*(size-base_size)
        row = vr.capture(run, '5', p)
        (root/('edge-'+str(size))).write_text(c.encode(row))
        assert row['answer']['action'] == 'candidate'
        try:
            data, ticket = vr.record(run, row, 'A', Counter())
        except ValueError as exc:
            assert size == LIMIT+1 and str(exc) == 'oversize vote'
            print('one byte over rejected')
        else:
            assert size <= LIMIT
            if not size:
                base_size = len(data.encode())
            else:
                assert len(data.encode()) == size
                (root/'edge-ticket').write_text(ticket)
                (root/'edge-vote').write_text(data)
                (root/'edge-run').write_text(run)


def edge_read(root):
    run = (root/'edge-run').read_text()
    row = json.loads((root/('edge-'+str(LIMIT))).read_text())
    data = (root/'edge-vote').read_text()
    ticket = (root/'edge-ticket').read_text()
    assert len(data.encode()) == LIMIT
    assert vr.restore(run, row, 'A', 11, ticket, data) == ('candidate','ok')
    assert vr.restore(run, row, 'A', 11, ticket, data+' ') == ('abstain','invalid_record')
    print('exact byte limit restored, trailing byte rejected')


if __name__ == '__main__':
    sys.addaudithook(a.offline)
    op, version, path = sys.argv[1:]
    assert version in ('before','after')
    if op == 'write':
        write(Path(path))
    elif op == 'dense':
        dense(Path(path), version == 'before')
    elif op == 'edge':
        edge(Path(path))
    else:
        c.answer = a.ballot = a.enot.scan = c.exact = c.strict = unavailable
        if op == 'read':
            read(Path(path), version == 'before')
        else:
            assert version == 'after'
            {'faults':faults, 'edge_read':edge_read}[op](Path(path))
