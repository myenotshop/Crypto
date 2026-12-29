"""V92. Single-threaded synthetic YUV420p bench. No review or training credit.

Use (exact seconds spans, immutable frames) per input, with aligned clocks.
Control is intended to preserve the mark. Neither its identity nor label
placement can be certified from pixel differences. No semantic verdicts.
"""
from contextlib import nullcontext
from fractions import Fraction
from unittest.mock import patch

import focus_trace as trace
import mark_loss as loss

np = loss.np


def _parts(data, rect, step):
    x, y, r, b = rect
    return (data[(y+step-1)//step:b//step, (x+step-1)//step:r//step],
            data[y//step:(b+step-1)//step, x//step:(r+step-1)//step])


def _signal(delta):
    if not delta.size:
        return 0.
    shape = tuple(min(axis, 4) for axis in delta.shape)
    blocks = np.lib.stride_tricks.sliding_window_view(delta, shape)
    return float(np.abs(blocks.mean(axis=(-2, -1))).max())


def _measure(source, copy, control, size, box):
    x, y, r, b = box
    w, h = size
    left, top, right, bottom = max(x-4, 0), max(y-4, 0), min(w, r+4), min(h, b+4)
    strips = [(left, top, right, y), (left, b, right, bottom),
              (left, y, x, b), (r, y, right, b)]
    signal = noise = peak = baseline = contrast = nearby = 0.
    planes = [loss._planes(data, size) for data in (source, copy, control)]
    for s, a, c, k in zip((1, 2, 2), *planes):
        mask = np.zeros_like(a, dtype=bool)
        for strip in strips:
            _parts(mask, strip, s)[0].fill(True)
            u, v = [_parts(p, strip, s)[0] for p in (c, k)]
            nearby = max(nearby, _signal(np.subtract(u, v, dtype='i2')))
        label, region = _parts(a, box, s)
        if mask.any():
            contrast = max(contrast, _signal(label - np.median(a[mask])))
        ci, co = _parts(c, box, s)
        ki, ko = _parts(k, box, s)
        signal = max(signal, _signal(np.subtract(ci, ki, dtype='i2')))
        # Opposite signs may cancel. Never call a high residual quiet.
        residual = np.abs(np.subtract(co, ko, dtype='i2'))
        peak = max(peak, float(residual.max()))
        noise = max(noise, _signal(residual))
        baseline = max(baseline, _signal(np.abs(np.subtract(ko, region, dtype='i2'))))
    if baseline > 6:
        state = 'control_off'
    elif contrast <= 6:
        state = 'flat'
    elif signal > max(6, 2*baseline):
        state = 'beside' if nearby >= 2*signal else 'differs'
    else:
        state = 'quiet' if peak <= 3 else 'grey'
    return dict(local=state, signal=signal, absolute=noise, peak=peak,
                nearby=nearby, baseline=baseline, contrast=contrast)


def _matches(frame, reference, size, box):
    for s, p, q in zip((1, 2, 2), loss._planes(frame, size), loss._planes(reference, size)):
        u, v = [_parts(data, box, s)[1] for data in (p, q)]
        if np.abs(np.subtract(u, v, dtype='i2')).max() > 3:
            return False
    return True


def inspect(source, copy, control, size, count, marks):
    """V91 marks. None means unknown. count limits evidence to a prefix."""
    check = trace.check
    check(type(count) is int and 0 < count <= 18000 and marks)
    loss._validate(size, (0, 0, 1, 1))
    check(size[0]*size[1] <= 1920*1080)
    clock = None
    inputs = []
    for times, data in (source, copy, control):
        spans = tuple(map(tuple, times))
        check(count <= len(spans) == len(data) and (clock is None or clock == spans))
        last = 0
        for start, end in spans:
            check(type(start) in (Fraction, int) and type(end) in (Fraction, int)
                  and start == last and start < end)
            last = end
        clock = spans
        frames = tuple(data[i] for i in range(count))
        for frame in frames:
            tuple(loss._planes(frame, size))
        inputs.append(frames)
    origin, trial, kept = inputs
    evidence = {}
    gates = {'copy': {}, 'control': {}}
    for name, (start, labels) in marks.items():
        check(type(start) is int and labels and 0 <= start <= len(clock)-len(labels))
        rows = []
        for side in gates:
            gates[side][name] = [None]*len(labels)
        for j, box in enumerate(labels):
            i = start+j
            row = dict(frame=i, local='unknown', lag_candidates=[])
            rows.append(row)
            if box is None:
                continue
            loss._validate(size, box)
            if i >= count:
                continue
            row.update(_measure(origin[i], trial[i], kept[i], size, box))
            for side, data in [('copy', trial), ('control', kept)]:
                gates[side][name][j] = loss.explain(data[i], origin[i], size, box)['gate']
            if row['local'] == 'differs':
                row['lag_candidates'] = [d for d in (-2, -1, 1, 2) if 0 <= i+d < count
                                         and _matches(trial[i+d], kept[i], size, box)]
        evidence[name] = rows

    def memory(frames, dimensions, total):
        check(dimensions == size and total == len(clock))
        return nullcontext(frames.__getitem__)

    views = {}
    with patch.object(trace.ct, 'detail_reader', memory):
        for side, data in [('copy', trial), ('control', kept)]:
            views[side] = trace.review([data, origin], clock, size, count, marks, gates[side])
    for name, rows in evidence.items():
        for j, row in enumerate(rows):
            t = float(clock[row['frame']][0])
            for side, view in views.items():
                report = view['marks'][name]
                detail = report['frames'][j]
                # A kept track can peak on another frame. V87 has no peak time.
                peaks, uncertain = [], []
                for pos in report['exact'] + report['possible']:
                    place = view['focus']['places'][pos-1]
                    a, b = place['difference_s']
                    if place['peak_s'] == t:
                        (peaks if pos in report['exact'] else uncertain).append(pos)
                    elif place['peak_s'] is None and a <= t < b:
                        uncertain.append(pos)
                row[side] = dict(detail, peaks=peaks, uncertain=uncertain)
            hint = row['copy']
            state = row['local']
            reading = 'undecided'
            if state in ('quiet', 'differs') and not row['lag_candidates']:
                if hint['peaks']:
                    reading = 'changed_at_peak' if state == 'differs' else 'hint_unsupported'
                elif not hint['uncertain'] and 'unknown' not in hint['state']:
                    reading = 'changed_without_peak' if state == 'differs' else 'no_change_seen'
            row['reading'] = reading
    return dict(marks=evidence, review_credit=False,
                focus={side: view['focus'] for side, view in views.items()})
