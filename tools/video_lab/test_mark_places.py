"""V87 acceptance on generated media and raw YUV420 frames only."""
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import clip_timing as ct
from test_mark_review import render, measure


@unittest.skipIf(ct.np is None, "needs NumPy")
class Places(unittest.TestCase):
    def test_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp)/name for name in ("copy.mp4", "original.mp4")]
            render(paths[1], 32, 0, 31, 3, size=5)
            one = [[1.28, 1.4]]
            for frame, expected in [(200, one), (63, one+[[2.52, 2.64]]), (32, [])]:
                paths[0].unlink(missing_ok=True)
                render(paths[0], frame, 0, 31, 3, size=5)
                result = measure(paths)
                self.assertFalse(result["candidates"])
                review = result["places"]
                self.assertFalse(review["review_credit"])
                self.assertEqual(review["unmeasured_s"], [[3.84, 4.]])
                self.assertEqual([p["difference_s"] for p in review["places"]], expected)
                for p in review["places"]:
                    self.assertEqual(p["clip_s"], p["original_s"])
                    self.assertLess(p["clip_s"][0], p["difference_s"][0])
                    self.assertGreater(p["clip_s"][1], p["difference_s"][1])

    def simulate(self, frames):
        base = bytes([100])*1536
        bounds = [(Fraction(i, 25), Fraction(i+1, 25)) for i in range(len(frames))]
        @contextmanager
        def reader(which, size, total):
            yield lambda k: frames[k] if which else base
        with patch.object(ct, "detail_reader", reader):
            return ct._review_places([0, 1], bounds, (32, 32), len(bounds))

    def test_overflow_and_short_gaps(self):
        frames = [bytes([100+(i//2+10 if i%2 == 0 else 0)])*1536 for i in range(27)]
        r = self.simulate(frames)
        self.assertTrue(r["overflow"])
        self.assertEqual(len(r["places"]), 12)
        self.assertEqual(r["unlisted_s"], [[0., .04], [.08, .12]])
        self.assertEqual(r["places"][-1]["difference_s"], [1.04, 1.08])
        self.assertEqual(r["watch_share"], 1.)
        self.assertTrue(r["low_selectivity"])
        self.assertEqual(len(r["noisy"]), 14)

    def test_moving_loss_whole_clip(self):
        frames = []
        for x in range(25):
            frame = ct.np.full((48, 32), 100, dtype="u1")
            frame[8:16, x:x+8] = 155
            frames.append(frame.tobytes())
        r = self.simulate(frames)
        self.assertEqual(r["places"][0]["difference_s"], [0., 1.])
        self.assertEqual(r["watch_share"], 1.)

    def test_equal_average_and_chroma(self):
        base = bytes([100])*1536
        a = bytearray(base)
        for row in range(8):
            a[row*32:row*32+8] = bytes([60, 140])*4
        b = bytearray(base)
        for row in range(4):
            b[1024+row*16:1028+row*16] = bytes([155])*4
        r = self.simulate([a, base, b])
        self.assertEqual([v["peak"] for v in r["places"]], [40, 55])

    def test_fail_closed(self):
        pair = [ct.SimpleNamespace(video_bounds=[(0, 2)]), ct.SimpleNamespace(video_bounds=[(0, 3)])]
        with patch.object(ct, "detail_size", return_value=(32, 32)):
            r = ct.mark_timing(["a", "b"], pair)["places"]
        self.assertEqual(r["reason"], "different_frame_grids")
        self.assertEqual(r["unmeasured_s"], [[0., 3.]])
        with self.assertRaisesRegex(ct.media.IntakeError, "memory_limit"):
            ct._review_places([], [], (3840, 2160), 1)

    def test_noisy_full_frame_control(self):
        sample = bytes([123])*1536
        r = self.simulate([sample]*8)
        self.assertTrue(r["low_selectivity"])
        self.assertEqual(r["broad_s"], [[0., .32]])
        self.assertEqual(r["noisy"], r["broad_s"])

    def test_independent_refusal(self):
        track = ct.SimpleNamespace(video_bounds=[(0, 1)])
        with patch.object(ct, "detail_size", return_value=(32, 32)), \
                patch.object(ct, "_mark_grid", return_value=1), \
                patch.object(ct, "_review_places", side_effect=MemoryError), \
                patch.object(ct, "_mark_windows", return_value=None), \
                patch.object(ct, "_mark_scan", return_value=([], {})):
            r = ct.mark_timing(["a", "b"], [track, track])
        self.assertEqual(r["state"], "review_only")
        self.assertEqual(r["places"]["reason"], "measurement_failed")
        self.assertEqual(r["places"]["unmeasured_s"], [[0., 1.]])
