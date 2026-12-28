"""SIM/M1 only. Keep the receipt with the trusted first decision, apart from the vote file."""
from collections import Counter
from pathlib import Path
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_anchors as a
import strict_advisors as strict
from check_vote_replay import decode

SCHEMA = 'ai03.bound/2'
POLICY = strict.POLICY
DECISION = '1.1'
MAX_VOTE_BYTES = 65536


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate field')
        result[key] = value
    return result


def _binding(run, ep, packet, answer):
    if not all(type(s) is str and s.strip() for s in (run, ep)):
        raise ValueError('identity')
    return a.digest(dict(schema=SCHEMA, run=run, ep=ep, packet=packet, answer=answer))


def capture(run, ep, packet):
    """Freeze the anonymous visible packet and its first reply before any consultation."""
    strict.check_shelf(packet)
    p = json.loads(a.c.encode(packet), object_pairs_hook=_unique)
    if (type(p) is not dict or set(p) != {'t','length','tolerance','shelf','rows'}
            or type(p['t']) is not int or type(p['rows']) is not list
            or any(type(r) is not dict or type(r.get('received')) is not int
                   or r['received'] > p['t'] for r in p['rows'])):
        raise ValueError('expected a visible packet')
    out = a.c.answer(p)
    return dict(ep=ep, packet=p, answer=out, binding=_binding(run, ep, p, out))


def _context(run, first, label):
    if (type(first) is not dict or set(first) != {'ep','packet','answer','binding'}
            or label not in ('A','B','AB')):
        raise ValueError('first record or mode')
    ep, p, out = first['ep'], first['packet'], first['answer']
    strict.check_shelf(p)
    if first['binding'] != _binding(run, ep, p, out):
        raise ValueError('first reply does not match the capture')
    t = p['t']
    if (type(t) is not int or t <= 0 or type(out['t']) is not int or out['t'] != t
            or out['version'] != DECISION or a.enot.VERSION != DECISION):
        raise ValueError('clock or decision version')
    return dict(schema=SCHEMA, policy=POLICY, decision=DECISION, run=run, ep=ep,
                at=t, mode='bound/'+label, first=a.digest(first))


def record(run, first, label, calls: Counter):
    """Write-time only. Bind at source, before any extraction from a log."""
    context = _context(run, first, label)
    action, groups = strict.consult(first['packet'], first['answer'], context['mode'], calls)
    ballots = None if groups is None else [
        dict(source=name, records=items) for name, items in zip(label, groups, strict=True)]
    body = dict(context=context, ballots=ballots, action=action)
    data = a.c.encode(body)
    if len(data.encode('utf-8')) > MAX_VOTE_BYTES:
        raise ValueError('oversize vote')
    return data, a.digest(body)


def restore(run, first, label, at, receipt, data):
    """Read one stored vote set for exactly the requested historical cut.

    run, first, label, at and receipt must come from the caller's separate index.
    A refusal to read is distinct from a successfully replayed abstention.
    """
    try:
        context = _context(run, first, label)
        if type(at) is not int or at != context['at']:
            return 'abstain', 'wrong_cut'
        if (type(data) is not str or len(data) > MAX_VOTE_BYTES
                or len(data.encode('utf-8')) > MAX_VOTE_BYTES):
            return 'abstain', 'invalid_record'
        body = json.loads(data, object_pairs_hook=_unique)
        if type(body) is not dict or set(body) != {'context','action','ballots'}:
            return 'abstain', 'schema'
        if a.c.encode(body['context']) != a.c.encode(context):
            return 'abstain', 'context'
        if type(receipt) is not str or receipt != a.digest(body):
            return 'abstain', 'receipt'
        view, out = a.snapshot(first['packet']), first['answer']
        groups = body['ballots']
        raw = None
        if groups is not None:
            if type(groups) is not list or len(groups) != len(label):
                return 'abstain', 'count'
            raw = []
            for source, group in zip(label, groups, strict=True):
                if (type(group) is not dict or set(group) != {'source','records'}
                        or group['source'] != source):
                    return 'abstain', 'source'
                raw.append(group['records'])
        votes = decode(view, out, label, raw)
        if view is None:
            action = 'abstain'
        else:
            tagged = [strict.Ballot(k, v) for k,v in zip(label, votes, strict=True)]
            action = strict.combine(view, out, tagged, label)
        if action != body['action']:
            return 'abstain', 'action'
        return action, 'ok'
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError):
        return 'abstain', 'invalid_record'


def _read(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_VOTE_BYTES + 1)
    if len(data) > MAX_VOTE_BYTES:
        raise ValueError('oversize')
    return data.decode('utf-8')


# c.encode writes the manifest in sorted order, without spaces. Each
# entry includes its trailing comma or closing brace. A large index must
# be validated to the end, even when the requested key appears first.
_ENTRY = re.compile(rb'"([0-9a-f]{64})":"([0-9a-f]{64})"([,}])')
_ENTRY_BYTES = 2 * 64 + 6


def _lookup(path, key):
    with path.open('rb') as stream:
        # Preserve the original JSON reader for small, possibly pretty-printed indexes.
        prefix = stream.read(65537)
        if len(prefix) <= 65536:
            index = json.loads(prefix.decode('utf-8'), object_pairs_hook=_unique)
            if type(index) is not dict:
                raise ValueError('invalid index')
            return index.get(key)
        stream.seek(0)
        if stream.read(1) != b'{':
            raise ValueError('invalid index header')
        previous, wanted, ticket = b'', key.encode('ascii'), None
        while True:
            entry = _ENTRY.fullmatch(stream.read(_ENTRY_BYTES))
            if entry is None or entry[1] <= previous:
                raise ValueError('invalid or repeated index entry')
            previous = entry[1]
            if previous == wanted:
                ticket = entry[2].decode('ascii')
            if entry[3] == b'}':
                if stream.read(1):
                    raise ValueError('trailing index data')
                return ticket


def storage_key(run, first, label, at):
    """One local filename per captured context, never derived from a raw path."""
    context = _context(run, first, label)
    if type(at) is not int or at != context['at']:
        raise ValueError('wrong cut')
    return a.digest(context)


def read_file(root, run, first, label, at):
    """Read from a local trusted SIM directory using the separate run index."""
    try:
        key = storage_key(run, first, label, at)
        ticket = _lookup(root/'index.json', key)
        if ticket is None:
            return 'abstain', 'no_index_entry'
        return restore(run, first, label, at, ticket, _read(root/'votes'/key))
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return 'abstain', 'unreadable'
