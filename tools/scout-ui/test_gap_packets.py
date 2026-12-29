"""Observe actual callback packets independently of the history reader."""
from itertools import product
import json
import unittest
from unittest.mock import patch

import test_gap_history as base

case, app = base.case, base.app


class Packets(unittest.TestCase):
    def test_two_candidate_matrix(self):
        for pair in product(("ok", "oi", "unverified", "missing"), repeat=2):
            if pair == ("ok", "ok"):
                continue
            with self.subTest(pair=pair):
                self.replay(pair)

    def replay(self, pair):
        attempt = base.Gaps()
        self.addCleanup(attempt.doCleanups)
        attempt.setUp()
        inputs = {v: None for v, state in zip((900, 700), pair) if state == "oi"}
        quotes = {v: 1 if state == "unverified" else "missing"
                  for v, state in zip((60, 70), pair) if state in ("unverified", "missing")}
        with patch.object(case, "_policy", wraps=case._policy) as prepared, \
                patch.object(case, "_world") as future:
            attempt.make(inputs, quotes)
            self.assertEqual(prepared.call_count, 3)
            future.assert_not_called()
        text = attempt.check()
        expected = list(case.ROLES) if "ok" in pair else []
        self.assertEqual([role for role, _ in attempt.calls], expected)
        self.assertEqual("Вызовов ролей не было" in text, not expected)
        plan = json.loads((attempt.trial / "plan.json").read_bytes())
        for _, packet in attempt.calls:
            self.assertEqual(app.digest(app.as_bytes(packet)), plan["input_sha256"])
            for item, state in zip(packet["candidates"], pair, strict=True):
                self.assertEqual(item["inputs"]["oi"] is None, state == "oi")
                self.assertEqual(item["confirmation"] is None, state in ("missing", "unverified"))
        for symbol, state in zip((case.A, case.B), pair):
            if state == "ok":
                self.assertIn(symbol + " · роль B · явный отказ (pass)", text)
            else:
                self.assertNotIn(symbol + " · роль", text)
                detail = {"oi": "OI · нет наблюдения", "unverified": "котировка получена",
                          "missing": "к решению нет пригодной котировки"}[state]
                self.assertIn(symbol + " · " + detail, text)
