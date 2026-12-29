"""V109. Synthetic controls. Run measure(baseline) with the pre-change module."""
from collections import Counter
from time import perf_counter
import unittest

import numpy as np
from test_busy_surround import W, H, SITE, STRIDE, busy, scene, codec, read

FLAG = 'origin_copy_risk'


def draw(k, style, dx=0, height=16):
    def render(point):
        out = bytearray(scene([point], 100, 231044+k))
        y = np.frombuffer(out, 'u1', W*H).reshape(H, W)
        mask = (y >= 82) & (y <= 90)
        if style == 'grid':
            y[mask] = 86
        if style == 'detail':
            noise = np.random.default_rng(9401+k).integers(38, 132, y.shape)
            y[mask] = noise[mask]
        if point != SITE:
            y[52:52+height, 36:52] = y[52:52+height, 36+dx:52+dx]
        return bytes(out)
    return render(SITE), render((122+4*k, 128))


class Repeat(unittest.TestCase):
    def test_scope(self):
        a, b = draw(3, 'detail', 27)
        q = read(a, b)['busy']
        self.assertTrue(q['places'] and FLAG in q['reasons'])
        self.assertNotIn(FLAG, read(a, b, mode=False)['busy']['reasons'])
        for i in (0, W*H, STRIDE-1):
            ref = bytearray(a)
            ref[i] ^= 1
            bad = read(a, b, bytes(ref))['busy']
            self.assertFalse(bad['places'] or FLAG in bad['reasons'])
        self.assertNotIn(FLAG, read(a, a)['busy']['reasons'])

    def test_period(self):
        plain = draw(4, 'grid')
        self.assertEqual(plain, draw(4, 'grid', 26))
        self.assertNotIn(FLAG, read(*plain)['busy']['reasons'])

    def test_genuine_twin(self):
        a, b = draw(2, 'detail', 29)
        # A real duplicate hidden by the source label produces the same pair.
        back = bytearray(b)
        y = np.frombuffer(back, 'u1', W*H).reshape(H, W)
        y[128:144, 130:146] = np.frombuffer(a, 'u1', W*H).reshape(H, W)[128:144, 130:146]
        y[52:68, 36:52] = 186
        self.assertEqual(bytes(back), a)
        self.assertIn(FLAG, read(a, b)['busy']['reasons'])

    def test_edges(self):
        planes = tuple(busy.panel.loss._planes(scene([]), (W, H)))
        for box in [(0, 0, 12, 12), (301, 173, 320, 192), (20, 35, 39, 52),
                    (33, 31, 161, 159), (1, 1, 130, 129), (2, 3, 13, 17)]:
            self.assertIs(busy._copy_warning(planes, box, [], [186, 128, 128]), False)


def measure(old):
    keys = [(s, d, h, k) for s in ('mild', 'grid', 'detail')
            for d, h in [(0, 16), (26, 16), (33, 16), (26, 8)] for k in range(16)]
    raw = b''.join(b''.join(draw(k, s, d, h)) for s, d, h, k in keys)
    for crf in (0, 20, 28):
        data = codec(raw, crf, 2) if crf else raw
        tally = Counter()
        times = []
        for j, (s, d, h, k) in enumerate(keys):
            a, b = [data[i*STRIDE:(i+1)*STRIDE] for i in (2*j, 2*j+1)]
            start = perf_counter()
            before = read(a, b, engine=old)
            mid = perf_counter()
            after = read(a, b)
            times.append((mid-start, perf_counter()-mid))
            q = after['busy']
            flag = FLAG in q['reasons']
            if flag:
                assert q['places'] and 'busy_surround' in q['reasons']
                q['reasons'].remove(FLAG)
            assert after == before
            ref = bytearray(a)
            ref[k+W*H] ^= 1
            for opts in [dict(mode=False), dict(ref=bytes(ref))]:
                assert read(a, b, engine=old, **opts) == read(a, b, **opts)
            tally[s, d, h, int(flag) if q['places'] else -1] += 1
        print(crf, sorted(tally.items()), np.percentile(times, [50, 95], axis=0)*1000)


if __name__ == '__main__':
    unittest.main()
