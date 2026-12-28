"""Local synthetic V86 controls, run directly to print the compression matrix."""
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import clip_timing as ct
import test_clip_timing as fixtures


def render(path, frame, q, x=25, duration=None, moving=False, size=6, silent=False):
    scene = "testsrc2" if moving else "color=c=0x646464"
    scene += (":" if not moving else "=")+"s=320x180:r=25:d=4"
    sound = "anullsrc=r=48000:cl=mono:d=4" if silent else "anoisesrc=r=48000:d=4:seed=3917"
    event = f"gte(n,{frame})" if duration is None else f"between(n,{frame},{frame+duration-1})"
    filters = ("drawbox=x=12:y=12:w=48:h=48:c=0x707070:t=fill,"
               f"drawbox=x={x}:y=27:w={size}:h={size}:c=0x909090:t=fill:enable='{event}'")
    fixtures.Timing.make(path, audio=sound, image=scene,
                         extra=("-vf", filters, "-crf", str(q), "-threads:v", "1"))


def measure(paths):
    pair = [ct.decode(p, ct.media.inspect_media(p)) for p in paths]
    return ct.mark_timing(paths, pair)


@unittest.skipIf(ct.np is None, "needs NumPy")
class MarkReview(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.paths = [Path(directory.name)/(name+".mp4") for name in ("copy", "source")]

    def test_signed(self):
        render(self.paths[1], 39, 0)
        for delta in (8, -7, 0):
            self.paths[0].unlink(missing_ok=True)
            render(self.paths[0], 39+delta, 18)
            report = measure(self.paths)
            self.assertFalse(report["review_credit"])
            self.assertEqual(report["unmeasured_s"], [[3.84, 4.]])
            self.assertEqual([r["shift_ms"] for r in report["candidates"]],
                             [40*delta] if delta else [], report)

    def test_missing_and_transient(self):
        for frame, duration in ((200, None), (69, 4)):
            for path, k in zip(self.paths, (frame, 31)):
                path.unlink(missing_ok=True)
                render(path, k, 0, duration=duration)
            report = measure(self.paths)
            self.assertFalse(report["candidates"])
            self.assertTrue(report["uncertain_windows"])

    def test_clock_and_fallback(self):
        for p in self.paths:
            render(p, 41, 0, silent=True)
        result = measure(self.paths)
        self.assertEqual(result["reason"], "uncertain_audio")
        self.assertEqual(result["unmeasured_s"], [[0., 4.]])
        pair = [ct.decode(p, ct.media.inspect_media(p)) for p in self.paths]
        pair[0].video_bounds.pop(31)
        self.assertEqual(ct.mark_timing(self.paths, pair)["reason"], "different_frame_grids")

    def test_disagreement_and_colour(self):
        a = ct.np.zeros((40, 3, 1, 4), dtype=ct.np.float32)
        b = a.copy()
        b[10:, 1] = 15
        a[17:, 1] = 15
        clock = [i/25 for i in range(40)]
        rows, _ = ct._mark_scan(a, b, clock)
        self.assertEqual((rows[0]["plane"], rows[0]["shift_ms"]), ("U", 280))
        a[18:, 2] = 13
        b[10:, 2] = 13
        rows, doubts = ct._mark_scan(a, b, clock)
        self.assertFalse(rows)
        self.assertIn("conflicting_times", doubts)

    def test_spatial_budget(self):
        a = ct.np.full((10, 3, 100, 70), 20, dtype=ct.np.float32)
        with self.assertRaisesRegex(ct.media.IntakeError, "excessive_differences"):
            ct._mark_scan(a, a*0, list(range(10)))

    def test_optional(self):
        for path, k in zip(self.paths, (47, 39)):
            render(path, k, 0, moving=True)
        base = ct.compare(*self.paths)
        with patch.object(ct, "_mark_windows", side_effect=MemoryError):
            result = ct.compare(*self.paths, marks=True)
        self.assertEqual(result.pop("mark_timing")["state"], "unavailable")
        self.assertEqual(result, base)
        result = ct.compare(*self.paths, marks=True)
        self.assertEqual(result.pop("mark_timing")["candidates"][0]["frames"], 8)
        self.assertEqual(result, base)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        paths = [Path(folder)/(name+".mp4") for name in ("copy", "source")]
        for moving in (False, True):
            for x in (21, 26, 35):
                paths[1].unlink(missing_ok=True)
                render(paths[1], 39, 0, x, moving=moving)
                for quality in (0, 18, 28, 36):
                    for delta in (0, 8, -7):
                        paths[0].unlink(missing_ok=True)
                        render(paths[0], 39+delta, quality, x, moving=moving)
                        start = time.perf_counter()
                        result = measure(paths)
                        print(moving, x, quality, delta,
                              [r["frames"] for r in result["candidates"]],
                              sum(result.get("uncertain_windows", {}).values()),
                              result["state"], round(time.perf_counter()-start, 3), flush=True)
