"""Open, synthetic case1 episodes only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import gap_history as view
from test_case_desktop import Desktop as _Desktop

app, case = view.app, view.case
# Keep the native helpers without exposing a second TestCase to discovery.
fixture = _Desktop()
del _Desktop


class Gaps(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.store = app.Episodes(self.root)

    def make(self, inputs, quotes):
        self.calls = []
        run = case.trial.run

        def watch(folder, pin, role, callback):
            def called(packet):
                self.calls.append((role, json.loads(packet)))
                return callback(packet)
            return run(folder, pin, role, called)

        error = app.InputRefused if inputs else app.QuoteUnconfirmed
        with fixture.input_change(inputs), fixture.quote_clock(quotes), \
                patch.object(case.trial, "run", watch), self.assertRaises(error) as outcome:
            self.store.new()
        self.name = outcome.exception.name
        folder, seals = self.store.paths(self.name)
        self.stage = folder / "plan"
        self.trial = self.stage / "journal" / "trial"
        self.seal, = seals.iterdir()
        self.prior = app.digest(self.seal.read_bytes())
        self.native = app._episode_status(app.Episodes(self.root), self.name)[1]

    def check(self, expected=0):
        stamp = app.inventory(self.root)
        with patch.object(case, "_policy") as policy, patch.object(case, "_world") as future, \
                patch.object(case.trial, "run") as run:
            code, text = view.inspect(self.root, self.name, self.prior)
            for mock in (policy, future, run):
                mock.assert_not_called()
        self.assertEqual(stamp, app.inventory(self.root))
        self.assertEqual(code, expected, text)
        if expected:
            self.assertNotIn(case.A, text)
            self.assertNotIn("pass", text)
        return text

    def test_mixed_sources_no_callback(self):
        self.make({900: None}, {70: 1})
        self.assertIn(case.A, self.native)
        self.assertNotIn(case.B, self.native)
        self.assertEqual(self.calls, [])
        text = self.check()
        self.assertIn(case.A + " · OI · нет наблюдения", text)
        self.assertIn(case.B + " · котировка получена за 280 мс", text)
        self.assertIn("Вызовов ролей не было", text)
        self.assertNotIn("pass", text)

    def test_raw_pass_for_blocked_symbol_is_not_a_decision(self):
        self.make({700: None}, {})
        body = json.loads((self.trial / "B.json").read_bytes())["body"]
        self.assertEqual(json.loads(body["response_json"])[case.B]["action"], "pass")
        self.assertEqual([r for r, _ in self.calls], list(case.ROLES))
        for _, packet in self.calls:
            self.assertIsNone(packet["candidates"][1]["inputs"]["oi"])
        text = self.check()
        self.assertIn(case.A + " · роль B · явный отказ (pass)", text)
        self.assertNotIn(case.B + " · роль", text)
        self.assertNotIn("Без входа по правилу", text)

    def test_two_quotes(self):
        self.make({}, {60: None, 70: "missing"})
        self.assertEqual(self.calls, [])
        text = self.check()
        self.assertIn(case.B + " · к решению нет пригодной котировки", text)
        self.assertIn("к решению не подтверждена", text)
        self.assertNotIn("pass", text)

    def test_same_symbol_without_receipt(self):
        with fixture.input_change({700: None}), fixture.quote_clock({70: 1}), \
                self.assertRaisesRegex(ValueError, "Unverified input refusal"):
            self.store.new()
        name, = self.store.names()
        self.assertEqual(view.inspect(self.root, name)[0], 2)

    def test_restart(self):
        self.make({}, {70: 1})
        command = [sys.executable, "-I", "-B", view.__file__, self.name, str(self.root)]
        out = subprocess.run(command + ["--prior", self.prior], capture_output=True,
                             check=True, encoding="utf-8")
        self.assertEqual(out.stdout.strip(), self.check())
        self.assertEqual(view.inspect(self.root, self.name, "0"*64)[0], 2)
        self.seal.unlink()
        self.check(2)

    def reseal(self):
        fields = json.loads(self.seal.read_bytes())
        fields[2] = app.inventory(self.stage)
        self.seal.write_bytes(app.as_bytes(fields))
        self.prior = app.digest(self.seal.read_bytes())

    def test_wrong_start_even_with_matching_inventory(self):
        self.make({}, {70: None})
        marker = self.trial / "B.started"
        marker.write_bytes((self.trial / "A.started").read_bytes())
        self.reseal()
        self.check(2)

    def test_invented_start_even_with_matching_inventory(self):
        self.make({700: None, 900: None}, {})
        (self.trial / "local.started").write_bytes(b"{}")
        self.reseal()
        self.check(2)

    def test_receipt_changed_at_end(self):
        self.make({900: "unverified"}, {})
        original = view._calls

        def change(*args):
            result = original(*args)
            self.seal.write_bytes(b"[]")
            return result

        with patch.object(view, "_calls", change):
            self.assertEqual(view.inspect(self.root, self.name, self.prior)[0], 2)

    def test_call_failures_are_separate_from_input_gaps(self):
        for mode, message, called in (
                ("timeout", "время ответа истекло", True),
                ("error", "вызов завершился ошибкой", True),
                ("unavailable", "роль недоступна, вызова не было", False),
                ("interrupted", "есть отметка начала, неизвестно, состоялся ли вызов", False)):
            calls = []
            with self.subTest(mode=mode), fixture.fail_calls({"B": mode}, calls):
                self.make({700: None}, {})
                self.assertEqual("B" in calls, called)
                self.assertNotIn(message, self.native)
                text = self.check()
                self.assertIn("Роль B · " + message, text)
                self.assertIn(case.B + " · OI · нет наблюдения", text)
                self.assertNotIn("роль B · явный отказ", text)
                self.assertNotIn("private", text)

    def test_missing_answer_on_usable_symbol(self):
        original = case._policy
        for empty in (False, True):
            def partial(role, *args):
                reply = original(role, *args)
                if role == "B":
                    if empty:
                        reply[case.A] = None
                    else:
                        del reply[case.A]
                return reply
            with patch.object(case, "_policy", partial):
                self.make({}, {70: 1})
            text = self.check()
            self.assertIn(case.A + " · роль B · нет решения", text)
            self.assertIn("пустое значение" if empty else "нет ключа", text)
            self.assertNotIn("роль B · явный отказ", text)

    def test_failure_without_required_marker(self):
        with fixture.fail_calls({"local": "timeout"}, []):
            self.make({}, {70: 1})
        (self.trial / "local.started").unlink()
        self.reseal()
        self.check(2)

    def test_failed_encoding_does_not_become_pass(self):
        with patch.object(case, "_policy", return_value=object()):
            self.make({}, {70: "missing"})
        text = self.check()
        self.assertEqual(text.count("не удалось записать"), 3)
        self.assertNotIn("pass", text)

    def test_changed_capture_even_with_rebuilt_inventory(self):
        self.make({700: None}, {})
        capture, = (self.stage / "journal").glob("*.capture")
        capture.write_bytes(b"{}")
        self.reseal()
        self.check(2)

    def test_other_snapshot_capture_under_correct_name(self):
        self.make({}, {70: None})
        earlier, = (self.stage / "journal").glob("*.capture")
        self.make({700: None}, {})
        now, = (self.stage / "journal").glob("*.capture")
        self.assertNotEqual(earlier.read_bytes(), now.read_bytes())
        now.write_bytes(earlier.read_bytes())
        self.reseal()
        self.check(2)
