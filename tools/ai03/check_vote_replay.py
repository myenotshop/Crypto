"""Offline diagnostic for the three published open check_anchors.py matrices."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_anchors as a

LOGS = {
    'base': 'e4f493fc404dab86dea6948aae2d373f1efba25e348b11dbc0b57d2b318d7a36',
    'hq': 'f395993c427983ad8ead55b46610baf94b24076e9df557eac51f47b50dcf5386',
    'shift': 'ee5a7431d9cfa136004505c52535aadb786322d440a4ea19db07b164ccc880d9',
}


def unavailable(*args, **kwargs):
    raise AssertionError('replay must not call the decision program or either advisor')


def decode(view, out, labels, raw):
    # Narrow control for the pinned logs only. No re-evaluation of the candles.
    if view is None:
        if out['action'] != 'abstain' or raw is not None:
            raise ValueError('incomplete input')
        return None
    if labels not in ('A', 'B', 'AB') or type(raw) is not list or len(raw) != len(labels):
        raise ValueError('missing or extra ballot')
    expected = set(a.keys(out['sides'], a.digest(view)))
    result = []
    for records in raw:
        seen = set()
        ballot = []
        for key, passed in records:
            if (type(key) is not list or len(key) != 7 or type(passed) is not bool
                    or not all(type(k) is int for k in key[2:6])
                    or not all(type(k) is str for k in (key[0], key[1], key[6]))):
                raise ValueError('wrong record type')
            obj = tuple(key)
            if obj not in expected or obj in seen:
                raise ValueError('wrong or repeated object')
            seen.add(obj)
            ballot.append((obj, passed))
        if seen != expected:
            raise ValueError('missing object')
        result.append(ballot)
    return result


def negative_checks(view, out, votes):
    key, passed = votes[0][0]
    stale = ['other'] + key[1:]
    for broken in ([], [[]], [[(stale, passed)]], [votes[0]*2], [[(key, 'false')]]):
        try:
            decode(view, out, 'A', broken)
        except ValueError:
            continue
        raise AssertionError('accepted invalid record')


def replay(name, path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != LOGS[name]:
        raise ValueError('unexpected log digest')
    first = {}
    seen = set()
    checks = False
    counts = {mode: Counter() for mode in ('A','B','AB')}
    for line in raw.splitlines():
        row = json.loads(line)
        if row.get('stage') == 'on':
            first[row['ep']] = row
        if not row.get('mode','').startswith('bound/'):
            continue
        ep, labels = row['ep'], row['mode'].split('/')[1]
        assert (ep, labels) not in seen
        seen.add((ep, labels))
        out = first[ep]['answer']
        view = a.snapshot(first[ep]['input'])
        votes = row['votes']
        stats = counts[labels]
        decoded = decode(view, out, labels, votes)
        if view is None:
            assert row['action'] == 'abstain'
            stats['no_vote'] += 1
            continue
        if not checks and labels == 'A' and votes[0]:
            negative_checks(view, out, votes)
            checks = True
        try:
            direct = a.combine(view, out, votes)
        except TypeError as exc:
            assert str(exc) == "unhashable type: 'list'"
            stats['raw_type_error'] += 1
        else:
            assert direct == row['action']
            stats['raw_ok'] += 1
        restored = a.combine(view, out, decoded)
        assert restored == row['action']
        stats['decoded_ok'] += 1
        print(a.c.encode(dict(suite=name, ep=ep, mode=labels, restored=restored)))
    assert checks and len(first) == (48 if name == 'shift' else 36)
    assert len(seen) == 3*len(first)
    for stats in counts.values():
        assert stats['no_vote'] * 3 == len(first)
        assert stats['decoded_ok'] == stats['raw_ok'] + stats['raw_type_error']
        assert stats['no_vote'] + stats['decoded_ok'] == len(first)
        assert stats['raw_type_error'] > 0
    print(a.c.encode(dict(suite=name, counts=counts, rejected_mutations=5)))


if __name__ == '__main__':
    sys.addaudithook(a.offline)
    a.c.answer = a.ballot = a.c.exact = a.c.strict = unavailable
    for suite in LOGS:
        replay(suite, Path(sys.argv[1]) / (suite + '.log'))
