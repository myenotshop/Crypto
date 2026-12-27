"""Open synthetic AI03 replay test. Use distinct processes for write and read."""
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path
from time import perf_counter
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_vote_replay as old
from check_anchors import c
import vote_receipt as vr
import check_anchors as a


def examples():
    for i, (side, kind) in enumerate(product('hl', ('near','exact','flat','none','gap','wait'))):
        v = [511, 519, 552, 517, 512, 518, 521, 550, 516, 512]
        if kind in ('exact', 'flat'):
            v[7] = 552
        if kind == 'flat':
            v[8] = 552
        if kind == 'none':
            v[7] = 544
        rows = a.candles(v, side)
        if kind == 'gap':
            rows[2]['received'] = 11
        t = 8 if kind == 'wait' else 10
        yield str(i), kind, c.packet(rows, t, 10)


def write(root):
    root.mkdir()
    calls = Counter()
    with (root/'first.jsonl').open('x') as primary, (root/'modes.jsonl').open('x') as modes:
        for ep, kind, p in examples():
            start = perf_counter()
            row = vr.capture(RUN, ep, p)
            elapsed = perf_counter() - start
            print(c.encode(row), file=primary, flush=True)
            p, out = row['packet'], row['answer']
            assert out['action'] == dict(near='mark', exact='mark', flat='candidate',
                                         gap='abstain', wait='wait', none='no_match')[kind]
            for label in ('A', 'B', 'AB'):
                start = perf_counter()
                action, votes = a.consult(p, out, 'bound/'+label, calls)
                assert elapsed + perf_counter()-start < 1
                print(c.encode(dict(ep=ep, label=label, action=action, votes=votes)),
                      file=modes, flush=True)
    assert set(calls.values()) == {10} and len(calls) == 4
    print(c.encode(dict(first=12, stored=36, calls=calls)))


def load(root):
    first = [json.loads(s) for s in (root/'first.jsonl').read_text().splitlines()]
    modes = [json.loads(s) for s in (root/'modes.jsonl').read_text().splitlines()]
    assert len(first) == 12 and len(modes) == 36
    return {r['ep']:r for r in first}, {(r['ep'], r['label']):r for r in modes}


def reproduce(root):
    first, modes = load(root)
    changed = []
    for ep, row in first.items():
        view, out = a.snapshot(row['packet']), row['answer']
        if view is None:
            continue
        for wanted, other in [('A','B'), ('B','A')]:
            # Deliberate cross-wiring after extraction, not a change to the pinned log.
            raw = modes[ep,other]['votes']
            decoded = old.decode(view, out, wanted, raw)
            got = a.combine(view, out, decoded)
            if got != modes[ep,wanted]['action']:
                changed.append((ep, wanted, modes[ep,wanted]['action'], got))
    print(c.encode(changed))
    assert len(changed) == 8


RUN = 'open-28'


def save(root):
    first, modes = load(root)
    folder = root/'votes'
    folder.mkdir()
    calls = Counter()
    index = {}
    for (ep, label), mode in modes.items():
        start = perf_counter()
        data, receipt = vr.record(RUN, first[ep], label, calls)
        assert perf_counter() - start < 1
        assert json.loads(data)['action'] == mode['action']
        key = vr.storage_key(RUN, first[ep], label, first[ep]['packet']['t'])
        with (folder/key).open('x') as stream:
            stream.write(data)
        index[key] = receipt
    assert len(index) == 36 and sum(calls.values()) == 40
    (root/'index.json').write_text(c.encode(index))
    print(c.encode(dict(records=len(index), calls=calls)))


def verify(root):
    first, modes = load(root)
    index = json.loads((root/'index.json').read_text())
    counts = Counter()
    folder = root/'votes'
    for (ep, label), mode in modes.items():
        row = first[ep]
        key = vr.storage_key(RUN, row, label, row['packet']['t'])
        data = (folder/key).read_text()
        ctx = dict(run=RUN, first=row, label=label, at=row['packet']['t'],
                   receipt=index[key], data=data)
        assert vr.restore(**ctx) == (mode['action'], 'ok')
        counts['ok'] += 1
        print(c.encode([ep+'-'+label, mode['action'], 'ok']))

        def reject(case, **change):
            result, why = vr.restore(**dict(ctx, **change))
            assert result == 'abstain' and why != 'ok', (key, case, why)
            counts[case] += 1

        reject('previous_run', run='other')
        reject('previous_cut', at=ctx['at']+1)
        reject('before_cut', at=ctx['at']-1)
        reject('wrong_ep', first=dict(row, ep='other'))
        reject('no_receipt', receipt=None)
        reject('truncated', data=data[:-1])
        reject('missing_file', data=None)
        reject('old_format', data=c.encode(mode))
        reject('duplicate_field', data='{"action":"mark",'+data[1:])
        revised = deepcopy(row)
        revised['packet']['rows'][0]['c'] += 1
        reject('changed_input', first=revised)
        reject('changed_answer', first=dict(row, answer=dict(row['answer'], version='1.2')))
        other = vr.storage_key(RUN, row, 'A' if label != 'A' else 'B', ctx['at'])
        reject('other_mode', data=(folder/other).read_text(), receipt=index[other])
        # Even with a matching checksum, incompatible records must not load.
        def invalid(case, body):
            reject(case, data=c.encode(body), receipt=a.digest(body))

        for field in ('schema', 'policy', 'decision', 'first', 'mode'):
            obj = json.loads(data)
            obj['context'][field] = 'obsolete'
            invalid(field, obj)
        obj = json.loads(data)
        del obj['context']['at']
        invalid('missing_time', obj)
        obj = json.loads(data)
        obj['action'] = 'mark' if mode['action'] != 'mark' else 'abstain'
        invalid('wrong_result', obj)
        obj = json.loads(data)
        if obj['ballots'] is None:
            obj['ballots'] = []
            invalid('invented_vote', obj)
            continue
        obj['ballots'].pop()
        invalid('missing_ballot', obj)
        obj = json.loads(data)
        obj['ballots'][0]['source'] = 'B' if label[0] == 'A' else 'A'
        invalid('wrong_advisor', obj)
        obj = json.loads(data)
        if label == 'AB':
            obj['ballots'].reverse()
            invalid('reversed', obj)
        obj = json.loads(data)
        records = obj['ballots'][0]['records']
        if records:
            records[0][1] = not records[0][1]
            reject('flipped', data=c.encode(obj))
            obj = json.loads(data)
            obj['ballots'][0]['records'][0][0][2] += 1
            invalid('wrong_anchor', obj)
            obj = json.loads(data)
            obj['ballots'][0]['records'][0][0][5] += 1
            invalid('wrong_confirmation', obj)
    assert counts['ok'] == 36
    print(c.encode(dict(counts=counts, rejected=sum(counts.values())-counts['ok'])))


def twins(root):
    # Equal prices, two simultaneous pairs, opposite outcomes of the equality test.
    root.mkdir()
    rows = a.candles([519,559,522,524,557,519,520,557,518,516], 'h')
    with (root/'first.jsonl').open('x') as primary:
        for name, run, ep, t, delayed in [
                ('current', 'r2', 'x', 10, False),
                ('old', 'r1', 'x', 10, False),
                ('other', 'r2', 'y', 10, False),
                ('earlier', 'r2', 'x', 9, False),
                ('later_receipt', 'r2', 'x', 10, True)]:
            data = deepcopy(rows)
            if delayed:
                data[8]['received'] = 10
            start = perf_counter()
            p = c.packet(data, t, 10)
            row = vr.capture(run, ep, p)
            elapsed = perf_counter()-start
            print(c.encode([name, run, row]), file=primary, flush=True)
            start = perf_counter()
            body, ticket = vr.record(run, row, 'AB', Counter())
            assert elapsed + perf_counter()-start < 1
            assert json.loads(body)['action'] == 'mark'
            assert [v for _,v in json.loads(body)['ballots'][0]['records']] == [False, True]
            (root/name).write_text(body)
            (root/(name+'.ticket')).write_text(ticket)


def swap(root):
    entries = [json.loads(s) for s in (root/'first.jsonl').read_text().splitlines()]
    assert len(entries) == 5
    _, current_run, current = entries[0]
    for name, run, row in entries:
        data = (root/name).read_text()
        ticket = (root/(name+'.ticket')).read_text()
        assert vr.restore(run, row, 'AB', row['packet']['t'], ticket, data) == ('mark','ok')
        outcome = vr.restore(current_run, current, 'AB', 10, ticket, data)
        assert outcome == (('mark','ok') if name == 'current' else ('abstain','context'))
        print(c.encode([name, outcome]))
    # Mixing votes and matching labels from two versions under a current header.
    obj = json.loads((root/'current').read_text())
    obj['ballots'][1] = json.loads((root/'later_receipt').read_text())['ballots'][1]
    assert vr.restore(current_run, current, 'AB', 10, a.digest(obj),
                      c.encode(obj)) == ('abstain','invalid_record')
    print('mixed version rejected')


def files(root):
    from tempfile import TemporaryDirectory
    first, modes = load(root)
    for (ep,label), mode in modes.items():
        row = first[ep]
        got = vr.read_file(root, RUN, row, label, row['packet']['t'])
        assert got == (mode['action'],'ok')
    print('verified', len(modes))
    with TemporaryDirectory() as tmp:
        test = Path(tmp)
        (test/'votes').mkdir()
        key = vr.storage_key(RUN, first['1'], 'AB', 10)
        other = vr.storage_key(RUN, first['7'], 'AB', 10)
        index, vote = test/'index.json', test/'votes'/key
        original = (root/'votes'/key).read_bytes()
        ids = (root/'index.json').read_bytes()
        row = first['1']
        for name, manifest, data in [
                ('missing_index',None,original),
                ('invalid_index',ids[:10],original),
                ('duplicate_index',b'{"'+key.encode()+b'":"other",'+ids[1:],original),
                ('absent_key',b'{}',original),
                ('missing_data',ids,None),
                ('empty',ids,b''),
                ('truncated',ids,original[:-1]),
                ('bad_utf8',ids,b'\\xff'),
                ('oversize',ids,original + b' '*65537),
                ('wrong_file',ids,(root/'votes'/other).read_bytes()),
                ('two_records',ids,original+b'\\n'+original)]:
            for path, content in [(index, manifest),(vote,data)]:
                path.unlink(missing_ok=True)
                if content is not None:
                    path.write_bytes(content)
            action, reason = vr.read_file(test, RUN, row, 'AB', 10)
            assert action == 'abstain' and reason != 'ok'
            print(name, reason)
        vote.write_bytes(original)
        assert vr.read_file(test, RUN, row, 'AB', 10) == ('mark','ok')
        print('recovered')


if __name__ == '__main__':
    sys.addaudithook(a.offline)
    op, path = sys.argv[1:]
    if op in ('read','before','swap','files'):
        c.answer = a.ballot = c.exact = c.strict = a.enot.scan = old.unavailable
    {'write':write, 'before':reproduce, 'save':save, 'twins':twins, 'swap':swap, 'files':files, 'read':verify}[op](Path(path))
