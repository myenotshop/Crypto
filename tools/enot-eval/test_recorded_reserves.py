"""RISK01. Joint cash decisions on the verified tape, never settlement claims."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

import listing_radar as radar
from memory import as_bytes
import test_role_cash as fx
from test_role_cash import A, B, C, Q1, ROLES, ev, mark

D = Q1 + 400
WISH = dict(zip(ROLES, ((A, B), (A,), (B,)), strict=True))


def episode(delta=None, *, fee_inclusive=70, wait=2000, kind="stop_exit", uid=A, prices=None):
    # Separate last=0 coverage for the second snapshot before the exit.
    feed = [mark(D-500, 0, D-500), mark(Q1, 1, Q1+100)]
    if delta is not None:
        feed.append(ev(1, kind, uid, Q1, D+delta))
    with patch.multiple(fx, COST={A: 40, B: 50}, SELL={A: 60, B: 70}, WAIT=wait):
        return fx.run(fx.STEPS(D), WISH, fx.base(D, 1, feed),
                      prices if prices is not None else {A: Q1+200, B: Q1+200},
                      fee_inclusive-1)


class RecordedReserves(TestCase):
    def paths(self, batch):
        self.assertIsNone(batch["variants"])
        record = batch["recorded_reservations"]
        self.assertEqual(record["basis"], "confirmed_credits_only")
        self.assertTrue(record["paths"])
        for path in record["paths"]:
            self.assertTrue(all(a["settled"] is None for a in path["accounts"].values()))
        return record["paths"]

    def outcomes(self, batch, cost=70):
        results = set()
        for path in batch["variants"] or self.paths(batch):
            triple = []
            for role in ROLES:
                row = path["accounts"][role]["decisions"][-1]
                self.assertEqual(row["key"][1], C)
                f = row["free_before"]
                debit = cost if f >= cost else 0
                self.assertEqual((row["action"], row["amount"], row["free"]),
                                 ("reserve" if debit else "skip", debit, f-debit))
                triple.append(f)
            results.add(tuple(triple))
        return results

    def test_missing_sequence_cannot_fund_any_role(self):
        batch = episode()
        self.assertEqual(self.outcomes(batch), {(9, 60, 50)})
        path, = self.paths(batch)
        for role in ROLES:
            p = batch["reservation_prefixes"][role]
            self.assertEqual(p["status"], "unresolved_credit")
            self.assertEqual(p["decisions"], path["accounts"][role]["decisions"][:-1])
            self.assertEqual(path["accounts"][role]["unproven_credits_due_by_last_decision"],
                             [("r0:snap", s) for s in WISH[role]])

    def test_unproven_sale_and_independent_good_credit(self):
        for cost in (50, 51, 68, 69, 119, 120):
            with self.subTest(cost=cost):
                batch = episode(-1, fee_inclusive=cost, kind="unclear", uid=B)
                self.assertEqual(self.outcomes(batch, cost), {(68, 119, 50)})

    def test_shared_permission_tie_and_one_unclear_sale(self):
        self.assertEqual(self.outcomes(episode(-1, kind="unclear")), {(78, 60, 119)})
        batch = episode(0, kind="unclear")
        self.assertEqual(self.outcomes(batch), {(9, 60, 50), (78, 60, 119)})
        self.assertEqual(len(self.paths(batch)), 2)
        self.assertEqual(self.outcomes(episode(1, kind="unclear")), {(9, 60, 50)})

    def test_arrival_before_decision_can_miss_deadline(self):
        self.assertEqual(self.outcomes(episode(-1, wait=398)), {(9, 60, 50)})
        exact = episode(-1, wait=399)
        self.assertNotIn("recorded_reservations", exact)
        self.assertEqual(self.outcomes(exact), {(78, 60, 119)})

    def test_price_missing_or_tied(self):
        batch = episode(-1, kind="unclear", prices={A: Q1+200, B: None})
        self.assertEqual(self.outcomes(batch), {(9, 60, 50)})
        batch = episode(-1, kind="unclear", prices={A: Q1+200, B: D})
        self.assertEqual(self.outcomes(batch), {(9, 60, 50), (78, 60, 119)})

    def test_withheld_exit_and_other_price_missing(self):
        original = radar.compare

        def inspect(*args):
            report = original(*args)
            self.assertEqual(report["status"], "incomplete")
            self.assertIsNone(report["shared"])
            self.assertIsNone(report["separate"])
            self.assertNotIn("conditional_envelope", report)
            with patch.object(radar, "compare", original):
                radar.verify_report(*args, as_bytes(report))
            return report

        with patch.object(radar, "compare", inspect):
            batch = episode(-1, prices={A: Q1+200, B: None})
        self.assertEqual(self.outcomes(batch), {(9, 60, 50)})
        path, = self.paths(batch)
        self.assertEqual(path["accounts"]["local"]["unproven_credits_due_by_last_decision"],
                         [("r0:snap", B)])

    def test_late_denial_releases_without_reopening_skips(self):
        _, steps, feed, quotes = next(c for c in fx.cases() if c[0] == "entry A refused late, unclear")
        path, = self.paths(fx.run(steps, WISH, feed, quotes, 55))
        acc = path["accounts"]["local"]
        self.assertEqual([r["action"] for r in acc["decisions"]], ["reserve", "skip", "reserve"])
        self.assertEqual(acc["released"], [dict(at_ms=fx.T+fx.D1+100, key=("r0:snap", A), fee=0)])
        self.assertEqual(acc["decisions"][-1]["free_before"], 101)
        self.assertFalse(acc["unproven_credits_due_by_last_decision"])

    def test_third_batch_no_sale_of_skipped_purchase(self):
        _, steps, feed, quotes = next(c for c in fx.chain() if c[0] == "chain B unclear, A allowed")
        path, = self.paths(fx.run(steps, WISH, feed, quotes, 55))
        self.assertEqual([d["free_before"] for d in path["accounts"]["local"]["decisions"]],
                         [101, 60, 60])
        self.assertEqual([path["accounts"][r]["decisions"][-1]["free"] for r in ROLES],
                         [4, 53, 4])

    def test_external_replay_rejects_modified_path(self):
        compare = radar.compare
        def checked(*args):
            report = compare(*args)
            radar.verify_report(*args, as_bytes(report))
            for edit in ("drop", "cash", "settle"):
                bad = deepcopy(report)
                paths = self.paths(bad["entry_round"])
                acc = paths[0]["accounts"]["local"]
                if edit == "drop":
                    paths.pop()
                elif edit == "cash":
                    acc["decisions"][-1]["free_before"] += 1
                else:
                    acc["settled"] = {"net": 0}
                with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                    radar.verify_report(*args, as_bytes(bad))
            return report
        def once(*args):
            with patch.object(radar, "compare", compare):
                return checked(*args)

        with patch.object(radar, "compare", once):
            episode(0, kind="unclear")
