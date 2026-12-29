"""Synthetic acceptance for V90. Run directly with the project's NumPy and FFmpeg."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import mark_loss as ml
from test_mark_review import render

np = ml.np
SIZE = (320, 180)
BOX = (80, 80, 88, 88)


def frame(*marks):
    a = np.full((270, 320), 100, 'u1')
    for x, y, power in marks:
        a[y:y+8, x:x+8] += power
    return a.tobytes()


def stream(*frames):
    return [(i, i+1) for i in range(len(frames))], frames.__getitem__


@unittest.skipIf(np is None, 'optional numpy')
class MarkLoss(unittest.TestCase):
    def test_edges(self):
        for power, expected in [(6, 'threshold'), (7, 'reached')]:
            row = ml.explain(frame((0, 0, power)), frame(), SIZE, (0, 0, 1, 1))
            self.assertEqual(row['gate'], expected)
        self.assertEqual(ml.explain(frame((0, 0, 7)), frame(), SIZE,
                                    (8, 0, 9, 1))['gate'], 'threshold')

    def test_neighbour(self):
        for x, gate, power in [(100, 'neighbour', 14), (104, 'reached', 7), (108, 'reached', 14)]:
            row = ml.explain(frame((80, 80, 24), (x, 80, 14)), frame(), SIZE, (x, 80, x+8, 88))
            self.assertEqual((row['gate'], row['strength']), (gate, power))
            self.assertEqual(sum(row['windows'].values()), 9)
            self.assertFalse(row['more'])

    def test_limit_and_tie(self):
        for step in (0, 1):
            marks = [(16+64*i, 80, 25-step*i) for i in range(5)]
            a, b = [ml.explain(frame(*marks[:n]), frame(), SIZE, (272, 80, 280, 88))
                    for n in (4, 5)]
            self.assertEqual(a['hits'], b['hits'])
            self.assertFalse(a['more'])
            self.assertTrue(b['more'])
            self.assertEqual(b['gate'], 'limit')

    def test_surround(self):
        a = np.full((270, 320), 100, 'u1')
        a[:180] += 16
        r = ml.explain(a.tobytes(), frame(), SIZE, BOX)
        self.assertEqual(r['gate'], 'surround')
        self.assertEqual(r['ring_overlap'], 0)
        a[:180] = 100
        a[60:120, 60:120] += 16
        r = ml.explain(a.tobytes(), frame(), SIZE, (60, 60, 120, 120))
        self.assertEqual((r['gate'], r['ring_overlap']), ('reached', 1))
        self.assertEqual(r['windows']['surround'], 228)
        a[:180] = 102
        a[60:120, 60:120] = 116
        r = ml.explain(a.tobytes(), frame(), SIZE, (60, 60, 120, 120))
        self.assertEqual(r['gate'], 'surround')
        self.assertGreater(r['ring_overlap'], .75)

    def test_cancellation(self):
        a = np.full((270, 320), 100, 'u1')
        a[80:88, 80:88:2] = 120
        a[80:88, 81:88:2] = 80
        r = ml.explain(a.tobytes(), frame(), SIZE, BOX)
        self.assertEqual((r['gate'], r['cancelled']), ('threshold', 5))

    def test_mixed_and_missing(self):
        a, b = frame(), frame((80, 80, 15))
        s = stream(a, a, a, a)
        def checked(i):
            self.assertLess(i, 3)
            return [b, None, b][i]
        r = ml.diagnose(s, (s[0], checked), SIZE, 0, [BOX]*4,
                        stream(b, a, frame((80, 80, 15), (4, 4, 12)), b), until=3)
        self.assertTrue(r['mixed'])
        self.assertEqual(r['causes'], dict(unknown=2, indistinguishable=1, reached=1))
        self.assertEqual(r['frames'][2]['pair'], 'same_near_mark')
        self.assertEqual(r['frames'][0]['gate'], 'reached')
        self.assertEqual(ml.diagnose(s, s, SIZE, 1, [BOX])['frames'][0]['pair'], 'unknown')

    def test_chroma(self):
        a = np.full((270, 320), 100, 'u1')
        a.ravel()[72000:].reshape(90, 160)[40:44, 40:44] += 18
        s = stream(frame())
        r = ml.diagnose(s, stream(a.tobytes()), SIZE, 0, [(87, 87, 88, 88)], s)['frames'][0]
        self.assertEqual((r['gate'], r['pair'], r['control_gate']), ('reached', 'different', 'threshold'))

    def test_refuse(self):
        s = stream(frame())
        for bad in [stream(b''), ([(0, 2)], s[1]), stream(None, None)]:
            with self.assertRaises(ValueError):
                ml.diagnose(s, bad, SIZE, 0, [BOX])
        with self.assertRaises(ValueError):
            ml.diagnose(s, s, SIZE, 0, [(0, 0, 321, 5)])
        with patch.object(ml.ct, '_isolated_marks', return_value=([], True)):
            with self.assertRaises(ValueError):
                ml.diagnose(s, s, SIZE, 0, [BOX])

    def test_motion(self):
        rng = np.random.default_rng(91)
        for w, h in [(8, 8), (36, 28), (128, 72), SIZE]:
            n = w*h*3//2
            for i in range(24):
                x, y = i % w, i % h
                a = rng.integers(94, 107, n, dtype='u1')
                a[:w*h].reshape(h, w)[y:y+4, x:x+4] += 64
                ml.explain(a.tobytes(), bytes([100])*n, (w, h), (x, y, x+1, y+1))

    def test_compressed(self):
        with TemporaryDirectory() as tmp:
            a, b, c = [Path(tmp)/(i+'.mp4') for i in 'abc']
            for path, k, q in [(a, 29, 10), (b, 200, 35), (c, 29, 35)]:
                render(path, k, q, 23, 3, True, 6)
            read = ml.ct.detail_reader
            clock = [(i, i+1) for i in range(100)]
            with read(a, SIZE, 100) as src, read(b, SIZE, 100) as cut, read(c, SIZE, 100) as keep:
                rows = ml.diagnose((clock, src), (clock, cut), SIZE, 29,
                                   [(23, 27, 29, 33)]*3, (clock, keep))['frames']
            # Exact gates depend on the encoder. Always cross-check both copies above.
            self.assertEqual(len(rows), 3)
            if __name__ == '__main__':
                print(rows)


if __name__ == '__main__':
    unittest.main()
