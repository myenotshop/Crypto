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


if __name__ == '__main__':
    sys.addaudithook(a.offline)
    op, version, path = sys.argv[1:]
    assert version in ('before','after')
    if op == 'write':
        write(Path(path))
    elif op == 'dense':
        dense(Path(path), version == 'before')
    else:
        assert op == 'read'
        c.answer = a.ballot = a.enot.scan = c.exact = c.strict = unavailable
        read(Path(path), version == 'before')
