"""V91. Offline inspection of labelled synthetic pairs, never review credit.

Labels: name -> (first frame, sequence of boxes or None). Outside that
sequence the mark is known absent. Inside, None means unknown. Exact means
at least one geometric witness, not coverage of every frame or causality.
review() is an isolated test harness: never run it alongside other reviews.
"""
from collections import Counter, defaultdict
from math import isfinite
from unittest.mock import patch

import clip_timing as ct
from mark_loss import STAGES


def check(condition):
    if not condition:
        raise ValueError("inconsistent focus evidence")


def intersects(a, b):
    return all(max(a[k], b[k]) < min(a[k+2], b[k+2]) for k in range(2))


def valid(box):
    return (len(box) == 4 and all(type(x) is int for x in box)
            and 0 <= box[0] < box[2] and 0 <= box[1] < box[3])


def union(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def tracks(events, index, clock):
    # As in V89, preserve the order of the preceding frame for tied distances.
    paths, last = [], {}
    prev = -1
    for a, b, hits in events:
        i = index.get(a, -1)
        check(i > prev and clock[i][1] == b and 0 < len(hits) <= 4)
        pool = last if i == prev+1 else {}
        last = {}
        prev = i
        for power, rect in hits:
            check(valid(rect) and isfinite(power) and power > 6)
            def distance(key):
                end = paths[key][-1][2]
                return max(abs(rect[j]-end[j]) for j in (0, 1))
            key = min(pool, key=distance, default=None)
            if key is None or distance(key) > 16:
                key = len(paths)
                paths.append([])
            else:
                del pool[key]
            paths[key].append((i, power, rect))
            last[key] = True
    peaks = [max(path, key=lambda hit: hit[1]) for path in paths]
    return sorted(zip(peaks, paths), key=lambda pair: -pair[0][1])


def trace(bounds, count, events, runs, crowded, marks, gates=None, observed=None):
    check(type(count) is int and 0 < count <= min(len(bounds), 18000))
    clock = [tuple(map(float, span)) for span in bounds]
    end = 0.
    for a, b in clock:
        check(a == end and a < b and isfinite(b))
        end = b
    until = clock[count-1][1]
    index = {clock[i][0]: i for i in range(count)}
    stops = {clock[i][1]: i+1 for i in range(count)}
    for spans in (runs, crowded):
        prev = -1
        for a, b, *_ in spans:
            check(a in index and b in stops and prev <= a < b)
            prev = b
    paths = tracks(events, index, clock)
    by_frame = defaultdict(list)
    candidates = []
    for rank, ((i, strength, rect), path) in enumerate(paths, 1):
        a, b = clock[path[0][0]][0], clock[path[-1][0]][1]
        candidates.append(('V88', a, b, strength, rect, clock[i][0]))
        for j, power, box in path:
            by_frame[j].append((box, power, rank, i, rect, strength))
    primary = candidates[:24]
    for a, b, strength, rect in sorted(runs, key=lambda row: -row[2]):
        check(valid(rect) and isfinite(strength))
        if b-a <= .600000001 and not any(
                a <= t < b and other == rect for *_, other, t in primary):
            candidates.append(('V87', a, b, strength, rect, None))
    places = [dict(source=kind, difference_s=[a, b], peak=power, box=box,
                   peak_s=t, replay_s=[max(0., a-.2), min(until, b+.2)])
              for kind, a, b, power, box, t in candidates[:24]]
    spill = union(row[1:3] for row in candidates[24:])
    duration = sum(b-a for a, b in union(p['replay_s'] for p in places))
    expected = dict(method='V88', state='review_order', review_credit=False,
                    places=places, overflow_s=spill, doubts_s=[r[:2] for r in runs],
                    crowded_s=crowded, shortlist_s=round(duration, 6),
                    overloaded=bool(spill or crowded or duration >= .8*until))
    focus = ct._focus_order(events, runs, crowded, until)
    check({k: v for k, v in focus.items() if k != 'note'} == expected)
    expected['unmeasured_s'] = [[until, end]] if count < len(clock) else []
    if observed is not None:
        check({k: v for k, v in observed.items() if k != 'note'} == expected)

    reports = {}
    for name, (start, boxes) in marks.items():
        check(type(start) is int and boxes and 0 <= start <= len(clock)-len(boxes))
        check(all(b is None or valid(b) for b in boxes))
        reasons = [None]*len(boxes) if gates is None else gates.get(name, [])
        check(len(reasons) == len(boxes))

        def covers(i, rect):
            if not start <= i < start+len(boxes):
                return False
            label = boxes[i-start]
            return None if label is None else intersects(label, rect)

        exact, possible, rows = [], [], []
        for pos, p in enumerate(places, 1):
            a, b = p['difference_s']
            indices = (range(index[a], stops[b]) if p['peak_s'] is None
                       else [index[p['peak_s']]])
            seen = {covers(i, p['box']) for i in indices}
            if seen == {True}:
                exact.append(pos)
            elif seen != {False}:
                possible.append(pos)
        for i, label in enumerate(boxes, start):
            gate = reasons[i-start]
            row = dict(frame=i, state='unknown', hits=[], gate=gate, replay=[])
            rows.append(row)
            if i >= count or label is None:
                check(gate is None)
                continue
            a, b = clock[i]
            def during(span):
                return span[0] < b and span[1] > a
            row['replay'] = [n for n, p in enumerate(places, 1) if during(p['replay_s'])]
            for key in ('overflow_s', 'crowded_s', 'doubts_s'):
                row[key] = any(map(during, expected[key]))
            for box, value, rank, j, rect, strength in by_frame[i]:
                if intersects(label, box):
                    cause = {True: 'kept', False: 'peak', None: 'peak_unknown'}[covers(j, rect)]
                    if rank > 24:
                        cause = 'limit' if cause == 'kept' else cause+'+limit'
                    path = paths[rank-1][1]
                    row['hits'].append(dict(rank=rank, box=box, value=value, fate=cause,
                                            track_frames=[path[0][0], path[-1][0]+1],
                                            peak_frame=j, peak_box=rect, peak=strength))
            check(gate is None or (gate in STAGES and (gate == 'reached') == bool(row['hits'])))
            states = sorted({hit['fate'] for hit in row['hits']})
            row['state'] = '|'.join(states) or 'not_reached'
        summary = Counter(r['state'] for r in rows)
        complete = not any('unknown' in s for s in summary)
        verdict = ('exact' if exact else 'unknown' if possible or not complete else
                   'replay_only' if any(r['replay'] for r in rows) else 'absent')
        reports[name] = dict(verdict=verdict, exact=exact, possible=possible, frames=rows,
                             states=dict(summary), mixed=len(summary) > 1, complete=complete)
    return dict(focus=expected, tracks=len(paths), marks=reports,
                cutoff=paths[23][0][1] if len(paths) >= 24 else None)


def review(paths, bounds, size, count, marks, gates=None):
    """Inspect the actual selection in a single-threaded fixture."""
    with patch.object(ct, '_focus_order', wraps=ct._focus_order) as capture:
        result = ct._review_places(paths, bounds, size, count)
    check(capture.call_count == 1)
    events, runs, crowded, until = capture.call_args.args
    check(until == float(bounds[count-1][1]))
    return trace(bounds, count, events, runs, crowded, marks, gates, result['focus'])
