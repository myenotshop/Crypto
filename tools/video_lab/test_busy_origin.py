"""V107 regression tests. Synthetic pairs only, no identity or review credit."""
import unittest
from collections import Counter
from time import perf_counter

import numpy as np
from test_busy_surround import SITE, W, H, STRIDE, read, scene, codec, hits, busy

DEST = (162, 118)
SECOND = (256, 24)


def overlay(frame, height, value):
    buf = bytearray(frame)
    y = np.frombuffer(buf, 'u1', W*H).reshape(H, W)
    x, t = SITE
    y[t:t+height, x:x+16] = value
    return bytes(buf)


class Origin(unittest.TestCase):
    def test_visible(self):
        for channel in range(3):
            for prior in ([SITE], [SITE, SECOND]):
                a = scene(prior, channel=channel)
                b = scene([SITE, DEST], channel=channel)
                q = read(a, b)['busy']
                self.assertFalse(q['places'] or q['separate'] or q['set_aside'])
                self.assertIn('original_visible', q['reasons'])
                self.assertEqual('source_twin' in q['reasons'], len(prior) == 2)
                self.assertGreater(q['changed_parts']['rest'], 0)
                self.assertEqual(q['changed_parts']['candidate'], 0)
                self.assertEqual(q['hint'], 'uncertain')

    def test_residual(self):
        for n, value, warning in [(4, 141, 'original_partial'), (16, 159, 'original_unclear')]:
            b = overlay(scene([DEST]), n, value)
            q = read(scene([SITE]), b)['busy']
            self.assertIn(warning, q['reasons'])
            self.assertEqual(q['places'][0]['box'][:2], DEST)
        q = read(scene([SITE, SECOND]), scene([DEST]))['busy']
        self.assertIn('source_twin', q['reasons'])
        self.assertEqual(q['hint'], 'uncertain')

    def test_bad_control(self):
        a = scene([SITE])
        for k in (0, W*H, STRIDE-1):
            ref = bytearray(a)
            ref[k] ^= 16
            for dest in ([DEST], [SITE, DEST]):
                q = read(a, scene(dest), bytes(ref))['busy']
                self.assertFalse(q['searched'] or q['places'])
                self.assertIn('control_frame', q['reasons'])


def pairs():
    for k in range(20):
        dest = (92+6*k, 90+4*(k%9))
        strength = (50, 74, 110, 137)[k%4]

        def draw(*points):
            return scene(points, strength, seed=630013+17*k)

        a, b = draw(SITE), draw(dest)
        yield 'move', dest, a, b
        yield 'copy', dest, a, draw(SITE, dest)
        yield 'twin', dest, draw(SITE, SECOND), draw(SITE, dest)
        yield 'gone', dest, a, draw()
        yield 'residue', dest, a, overlay(b, 4, 86+strength)
        yield 'paint', dest, a, overlay(b, 16, 21)


def bench(reference):
    """Pass the unmodified V106 module as reference, never a PR script."""
    rows = list(pairs())
    raw = b''.join(a+b for _, _, a, b in rows)
    for crf in (0, 26, 34):
        data = codec(raw, crf, 2) if crf else raw
        times, counts = [], Counter()
        for j, (kind, dest, _, _) in enumerate(rows):
            a, b = [data[i*STRIDE:(i+1)*STRIDE] for i in (2*j, 2*j+1)]
            sparse = bool(j%2)
            assert read(a, b, mode=False, sparse=sparse) == read(
                a, b, mode=False, engine=reference, sparse=sparse)
            t = perf_counter()
            old = read(a, b, engine=reference, sparse=sparse)
            mid = perf_counter()
            new = read(a, b, sparse=sparse)
            times.append((mid-t, perf_counter()-mid))
            prev, curr = old.pop('busy'), new.pop('busy')
            assert old == new and set(prev['reasons']) <= set(curr['reasons'])
            assert not curr['places'] or curr['places'] == prev['places']
            if prev['places'] != curr['places']:
                assert 'original_visible' in curr['reasons']
                assert not any(curr[key] for key in ('separate','set_aside','more','separate_more','set_aside_more'))
            if kind in ('move', 'residue'):
                assert prev['places'] == curr['places']
            bad = bytearray(a)
            bad[-1] ^= 16
            assert not read(a, b, bytes(bad))['busy']['places']
            for idx, q in enumerate((prev, curr)):
                boxes = [v['box'] for v in q['places']]
                counts[kind, idx] += bool(boxes)
                assert not boxes or (kind != 'gone' and hits(boxes, dest))
        print(crf, sorted(counts.items()), np.round(np.percentile(times, [50,95], axis=0)*1000, 2))
