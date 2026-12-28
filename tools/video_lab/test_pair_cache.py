"""Reproduce retained PNGs and both logs with and without neighbour reuse."""
from io import StringIO
import json
from pathlib import Path
import random
import tempfile
import unittest

from regions import Pairs
from screen import png


def trial(frames, budget, skips=(), limit=Pairs.cache_bytes, cls=Pairs, size=(16, 12)):
    calls = 0

    def encode(rgb):
        nonlocal calls
        calls += 1
        return png(rgb, *size)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        p = cls(root, budget, encode)
        p.cache_bytes = limit
        spool = StringIO()
        for i, frame in enumerate(frames):
            hits = [2] if i and i not in skips else []
            if hits:
                p.offer(i, i/len(frames), i % 3, frames[i-1], frame)
            pts = i*40 + (80 if i >= 7 else 0)
            spool.write(json.dumps(dict(index=i, hits=hits, pts=pts, from_s=pts/1000,
                                        to_s=(pts+40)/1000, boundary="gap" if i == 7
                                        else "continuous"))+"\n")
        result = p.finish(spool)
        files = {f.name: f.read_bytes() for f in root.iterdir()}
        return calls, (result, files, p.used, p.refs, p.sizes, p.groups)


class PairCache(unittest.TestCase):
    def test_equivalence(self):
        rng = random.Random(82)
        noisy = [rng.randbytes(576) for _ in range(32)]
        for seq, skips in [(noisy, ()), (noisy[:2]*16, ()), (noisy, range(2, 32, 3)),
                           ([bytes([i])+bytes(575) for i in range(32)], ())]:
            for budget in (0, 1, 150, 1300, 4800, 10**6):
                old, a = trial(seq, budget, skips, limit=0)
                new, b = trial(seq, budget, skips)
                self.assertEqual(a, b)
                self.assertLessEqual(new, old)
                if budget in (0, 10**6):
                    self.assertEqual(new, old)
                if budget == 1 and not skips:
                    self.assertEqual((old, new), (62, 32))

    def test_limits(self):
        a = bytes(576)
        size = len(a)+len(png(a, 16, 12))
        self.assertEqual(trial([a]*3, 1, limit=size)[0], 3)
        self.assertEqual(trial([a]*3, 1, limit=size-1)[0], 4)
        self.assertEqual(trial([a]*4, 1, skips=[2])[0], 4)
        self.assertEqual(trial([a]*3, 1, cls=Pairs)[1][0], (2, .04))

    def test_changed_buffer_or_replaced_frame(self):
        for mutable in (True, False):
            with tempfile.TemporaryDirectory() as tmp:
                p = Pairs(Path(tmp), 200, lambda rgb: png(rgb, 16, 12))
                first = random.Random(7).randbytes(576)
                middle = bytearray(first) if mutable else first
                p.offer(1, .25, 1, first, middle)
                self.assertFalse(p.refs)
                if mutable:
                    middle[:] = bytes(576)
                else:
                    middle = bytes(576)
                p.offer(2, .5, 1, middle, bytes(576))
                self.assertEqual(p.path(1).read_bytes(), png(bytes(576), 16, 12))
                self.assertIsNone(p._pending)
