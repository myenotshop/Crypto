"""Same observable history, different hidden timestamps and values."""
import unittest
from unittest.mock import patch

import test_gap_history as base

case = base.case


class Cutoffs(unittest.TestCase):
    def attempt(self, *, offset=None, late_delivery=False, value=700, quote=None,
                missing=False, age=None):
        g = base.Gaps()
        self.addCleanup(g.doCleanups)
        g.setUp()
        original = case.fx.obs

        def observe(v, event, *args, **kwargs):
            tick = original(v, event, *args, **kwargs)
            if v == 700:
                tick["value"] = value
                if offset is not None:
                    tick["verified_ms"] = case.M.at_ms + offset
                    if late_delivery:
                        tick["available_ms"] = case.M.at_ms + offset
                if age is not None:
                    tick["event_ms"] = case.D - age
            return tick

        # Always block A so the B boundary can be tested without a new plan.
        inputs = {900: None}
        if missing:
            inputs[value] = None
        with patch.object(case.fx, "obs", observe):
            g.make(inputs, {} if quote is None else {70: quote})
        text = g.check()
        # Omit identity and digest only, never alter the explanation.
        return len(g.calls), text.splitlines()[2:-1]

    def test_snapshot_inclusive(self):
        self.assertEqual(self.attempt(offset=-1), self.attempt(offset=0))
        self.assertEqual(self.attempt(offset=0)[0], 3)
        count, lines = self.attempt(offset=1)
        self.assertEqual(count, 0)
        self.assertIn(case.B + " · OI · получено, но не подтверждено к срезу", lines)
        self.assertEqual((count, lines), self.attempt(offset=3000, value=123456789))

    def test_unseen_delivery_is_indistinguishable_from_absence(self):
        absent = self.attempt(missing=True)
        self.assertEqual(absent, self.attempt(offset=1, late_delivery=True))
        self.assertEqual(absent, self.attempt(offset=3000, late_delivery=True, value=987654321))

    def test_quote_inclusive(self):
        self.assertEqual(self.attempt(quote=-1), self.attempt(quote=0))
        self.assertEqual(self.attempt(quote=0)[0], 3)
        self.assertEqual(self.attempt(quote=1)[0], 0)
        self.assertEqual(self.attempt(quote=1), self.attempt(quote=4000))

    def test_age_inclusive(self):
        self.assertEqual(self.attempt(age=15000)[0], 3)
        count, lines = self.attempt(age=15001)
        self.assertEqual(count, 0)
        self.assertIn(case.B + " · OI · возраст к решению 15001 мс превышает предел 15000 мс", lines)
