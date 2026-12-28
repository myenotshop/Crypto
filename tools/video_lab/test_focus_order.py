"""Independent V88 controls for optional comparison of two local copies."""
import unittest
from unittest.mock import patch

import clip_timing as ct
import test_mark_places


@unittest.skipIf(ct.np is None, "requires numpy")
class FocusOrder(unittest.TestCase):
    def setUp(self):
        self.simulate = test_mark_places.Places().simulate
        self.flat = ct.np.full((48, 32), 100, dtype='u1')

    def test_full_review_unchanged(self):
        alt = self.flat.copy()
        alt[:8, :8:2], alt[:8, 1:8:2] = 160, 40
        result = self.simulate([alt.tobytes()]*16)
        self.assertTrue(result["low_selectivity"])
        self.assertEqual(result["focus"]["places"], [])
        self.assertEqual(result["focus"]["doubts_s"], [[0., .64]])
        self.assertFalse(result["focus"]["review_credit"])

    def test_edge_colour_and_peak(self):
        raw = self.flat.copy().ravel()
        raw[1280:].reshape(16, 16)[-4:, -4:] = 30
        f = self.simulate([self.flat.tobytes(), raw.tobytes()])["focus"]
        self.assertEqual(f["places"][0]["box"], [24, 24, 32, 32])
        self.assertEqual(f["places"][0]["peak_s"], .04)
        self.assertEqual(f["places"][0]["source"], "V88")
        self.assertEqual(f["doubts_s"], [[.04, .08]])

    def test_short_balanced_noise_and_spill(self):
        alt = self.flat.copy()
        alt[8:16, :8:2], alt[8:16, 1:8:2] = 130, 70
        f = self.simulate([alt.tobytes(), self.flat.tobytes()]*26)["focus"]
        self.assertEqual(len(f["places"]), 24)
        self.assertEqual({p["source"] for p in f["places"]}, {"V87"})
        self.assertEqual(f["overflow_s"], [[1.92, 1.96], [2., 2.04]])
        self.assertEqual(len(f["doubts_s"]), 26)

    def test_independent_failure(self):
        data = [bytes([124])*1536]
        for name in ["_isolated_marks", "_focus_order"]:
            with patch.object(ct, name, side_effect=MemoryError):
                result = self.simulate(data)
            self.assertEqual(result["focus"]["unmeasured_s"], [[0., .04]])
            self.assertEqual(result["focus"]["state"], "unavailable")
            self.assertTrue(result["places"])

    def test_multiple_and_crowding(self):
        frame = ct.np.full((96, 256), 100, dtype='u1')
        before = frame.tobytes()
        for col in range(0, 250, 48):
            frame[16:24, col:col+8] = 215
        marks, more = ct._isolated_marks(before, frame.tobytes(), (256, 64))
        self.assertTrue(more)
        self.assertEqual(len(marks), 4)
        self.assertEqual(len({tuple(b) for _, b in marks}), 4)

    def test_track_gaps_and_overlapping_replay(self):
        m = [(12., [4, 4, 12, 12])]
        n = [(19., [8, 4, 16, 12])]
        f = ct._focus_order([(0., .04, m), (.04, .08, n), (.12, .16, m)],
                            [], [], .16)
        self.assertEqual([p["difference_s"] for p in f["places"]], [[0., .08], [.12, .16]])
        self.assertEqual(f["places"][0]["peak_s"], .04)
        self.assertEqual(f["places"][0]["box"], n[0][1])
        self.assertEqual(f["shortlist_s"], .16)
        self.assertTrue(f["overloaded"])

    def test_spill_even_when_list_is_short(self):
        events = [(i, i+.04, [(50., [0, 0, 8, 8])]) for i in range(25)]
        f = ct._focus_order(events, [], [], 90.)
        self.assertEqual(f["overflow_s"], [[24., 24.04]])
        self.assertLess(f["shortlist_s"], 12)
        self.assertTrue(f["overloaded"])
