"""Synthetic checks only. No trading or market data dependencies."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from funding_review import Event, Forecast, Leg, Payment, Result, freeze, long_net, paired
from funding_sweep_676 import extract


class FundingChecks(unittest.TestCase):
    a, b = Event("A", 1_000_000), Event("B", 1_000_000)
    t = a.settlement_ms
    pay = Payment(t, -.003, 90)
    leg = Leg(t-10, t+10, 100, -.01, .002)

    def test_clock_before_vs_after_cutoff(self):
        data = [Forecast(self.a, self.t-480000, -.003, "snapshot"),
                Forecast(self.a, self.t-479999, .001, "snapshot")]
        self.assertEqual(freeze([self.a], data, 480000, "snapshot", -.003)[0][2], "included")
        self.assertEqual(freeze([self.a], data, 479999, "snapshot", -.003)[0][2], "outside")

    def test_missing_is_unknown(self):
        self.assertEqual(freeze([self.a], [], 1, "model", -.003)[0][2], "unknown")

    def test_sources(self):
        for src in ("model", "realized"):
            with self.assertRaises(ValueError):
                freeze([self.a], [Forecast(self.a, 10, -.01, src)], 1, "snapshot", -.003)

    def test_conflicting_snapshot(self):
        with self.assertRaises(ValueError):
            freeze([self.a], [Forecast(self.a, 10, r, "model") for r in (0, .01)], 1, "model", -.003)

    def test_numerators_must_have_same_keys_even_at_equal_size(self):
        with self.assertRaises(ValueError):
            paired([self.a], [Result(self.a, -.01)], [Result(self.b, .01)])

    def test_only_explicit_skip_is_zero(self):
        for right in ([], [Result(self.a, None)], [Result(self.a, 0, "skipped")]):
            with self.assertRaises(ValueError):
                paired([self.a], [Result(self.a, -.01)], right)
        self.assertEqual(paired([self.a], [Result(self.a, -.01)],
                                [Result(self.a, None, "no reclaim")])[0][-1], .01)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            paired([self.a], [Result(self.a, 0)]*2, [Result(self.a, 0)])

    def test_mark_not_entry_or_last(self):
        self.assertAlmostEqual(long_net(self.leg, [self.pay], self.t+10), -.0093)
        with self.assertRaises(ValueError):
            long_net(self.leg, [Payment(self.t, -.003, None)], self.t+10)

    def test_stop_and_post_entry(self):
        for start, end in ((-100, -10), (1, 10)):
            leg = Leg(self.t+start, self.t+end, 100, -.01, .002)
            self.assertAlmostEqual(long_net(leg, [self.pay], self.t+10), -.012)

    def test_reentry_pays_twice(self):
        legs = [Leg(self.t+i, self.t+j, 100, 0, .002) for i,j in ((-100,-10),(10,100))]
        self.assertAlmostEqual(sum(long_net(x, [self.pay], self.t+100) for x in legs), -.004)

    def test_clock_ties_are_unresolved(self):
        next_t = self.t + 3600000
        for start in (self.t, self.t+1):
            with self.assertRaises(ValueError):
                long_net(Leg(start, next_t, 100, 0, .002),
                         [self.pay, Payment(next_t, .001, 100)], next_t)

    def test_second_payment_and_incomplete_history(self):
        with self.assertRaises(ValueError):
            long_net(self.leg, [self.pay], self.t+9)
        self.assertAlmostEqual(long_net(self.leg, [self.pay, Payment(self.t+5, .001, 100)],
                                        self.t+10), -.0103)

    def test_nonfinite_or_duplicate(self):
        for data in ([self.pay, self.pay], [Payment(self.t, float("nan"), 100)]):
            with self.assertRaises(ValueError):
                long_net(self.leg, data, self.t+10)

    def test_journal_changed(self):
        with self.assertRaises(ValueError):
            extract(b"other dataset")


if __name__ == "__main__":
    unittest.main()
