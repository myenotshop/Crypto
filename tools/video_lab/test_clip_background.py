"""V51. Local background warnings are neither replay spans nor review credit."""
import unittest

from test_clip_extent import inspect, make_pair, np, roundtrip, scores
from clip_timing import background_review


class Background(unittest.TestCase):
    def test_strict_boundary_and_joints(self):
        def row(i, db, kind="block"):
            return dict(kind=kind, start_s=i*.48, end_s=(i+1)*.48,
                        masked=dict(state="local_only", threshold_db_range=[-30, db]))
        result = background_review([row(0, -10), row(.5, 0, "joint"), row(1, -9.99)])
        self.assertEqual(result["unreliable_s"], [[.48, .96]])
        self.assertEqual(result["unmeasured_seconds"], 0)

    @unittest.skipIf(np is None, "NumPy")
    def test_quiet_and_short(self):
        for length, db in [(0, -12), (100, -12), (240, -12), (3840, -12),
                           (3840, -20), (3840, -26)]:
            band = inspect(*make_pair(20260, length, 1920, db))[1][0]
            check = band["background_review"]
            self.assertIn("Подмену исключить нельзя", check["message"])
            if length in (100, 240):
                self.assertTrue(band["masked_replay_s"])
            else:
                self.assertEqual(check["unreliable_seconds"], 3.84 if length and db >= -20 else 0)
                self.assertEqual(check["unmeasured_seconds"], 0)

    @unittest.skipIf(np is None, "NumPy")
    def test_isolation(self):
        src, cut = make_pair(20261, 1920, 960)
        for mode in ("gap", "channel", "video"):
            out, bands = inspect(src, cut, 4, mode)
            self.assertTrue(out["joints_unchecked"])
            spans = [s for b in bands for s in b["background_review"]["unreliable_s"]]
            self.assertEqual(len(spans), 4)
            self.assertEqual(spans[-1][1], 1.92)
        cut[:23040] = 0
        review = inspect(src, cut)[1][0]["background_review"]
        self.assertEqual(review["unmeasured_s"], [[0, .48]])
        self.assertEqual(review["unreliable_seconds"], 1.44)


def matrix():
    """Sum milliseconds across four files. Exact half-open sample mask."""
    for codec in ("pcm", "64k", "48k"):
        for length, db in [(0, -12), (100, -12), (1440, -12), (2400, -12),
                           (3840, -12), (3840, -20), (3840, -26)]:
            totals = np.zeros(5, dtype=int)
            for seed in range(20300, 20304):
                src, cut = make_pair(seed, length, 1920, db, gain_step=True)
                if length:
                    # Include the left endpoint excluded by make_pair.
                    a = (1920-length//2)*48
                    cut[a] = cut[a+1]
                band = inspect(src, roundtrip(cut, codec))[1][0]
                report = band["background_review"]
                hits = np.zeros(3840, dtype=bool)
                for a, b in report["unreliable_s"]:
                    hits[round(a*1000):round(b*1000)] = True
                truth = abs(np.arange(3840)+.5-1920) < length/2
                totals += [sum(hits & truth), sum(~hits & truth), sum(hits & ~truth),
                           round(report["unmeasured_seconds"]*1000), scores(band, length, 1920)[0]]
            print(codec, length, db, *totals, flush=True)
