"""Observe the original precomputed case1 answer, not a substitute policy."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_trade_clock as clock

app, case, first = clock.app, clock.case, clock.first


class Native(unittest.TestCase):
    def capture(self, symbol, ago):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "trial-copy"
            store = app.Episodes(root)
            policy, run = case._policy, case.trial.run
            seen = []

            def observe(role, candidates, values):
                self.assertEqual(role, "local")
                answer = policy(role, candidates, values)
                seen.append(app.as_bytes([candidates, values, answer]))
                return answer

            def stop(folder, pin, role, callback):
                self.assertEqual(role, "local")
                self.assertEqual(len(seen), 1)

                def deliver(raw):
                    answer = callback(raw)
                    self.assertEqual(answer, json.loads(seen[0])[2])
                    seen.extend([raw, app.as_bytes(answer)])
                    return answer

                with patch.object(case.trial, "run", run):
                    seen.append(first.run_first(root, folder.parents[2].name, pin, deliver))
                raise clock.demo.Cut

            with clock.shift(symbol, ago), patch.object(case, "_policy", observe), \
                    patch.object(case.trial, "run", stop), patch.object(case, "_world", side_effect=AssertionError), \
                    self.assertRaises(clock.demo.Cut):
                store.new()
            name, = store.names()
            self.assertEqual(len(seen), 4)
            token = seen.pop()
            files, text = clock.view.describe(root, name, token)
            self.assertEqual(text.count("Идея на момент решения"), 2)
            self.assertIn(f"возраст {ago + 1500} мс", text)
            return seen, files["minute"], files["trial/plan.json"]

    def test_policy_operands_packet_and_response(self):
        baseline, minute, pin = self.capture(case.A, 15000)
        for symbol in (case.A, case.B):
            for ago in (15001, 30000):
                with self.subTest(symbol=symbol, ago=ago):
                    trace, changed, plan = self.capture(symbol, ago)
                    self.assertEqual(trace, baseline)
                    self.assertNotEqual(changed, minute)
                    self.assertNotEqual(plan, pin)
