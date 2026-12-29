"""V90. Offline diagnostics for labelled synthetic YUV420p pairs only.

A gate describes selection, never semantic evidence. No media or journal writes.
Call diagnose once per mark. Clocks are sequences of adjacent half-open spans
in common exact ticks. Readers return immutable bytes or None for missing data.
"""
from collections import Counter
from fractions import Fraction

import clip_timing as ct

np = ct.np
STAGES = ('threshold', 'surround', 'neighbour', 'limit', 'reached')


def _require(ok):
    if not ok:
        raise ValueError('Incompatible diagnostic inputs or selection mismatch')


def _planes(frame, size):
    w, h = size
    _require(type(frame) is bytes and len(frame) == w*h*3//2)
    for part, scale in zip(np.split(np.frombuffer(frame, 'u1'), [w*h, w*h*5//4]), (1, 2, 2)):
        yield part.reshape(h//scale, w//scale)


def _scores(a, b, size):
    # Generalize the V89 offline oracle, also keeping unsigned responses.
    w, h = size
    maps = np.zeros((2, h//4-1, w//4-1))
    for x, y in zip(_planes(a, size), _planes(b, size)):
        side = 4*x.shape[1]//w
        d = np.subtract(x, y, dtype='i2').reshape(h//4, side, w//4, side)
        for out, tiles in zip(maps, (abs(d.mean((1, 3))), abs(d).mean((1, 3)))):
            values = np.lib.stride_tricks.sliding_window_view(tiles, (2, 2))
            np.maximum(out, values.mean((-2, -1)), out=out)
    return maps


def _ring(a):
    # Separable running sums. Zero outside the frame, including in the counts.
    def square(k):
        x = a
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (k+1, k)
            p = np.pad(x, pad).cumsum(axis)
            width = 2*k+1
            x = p[width:] - p[:-width] if not axis else p[:, width:] - p[:, :-width]
        return x
    return square(9) - square(3)


def _validate(size, box):
    w, h = size
    l, top, r, bottom = box
    _require(all(type(i) is int for i in (*size, *box)))
    _require(min(size) >= 8 and w % 4 == h % 4 == 0)
    _require(0 <= l < r <= w and 0 <= top < bottom <= h)


def explain(copy, source, size, box):
    """Classify every overlapping window and cross-check production before returning."""
    _validate(size, box)
    score, unsigned = _scores(copy, source, size)
    y, x = np.ogrid[:score.shape[0], :score.shape[1]]
    l, top, right, bottom = box
    overlap = (x*4 < right) & (x*4+8 > l) & (y*4 < bottom) & (y*4+8 > top)
    mass = _ring(score)
    counts = _ring(np.ones_like(score))
    eligible = (score > 6) & (score*counts > 3*mass)
    stage = np.where(score <= 6, 0, np.where(eligible, 3, 1))
    live = np.where(eligible, score, 0)
    hits = []
    while len(hits) < 4 and live.any():
        i, j = divmod(int(live.argmax()), live.shape[1])
        hits.append((float(live[i, j]), [4*j, 4*i, 4*j+8, 4*i+8]))
        area = (abs(y-i) <= 6) & (abs(x-j) <= 6)
        stage[area & (live > 0)] = 2
        live[area] = 0
        stage[i, j] = 4
    more = bool(live.any())
    _require((hits, more) == ct._isolated_marks(copy, source, size))
    best = int(stage[overlap].max())
    mask = overlap & (stage == best)
    i, j = divmod(int(np.where(mask, score, -1).argmax()), score.shape[1])
    ring = (np.maximum(abs(y-i), abs(x-j)) >= 4) & (np.maximum(abs(y-i), abs(x-j)) <= 9)
    # Geometric overlap of windows does not establish who caused a difference.
    share = float(score[ring & overlap].sum()/mass[i, j]) if mass[i, j] else None
    return dict(gate=STAGES[best], hits=hits, more=more,
                windows=dict(zip(STAGES, np.bincount(stage[overlap], minlength=5).tolist())),
                witness=[4*j, 4*i, 4*j+8, 4*i+8], strength=float(score[i, j]),
                ring_overlap=share, cancelled=int(np.count_nonzero(
                    overlap & (stage == 0) & (unsigned > 6))))


def diagnose(source, cut, size, start, boxes, control=None, *, until=None):
    """Input pairs are (clock, reader). until is exclusive, never read the tail."""
    clock = tuple(map(tuple, source[0]))
    _require(clock and all(type(t) in (int, Fraction) for pair in clock for t in pair))
    _require(all(a < b and (not i or clock[i-1][1] == a)
                 for i, (a, b) in enumerate(clock)))
    for pair in (cut, control):
        if pair is not None:
            other = tuple(map(tuple, pair[0]))
            _require(other == clock and all(type(t) in (int, Fraction)
                                            for span in other for t in span))
    until = len(clock) if until is None else until
    _require(type(until) is int and 0 <= until <= len(clock))
    boxes = tuple(tuple(b) for b in boxes)
    _require(type(start) is int and boxes and 0 <= start <= len(clock)-len(boxes))
    for b in boxes:
        _validate(size, b)
    rows = []
    for i, box in enumerate(boxes, start):
        row = dict(frame=i, cause='unknown', gate=None, pair='unknown', control_gate=None)
        rows.append(row)
        if i >= until:
            continue
        a, b, k = (pair[1](i) if pair is not None else None for pair in (source, cut, control))
        for data in (a, b, k):
            if data is not None:
                tuple(_planes(data, size))
        if a is None or b is None:
            continue
        row.update(explain(b, a, size, box))
        row['cause'] = row['gate']
        if k is not None:
            row['control_gate'] = explain(k, a, size, box)['gate']
            l, top, r, bot = box
            def region(plane, s):
                return plane[top//s:(bot+s-1)//s, l//s:(r+s-1)//s]
            same = all(np.array_equal(region(u, s), region(v, s))
                       for u, v, s in zip(_planes(k, size), _planes(b, size), (1, 2, 2)))
            if k == b:
                row['pair'] = row['cause'] = 'indistinguishable'
            else:
                row['pair'] = 'same_near_mark' if same else 'different'
    causes = Counter(row['cause'] for row in rows)
    return dict(frames=rows, causes=dict(causes), mixed=len(causes) > 1)
