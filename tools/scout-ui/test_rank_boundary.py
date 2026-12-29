"""Independent oracle: sum registered pre-cutoff trades with unique sequences."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

import plan_history as history

app = history.app
case = app.case


class Boundary(unittest.TestCase):
    def test_quantity_flip_without_changing_any_price(self):
        # Replace A's first price by 57 once. Its qty alone then selects
        # 232 / 289. B's unchanged turnover is 287.
        original = case.trade
        packets = []
        for qty, expected in ((1, case.B), (2, case.A)):
            def feed(seq, event, price, size, *args, **kwargs):
                if seq == 1 and kwargs["symbol"] == case.A:
                    price, size = 57, qty
                return original(seq, event, price, size, *args, **kwargs)

            with tempfile.TemporaryDirectory() as tmp, patch.object(case, "trade", feed), \
                    patch.object(case, "_world", side_effect=AssertionError):
                root = Path(tmp).resolve()
                store = app.Episodes(root)
                name = store.new()
                journal = store.paths(name)[0] / "plan" / "journal"
                rows = json.loads((journal / "minute").read_bytes())["messages"]
                scores = {}
                for symbol in (case.A, case.B):
                    trades = [m for m in rows if m["kind"] == "trade" and m["symbol"] == symbol]
                    self.assertEqual([m["seq"] for m in trades], [1, 2, 3, 4])
                    self.assertTrue(all(case.T - 60000 <= m["event_ms"] < case.T
                                        and m["got_ms"] <= case.M.at_ms for m in trades))
                    scores[symbol] = sum(m["price"] * m["qty"] for m in trades)
                self.assertEqual(scores, {case.A: 175 + 57 * qty, case.B: 287})
                self.assertEqual(max(scores, key=scores.get), expected)
                trial = journal / "trial"
                packets.append(json.loads((trial / "plan.json").read_bytes())["input"])
                cards = json.loads((trial / "A.json").read_bytes())["body"]["cards"]
                self.assertEqual([c["row"]["symbol"] for c in cards if c["status"] == "idea"],
                                 [expected])
                code, text = history.inspect(name, root)
                self.assertEqual(code, 0, text)
                self.assertIn("Лидер по журналу · " + expected, text)
        self.assertEqual(app.as_bytes(packets[0]), app.as_bytes(packets[1]))
