"""Two M1 batches. No execution follows from a funding sensitivity."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

import listing_radar as radar
from memory import as_bytes
import test_role_cash as fx
from test_role_cash import A, B, C, D1, D2, Q1, ROLES, mark

WISH = dict(zip(ROLES, ((B,), (A, B), (A,)), strict=True))


def scenario(want, *, offer=None, quotes=None, permission=Q1+50, wish=WISH):
    feed = fx.base(D2, 0, [mark(Q1, 0, permission)])
    with patch.object(fx, "WAIT", 65000):
        return fx.run(offer or fx.STEPS(D2), wish, feed,
                      quotes if quotes is not None else {A: Q1+200, B: None}, want)


class FundingFloor(TestCase):
    def test_floor_is_not_a_posting(self):
        for cost in (59, 60, 61, 81):
            batch = scenario(cost-1)
            pre = batch["reservation_prefixes"]["local"]
            self.assertEqual(pre["status"], "unresolved_credit")
            self.assertEqual(pre["blocked_before"]["free_floor"], 60)
            self.assertIsNone(pre["settled"])
            self.assertEqual(len(pre["decisions"]), 1)
            self.assertEqual(pre["funding_check"], dict(
                key=("r1:snap", C), required=cost, covered_at_floor=cost <= 60,
                shortfall=max(0, cost-60),
                if_timely_sale=dict(key=("r0:snap", B), min_price=max(1, cost-59))))
            path, = batch["recorded_reservations"]["paths"]
            row = path["accounts"]["local"]["decisions"][-1]
            self.assertEqual((row["free_before"], row["action"]),
                             (60, "reserve" if cost <= 60 else "skip"))
            for role in ("A", "B"):
                self.assertNotIn("funding_check", batch["reservation_prefixes"][role])

    def test_reprice_and_late_quote(self):
        threshold = scenario(80)["reservation_prefixes"]["local"]["funding_check"]
        self.assertEqual(threshold["if_timely_sale"]["min_price"], 22)
        for price, lag, expected in ((21, -1, {80}), (22, -1, {81}), (23, -1, {82}),
                                     (22, 0, {60, 81}), (200, 1, {60})):
            with patch.object(fx, "SELL", {A: 80, B: price}):
                batch = scenario(80, quotes={A: Q1+200, B: D2+lag})
            rows = [v["accounts"]["local"]["decisions"][-1] for v in batch["variants"]]
            self.assertEqual({r["free_before"] for r in rows}, expected)
            for row in rows:
                self.assertEqual(row["action"], "reserve" if row["free_before"] >= 81 else "skip")

    def test_tied_or_late_permission(self):
        for when in (D2, D2+1):
            pre = scenario(80, permission=when)["reservation_prefixes"]["local"]
            self.assertIsNone(pre["funding_check"]["if_timely_sale"])

    def test_unclear_sale_is_not_a_missing_quote(self):
        _, steps, feed, quotes = next(c for c in fx.cases() if c[0] == "unclear")
        pre = fx.run(steps, WISH, feed, quotes, 59)["reservation_prefixes"]["local"]
        self.assertTrue(pre["funding_check"]["covered_at_floor"])
        self.assertIsNone(pre["funding_check"]["if_timely_sale"])

    def test_two_missing_quotes_have_no_unique_price(self):
        with patch.object(fx, "COST", {A: 30, B: 40}):
            batch = scenario(80, quotes={A: None, B: None})
        pre = batch["reservation_prefixes"]["A"]
        self.assertEqual(len(pre["blocked_before"]["unresolved"]), 2)
        self.assertEqual(pre["funding_check"]["shortfall"], 52)
        self.assertIsNone(pre["funding_check"]["if_timely_sale"])

    def test_competing_requests_and_tied_other_credit(self):
        batch = scenario(50, offer=((D1, (B,)), (D2, (A, C))), quotes={B: None})
        roles = batch["reservation_prefixes"]
        self.assertNotIn("funding_check", roles["A"])
        self.assertTrue(roles["local"]["funding_check"]["covered_at_floor"])
        with patch.object(fx, "COST", {A: 30, B: 40}):
            batch = scenario(50, quotes={A: D2, B: None})
        pre = batch["reservation_prefixes"]["A"]
        self.assertEqual(pre["status"], "order_dependent")
        self.assertNotIn("funding_check", pre)

    def test_saved_report_rejects_fictitious_coverage(self):
        compare = radar.compare
        def inspect(*args):
            report = compare(*args)
            with patch.object(radar, "compare", compare):
                radar.verify_report(*args, as_bytes(report))
                for key, value in (("covered_at_floor", True), ("shortfall", 0),
                                   ("if_timely_sale", None)):
                    edited = deepcopy(report)
                    pre = edited["entry_round"]["reservation_prefixes"]["local"]
                    pre["funding_check"][key] = value
                    with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                        radar.verify_report(*args, as_bytes(edited))
            return report
        with patch.object(radar, "compare", inspect):
            scenario(80)
