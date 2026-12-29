"""V95. Offline review of one labelled YUV420p track, following #1200.

A flat patch in the copy is a review hint only. Even exact decoded equality
cannot rule out an edit. No timing inference, selection or review credit.
"""
from fractions import Fraction

import mark_loss as loss

np = loss.np


def _observe(frames, size, box):
    l, top, right, bottom = box
    detail = []
    flags = set()
    changed = remote = 0
    for k, (a, c, r) in enumerate(zip(*(loss._planes(f, size) for f in frames))):
        scale = 2 if k else 1
        x, y = l//scale, top//scale
        w, h = (right+scale-1)//scale, (bottom+scale-1)//scale
        pad = 10//scale
        i, j = max(0, y-pad), max(0, x-pad)
        win = np.s_[i:h+pad, j:w+pad]
        core = np.s_[y-i:h-i, x-j:w-j]
        delta = np.abs(np.subtract(c, r, dtype=np.int16))
        changed += int(np.count_nonzero(delta))
        delta[win] = 0
        remote = max(remote, int(delta.max()))
        src, trial, ref = (p[win].astype(float) for p in (a, c, r))
        ring = np.ones(src.shape, bool)
        ring[core] = False
        if ring.sum() < 16:
            flags.add('background')
            continue
        base = float(np.median(src[ring]))
        if np.max(abs(src[ring]-base)) > 6:
            flags.add('background')
        if np.max(abs(ref-src)) > 9:
            flags.add('control')
        if np.max(abs(trial[ring]-base)) > 6:
            flags.add('nearby')
        template = src[core]-base
        if abs(template).max() <= 3:
            if np.max(abs(trial[core]-ref[core])) > 3:
                flags.add('other_plane')
            continue
        if abs(template).max() < 14 or np.count_nonzero(abs(template) >= 10) < 4:
            flags.add('weak')
            continue
        # Retain the V94 projection but fit only to the labelled site.
        def share(p):
            return float(np.sum((p[core]-base)*template)/np.sum(template**2))

        control, residual = share(ref), share(trial)
        detail.append((k, control, residual))
        if not .75 <= control <= 1.25:
            flags.add('control')
        if abs(residual) >= .12 or np.max(abs(trial[core]-base)) > 3:
            flags.add('residual')
    if not detail:
        flags.add('weak')
    if remote > 10:
        flags.add('remote_change')
    if not changed:
        flags.add('equal_to_control')
    return dict(state='uncertain' if flags else 'candidate', reasons=sorted(flags),
                planes=detail, changed_samples=changed, remote_peak=remote)


def inspect(source, copy, control, size, count, marks):
    """Same clocks as blink.inspect. None denotes an unavailable frame/label.
    changed_samples counts all decoded Y,U,V differences from control.
    remote_peak includes all samples outside the padded mark window.
    """
    require = loss._require
    loss._validate(size, (0, 0, 1, 1))
    require(size[0]*size[1] <= 1920*1080)
    require(type(count) is int and 1 <= count <= 120)
    require(isinstance(marks, dict) and len(marks) == 1)
    name, (start, path) = next(iter(marks.items()))
    total = len(source[0])
    require(type(start) is int and start >= 0 and 0 < len(path) <= total-start)
    inputs = source, copy, control
    require(all(count <= total == len(clock) == len(seq) for clock, seq in inputs))
    rows = []
    stop = 0
    for n in range(count):
        span = source[0][n]
        frames = []
        for times, seq in inputs:
            left, right = times[n]
            require(type(left) in (int, Fraction) and type(right) in (int, Fraction))
            require(left == stop and right > left and right == span[1])
            frame = seq[n]
            require(frame is None or
                    (type(frame) is bytes and len(frame) == size[0]*size[1]*3//2))
            frames.append(frame)
        stop = span[1]
        row = dict(frame=n, span=tuple(span), state='outside')
        if start <= n < start+len(path):
            box = path[n-start]
            if box is not None:
                loss._validate(size, box)
            if None in frames:
                row.update(state='missing')
            elif box is None:
                row.update(state='unknown')
            else:
                row.update(_observe(frames, size, box))
        rows.append(row)
    return dict(marks={name: rows}, unmeasured=total-count, review_credit=False)
