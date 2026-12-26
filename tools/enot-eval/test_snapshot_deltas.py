"""One common M1 outcome, never match two saved reports by snapshot name."""
from copy import deepcopy
from unittest import TestCase

import listing_radar
from memory import as_bytes
from test_snapshot_exits import A, B, run


def pair(report, left="local", right="B"):
    rows = report["snapshot_exit_evidence"]["pair_deltas"]
    row, = [r for r in rows if (r["left"], r["right"]) == (left, right)]
    return row


class SnapshotDeltas(TestCase):
    def amounts(self, row, cash, fees, net, conditional):
        self.assertEqual((row["cash"], row["fees"], row["net"]), (cash, fees, net))
        assumption = row["if_same_execution"]
        self.assertEqual((assumption["cash"], assumption["fees"]), conditional)

    def test_common_missing_price(self):
        report = run(None)
        row = pair(report)
        self.amounts(row, None, None, None, (18, 2))
        self.assertEqual(row["common_reserves"], [B])
        self.assertEqual(row["if_same_execution"]["cash_depends_on"], [B])
        self.assertEqual(row["if_same_execution"]["fees_depend_on"], [B])
        self.assertIsNone(report["shared"])
        self.assertEqual(report["entry_round"]["variants"][0]["accounts"]["local"]
                         ["cash_checkpoints"][0]["free_end_ms"], 9)
        self.amounts(pair(run(None, missing=())), 18, 2, 18, (18, 2))

    def test_held_is_not_a_loss(self):
        self.amounts(pair(run()), None, None, None, (-41, 1))
        self.amounts(pair(run(missing=())), -41, 1, None, (-41, 1))
        self.amounts(pair(run("unclear")), None, None, None, (None, None))

    def test_unproven_common_entry(self):
        report = run(None, entry="unclear", missing=())
        view = report["snapshot_exit_evidence"]
        self.assertEqual(view["status"], "entry_unproven")
        self.assertIsNone(view["roles"])
        self.assertEqual(view["unproven_entries"], [A])
        self.amounts(pair(report, right="A"), None, None, None, (18, 2))
        self.amounts(pair(report), None, None, None, (None, None))
        view = run(None, entry="stop", lag=0, cost_b=70)["snapshot_exit_evidence"]
        self.assertIsNone(view["pair_deltas"])

    def test_same_floor_distinct_units(self):
        report = run(None, missing=(A, B), cost_b=40)
        roles = report["snapshot_exit_evidence"]["roles"]
        self.assertEqual(roles["A"]["cash_min"], roles["B"]["cash_min"])
        self.assertEqual(roles["A"]["cash_max"], roles["B"]["cash_max"])
        row = pair(report, "A", "B")
        self.assertEqual(row["common_reserves"], [])
        self.amounts(row, None, None, None, (None, None))
        self.amounts(pair(run(None, missing=(), cost_b=40), "A", "B"), -10, 0, -10, (-10, 0))

    def test_skip_and_refund(self):
        row = pair(run(None, cost_b=70))
        self.assertEqual(row["common_reserves"], [])
        self.amounts(row, None, None, None, (None, None))
        self.amounts(pair(run(None, cost_b=70, missing=())), 20, 0, 20, (20, 0))
        self.amounts(pair(run(None, entry="stop", missing=())), 0, 0, 0, (0, 0))

    def test_zero_credit_does_not_fix_fees(self):
        report = run("unclear", price_a=1, missing=())
        self.amounts(pair(report), -41, None, None, (-41, None))
        row = pair(report, right="A")
        self.amounts(row, 18, None, None, (18, 2))
        self.assertEqual(row["if_same_execution"]["cash_depends_on"], [])
        self.assertEqual(row["if_same_execution"]["fees_depend_on"], [A])

    def test_replay_rejects_relabelled_or_modified_delta(self):
        def inspect(args, report):
            listing_radar.verify_report(*args, as_bytes(report))
            for field, value in (("cash", 18), ("net", 18), ("common_reserves", []),
                                 ("if_same_execution", {"cash": -112})):
                wrong = deepcopy(report)
                pair(wrong)[field] = value
                with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                    listing_radar.verify_report(*args, as_bytes(wrong))
        run(None, inspect=inspect)
