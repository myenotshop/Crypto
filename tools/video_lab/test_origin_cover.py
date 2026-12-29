"""V108. Independent controls for optional review warnings, never identity."""
from collections import Counter
from time import perf_counter
import unittest

import numpy as np
from test_busy_origin import SITE, W, H, STRIDE, DEST, scene, overlay, codec, read, busy

FLAG = 'origin_cover_risk'


def trials(k):
    dest = (106+6*(k%21), 120+2*(k%9))
    def draw(points):
        v = bytearray(scene(points, 94, 881037+13*k))
        if k % 2:
            y = np.frombuffer(v, 'u1', W*H).reshape(H, W)
            jitter = np.random.default_rng(k+7547).integers(60, 112, y.shape)
            y[(y >= 82) & (y <= 90)] = jitter[(y >= 82) & (y <= 90)]
        return bytes(v)
    src, dst = draw([SITE]), draw([dest])
    shifted = bytearray(dst)
    y = np.frombuffer(shifted, 'u1', W*H).reshape(H, W)
    x, t = SITE
    y[t:t+16, x:x+16] = y[t:t+16, x+26:x+42]
    for name, frame in [('move', dst), ('paint', overlay(dst, 16, 33)),
                        ('half', overlay(dst, 8, 33)), ('panel', overlay(dst, 16, 86)),
                        ('clone', bytes(shifted)), ('copy', draw([SITE, dest]))]:
        yield name, src, frame


class Cover(unittest.TestCase):
    def test_scope(self):
        for name, src, dst in trials(0):
            q = read(src, dst)['busy']
            self.assertEqual(FLAG in q['reasons'], name in ('paint', 'half', 'panel'))
            self.assertEqual(bool(q['places']), name != 'copy')
            self.assertNotIn(FLAG, read(src, dst, mode=False)['busy']['reasons'])
            for offset in (0, W*H, STRIDE-1):
                ref = bytearray(src)
                ref[offset] ^= 32
                bad = read(src, dst, bytes(ref))['busy']
                self.assertFalse(bad['places'] or FLAG in bad['reasons'])

    def test_real_panel(self):
        panel = overlay(scene([]), 16, 86)
        # Rendering over a pre-existing panel gives identical input bytes.
        self.assertEqual(overlay(panel, 16, 141), scene([SITE]))
        self.assertEqual(overlay(scene([DEST]), 16, 86), scene([DEST])[:52*W]+panel[52*W:68*W]+scene([DEST])[68*W:])
        self.assertIn(FLAG, read(scene([SITE]), overlay(scene([DEST]), 16, 86))['busy']['reasons'])

    def test_odd_crop_and_bound(self):
        for box in [(1, 3, 18, 20), (303, 175, 320, 192), (31, 43, 48, 60),
                    (0, 0, 7, 8), (0, 1, 129, 21)]:
            x, y, r, b = box
            frame = bytearray(scene([]))
            np.frombuffer(frame, 'u1', W*H).reshape(H, W)[y:b, x:r] = 22
            planes = tuple(busy.panel.loss._planes(bytes(frame), (W, H)))
            self.assertEqual(busy._cover_warning(planes, box, [], (191, 128, 128)),
                             r-x == 17)


def measure(old, n=24):
    rows = [item for k in range(n) for item in trials(k)]
    raw = b''.join(a+b for _, a, b in rows)
    for crf in (0, 28, 32):
        data = codec(raw, crf, 2) if crf else raw
        counts, times = Counter(), []
        for j, (name, _, _) in enumerate(rows):
            a, b = [data[i*STRIDE:(i+1)*STRIDE] for i in (2*j, 2*j+1)]
            def get(engine, mode=True, ref=None):
                return read(a, b, ref, mode, engine, sparse=bool((j//6)%2))
            start = perf_counter()
            prev = get(old)
            mid = perf_counter()
            curr = get(busy)
            times.append((mid-start, perf_counter()-mid))
            q = curr['busy']
            warning = FLAG in q['reasons']
            if warning:
                assert q['places'] and 'busy_surround' in q['reasons']
                q['reasons'].remove(FLAG)
            assert prev == curr and get(old, False) == get(busy, False)
            ref = bytearray(a)
            ref[-1] ^= 32
            bad = get(busy, ref=bytes(ref))
            assert bad == get(old, ref=bytes(ref)) and not bad['busy']['places']
            counts[name, 'box'] += bool(q['places'])
            counts[name, 'active'] += bool(q['places']) and 'busy_surround' in q['reasons']
            counts[name, 'warning'] += warning
        print(crf, sorted(counts.items()), np.round(np.percentile(times,[50,95],axis=0)*1000,2), flush=True)
