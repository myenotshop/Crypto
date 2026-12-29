"""V97. Optional candidate overlay on blink_panel for labelled YUV420p clips.

Based on the absolute-colour search and partition proposed in #1207.
All candidates are ambiguous. No claim about identity, absence or timing.
Both recordings, including every audio track, still require full review.
"""
import blink_panel as panel

np = panel.np
SCALES = (1, 2, 2)
MARGIN = 3
LIMIT = 8


def _mask(frame, colour):
    planes = [abs(p.astype('i2') - value) <= tol
              for p, value, tol in zip(frame, colour, (14, 9, 9))]
    return planes[0] & (planes[1] & planes[2]).repeat(2, 0).repeat(2, 1)


def _counts(mask, h, w):
    # At most 1920*1080 samples, including in intermediate sums.
    table = np.pad(mask, ((1, 0), (1, 0))).cumsum(0, dtype='i4').cumsum(1, dtype='i4')
    return (table[h:, w:] - table[:-h, w:]) - (table[h:, :-w] - table[:-h, :-w])


def _search(src, trial, ref, box, reasons):
    x, y, r, b = box
    h, w = b-y, r-x
    g = MARGIN
    flags = set(reasons).intersection(('weak', 'background', 'control'))
    # Check every plane, including partial tiles at the bottom and right.
    if any(abs(np.subtract(a, k, dtype='i2')).max() > 9 for a, k in zip(src, ref)):
        flags.add('control_frame')
    if flags:
        return [], False, sorted(flags)

    colour = [float(np.median(p[panel._cut(box, z)])) for p, z in zip(src, SCALES)]
    target = _mask(trial, colour)
    core = _counts(target, h, w)
    live = core >= .60*h*w
    for frame in (src, ref):
        old = _mask(frame, colour)
        if old[y:b, x:r].mean() < .75:
            return [], False, ['template']
        live &= _counts(old, h, w) < .5*h*w
    # Only non-overlapping locations. Changes at/near the label remain accounted.
    live[max(0, y-h+1):max(0, b), max(0, x-w+1):max(0, r)] = False
    if not live.any():
        return [], False, []
    ring = _counts(np.pad(target, g), h+2*g, w+2*g) - core
    # Rank, never certify. A visible fragment of a larger icon can score perfectly.
    score = core.astype('f4') / (h*w) - .5*ring / ((h+2*g)*(w+2*g)-h*w)
    score[~live] = -1
    places = []
    while len(places) < LIMIT and score.max() >= 0:
        i, j = divmod(int(score.argmax()), score.shape[1])
        area = (j, i, j+w, i+h)
        edge = min(j, i, target.shape[1]-j-w, target.shape[0]-i-h) < g
        places.append(dict(box=area, clipped_ring=edge, fraction=float(core[i, j])/(h*w)))
        score[max(0, i-h+1):i+h, max(0, j-w+1):j+w] = -1
    return places, bool(score.max() >= 0), []


def _partition(trial, ref, box, places, skipped):
    parts = dict(site=0, near=0, candidate=0, unsearched=0, rest=0)
    areas = [('site', box), ('near', panel._pad(box, 10))]
    areas.extend(('candidate', p['box']) for p in places)
    for a, k, z in zip(trial, ref, SCALES):
        delta = a != k
        for label, rect in areas:
            region = delta[panel._cut(rect, z)]
            parts[label] += int(region.sum())
            region[:] = False
        parts['unsearched' if skipped else 'rest'] += int(delta.sum())
    return parts


def inspect(source, copy, control, size, count, marks):
    """Same contract as blink_panel. busy is absent on unavailable/unlabelled rows.

    Counts are copy vs control, in priority order site, near, candidate, then
    unsearched if skipped, rest otherwise. They never count coverage.
    more refers to unsuppressed disjoint proposals only.
    """
    inputs = (source, copy, control)
    panel.loss._require(all(type(seq) in (list, tuple) for _, seq in inputs))
    frozen = [(times, tuple(seq)) for times, seq in inputs]
    result = panel.inspect(*frozen, size, count, marks)
    (name, rows), = result['marks'].items()
    start, path = marks[name]
    for row in rows:
        if 'changed_samples' not in row:
            continue
        n = row['frame']
        box = path[n-start]
        src, trial, ref = [tuple(panel.loss._planes(seq[n], size)) for _, seq in frozen]
        places, more, why = _search(src, trial, ref, box, row['reasons'])
        parts = _partition(trial, ref, box, places, bool(why))
        panel.loss._require(sum(parts.values()) == row['changed_samples'])
        row['busy'] = dict(hint='uncertain' if why or not places else 'possible_locations',
                           places=places, more=more, reasons=why, changed_parts=parts,
                           full_review_required=True)
    return result
