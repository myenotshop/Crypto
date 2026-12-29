"""Exercise two possible boundaries after the SAME kind of first local answer."""
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import reply_transition as flow

first, app, case = flow.first, flow.app, flow.case
REASON = "Отказ от первой монеты"


class Transition(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.top = Path(temp.name).resolve()
        self.store = app.Episodes(self.top / "live")
        self.early = self.top / "cut"

    def capture(self, failure=None):
        run = case.trial.run
        policy = case._policy
        self.roles = []

        def answers(role, candidates, values):
            reply = policy(role, candidates, values)
            if role == "local":
                reply[case.A] = case.decision("pass", case.D, 60, REASON)
                reply[case.B] = case.decision("now", case.D, 70, "Вторая монета")
            if role == "A" and failure == app.DECISION_GAP:
                del reply[case.B]
            return reply

        def observe(folder, pin, role, callback):
            self.roles.append(role)
            if role == "local":
                self.name = folder.parents[2].name
                with patch.object(case.trial, "run", run):
                    self.token = first.run_first(self.store.home, self.name, pin, callback)
                shutil.copytree(self.store.home, self.early)
                return case.trial.progress(folder, pin)
            if role == "A" and failure == app.ROLE_FAILURE:
                callback = None
            return run(folder, pin, role, callback)

        with patch.object(case.trial, "run", observe), patch.object(case, "_policy", answers):
            if failure:
                with self.assertRaises(flow.refusal.KINDS[failure]):
                    self.store.new()
            else:
                self.assertEqual(self.store.new(), self.name)
        self.assertEqual(self.roles, list(case.ROLES))
        self.assertEqual(first.inspect(self.early, self.name, self.token)[0], 0)
        self.assertEqual(first.inspect(self.store.home, self.name, self.token)[0], 2)
        self.assertEqual(flow.inspect(self.early, self.name, self.token)[0], 2)

    def check(self, root):
        stamp = app.inventory(self.top)
        with patch.object(case, "_world", side_effect=AssertionError), \
                patch.object(case, "_policy", side_effect=AssertionError), \
                patch.object(case.trial, "run", side_effect=AssertionError), \
                patch.object(case, "reveal", side_effect=AssertionError):
            code, text = flow.inspect(root, self.name, self.token)
            self.assertEqual(code, 0, text)
            self.assertIn(REASON, text)
            code, other = flow.inspect(root, self.name, "0"*64)
            self.assertEqual(code, 2)
            self.assertNotIn(REASON, other)
        self.assertEqual(stamp, app.inventory(self.top))
        return text

    def test_plan_with_opposite_futures(self):
        self.capture()
        text = self.check(self.store.home)
        other = app.Episodes(self.top / "other")
        shutil.copytree(self.store.home, other.home)
        self.store.reveal(self.name)
        reveal = case.reveal
        with patch.object(case, "reveal", lambda journal, pin, _: reveal(journal, pin, "reverse")):
            other.reveal(self.name)
        self.assertNotEqual(self.store.read(self.name)[1], other.read(self.name)[1])
        self.assertEqual(self.check(self.store.home), text)
        self.assertEqual(self.check(other.home), text)

    def test_gap(self):
        self.capture(app.DECISION_GAP)
        self.assertIn("нет ключа", self.check(self.store.home))

    def test_failure(self):
        self.capture(app.ROLE_FAILURE)
        self.assertIn("вызова не было", self.check(self.store.home))

    def test_conflicting_receipt(self):
        self.capture()
        _, anchors = self.store.paths(self.name)
        (anchors / app.DECISION_GAP).touch()
        code, text = flow.inspect(self.store.home, self.name, self.token)
        self.assertEqual(code, 2)
        self.assertNotIn(REASON, text)
