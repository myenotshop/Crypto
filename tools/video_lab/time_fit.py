"""V93. Synthetic YUV420p triples only. No correction or review credit.

One offset over an observed prefix. Positive d compares copy[j] to control[j-d].
Implements the sequence/clean-plate test from ACK #1193 with conservative
pixel gates. All hypotheses are conditional on labels and search range.
"""
from fractions import Fraction
import triple_check as tc

np = tc.np
require = tc.trace.check


def _region(size, boxes, pad=0):
    w, h = size
    pixels = np.zeros((h, w), bool)
    for x, y, r, b in boxes:
        pixels[max(0, y-pad):b+pad, max(0, x-pad):r+pad] = True
    uv = pixels.reshape(h//2, 2, w//2, 2).any(axis=(1, 3))
    return np.concatenate((pixels.ravel(), uv.ravel(), uv.ravel()))


def _peak(a, b):
    return int(np.abs(np.subtract(a, b, dtype=np.int16)).max(initial=0))


def _compare(a, b, mask, size, *, absolute=False):
    # Reject only coherent change. A lone outlier still prevents a match.
    delta = np.subtract(a, b, dtype=np.int16)
    if absolute:
        delta = np.abs(delta)
    if np.abs(delta).max(initial=0) <= 3:
        return True
    if np.abs(delta).max(initial=0) > 6:
        w, h = size
        field = np.zeros(mask.size, dtype=np.int16)
        field[mask] = delta
        for plane, width in zip(np.split(field, [w*h, w*h*5//4]), (w, w//2, w//2)):
            if not plane.any():
                continue
            grid = plane.reshape(-1, width)
            rows, cols = np.nonzero(grid)
            crop = grid[max(0, rows.min()-3):rows.max()+4,
                        max(0, cols.min()-3):cols.max()+4]
            if tc._signal(crop) > 6:
                return False
    return None


def _background(size, labels, valid, controls, region):
    # Every position must have a labelled, stable view without the mark.
    if None in labels:
        return None
    lo = np.full(region.sum(), 255, dtype='u1')
    hi = np.zeros_like(lo)
    for i in valid:
        box = labels[i]
        clear = ~_region(size, [box] if box else [], 2)[region]
        np.minimum(lo, controls[i], out=lo, where=clear)
        np.maximum(hi, controls[i], out=hi, where=clear)
    if (hi < lo).any() or _peak(lo, hi) > 3:
        return None
    return (lo.astype('i2') + hi) // 2


def _analyse(raw, size, labels, bound):
    boxes = [b for b in labels if b]
    n = len(labels)
    region = _region(size, boxes)
    away = ~_region(size, boxes, 4)
    source, copy, control = [[np.frombuffer(f, 'u1') for f in seq] for seq in raw]
    a, c, k = [[frame[region] for frame in seq] for seq in (source, copy, control)]
    off = [i for i in range(n) if _peak(a[i], k[i]) > 12
           or _compare(a[i], k[i], region, size, absolute=True) is False]
    valid = [i for i, b in enumerate(labels) if b is not None and i not in off]
    plate = _background(size, labels, valid, k, region) if boxes else None

    def compare(x, y):
        return _compare(x, y, region, size)

    visible = set()
    for i in valid:
        if labels[i] and (plate is None or compare(k[i], plate) is False):
            src, _, ref = raw
            if min(tc._measure(f, f, f, size, labels[i])['contrast']
                   for f in (src[i], ref[i])) > 6:
                visible.add(i)

    frames = []
    shifts = {d: {key: [] for key in
              ('match', 'empty', 'blank', 'refuted', 'open', 'outside', 'unexplained')}
              for d in range(-bound, bound+1)}
    for j, sample in enumerate(c):
        same = {i: compare(sample, k[i]) for i in valid}
        seen = sorted(i for i in visible if same[i])
        blank = compare(sample, plate) if plate is not None else None
        if seen:
            blank = False
        frames.append(dict(frame=j, shows=seen, blank=blank,
                           empty_like=[i for i in valid if not labels[i] and same[i]]))
        for d, row in shifts.items():
            i = j-d
            if not 0 <= i < n:
                key = 'outside'
            elif same.get(i) is None or (labels[i] and i not in visible):
                key = 'open'
            elif same[i]:
                key = 'match' if labels[i] else 'empty'
            elif blank is True and labels[i]:
                key = 'blank'
            elif blank is None:
                key = 'unexplained'
            else:
                key = 'refuted'
            row[key].append(j)

    possible = [d for d, row in shifts.items() if not row['refuted']]
    scope = 'unknown'
    if not visible:
        verdict = 'unknown'
    elif all(f['blank'] for f in frames):
        verdict = 'blank_everywhere'
    elif not possible:
        verdict = 'no_fit'
    elif len(possible) > 1:
        verdict = 'ambiguous'
    else:
        d, = possible
        row = shifts[d]
        verdict = next((state for flag, state in (
            (len(row['match']) < 3, 'weak'), (row['unexplained'], 'unexplained'),
            (row['open'], 'partial'), (row['blank'], 'shift_with_blanks'))
                        if flag), 'shift')
        if verdict.startswith('shift') and away.any() and None not in labels:
            # A contradiction away from the mark is evidence against a
            # whole-picture shift. Silence there does not prove one.
            for j in range(n):
                i = j-d
                if (0 <= i < n and _peak(source[i][away], control[i][away]) <= 3
                        and _compare(copy[j][away], control[i][away], away, size) is False):
                    scope = 'background_conflict'
                    break
    return dict(verdict=verdict, shifts=shifts, possible=possible, frames=frames,
                scope=scope, plate=plate is not None, control_off=off)


def inspect(source, copy, control, size, count, marks, bound=None):
    """V92 input. Outside the label interval = absent, None = unknown.
    Clock, pixels and labels beyond count never participate in evidence.
    Seconds are exact offsets at frame starts, not an audio measurement.
    """
    require(type(count) is int and 1 <= count <= 120 and isinstance(marks, dict) and marks)
    tc.loss._validate(size, (0, 0, 1, 1))
    require(size[0]*size[1] <= 1920*1080)
    if bound is None:
        bound = min(12, count//2)
    require(type(bound) is int and 0 <= bound <= count//2)
    total = len(source[0])
    clock, raw = [], []
    for times, data in (source, copy, control):
        require(count <= total == len(times) == len(data))
        seq = []
        for j in range(count):
            start, stop = times[j]
            require(type(start) in (int, Fraction) and type(stop) in (int, Fraction)
                    and start == (clock[j-1][1] if j else 0) and start < stop)
            if not raw:
                clock.append((start, stop))
            else:
                require(clock[j] == (start, stop))
            frame = data[j]
            require(type(frame) is bytes and len(frame) == size[0]*size[1]*3//2)
            seq.append(frame)
        raw.append(seq)
    reports = {}
    for name, (first, track) in marks.items():
        require(type(first) is int and 0 <= first and 0 < len(track) <= total-first)
        labels = [()] * count
        for j in range(first, min(count, first+len(track))):
            box = track[j-first]
            if box is not None:
                tc.loss._validate(size, box)
            labels[j] = box
        r = _analyse(raw, size, labels, bound)
        r['seconds'] = {d: sorted({clock[j][0]-clock[j-d][0] for j in range(count)
                                   if 0 <= j-d < count}) for d in r['possible']}
        reports[name] = r
    return dict(marks=reports, searched=[-bound, bound], unmeasured=total-count,
                review_credit=False)
