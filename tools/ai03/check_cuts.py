"""Open SIM/M1 storage regression. One episode, multiple cuts, one directory."""
from collections import Counter
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_anchors as a
import vote_receipt as vr
from check_vote_replay import unavailable

c = a.c
RUN = 'open-cuts'
LABELS = ('A', 'B', 'AB')


def write(root):
    folder = root/'votes'
    folder.mkdir(parents=True)
    index = {}
    with (root/'first.jsonl').open('x') as stream:
        for ep, side in enumerate('hl'):
            raw = a.candles([511,521,529,535,572,546,529,511,520,572,572,525,510], side)
            raw[8]['received'] = 13
            for t in (12, 13):
                p = c.packet(raw, t, 13)
                row = vr.capture(RUN, str(ep), p)
                print(c.encode(row), file=stream, flush=True)
                assert row['answer']['action'] == ('abstain' if t == 12 else 'candidate')
                for label in LABELS:
                    calls = Counter()
                    data, ticket = vr.record(RUN, row, label, calls)
                    assert sum(calls.values()) == (0 if t == 12 else len(label))
                    if hasattr(vr, 'storage_key'):
                        key = vr.storage_key(RUN, row, label, t)
                        assert key not in index
                    else:
                        # The original single-cut fixture used ep + '-' + label.
                        key = row['ep'] + '-' + label
                    (folder/key).write_text(data)
                    index[key] = ticket
    (root/'index.json').write_text(c.encode(index))
    print('files', len(index))


def read(root):
    counts = Counter()
    rows = [json.loads(s) for s in (root/'first.jsonl').read_text().splitlines()]
    assert len(rows) == 4
    for row in reversed(rows):
        t = row['packet']['t']
        for label in LABELS:
            result = vr.read_file(root, RUN, row, label, t)
            print(c.encode([row['ep'], t, label, result]))
            if t == 12 and not hasattr(vr, 'storage_key'):
                assert result == ('abstain', 'context')
                counts['lost'] += 1
                continue
            expected = 'candidate' if t == 13 and label == 'A' else 'abstain'
            assert result == (expected, 'ok')
            counts['restored'] += 1
            for run, cut in [(RUN, 25-t), ('other', t)]:
                action, reason = vr.read_file(root, run, row, label, cut)
                assert action == 'abstain' and reason != 'ok'
                counts['rejected'] += 1
    print(c.encode(counts))
    if hasattr(vr, 'storage_key'):
        assert counts == dict(restored=12, rejected=24)
    else:
        assert counts == dict(restored=6, lost=6, rejected=12)


if __name__ == '__main__':
    sys.addaudithook(a.offline)
    op, path = sys.argv[1:]
    if op == 'read':
        c.answer = a.ballot = a.enot.scan = c.exact = c.strict = unavailable
    {'write': write, 'read': read}[op](Path(path))
