"""Check the frozen archive against coordinated drift and later transfer loss. No media output."""
import contextlib
import inspect
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

if not __debug__:
    raise RuntimeError('requires assertions')
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gap30_guard import TOPICS, open_archive, matches
from bundle import Incomplete, encode, digest


def reject(fn, *args):
    try:
        fn(*args)
    except Incomplete:
        return
    raise AssertionError('expected controlled refusal')


def before_snapshot():
    # Interpose only after live annotation lookups, before witness.clean_inputs.
    run = runpy.run_path
    changed = []
    def wrap(path, *args, **kwargs):
        result = run(path, *args, **kwargs)
        if Path(path).name == 'annotations.py':
            c = result['m']['c']
            c[1740] = c[1740][:3] + (c[1740][-1] + '!',)
            changed.append(1740)
        return result
    with patch.object(runpy, 'run_path', wrap):
        try:
            open_archive()
        except Incomplete as exc:
            frames = []
            tb = exc.__traceback__
            while tb:
                frames.append(tb.tb_frame.f_code.co_name)
                tb = tb.tb_next
            assert changed == [1740] and 'clean_inputs' in frames
        else:
            raise AssertionError('accepted a damaged pre-snapshot cue')
    print('before snapshot 1740 refused inside witness.clean_inputs')


def replace(t, i, v):
    return t[:i] + (v,) + t[i+1:]


def run():
    before_snapshot()
    issue, verify = open_archive()
    # Test-only access to the ordinary mutable source, never to the reference pool.
    scope = inspect.getclosurevars(issue).nonlocals
    live, current = scope['live'], scope['current']
    ref, c = live['ref'], live['c']
    old_get, old_verify = live['get'], live['verify']
    clean = {}
    cuts = 0
    for topic, lo, hi in TOPICS:
        for side in 'AB':
            packet = issue(topic, side)
            clean[topic,side] = packet
            verify(topic, side, packet)
            print(topic, side, lo, hi, 'parts', packet[4][0], packet[4][-1],
                  'records', len(packet[5]), 'cues', len(packet[3]))
            for stop in range(lo, hi):
                short = old_get(side, lo, stop)
                old_verify(short, side, lo, stop)
                reject(verify, topic, side, short)
                cuts += 1
    print('right cuts refused', cuts)
    topic, side = 'correction', 'A'
    valid = clean[topic, side]
    assert valid[4] == tuple(range(340,353))

    def trial(label, mutation):
        # Both live issuance and the original check see the same altered state.
        with contextlib.ExitStack() as stack:
            def change(mapping, key, value):
                old = mapping[key]
                stack.callback(mapping.__setitem__, key, old)
                mapping[key] = value
            mutation(change)
            lo, hi = current[topic]
            bad = old_get(side, lo, hi)
            assert not matches(bad, valid)
            old_verify(bad, side, lo, hi, True)
            reject(issue, topic, side)
            verify(topic, side, valid)
            reject(verify, topic, side, bad)
        # Receiver gets a complete envelope assembled from the damaged copy.
        reject(verify, topic, side, bad)
        assert matches(issue(topic,side), valid)
        print(label, 'old shared accepted, issue refused, original retained, transfer refused')

    for j in (340, 352):
        def hide_part(change):
            edge = 'right' if j == 340 else 'left'
            axis = live['windows'].__globals__
            change(axis, edge, replace(axis[edge], j-1, 2016 if j == 340 else 2069))
            for n in range(2017, 2069):
                change(live['oracle'], n, live['oracle'][n] - {j})
        trial(f'part {j}', hide_part)

    # Run both human (one-based) and archive (zero-based) interpretations of 345 and 348.
    for i in (344, 345):
        def hide_zoom(change):
            board = (side, 'part-'+str(i))
            zoom = (side, 'zoom-'+str(i))
            assert live['stage_keys'][side,i+1] == (board,zoom)
            rec = json.loads(ref[board])
            rec['reply']['detail'] = []
            rec['output'] = digest(encode(rec['reply']))
            change(ref, board, encode(rec))
            change(live['stage_keys'], (side,i+1), (board,))
        trial(f'hidden A zoom-{i}', hide_zoom)

    for i in (347, 348):
        for stage in ('part', 'zoom'):
            def altered_text(change):
                key = (side, stage+'-'+str(i))
                rec = json.loads(ref[key])
                rec['reply']['rules'] += '!'
                rec['output'] = digest(encode(rec['reply']))
                change(ref, key, encode(rec))
            trial(f'changed A {stage}-{i}', altered_text)

    def changed_cue(change):
        old = c[2062]
        assert old[-1].count('однією') == 1
        change(c, 2062, old[:3] + (old[-1].replace('однією', 'трьома'),))
    trial('cue 2062', changed_cue)
    trial('topic cut 2025', lambda change:change(current, topic, (2017, 2025)))

    # Independent post-assembly mutations of the original envelope only.
    def without_parts(parts):
        kept = tuple(j for j in valid[4] if j not in parts)
        take = [i for i, key in enumerate(valid[5]) if 1 + int(key[1].split('-')[1]) in kept]
        return valid[:4] + (kept,) + tuple(tuple(t[i] for i in take) for t in valid[5:])

    after = [without_parts({340}), without_parts({352})]
    for i in (344, 345):
        k = valid[5].index(('A', 'zoom-' + str(i)))
        after.append(valid[:5] + tuple(t[:k]+t[k+1:] for t in valid[5:]))
    for i in (347, 348):
        for stage in ('part', 'zoom'):
            k = valid[5].index(('A', f'{stage}-{i}'))
            record = json.loads(valid[6][k])
            record['reply']['rules'] += '?'
            record['output'] = digest(encode(record['reply']))
            after.append(replace(valid, 6, replace(valid[6], k, encode(record))))
    idx = 2062 - valid[1]
    cue = valid[3][idx]
    edited = cue[:-1] + (cue[-1].replace('однією', 'трьома'),)
    after.append(replace(valid, 3, replace(valid[3], idx, edited)))
    short = without_parts(set(range(346, 353)))
    short = replace(replace(short, 2, 2025), 3, short[3][:9])
    old_verify(short, side, 2017, 2025, True)
    after.append(short)
    for envelope in after:
        reject(verify, topic, side, envelope)
    print('direct post-assembly substitutions refused', len(after))

    # Also remove a record from transmitted data without altering the original index.
    omitted = 0
    for (name,s), pack in clean.items():
        for i in range(len(pack[5])):
            bad = pack[:5] + tuple(t[:i]+t[i+1:] for t in pack[5:])
            reject(verify, name, s, bad)
            omitted += 1
        assert matches(issue(name,s), pack)
    print('paired key and payload omissions refused', omitted)
    print('all 8 clean packets accepted before and after')
    reject(verify, topic, 'B', valid)
    reject(verify, 'adding', side, valid)


if __name__ == '__main__':
    run()
