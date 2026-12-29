"""V109. Optional candidate overlay on blink_panel for labelled YUV420p clips.

Based on the absolute-colour search and partition proposed in #1207.
Interior chroma check adapted from #1211, only on identical controls.
All candidates are ambiguous. No claim about identity, absence or timing.
Both recordings, including every audio track, still require full review.
"""
import blink_panel as panel

np = panel.np
SCALES = (1, 2, 2)
MARGIN = 3
LIMIT = 8


def _mask(frame, colour, tolerances=(14, 9, 9)):
    planes = [abs(p.astype('i2') - value) <= tol
              for p, value, tol in zip(frame, colour, tolerances)]
    return planes[0] & (planes[1] & planes[2]).repeat(2, 0).repeat(2, 1)


def _integral(mask):
    # At most 1920*1080 samples, including in intermediate sums.
    return np.pad(mask, ((1, 0), (1, 0))).cumsum(0, dtype='i4').cumsum(1, dtype='i4')


def _counts(mask, h, w):
    table = _integral(mask)
    return (table[h:, w:] - table[:-h, w:]) - (table[h:, :-w] - table[:-h, :-w])


def _run(strip, lo, hi):
    """Longest overlap with the proposal among majority-colour runs."""
    hits = strip.sum(axis=0)*2 >= len(strip)
    cuts = np.flatnonzero(np.diff(hits, prepend=False, append=False))
    best, length = None, 0
    for a, b in cuts.reshape(-1, 2).tolist():
        overlap = min(b, hi) - max(a, lo)
        if overlap > length:
            best, length = (a, b), overlap
        elif overlap == length:
            best = None
    return best


def _contrast(src, box, colour):
    levels = []
    x, y, _, _ = box
    for plane, z, level in zip(src, SCALES, colour):
        border = plane[panel._cut(panel._pad(box, 6), z)]
        h, w = plane[panel._cut(box, z)].shape
        i, j = min(y, 6)//z, min(x, 6)//z
        ring = np.ones(border.shape, bool)
        ring[i:i+h, j:j+w] = False
        levels.append(abs(float(np.median(border[ring]))-level) if ring.any() else 0)
    return levels


def _size(mask, area, contrast):
    """Local extent, adapted from #1214. A touching strip may be another mark."""
    x, y, r, b = area
    w, h = r-x, b-y
    pad = min(64, max(w, h))+4
    u, v = max(0, x-pad), max(0, y-pad)
    crop = mask[v:b+pad, u:r+pad]
    result = dict(state='unclear', extent=None, open=False, why=[])
    chroma = max(contrast[1:])
    if contrast[0] < 21 and chroma < 14:
        return dict(result, why=['weak'])
    rows = (y-v, b-v)
    for _ in range(2):
        cols = _run(crop[slice(*rows)], x-u, r-u)
        if not cols:
            return dict(result, why=['texture'])
        rows = _run(crop[:, slice(*cols)].T, y-v, b-v)
        if not rows:
            return dict(result, why=['texture'])
    a, c = cols
    t, d = rows
    height, width = crop.shape
    result.update(extent=(u+a, v+t, u+c, v+d),
                  open=min(a, t, width-c, height-d) == 0)
    dw, dh = c-a-w, d-t-h
    if min(u+a, v+t, mask.shape[1]-u-c, mask.shape[0]-v-d) <= 1:
        return dict(result, why=['edge'])
    if max(dw, dh) > (2 if chroma > 9 else 1):
        return dict(result, state='larger_or_touching')
    if result['open']:
        return dict(result, why=['window'])
    sides = (crop[t:d, max(0, a-3):a-1], crop[t:d, c+1:c+3],
             crop[max(0, t-3):t-1, a:c], crop[d+1:d+3, a:c])
    if any(side.size and side.mean() > .25 for side in sides):
        return dict(result, why=['contact'])
    # Do not turn a partially visible or mixed chroma cell into a verdict.
    if min(dw, dh) < -2:
        return dict(result, why=['partial'])
    if chroma > 9 and max(dw, dh) > 0:
        return dict(result, why=['chroma'])
    return dict(result, state='close')


def _rare(mask, box):
    """Visible 2..10 px ring only, excluding the actual clipped inner box."""
    def area(pad):
        return mask[panel._cut(panel._pad(box, pad), 1)]
    outer, inner = area(10), area(2)
    samples = outer.size - inner.size
    return samples >= 32 and 10 * (int(outer.sum()) - int(inner.sum())) <= samples


def _compressed(src, trial, box, colour, *, textured=False):
    """Conservative fallback for ringing near a strong rectangular mark.

    Require a quiet source surround and an almost solid interior. One luma
    pixel inset excludes partially mixed 4:2:0 cells on odd edges. Do not
    promote the result or silently drop the original background warning.
    Optional #1235 variant uses local rarity instead of quiet surroundings.
    """
    x, y, r, b = box
    h, w = b-y, r-x
    if min(h, w) < 8:
        return None
    contrast = []
    for plane, scale, level in zip(src, SCALES, colour):
        around = plane[panel._cut(panel._pad(box, 10), scale)]
        ring = np.ones(around.shape, bool)
        i, j = min(y, 10)//scale, min(x, 10)//scale
        height, width = plane[panel._cut(box, scale)].shape
        ring[i:i+height, j:j+width] = False
        values = around[ring]
        if values.size < 32:
            return None
        base = float(np.median(values))
        error = abs(values-base)
        if not textured and (error.max() > 28 or (error > 6).mean() > .12):
            return None
        contrast.append(abs(level-base))
    if textured:
        if contrast[0] < 21 and max(contrast[1:]) < 14:
            return None
    elif max(contrast) < 40:
        return None
    old = _mask(src, colour)
    if textured and not _rare(old, box):
        return None
    if old[y+1:b-1, x+1:r-1].mean() < .90:
        return None
    target = _mask(trial, colour)
    core = _counts(target, h, w)
    inside = _counts(target[1:-1, 1:-1], h-2, w-2)
    live = (inside >= .90*(h-2)*(w-2)) & (core >= .70*h*w)
    prior = _counts(old, h, w)
    live &= prior < .10*h*w
    if textured:
        # Check disjoint source matches before discarding the count table.
        prior[max(0, y-h+1):b, max(0, x-w+1):r] = 0
    twin = textured and bool(prior.max() >= .60*h*w)
    del prior
    # A larger solid icon can fill the interior. Reject extensions even
    # if just one side continues. Keep a one-pixel allowance for chroma.
    before = live.copy()
    padded = np.pad(target, 3)
    rows, cols = live.shape
    for dy in (0, h+4):
        live &= _counts(padded[dy:dy+rows+1, 3:-3], 2, w) < .65*w
    for dx in (0, w+4):
        live &= _counts(padded[3:-3, dx:dx+cols+1], h, 2) < .65*h
    return target, core, live, before & ~live, twin


def _isolation(rank, mask, core, h, w, sparse=None):
    """Rerank every surviving window in place, using one visible colour ring.

    Inspired by #1217. No peak sampling or second mask. A tie still resolves
    in raster order. An isolated toolbar icon can outrank the actual mark.
    """
    radius = min(64, max(h, w))
    height, width = mask.shape
    table = _integral(mask)
    x = np.arange(rank.shape[1])
    left, right = np.maximum(0, x-radius), np.minimum(width, x+w+radius)
    # Bound temporary arrays even on nearly solid 1080p frames.
    for start in range(0, len(rank), 64):
        block = rank[start:start+64]
        y, col = np.nonzero(block >= 0)
        if not y.size:
            continue
        i = start+y
        top, end = np.maximum(0, i-radius), np.minimum(height, i+h+radius)
        a, b = left[col], right[col]
        total = table[end, b]-table[end, a]-table[top, b]+table[top, a]
        outside = (end-top)*(b-a)-h*w
        density = (total-core[i, col])/np.maximum(1, outside)
        block[y, col] += 1 - density
        if sparse is not None:
            # Reuse the proposal mask. Suppressed positions stay negative in rank.
            sparse[i, col] = density <= .02


def _recover(src, trial, box, colour, target, core, site):
    """V106. Only for an empty textured search with an exact control.

    Adapted from the change test in #1238. Keep the strict colour mask,
    extent contract and weak-plane veto. Check both frames for rivals.
    """
    x, y, r, b = box
    h, w = b-y, r-x
    area = h*w
    if min(w, h) < 12 or core[y, x] > .15*area:
        return None
    # Wider tolerance only for vetoes and checking the visible extent.
    wide = (22, 13, 13)
    old = _mask(src, colour, wide)
    previous = _counts(old, h, w)
    previous[site] = 0
    if previous.max() >= .25*area:
        return None
    gained = _counts(target & ~old, h, w)
    gained[site] = 0
    i, j = divmod(int(gained.argmax()), gained.shape[1])
    if gained[i, j] < .62*area or previous[i, j] > .08*area:
        return None
    # No ties resolved by making a weak runner-up into a second hint.
    broad = _mask(trial, colour, wide)
    rivals = _counts(broad, h, w) >= .25*area
    # A second icon may decode outside even the wide colour band.
    # A large disjoint change only vetoes, never supplies a location.
    jump = np.zeros_like(target)
    for a, b_plane, scale in zip(src, trial, SCALES):
        delta = abs(np.subtract(a, b_plane, dtype='i2')) >= 32
        jump |= delta if scale == 1 else delta.repeat(2, 0).repeat(2, 1)
    rivals |= _counts(jump, h, w) >= .25*area
    rivals[site] = False
    rivals[max(0, i-h+1):i+h, max(0, j-w+1):j+w] = False
    if rivals.any():
        return None
    rect = (j, i, j+w, i+h)
    for p, z, value, tol in zip(trial, SCALES, colour, (3, 3, 3)):
        if abs(float(np.median(p[panel._cut(rect, z)]))-value) > tol:
            return None
    size = _size(broad, rect, _contrast(src, box, colour))
    if size['state'] != 'close':
        return None
    return dict(box=rect, size=size, fraction=float(core[i, j])/area,
                clipped_ring=min(j, i, target.shape[1]-j-w, target.shape[0]-i-h) < MARGIN)


def _search(src, trial, ref, box, reasons, *, prefer_sparse=False, busy_surround=False):
    x, y, r, b = box
    h, w = b-y, r-x
    g = MARGIN
    flags = set(reasons).intersection(('weak', 'background', 'control'))
    # Check every plane, including partial tiles at the bottom and right.
    if any(abs(np.subtract(a, k, dtype='i2')).max() > 9 for a, k in zip(src, ref)):
        flags.add('control_frame')
    fallback = flags == {'background'} and all(
        np.array_equal(a, k) for a, k in zip(src, ref))
    if flags and not fallback:
        return [], False, sorted(flags), [], False, [], False

    colour = [float(np.median(p[panel._cut(box, z)])) for p, z in zip(src, SCALES)]
    extensions = None
    if fallback:
        proposal = _compressed(src, trial, box, colour)
        if proposal is None and busy_surround:
            proposal = _compressed(src, trial, box, colour, textured=True)
            if proposal is not None:
                flags.add('busy_surround')
        if proposal is None:
            return [], False, sorted(flags), [], False, [], False
        target, core, live, extensions, twin = proposal
        flags.add('interior_search')
    else:
        target = _mask(trial, colour)
        core = _counts(target, h, w)
        live = core >= .60*h*w
        for frame in (src, ref):
            old = _mask(frame, colour)
            if old[y:b, x:r].mean() < .75:
                return [], False, ['template'], [], False, [], False
            live &= _counts(old, h, w) < .5*h*w
    # Only non-overlapping locations. Changes at/near the label remain accounted.
    site = np.s_[max(0, y-h+1):b, max(0, x-w+1):r]
    live[site] = False
    if extensions is not None:
        extensions[site] = False
    has_extra = extensions is not None and extensions.any()
    if not has_extra and not live.any():
        if 'busy_surround' in flags:
            hint = _recover(src, trial, box, colour, target, core, site)
            if hint is not None:
                return [hint], False, sorted(flags | {'change_search'}), [], False, [], False
        return [], False, sorted(flags), [], False, [], False
    ring = _counts(np.pad(target, g), h+2*g, w+2*g) - core
    # Rank, never certify. A visible fragment of a larger icon can score perfectly.
    score = core.astype('f4') / (h*w) - .5*ring / ((h+2*g)*(w+2*g)-h*w)
    contrast = _contrast(src, box, colour)

    def pick(rank, taken, limit=LIMIT, density=None):
        found = []

        def suppress(j, i):
            rank[max(0, i-h+1):i+h, max(0, j-w+1):j+w] = -1

        for item in taken:
            suppress(*item['box'][:2])
        while len(found) < limit and rank.max() >= 0:
            i, j = divmod(int(rank.argmax()), rank.shape[1])
            if density is not None:
                density.append(1.0 - (rank[i, j] - score[i, j]))
            area = (j, i, j+w, i+h)
            edge = min(j, i, target.shape[1]-j-w, target.shape[0]-i-h) < g
            found.append(dict(box=area, clipped_ring=edge, fraction=float(core[i, j])/(h*w),
                              size=_size(target, area, contrast)))
            suppress(j, i)
        return found, bool(rank.max() >= 0)

    remaining = np.where(live, score, -1)
    places, more = pick(remaining, ())
    extra, overflow = pick(np.where(extensions, score, -1), places) if has_extra else ([], False)
    # Ignore shifted windows overlapping the same object, but veto disjoint
    # extensions and competing locations. Keep the warning for manual review.
    if 'busy_surround' in flags:
        if extra:
            return [], False, sorted(flags | {'extension_veto'}), [], False, [], False
        if len(places) != 1 or places[0]['size']['state'] != 'close':
            return [], False, sorted(flags | {'ambiguous_extent'}), [], False, [], False
        # Compression can erase just enough of a second icon to fail the
        # strict interior test. A weaker disjoint match can veto, never win.
        rivals = core >= .60*h*w
        rivals[site] = False
        j, i = places[0]['box'][:2]
        rivals[max(0, i-h+1):i+h, max(0, j-w+1):j+w] = False
        if rivals.any():
            return [], False, sorted(flags | {'possible_rival'}), [], False, [], False
        # V107 / #1242. Only veto a substantially intact origin. A small
        # same-colour remnant also occurs after genuine moves. Keep the
        # box in that case, but flag the ambiguity. Never infer identity.
        if twin:
            flags.add('source_twin')
        if core[y, x] >= .90*h*w:
            return [], False, sorted(flags | {'original_visible'}), [], False, [], False
        if core[y, x] > .15*h*w:
            flags.add('original_partial')
        else:
            # Align the small crop to chroma cells, including odd origins.
            u, v = x % 2, y % 2
            aligned = (x-u, y-v, r+r%2, b+b%2)
            crop = [p[panel._cut(aligned, z)] for p, z in zip(trial, SCALES)]
            nearby = _mask(crop, colour, (22, 13, 13))
            if nearby[v:v+h, u:u+w].sum() > .15*h*w:
                flags.add('original_unclear')
    separate, hidden = [], False
    if more:
        # #1231. Keep the standard list available: a crowded icon may be real.
        density = [] if prefer_sparse else None
        _isolation(remaining, target, core, h, w, live if prefer_sparse else None)
        separate, hidden = pick(remaining, extra, density=density)
        if hidden and prefer_sparse:
            slots = sorted((k for k, value in enumerate(density) if value >= .04 - 1e-12),
                           key=density.__getitem__, reverse=True)[:2]
            if slots:
                # All original boxes, even displaced ones, are suppressed.
                # Any displaced box therefore witnesses hidden=True.
                remaining[~live] = -1
                replacements, _ = pick(remaining, (), limit=len(slots))
                for k, item in zip(slots, replacements):
                    separate[k] = item
    return places, more, sorted(flags), extra, overflow, separate, hidden


def _cover_warning(trial, box, places, colour):
    """Neighbour comparison from #1246, restricted to reliable interior samples.

    A genuine flat panel can produce the exact same pair. This flag only
    requests review. Keep the local working set bounded on large marks.
    """
    x, y, r, b = box
    w, h = r-x, b-y
    if min(w, h) < 8 or max(w, h) > 128:
        return False
    margin = 2*max(w, h)
    l, t, right, bottom = panel._pad(box, margin)
    l, t = l & ~1, t & ~1
    region = (l, t, right, bottom)
    planes = [p[panel._cut(region, z)] for p, z in zip(trial, SCALES)]
    rows, cols = planes[0].shape
    samples = [planes[0]] + [p.repeat(2, 0).repeat(2, 1)[:rows, :cols]
                             for p in planes[1:]]
    residue = np.ones((rows, cols), dtype=bool)
    for p, level, tol in zip(samples, colour, (22, 13, 13)):
        residue &= np.abs(p.astype('i2') - level) <= tol
    for item in places:
        a, c, d, e = panel._pad(item['box'], 2)
        residue[max(0, c-t):max(0, e-t), max(0, a-l):max(0, d-l)] = True
    usable = ~residue
    # Omit differences touching a masked pixel, including the preceding one.
    yy = samples[0].astype('i2')
    valid = usable[1:, 1:] & usable[1:, :-1] & usable[:-1, 1:]
    energy = np.zeros_like(yy)
    energy[1:, 1:] = (abs(np.diff(yy, axis=1)[1:]) +
                      abs(np.diff(yy, axis=0)[:, 1:])) * valid
    edges = np.zeros_like(usable)
    edges[1:, 1:] = valid
    x, y = x-l, y-t
    windows = [(x, y, w, h)]
    if w >= 16:
        windows.extend((u, y, w//2, h) for u in (x, x+w-w//2))
    if h >= 16:
        windows.extend((x, v, w, h//2) for v in (y, y+h-h//2))
    for u, v, width, height in windows:
        a, c = width-4, height-4
        site = (v+2, u+2)
        count = _counts(usable, c, a)
        near = count >= .75*a*c
        if not near[site]:
            continue
        near[max(0, y-c-1):y+h+2, max(0, x-a-1):x+w+2] = False
        if near.sum() < 4*width*height:
            continue
        # Require very low absolute variation too: codec smoothing alone
        # can halve texture in noisy scenes.
        n = _counts(edges, c, a)
        if n[site] >= .75*a*c:
            around = near & (n >= .75*a*c)
            variation = _counts(energy, c, a)/np.maximum(n, 1)
            if (variation[site] <= 1 and around.sum() >= 4*width*height
                    and 2*variation[site] < variation[around].min()):
                return True
        denom = np.maximum(count, 1)
        for p, gap in zip(samples, (6, 4, 4)):
            avg = _counts(p*usable, c, a)/denom
            levels = avg[near]
            if avg[site] < levels.min()-gap or avg[site] > levels.max()+gap:
                return True
    return False


def _copy_warning(trial, box, places, colour):
    """V109, adapted from #1249. Local luma repeat with discontinuous context.

    Bounded shortlist, never evidence of an edit. Genuine repeated icons
    can have exactly the same bytes. Compression can destroy a real match.
    """
    x, y, right, bottom = box
    w, h = right-x, bottom-y
    if min(w, h) < 12 or max(w, h) > 128:
        return False
    radius = 2*max(w, h)
    left, top, r, b = panel._pad(box, radius+8)
    left, top = left & ~1, top & ~1
    r, b = (r+1) & ~1, (b+1) & ~1
    patch = [p[panel._cut((left, top, r, b), scale)]
             for p, scale in zip(trial, SCALES)]
    light = patch[0].astype(np.int16)
    rows, cols = light.shape
    valid = ~_mask(patch, colour, (22, 13, 13))
    for place in places:
        a, c, d, e = panel._pad(place['box'], 2)
        valid[max(c-top, 0):max(e-top, 0), max(a-left, 0):max(d-left, 0)] = False

    x, y = x-left, y-top
    core = (x+2, y+2, w-4, h-4)
    def distance(rect, dx, dy):
        u, v, width, height = rect
        i, j = u+dx, v+dy
        if (min(u, v, i, j) < 0 or max(u, i)+width > cols or max(v, j)+height > rows):
            return None
        first = np.s_[v:v+height, u:u+width]
        second = np.s_[j:j+height, i:i+width]
        take = valid[first] & valid[second]
        n = np.count_nonzero(take)
        if 4*n < 3*take.size:
            return None
        return np.abs(light[first]-light[second]).sum(where=take)/n

    # Sample at most 64 points per possible donor. Only whole non-overlapping
    # rectangles within the stated radius compete for the 12 full checks.
    iy, ix = np.nonzero(valid[y+2:y+h-2, x+2:x+w-2])
    if 4*iy.size < 3*(w-4)*(h-4):
        return False
    score = np.zeros((rows-h+1, cols-w+1), dtype=np.int16)
    rh, rw = score.shape
    values = np.where(valid, light, np.int16(512))
    for k in np.linspace(0, iy.size-1, min(64, iy.size), dtype=int):
        i, j = int(iy[k])+2, int(ix[k])+2
        score += np.minimum(64, np.abs(values[i:i+rh, j:j+rw]-light[y+i, x+j]))
    reject = 32767
    score[np.abs(np.arange(rh)-y) > radius, :] = reject
    score[:, np.abs(np.arange(rw)-x) > radius] = reject
    score[max(0, y-h+1):y+h, max(0, x-w+1):x+w] = reject
    choices = []
    for _ in range(12):
        i, j = divmod(int(score.argmin()), rw)
        if score[i, j] == reject:
            break
        score[max(0, i-1):i+2, max(0, j-1):j+2] = reject
        dx, dy = j-x, i-y
        gap = distance(core, dx, dy)
        if gap is not None and gap <= 8:
            choices.append((gap, dx, dy))

    sides = [(x-8, y, 6, h), (x+w+2, y, 6, h),
             (x, y-8, w, 6), (x, y+h+2, w, 6)]
    found = False
    for gap, dx, dy in sorted(choices):
        if gap > 1.5*min(choices)[0]+.5:
            break
        bands = [distance(side, dx, dy) for side in sides]
        bands = [d for d in bands if d is not None]
        if sum(d <= 2*gap+1 for d in bands) >= 2:
            return False  # a comparable match continues outside the site
        if len(bands) < 3 or min(bands) < 1.6*gap+1:
            continue
        offsets = [distance(core, dx+i, dy+j)
                   for i in (-2, 0, 2) for j in (-2, 0, 2) if i or j]
        neighbours = [d for d in offsets if d is not None]
        if len(neighbours) >= 5 and min(neighbours) >= 1.4*gap+1:
            found = True
    return found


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


def inspect(source, copy, control, size, count, marks, *, prefer_sparse=False,
            busy_surround=False):
    """Same contract as blink_panel. busy is absent on unavailable/unlabelled rows.

    Counts are copy vs control, in priority order site, near, candidate, then
    unsearched if skipped, rest otherwise. They never count coverage.
    size.close means similar observed extent only. set_aside lists additional
    disjoint extended regions rejected by the interior search. Show both lists.
    These extras do not change the original accounting or imply coverage.
    more refers to live proposals after places only. If true, show separate
    (up to LIMIT additional locations favouring sparse surroundings) and
    separate_more (live proposals still disjoint from all three lists).
    Overlapping proposals can be hidden even with every flag false.
    With prefer_sparse=True, exchange up to two crowded extras for
    isolated alternatives. This may hide a true mark in a cluster.
    Neither supplementary list changes changed_parts or earns credit.
    busy_surround permits a secondary search on bit-identical controls only.
    change_search denotes a less complete match on newly coloured pixels.
    original_visible vetoes the textured suggestion when the old site
    still matches almost completely. original_partial, original_unclear
    and source_twin warn of residue, near-colour or a second source match.
    origin_copy_risk flags a local repeat, including possible real icons.
    origin_cover_risk flags an unusual old site, not a proven edit. A
    missing warning never rules out replacement.
    A single similar extent is still uncertain. Multiple disjoint matches or
    extended areas veto this hint. An empty list never proves absence.
    """
    panel.loss._require(type(prefer_sparse) is bool and type(busy_surround) is bool)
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
        places, more, why, extra, overflow, other, hidden = _search(
            src, trial, ref, box, row['reasons'], prefer_sparse=prefer_sparse,
            busy_surround=busy_surround)
        if busy_surround and places and 'busy_surround' in why:
            colour = [float(np.median(p[panel._cut(box, z)])) for p, z in zip(src, SCALES)]
            if _cover_warning(trial, box, places, colour):
                why = sorted(why + ['origin_cover_risk'])
            if _copy_warning(trial, box, places, colour):
                why = sorted(why + ['origin_copy_risk'])
        searched = not why or 'interior_search' in why
        parts = _partition(trial, ref, box, places, not searched)
        panel.loss._require(sum(parts.values()) == row['changed_samples'])
        row['busy'] = dict(hint='uncertain' if why or not places else 'possible_locations',
                           searched=searched, places=places, more=more, reasons=why, changed_parts=parts,
                           set_aside=extra, set_aside_more=overflow,
                           separate=other, separate_more=hidden, full_review_required=True)
    return result
