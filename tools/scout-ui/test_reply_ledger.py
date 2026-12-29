"""Synthetic B-only fixture. python -I -B test_reply_ledger.py
Exercise the open UI01 rehearsal in disposable directories only.
"""
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B test_reply_ledger.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import copy
import shutil
import unittest
from unittest.mock import patch

import test_reply_transition as demo

app, case = demo.app, demo.case
# Independent expected marks of one unit. Never given to the participants.
MARKS = {
    "demo": (70, 71, 72, 65, 67, 63, 65),
    "reverse": (70, 71, 72, 65, 67, 63, 82),
    "mid-gap-b": (70, 71, None, 65, 67, 63, 65),
    "gap-b": (70, 71, 72, 65, 67, 63, None),
}


class Ledger(unittest.TestCase):
    def setUp(self):
        self.cut = demo.Transition()
        self.addCleanup(self.cut.doCleanups)
        self.cut.setUp()
        self.cut.capture()
        self.plan = self.cut.check(self.cut.store.home)

    def replay(self, world):
        store = app.Episodes(self.cut.top / world)
        shutil.copytree(self.cut.store.home, store.home)
        name = self.cut.name
        pin, outcome, before, _ = store.read(name)
        self.assertIsNone(outcome)
        reveal = case.reveal
        with patch.object(case, "reveal", lambda journal, key, _: reveal(journal, key, world)):
            store.reveal(name, expected_pin=pin)
        self.assertEqual(self.cut.check(store.home), self.plan)
        stamp = app.inventory(store.home)
        with patch.object(case, "_policy", side_effect=AssertionError), \
                patch.object(case, "_world", side_effect=AssertionError):
            same, result, restored, report = app.Episodes(store.home).read(name)
        self.assertEqual(app.inventory(store.home), stamp)
        self.assertEqual(same, pin)
        self.assertIsNotNone(result)
        self.assertEqual(before["row"], restored["row"])
        return before["row"], report["single_case"]["values"]

    def audit(self, world, row, accounts):
        self.assertEqual(tuple(row["symbols"]), (case.A, case.B, case.C))
        self.assertEqual(row["candidates"], [case.A, case.B])
        self.assertEqual(row["rejected"], {case.C: "объём ниже порога"})
        self.assertEqual([(x["symbol"], x["status"]) for x in row["answers"]
                          if x["actor"] == "local"], [(case.A, "pass"), (case.B, "idea")])
        no = accounts["B"]
        self.assertEqual((no["state"], no["fees"], no["net"], no["ledger"]), ("pass", 0, 0, []))
        self.assertEqual([x["equity"] for x in no["valuation"]["nodes"]], [101]*8)
        local = accounts["local"]
        marks = MARKS[world]
        exit_price = marks[-1]
        net = exit_price - 70 - 2 if exit_price is not None else None
        expected = [("enter", (case.SID, case.B), 101, 30, 70, 1, None)]
        if exit_price is not None:
            expected.append(("exit", (case.SID, case.B), 30, 101+net, 0, 1, net))
        self.assertEqual([tuple(x[k] for k in ("action", "key", "before", "after", "locked", "fee", "net"))
                          for x in local["ledger"]], expected)
        self.assertEqual((local["paid"], local["fees"], local["net"]), (71, len(expected), net))
        self.assertEqual(local["state"], "missing_exit" if net is None else "closed")
        equity = [30+p if p is not None else None for p in marks]
        # At the exit boundary the sale is already a receivable net of fee.
        # The credit is not spendable until the later proof arrives.
        if net is not None:
            equity[-1] = 101 + net
            due, settled = local["valuation"]["nodes"][-2:]
            self.assertEqual(due["cash"], 30)
            self.assertEqual(due["marks"], [dict(key=(case.SID, case.B), kind="receivable",
                             value=exit_price-1, proof_ms=case.D+60500)])
            self.assertEqual((settled["cash"], settled["marks"]), (101+net, []))
        equity.append(equity[-1])
        valuation = local["valuation"]
        self.assertEqual([x["equity"] for x in valuation["nodes"]], equity)
        seen = [101] + [p for p in equity if p is not None]
        dip = max(high-low for i, high in enumerate(seen) for low in seen[i:])
        exact = None if None in equity else dip
        self.assertEqual(valuation["drawdown"], dict(lower=dip, exact=exact, upper=exact))
        return f'{world} · итог {net if net is not None else "неизвестен"} · комиссии {len(expected)} · просадка ' + (
            str(dip) if exact is not None else f"не меньше {dip}")

    def test_same_first_reply(self):
        for world in MARKS:
            with self.subTest(world=world):
                result = self.audit(world, *self.replay(world))
                if __name__ == "__main__":
                    print(result)

    def test_equal_totals_wrong_instrument_or_fee(self):
        row, accounts = self.replay("demo")
        self.audit("demo", row, accounts)
        for change in ("key", "fee", "credit"):
            altered = copy.deepcopy(accounts)
            buy, sale = altered["local"]["ledger"]
            if change == "key":
                buy["key"] = sale["key"] = (case.SID, case.A)
            elif change == "credit":
                due = altered["local"]["valuation"]["nodes"][-2]
                due["cash"], due["marks"] = due["equity"], []
            else:
                buy["fee"], sale["fee"] = 0, 2
            with self.assertRaises(AssertionError):
                self.audit("demo", row, altered)


if __name__ == "__main__":
    print("ИМИТАЦИЯ · один ответ на M1 · A отклонена, B выбрана, C ниже порога")
    unittest.main()
