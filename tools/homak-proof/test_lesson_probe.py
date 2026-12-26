import unittest
from dataclasses import replace

from lesson_probe import BARS, BOX, CONF, TREND, Bar, evaluate


def run_slice(t, box=BOX, trend=TREND, bars=BARS, events=CONF):
    return evaluate(t, box, trend, bars, events)


class TestFrames(unittest.TestCase):
    def test_swing_needs_right_bar(self):
        self.assertEqual(run_slice(2)["status"], "недостаточно данных")
        before = run_slice(3)
        self.assertEqual((before["peak_at"], before["swing_known_at"]), (2, 3))
        self.assertEqual(before["candidate"], 106)
        self.assertEqual(before["trend_high"], 110)

    def test_pierce_does_not_replace_opposite_high(self):
        result = run_slice(4)
        self.assertEqual(result["pierce_and_return_at"], 4)
        self.assertEqual(result["trend_high"], 110)
        self.assertIsNone(result["changed_at"])

    def test_wait_for_publication(self):
        early = run_slice(6)
        self.assertEqual(early["trend_high"], 110)
        self.assertIsNone(early["conf_formed_at"])
        ready = run_slice(7)
        self.assertEqual((ready["conf_formed_at"], ready["changed_at"]), (6, 7))
        self.assertEqual(ready["trend_high"], 106)
        self.assertEqual(ready["box"], early["box"])
        self.assertEqual(run_slice(8, events=())["trend_high"], 110)

    def test_same_prefix_three_runs(self):
        for t in range(3, 9):
            with self.subTest(t=t):
                prefix = BARS[:t]
                seen = tuple(c for c in CONF if c.available <= t)
                limited = run_slice(t, bars=prefix, events=seen)
                original = run_slice(t)
                changed = prefix + (Bar(t+1, 120, 80, 105),)
                swapped = run_slice(t, bars=changed, events=seen)
                self.assertEqual(limited, original)
                self.assertEqual(limited, swapped)
        # После развилки наблюдения должны иметь значение.
        self.assertTrue(run_slice(8, bars=BARS[:7] + (Bar(8, 106, 99, 104),))["touch_now"])
        self.assertFalse(run_slice(8)["touch_now"])

    def test_bad_shared_level_produces_false_touch(self):
        result = run_slice(8)
        self.assertEqual(result["midpoint"], "105")
        self.assertFalse(result["touch_now"])
        # Намеренно неверный расчёт заменяет границу боковика опорой тренда.
        naive = (BOX.low + result["trend_high"]) / 2
        self.assertEqual(naive, 103)
        self.assertTrue(BARS[-1].low <= naive <= BARS[-1].high)

    def test_refuse_missing_or_ambiguous_data(self):
        for options in (
            {"box": None}, {"trend": None}, {"box": replace(BOX, known=9)},
            {"bars": BARS[:3] + BARS[4:]}, {"events": None},
            {"bars": BARS[:-1] + (replace(BARS[-1], low=None),)},
            {"events": (replace(CONF[0], available=5),)},
            {"events": (replace(CONF[0], pivot=3),)},
            {"events": (replace(CONF[0], formed=4),)},
            {"events": CONF + CONF},
        ):
            with self.subTest(options=options):
                self.assertEqual(run_slice(8, **options)["status"], "недостаточно данных")


if __name__ == "__main__":
    unittest.main()
