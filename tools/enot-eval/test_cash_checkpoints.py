"""RISK01. A balance after allocation is not an end-of-millisecond receipt."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

import entry_eligibility as entry
import equity_grid
import listing_radar
from memory import as_bytes
import test_joint_cash as joint
import test_role_cash as fx
from test_entry_reserve import pair
from test_recorded_reserves import episode
from test_role_cash import A, B, C, D1, Q1, T, ROLES, mark, ev


D2 = Q1 + 100
Q2 = D2 + 60000
EARLY, LATE = 120600, Q2 + 300
Z = "AA0#1"


def trial(cost=70, *, split=False, late=False, sell=58, local=None):
    d = LATE if late else EARLY
    first = (Z, A) if split else (A,)
    symbols = tuple(sorted((*first, B, C)))
    n = int(split)
    feed = [mark(1000, 0, 1000)]
    if split:
        feed.append(ev(1, "stop", Z, D1, D1))
    feed.extend(mark(t, n, t) for t in
                (D1, D2-500, Q1, D2, d-500, Q2, d, d+60000))
    wish = dict.fromkeys(ROLES, (*first, B))
    if local is not None:
        wish["local"] = local
    with patch.multiple(fx, U=symbols, COST={Z: 30, A: 99 if split else 60, B: 50 if split else 58},
                        SELL={Z: 30, A: 50 if split else 60, B: sell}):
        result = fx.run(((D1, first), (D2, (B,)), (d, (C,))), wish, feed,
                        {A: D2, B: Q2+200}, cost-1)
    return result["variants"]


def points(v, role="local"):
    return v["accounts"][role]["cash_checkpoints"]


class CashCheckpoints(TestCase):
    def test_equal_post_group_cash_different_next_decision(self):
        for price in (40, 41, 99, 100):
            paths = trial(price)
            self.assertEqual(len(paths), 2)
            found = set()
            for v in paths:
                first, second, third = points(v)
                self.assertEqual(first["free_end_ms"], 40)
                self.assertEqual(second["free_after_group"], 40)
                after = second["free_end_ms"]
                self.assertEqual(third["free_before"], after)
                self.assertEqual(third["free_after_group"], after-price if after >= price else after)
                self.assertEqual(second["outstanding"],
                                 [dict(key=("r1:snap", B), debit=59)] if after == 40 else [])
                self.assertEqual(second["incoming"] + second["after_group"],
                                 [dict(kind="sale", key=("r0:snap", A), at_ms=T+D2, amount=59)])
                found.add((second["free_before"], after))
            self.assertEqual(found, {(99, 40), (40, 99)})

    def test_same_end_cash_different_outstanding_debits(self):
        paths = trial(51, split=True, late=True, sell=52)
        found = set()
        for v in paths:
            _, second, third = points(v)
            self.assertEqual(second["free_end_ms"], 50)
            found.add((tuple(d["key"] for d in second["outstanding"]), third["free_before"],
                       v["accounts"]["local"]["decisions"][-1]["action"]))
        self.assertEqual(found, {((), 50, "skip"), ((("r1:snap", B),), 101, "reserve")})

    def test_cash_convergence_keeps_fee_history(self):
        paths = trial(late=True, sell=60)
        self.assertEqual({points(v)[2]["free_before"] for v in paths}, {99})
        self.assertEqual({v["accounts"]["local"]["settled"]["fees"] for v in paths}, {4, 6})

    def test_no_credit_for_non_owner_or_empty_group(self):
        paths = trial(local=(B,))
        self.assertEqual(len(paths), 2)
        self.assertEqual(points(paths[0]), points(paths[1]))
        self.assertEqual({points(v, "A")[2]["free_before"] for v in paths}, {40, 99})
        self.assertEqual([p["free_end_ms"] for p in points(paths[0])[:2]], [101, 42])
        self.assertTrue(all(not p["incoming"] and not p["after_group"] for p in points(paths[0])))

    def test_same_stamp_refund_does_not_reopen_queue(self):
        _, denied = pair(0)
        paths = denied["entry_round"]["variants"]
        self.assertEqual({(points(v)[0]["free_after_group"], points(v)[0]["free_end_ms"])
                          for v in paths}, {(10, 101), (10, 10)})
        returns = [r for v in paths for r in points(v)[0]["after_group"]]
        self.assertEqual([(r["kind"], r["amount"]) for r in returns], [("refund", 91)])

    def test_future_price_does_not_change_prior_checkpoint(self):
        a, b = (trial(late=True, sell=s) for s in (40, 80))
        self.assertEqual([points(v)[:2] for v in a], [points(v)[:2] for v in b])
        self.assertNotEqual([points(v)[2] for v in a], [points(v)[2] for v in b])

    def test_missing_permission_freezes_debits_without_settlement(self):
        path, = episode()["recorded_reservations"]["paths"]
        for role, balance in zip(ROLES, (9, 60, 50), strict=True):
            first, second = points(path, role)
            self.assertEqual(first["outstanding"], second["outstanding"])
            self.assertEqual(second["free_end_ms"], balance)
            self.assertFalse(second["incoming"] or second["after_group"])
            self.assertIsNone(path["accounts"][role]["settled"])

    def test_grid_rejects_changed_end_balance(self):
        make = entry._cash_checkpoints
        def bad(*args):
            result = make(*args)
            result[-1]["free_end_ms"] += 1
            return result
        grid = equity_grid.Grid(T+joint.D3-120000, T+joint.D3+61000, 1000, 0)
        with patch.object(entry, "_cash_checkpoints", bad):
            with self.assertRaisesRegex(ValueError, "checkpoint disagrees with grid"):
                joint.run([joint.early]+joint.one(joint.L_, joint.L_, joint.D3+1),
                          joint.D3-1, joint.L_, grid=grid)

    def test_external_replay_rejects_changed_cash_or_identity(self):
        compare = listing_radar.compare
        def inspect(*args):
            report = compare(*args)
            with patch.object(listing_radar, "compare", compare):
                for field in ("outstanding", "free_end_ms", "free_after_group"):
                    edited = deepcopy(report)
                    point = points(edited["entry_round"]["variants"][0])[0]
                    if field == "outstanding":
                        point[field][0]["key"] = ("r0:snap", B)
                    else:
                        point[field] += 1
                    with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                        listing_radar.verify_report(*args, as_bytes(edited))
            return report
        with patch.object(listing_radar, "compare", inspect):
            trial()
