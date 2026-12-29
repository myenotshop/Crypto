"""V96. Review hints for a labelled solid mark and isolated rectangular changes.

Adapted from the panel search and sample partition in #1203. Only report
observations, never infer deletion, transfer, identity, sync or coverage.
A panel icon can be identical to a moved mark. Weak changes can be lost.
"""
import blink_local as local

loss, np = local.loss, local.np


def _cut(box, z):
    x, y, r, b = box
    return np.s_[y//z:(b+z-1)//z, x//z:(r+z-1)//z]


def _pad(box, margin):
    x, y, r, b = box
    return max(0, x-margin), max(0, y-margin), r+margin, b+margin


def _blocks(mask):
    # Split along empty rows/columns. Reject dense or ambiguous layouts.
    h, w = mask.shape
    todo, out = [(0, 0, w, h)], []
    while todo:
        x, y, r, b = todo.pop()
        m = mask[y:b, x:r]
        rows, cols = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
        if not rows.size:
            continue
        left, top = x+int(cols[0]), y+int(rows[0])
        right, bottom = x+int(cols[-1])+1, y+int(rows[-1])+1
        vr, vc = np.flatnonzero(np.diff(rows)>1), np.flatnonzero(np.diff(cols)>1)
        if vr.size:
            mid = y+int(rows[vr[0]])+1
            todo.extend([(left, top, right, mid), (left, mid, right, bottom)])
        elif vc.size:
            mid = x+int(cols[vc[0]])+1
            todo.extend([(left, top, mid, bottom), (mid, top, right, bottom)])
        else:
            out.append((left, top, right, bottom))
        if len(todo)+len(out) > 8:
            return None
    return out


def _signature(planes, box):
    # Signed contrast on all three planes, with a four-pixel quiet border.
    x, y, r, b = box
    h, w = planes[0].shape
    if min(x, y, w-r, h-b) < 4:
        return None
    values = []
    for p, z in zip(planes, (1, 2, 2)):
        tile = p[_cut(_pad(box, 4), z)]
        g = 4//z
        inside = tile[g:-g, g:-g]
        ring = np.ones(tile.shape, bool)
        ring[g:-g, g:-g] = False
        if np.ptp(inside) > 10 or np.ptp(tile[ring]) > 10:
            return None
        values.append(float(np.median(inside)-np.median(tile[ring])))
    return np.array(values)


def _describe(row, frames, size, box):
    src, trial, ref = (list(loss._planes(f, size)) for f in frames)
    mask = np.zeros((size[1], size[0]), bool)
    parts = dict(site=0, near=0, similar=0, rest=0)
    remaining = []
    bad = False
    for a, c, r, z in zip(src, trial, ref, (1, 2, 2)):
        bad |= bool(np.max(abs(np.subtract(a, r, dtype='i2'))) > 9)
        delta = abs(np.subtract(c, r, dtype='i2'))
        left = delta != 0
        for key, area in [('site', box), ('near', _pad(box, 10))]:
            cut = _cut(area, z)
            parts[key] += int(left[cut].sum())
            left[cut] = False
        remaining.append(left)
        active = left & (delta > 10)
        mask |= active if z == 1 else active.repeat(2, 0).repeat(2, 1)

    row.update(local=row['state'], hint='uncertain', changed_parts=parts, matches=[])
    blocks = _blocks(mask)
    template = _signature(src, box)
    why = set(row['reasons']) - {'remote_change'}
    if bad:
        why.add('control_frame')
    if template is None or max(abs(template)) < 14:
        why.add('template')
    if blocks is None:
        why.add('complex')
    x, y, r, b = box
    for area in blocks or []:
        l, t, end, stop = area
        shape = end-l, stop-t
        sig = _signature(trial, area)
        if sig is None or not mask[t:stop, l:end].all():
            why.add('texture')
        elif shape == (r-x, b-y):
            old = [_signature(p, area) for p in (src, ref)]
            if (template is not None and all(v is not None and max(abs(v)) <= 6 for v in old)
                    and np.all(abs(sig-template) <= np.maximum(4, abs(template)*.15))):
                row['matches'].append(area)
                for left, z in zip(remaining, (1, 2, 2)):
                    cut = _cut(area, z)
                    parts['similar'] += int(left[cut].sum())
                    left[cut] = False
            else:
                why.add('different_object')
        elif shape[0] <= 2*(r-x) and shape[1] <= 2*(b-y):
            why.add('size')
    parts['rest'] = sum(int(left.sum()) for left in remaining)
    loss._require(sum(parts.values()) == row['changed_samples'])
    if len(row['matches']) > 1:
        why.add('multiple')
    row['panel_reasons'] = sorted(why)
    if not why:
        row['hint'] = 'flat_with_match' if row['matches'] else 'flat_no_match'


def inspect(source, copy, control, size, count, marks):
    """As blink_local.inspect, stable lists/tuples of immutable frames. Keep V95 states intact."""
    inputs = source, copy, control
    loss._require(all(type(seq) in (tuple, list) for _, seq in inputs))
    loss._require(type(count) is int and 1 <= count <= 120)
    # Freeze frame references. Only the requested prefix is analysed.
    loss._require(all(len(clock) == len(seq) for clock, seq in inputs))
    inputs = tuple((clock, tuple(seq))
                   for clock, seq in inputs)
    result = local.inspect(*inputs, size, count, marks)
    (name, rows), = result['marks'].items()
    first, path = marks[name]
    for row in rows:
        if 'changed_samples' in row:
            i = row['frame']
            _describe(row, [seq[i] for _, seq in inputs], size, path[i-first])
    return result
