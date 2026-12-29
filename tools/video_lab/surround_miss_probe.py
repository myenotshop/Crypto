"""V106. Attribute V105 misses at known synthetic truth, never part of search."""
from collections import Counter

import numpy as np
from test_busy_surround import samples, codec, read, busy, STRIDE, W, H, SITE, LONE


def probe():
    rows = list(samples())
    data = codec(b''.join(pair for _, pair in rows), 34, 2)
    counts = Counter()
    for i, (kind, _) in enumerate(rows):
        if kind != 'move':
            continue
        offset = i*2*STRIDE
        a, b = data[offset:offset+STRIDE], data[offset+STRIDE:offset+2*STRIDE]
        q = read(a, b)['busy']
        if not q['searched']:
            counts['refused'] += 1
            continue
        if q['places']:
            counts['shown'] += 1
            continue
        planes = [tuple(busy.panel.loss._planes(f, (W, H))) for f in (a, b)]
        box = (*SITE, SITE[0]+16, SITE[1]+16)
        colour = [float(np.median(p[busy.panel._cut(box, z)]))
                  for p, z in zip(planes[0], busy.SCALES)]
        old, new = [busy._mask(f, colour) for f in planes]
        x, y = LONE
        tile = new[y:y+16, x:x+16]
        reasons = []
        if tile[1:-1, 1:-1].mean() < .90:
            reasons.append('interior')
        if tile.mean() < .70:
            reasons.append('coverage')
        if old[y:y+16, x:x+16].mean() >= .10:
            reasons.append('occupied')
        counts[tuple(reasons) or tuple(q['reasons'])] += 1
        print(i, q['reasons'], round(float(tile.mean()), 3),
              round(float(tile[1:-1, 1:-1].mean()), 3), reasons)
    assert sum(counts.values()) == 24
    print(counts)


if __name__ == '__main__':
    probe()
