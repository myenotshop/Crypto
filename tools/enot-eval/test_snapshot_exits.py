"""Single synthetic M1, one account can own both units. Never rank partial cash."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

import listing_radar as radar
from memory import as_bytes
import test_role_cash as fx
from test_role_cash import A, B, D1, Q1, ROLES, ev, mark


def run(exit_a="stop_exit", *, missing=(B,), cost_b=50, entry=None, lag=100,
        price_a=60, empty=False, inspect=None):
    wish = dict(zip(ROLES, ((A, B), (A,), () if empty else (B,)), strict=True))
    feed = [mark(D1-500, 0, D1-500)]
    n = 0
    if entry:
        n += 1
        feed.append(ev(n, entry, A, D1, D1+lag))
    feed.append(mark(D1, n, D1+lag))
    if exit_a:
        n += 1
        feed.append(ev(n, exit_a, A, Q1, Q1+10))
    feed.append(mark(Q1, n, Q1+100))
    quotes = {s: None if s in missing else Q1+200 for s in (A, B)}
    compare = radar.compare
    reports = []

    def observe(*args):
        result = compare(*args)
        if inspect and not reports:
            with patch.object(radar, "compare", compare):
                inspect(args, result)
        reports.append(result)
        return result

    with patch.multiple(fx, COST={A: 40, B: cost_b}, SELL={A: price_a, B: 70}), \
            patch.object(radar, "compare", observe):
        fx.run(((D1, (A, B)),), wish, feed, quotes, 70)
    original, replay = reports
    assert as_bytes(original) == as_bytes(replay)
    return original


class SnapshotExits(TestCase):
    def balance(self, role, lo, hi, fees, net=None):
        self.assertEqual((role["cash_min"], role["cash_max"]), (lo, hi))
        self.assertEqual(role["cash"], lo if lo == hi else None)
        self.assertEqual((role["fees_min"], role["fees_max"]), fees)
        self.assertEqual(role["net"], net)

    def test_mixed_two_purchases(self):
        report = run()
        self.assertEqual(report["status"], "incomplete")
        self.assertIsNone(report["shared"])
        self.assertIsNone(report["separate"])
        facts = report["snapshot_exit_evidence"]
        self.assertEqual(facts["status"], "partial")
        self.assertEqual(facts["instruments"][A], dict(state="held", credit_if_sold=None))
        self.assertEqual(facts["instruments"][B]["state"], "missing_price")
        roles = facts["roles"]
        self.balance(roles["local"], 9, None, (2, 3))
        self.balance(roles["A"], 60, 60, (1, 1))
        self.balance(roles["B"], 50, None, (1, 2))
        self.assertEqual(roles["local"]["bought"], [dict(uid=A, debit=41), dict(uid=B, debit=51)])
        account = report["entry_round"]["variants"][0]["accounts"]["local"]
        self.assertEqual(account["cash_checkpoints"][0]["free_end_ms"], 9)
        self.assertIsNone(account["settled"])

    def test_restore_price_without_spending_in_the_past(self):
        report = run(missing=())
        roles = report["snapshot_exit_evidence"]["roles"]
        self.balance(roles["local"], 78, 78, (3, 3))
        self.balance(roles["B"], 119, 119, (2, 2), 18)
        self.assertEqual(report["entry_round"]["variants"][0]["accounts"]["local"]
                         ["cash_checkpoints"][0]["free_end_ms"], 9)

    def test_known_credit_survives_unrelated_missing_quote(self):
        self.balance(run(None)["snapshot_exit_evidence"]["roles"]["local"], 68, None, (3, 4))
        self.balance(run(None, missing=(A,))["snapshot_exit_evidence"]["roles"]["local"],
                     78, None, (3, 4))

    def test_withheld_price_is_irrelevant(self):
        facts = run()["snapshot_exit_evidence"]
        self.assertEqual(facts, run(missing=(A, B))["snapshot_exit_evidence"])
        self.assertEqual(facts, run(price_a=1000)["snapshot_exit_evidence"])

    def test_unproven_is_a_shared_choice_not_a_sale(self):
        report = run("unclear")
        facts = report["snapshot_exit_evidence"]
        self.assertEqual(facts["instruments"][A], dict(state="unproven", credit_if_sold=59))
        self.assertEqual({tuple(k[1] for k in v["blocked_exits"])
                          for v in report["conditional_envelope"]}, {(), (A,)})
        self.balance(facts["roles"]["A"], 60, 119, (1, 2))
        self.balance(facts["roles"]["local"], 9, None, (2, 4))
        lost = run("unclear", missing=(A, B))["snapshot_exit_evidence"]
        self.assertEqual(lost["instruments"][A]["state"], "unproven_no_price")
        self.balance(lost["roles"]["A"], 60, None, (1, 2))

    def test_zero_proceeds_do_not_prove_closure(self):
        facts = run("unclear", price_a=1)["snapshot_exit_evidence"]
        self.balance(facts["roles"]["A"], 60, 60, (1, 2))

    def test_skip_and_pass_create_no_exposure(self):
        facts = run(cost_b=70, empty=True)["snapshot_exit_evidence"]
        self.assertNotIn(B, facts["instruments"])
        self.assertEqual(facts["roles"]["local"]["skipped"], [B])
        self.balance(facts["roles"]["local"], 60, 60, (1, 1))
        self.balance(facts["roles"]["B"], 101, 101, (0, 0), 0)

    def test_refund_and_unstable_entry(self):
        facts = run(None, entry="stop", cost_b=70)["snapshot_exit_evidence"]
        self.assertEqual(facts["roles"]["local"]["returned"], [A])
        self.assertEqual(facts["roles"]["local"]["skipped"], [B])
        self.balance(facts["roles"]["local"], 101, 101, (0, 0), 0)
        for kind, lag, expected in (("stop", 0, "entry_order"), ("unclear", 100, "entry_unproven")):
            view = run(None, entry=kind, lag=lag, cost_b=70)["snapshot_exit_evidence"]
            self.assertEqual(view["status"], expected)
            self.assertIsNone(view["roles"])

    def test_mixed_report_tampering(self):
        def inspect(args, report):
            radar.verify_report(*args, as_bytes(report))
            for field in ("cash", "fees_max", "net", "state"):
                edited = deepcopy(report)
                view = edited["snapshot_exit_evidence"]
                if field == "state":
                    view["instruments"][B][field] = "closed"
                else:
                    view["roles"]["local"][field] = 0
                with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                    radar.verify_report(*args, as_bytes(edited))
        run(inspect=inspect)
