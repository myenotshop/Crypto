"""V99. Synthetic 4:2:0, averaging mixed edge cells before encoding."""
import unittest
from collections import Counter
from time import perf_counter

import numpy as np
from test_blink_busy import SIZE, BASE, read, codec, busy

LABEL = (20, 18, 34, 34)
POS = (111, 47, 125, 63)


def render(boxes, k=0, level=69, seed=None):
    w, h = SIZE
    rng = np.random.default_rng(seed)
    frames = []
    for i, base in enumerate(BASE):
        plane = np.full((h, w), base, 'i2')
        if seed is not None:
            plane[:, 94:] += rng.integers(-27, 28, (h, w-94))
        for x, y, r, b in boxes:
            plane[y:b, x:r] = base + (level if i == k else 0)
        if i:
            plane = plane.reshape(h//2, 2, w//2, 2).mean((1, 3)).round()
        frames.append(plane.astype('u1').tobytes())
    return b''.join(frames)


def lookup(boxes, a=None, k=0):
    if a is None:
        a = render([LABEL], k)
    return read(a, render(boxes, k), a, LABEL)['busy']


class Extent(unittest.TestCase):
    def test_same_pixels(self):
        strip = (125, 47, 133, 63)
        icon = (111, 47, 133, 63)
        for k in range(3):
            self.assertEqual(render([POS, strip], k), render([icon], k))
            for boxes, state in [([POS, strip], 'larger_or_touching'),
                                 ([POS, (48, 76, 62, 92)], 'close')]:
                places = lookup(boxes, k=k)['places']
                self.assertEqual(len(places), len(boxes) if state == 'close' else 1)
                for p in places:
                    self.assertEqual(p['size']['state'], state)

    def test_edges_mixed_and_many(self):
        p = lookup([(178, 96, 192, 112)])['places'][0]
        self.assertTrue(p['size']['open'])
        self.assertEqual(p['size']['why'], ['edge'])
        p = lookup([(111, 47, 129, 63)], k=2)['places'][0]
        self.assertEqual(p['size']['why'], ['chroma'])
        a = bytearray(render([LABEL]))
        a[17*SIZE[0]+20] += 12
        boxes = [(x, y, x+22, y+16) for x in (60, 96, 132, 162) for y in (10, 40, 70)]
        q = lookup(boxes, bytes(a))
        self.assertEqual(q['places'], [])
        self.assertEqual(len(q['set_aside']), 8)
        self.assertTrue(q['set_aside_more'])
        self.assertTrue(all(p['size']['state']=='larger_or_touching' for p in q['set_aside']))
        c = render(boxes)
        self.assertFalse(read(bytes(a), c, render([LABEL]), LABEL)['busy']['set_aside'])
        self.assertNotIn('busy', read(bytes(a), None, bytes(a), LABEL))


def bench():
    import original  # V98 blink_busy.py in isolated comparison directory
    cases = []
    for k in range(3):
        for power in (-65, 53):
            for seed, x, y in [(139, 118, 42), (907, 119, 45), (803, 117, 54)]:
                a = render([LABEL], k, power)
                for delta in (-4, 0, 3, 4, 5, 9, 16):
                    site = (x, y, x+14+delta, y+16)
                    cases.append((delta, site, a, render([site], k, power, seed)))
    frames = [f for _, _, a, c in cases for f in (a, c)]
    for crf in (None, 23, 33):
        seq = codec(frames, crf) if crf else frames
        elapsed = Counter()
        stats = {d: Counter() for d, *_ in cases}
        for n, (delta, site, _, _) in enumerate(cases):
            a, c = seq[2*n:2*n+2]
            result = {}
            for m in ((busy, original) if n%2 else (original, busy)):
                start = perf_counter()
                result[m] = read(a, c, a, LABEL, m)
                elapsed[m.__name__] += perf_counter()-start
            q = result[busy]['busy']
            row = stats[delta]
            row['skip'] += int(not q['searched'])
            row['empty'] += int(q['searched'] and not q['places'])
            row['extra'] += len(q.pop('set_aside'))
            q.pop('set_aside_more')
            for p in q['places']:
                row[p.pop('size')['state']] += 1
                if delta == 0:
                    row['exact'] += int(p['box'] == site)
                    row['within2'] += int(max(abs(i-j) for i,j in zip(p['box'], site)) <= 2)
            assert result[busy] == result[original]
        print(crf, elapsed)
        for d, row in stats.items():
            print(d, +row)
