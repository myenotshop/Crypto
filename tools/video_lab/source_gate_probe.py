"""V105. Audit the source-side veto, without relaxing it or using target labels in search."""
from collections import Counter
from time import perf_counter

import numpy as np
from test_busy_sparse import W, H, STRIDE, SITE, cases, codec, inspect, busy


def causes(data):
    levels = []
    failures = []
    x, y = SITE
    src = tuple(busy.panel.loss._planes(data, (W, H)))
    for name, plane, z in zip("YUV", src, (1, 2, 2)):
        i, j, n, g = x//z, y//z, 16//z, 10//z
        middle = plane[j:j+n, i:i+n]
        outer = plane[j-g:j+n+g, i-g:i+n+g]
        ring = np.ones(outer.shape, bool)
        ring[g:g+n, g:g+n] = False
        values = outer[ring]
        base = np.median(values)
        levels.append(abs(np.median(middle)-base))
        diff = abs(values-base)
        if diff.max() > 28:
            failures.append(name+'-peak')
        if np.mean(diff > 6) > .12:
            failures.append(name+'-area')
    if max(levels) < 40:
        failures.append('contrast')
    # This probe has neutral U/V and one 16x16 luma mark.
    plane = src[0][y:y+16, x:x+16]
    if np.mean(abs(plane[1:-1, 1:-1]-np.median(plane)) <= 14) < .9:
        failures.append('core')
    return tuple(failures)


def main():
    rows = list(cases())
    for crf, period in [(31, 1), (36, 1), (38, 1), (36, 2)]:
        data = codec(b''.join(pair for _, pair in rows), crf, period)
        counts = Counter()
        tick = perf_counter()
        for index, (edge, _) in enumerate(rows):
            offset = index*STRIDE*2
            a = data[offset:offset+STRIDE]
            b = data[offset+STRIDE:offset+2*STRIDE]
            result = inspect(a, b)['marks']['m'][0]['busy']
            if not result['searched']:
                assert result['reasons'] == ['background']
                why = causes(a)
                assert why and not (result['places'] or result['separate'])
                counts[bool(edge), why] += 1
            else:
                counts[bool(edge), 'searched'] += 1
            # Even a remote sample outside the label must stop the search.
            ref = bytearray(a)
            ref[-1] ^= 128
            planes = [tuple(busy.panel.loss._planes(v, (W, H))) for v in (a, b, bytes(ref))]
            out = busy._search(*planes, (*SITE, 52, 68), ['background'], prefer_sparse=True)
            assert 'control_frame' in out[2] and not any(out[:2]+out[3:])
        print(crf, period, counts, round(perf_counter()-tick, 4))


if __name__ == '__main__':
    main()
