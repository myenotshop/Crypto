"""Price examples certify joint reserves, never three independent fills."""
from copy import deepcopy
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

import entry_eligibility as entry
import listing_radar as radar
from memory import as_bytes
import test_role_cash as fx
from test_role_cash import A, B, C, D2, Q1, ROLES, mark

WISH = dict(zip(ROLES, ((A,), (B,), (A, B)), strict=True))


def run(cost=101, prices=(None, None), *, permit=Q1+50, held=(23, 22),
        receipts=(Q1+200, Q1+200), wish=WISH):
    feed = fx.base(D2, 0, [mark(Q1, 0, permit)])
    quotes = {s: None if p is None else t
              for s, p, t in zip((A, B), prices, receipts, strict=True)}
    with patch.multiple(fx, COST=dict(zip((A, B), held)), SELL=dict(zip((A, B), prices)),
                        WAIT=65000):
        return fx.run(fx.STEPS(D2), wish, feed, quotes, cost-1)


def options(batch):
    return {tuple(row["reserve"]) for row in batch["joint_funding"]["examples"]}


class JointFunding(TestCase):
    def test_pairs_do_not_prove_a_triple(self):
        batch = run()
        joint = batch["joint_funding"]
        self.assertEqual(joint["key"], ("r1:snap", C))
        self.assertEqual(joint["missing"], [("r0:snap", A), ("r0:snap", B)])
        self.assertEqual(joint["required"], 101)
        self.assertEqual(len(joint["examples"]), 6)
        choices = options(batch)
        self.assertNotIn(("local", "A"), choices)
        self.assertNotIn(("B",), choices)
        for x, y in combinations(ROLES, 2):
            self.assertEqual(len({(x in t, y in t) for t in choices}), 4)
        self.assertIsNone(batch["variants"])
        path, = batch["recorded_reservations"]["paths"]
        for acc in path["accounts"].values():
            self.assertIsNone(acc["settled"])
            self.assertEqual(acc["decisions"][-1]["action"], "skip")

    def test_replay_each_price_example(self):
        for row in run()["joint_funding"]["examples"]:
            batch = run(prices=row["prices"])
            self.assertNotIn("joint_funding", batch)
            path, = batch["variants"]
            accounts = path["accounts"]
            self.assertEqual(row["reserve"], [r for r in ROLES
                             if accounts[r]["decisions"][-1]["action"] == "reserve"])

    def test_one_price_returns(self):
        partial = run(prices=(25, None))
        self.assertEqual(partial["joint_funding"]["missing"], [("r0:snap", B)])
        self.assertEqual(options(partial), {("local",), tuple(ROLES)})
        self.assertEqual(options(run(prices=(None, 24))), {("A",), tuple(ROLES)})

    def test_skipped_unit_contributes_nothing(self):
        batch = run(cost=52, held=(54, 50))
        self.assertEqual(len(options(batch)), 4)
        for group in options(batch):
            self.assertEqual("local" in group, "B" in group)

    def test_tied_or_late_evidence(self):
        for at in (D2, D2+1):
            self.assertNotIn("joint_funding", run(permit=at))
            self.assertNotIn("joint_funding", run(prices=(25, None), receipts=(at, Q1+200)))

    def test_verify_rejects_an_extra_combination(self):
        compare = radar.compare
        def inspect(*args):
            report = compare(*args)
            wrong = deepcopy(report)
            joint = wrong["entry_round"]["joint_funding"]
            joint["examples"].append(dict(reserve=["B"], prices=[1, 1]))
            with patch.object(radar, "compare", compare):
                radar.verify_report(*args, as_bytes(report))
                with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                    radar.verify_report(*args, as_bytes(wrong))
            return report
        with patch.object(radar, "compare", inspect):
            run()

    def test_integer_enumeration(self):
        for masks in product(range(4), repeat=3):
            for needs in product((-1, 0, 1, 3), repeat=3):
                conditions = dict(zip(ROLES, zip(masks, needs)))
                def bought(x, y):
                    amounts = (0, x, y, x+y)
                    return tuple(r for r, (m, k) in conditions.items() if amounts[m] >= k)
                expected = {bought(x, y) for x, y in product(range(4), repeat=2)}
                rows = entry._price_examples(conditions, (A, B), 1)
                self.assertEqual(len(rows), len(expected))
                for row in rows:
                    actual = bought(*(p-1 for p in row["prices"]))
                    self.assertEqual(tuple(row["reserve"]), actual)
                    expected.remove(actual)
                self.assertFalse(expected)
