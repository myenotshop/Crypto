"""V94. Offline candidate list for an isolated mark on a flat YUV420p field.

Uses the control-normalized projection suggested in #1197. No verdict on
preservation, cause or timing. A codec can erase a detail with no edit.
For shift hypotheses use time_fit separately. No journal or media writes.
"""
from fractions import Fraction
import mark_loss as loss

np = loss.np
check = loss._require


def _sample(frames, size, box):
    left, top, right, bottom = box
    evidence = []
    flat = identical = True
    for k, (a, c, r) in enumerate(zip(*(loss._planes(f, size) for f in frames))):
        scale = 2 if k else 1
        roi = (slice(top//scale, (bottom+scale-1)//scale),
               slice(left//scale, (right+scale-1)//scale))
        outside = np.ones(a.shape, bool)
        outside[roi] = False
        field = a[outside]
        if field.size < 16:
            return 'background', evidence
        base = float(np.median(field))
        if np.max(abs(field-base)) > 6 or np.max(abs(r[outside]-base)) > 8:
            return 'background', evidence
        flat &= bool(np.all(c == base))
        identical &= np.array_equal(c, r)
        template = a[roi].astype(float)-base
        peak = np.abs(template).max()
        if peak <= 3 and np.max(abs(r[roi]-base)) <= 3:
            continue
        if peak < 14 or np.count_nonzero(abs(template) >= 10) < 4:
            return 'weak', evidence
        # Fit a common brightness offset from the unmarked pixels, then
        # project the observed signal onto the source at the labelled site.
        def project(plane):
            signal = plane[roi]-float(np.median(plane[outside]))
            return float((signal*template).sum() / (template*template).sum())

        ref, residual = project(r), project(c)
        evidence.append((k, ref, residual))
        if not .75 <= ref <= 1.25 or np.max(abs(r[roi].astype(float)-a[roi])) > 10:
            return 'control', evidence
    if not evidence:
        return 'weak', evidence
    if identical:
        return 'same_pixels', evidence
    if flat and all(abs(x) < .12 for _, _, x in evidence):
        return 'candidate', evidence
    return 'uncertain', evidence


def inspect(source, copy, control, size, count, marks):
    """One track using time_fit clocks. Read only the measured prefix.
    same_pixels means byte equality to decoded control, never full credit.
    """
    check(type(count) is int and 1 <= count <= 120)
    check(isinstance(marks, dict) and len(marks) == 1)
    loss._validate(size, (0, 0, 1, 1))
    check(size[0]*size[1] <= 1920*1080)
    name, (first, track) = next(iter(marks.items()))
    total = len(source[0])
    check(type(first) is int and first >= 0 and 0 < len(track) <= total-first)
    triple = source, copy, control
    for times, seq in triple:
        check(count <= total == len(times) == len(seq))
    rows, stop = [], 0
    for i in range(count):
        frames = []
        for times, seq in triple:
            a, b = times[i]
            check(type(a) in (int, Fraction) and type(b) in (int, Fraction))
            check(a == stop and b > a and (not frames or b == end))
            end = b
            frame = seq[i]
            check(type(frame) is bytes and len(frame) == size[0]*size[1]*3//2)
            frames.append(frame)
        state, evidence = 'outside', []
        if first <= i < first+len(track):
            box = track[i-first]
            if box is None:
                state = 'unknown'
            else:
                loss._validate(size, box)
                state, evidence = _sample(frames, size, box)
        rows.append(dict(frame=i, span=(stop, end), state=state, planes=evidence))
        stop = end
    for i, row in enumerate(rows):
        if row['state'] == 'candidate':
            row['bounded'] = bool(i and i+1 < count and
                                  rows[i-1]['state'] == rows[i+1]['state'] == 'same_pixels')
    return dict(marks={name: rows}, unmeasured=total-count, review_credit=False)
