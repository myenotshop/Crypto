"""Open case1. Change the quote alone, never the source or M1 price."""
from contextlib import ExitStack
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import reply_context as context
import reply_transition as transition

first, app, case = transition.first, transition.app, transition.case
A, B = case.A, case.B


class Quotes(unittest.TestCase):
    def capture(self, quotes, *, change=None, error=None):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        top = Path(temp.name).resolve()
        self.early, self.root = top / "early", top / "later"
        store = app.Episodes(self.root)
        observe, run, policy = case.fx.obs, case.trial.run, case._policy
        calls = []

        def tick(v, t, *args, **kwargs):
            item = observe(v, t, *args, **kwargs)
            if t == case.T + 1100:
                item.update(value=quotes.get(v, v))
            return item

        def answer(role, candidates, values):
            reply = policy(role, candidates, values)
            if change:
                change(role, reply)
            return reply

        def save(folder, pin, role, callback):
            calls.append(role)
            if role != "local":
                return run(folder, pin, role, callback)
            self.name = folder.parents[2].name
            with patch.object(case.trial, "run", run):
                self.token = first.run_first(self.root, self.name, pin, callback)
            shutil.copytree(self.root, self.early)
            return case.trial.progress(folder, pin)

        with patch.object(case.fx, "obs", tick), patch.object(case, "_policy", answer), \
                patch.object(case.trial, "run", save), patch.object(case, "_world", side_effect=AssertionError):
            if error is ValueError:
                with self.assertRaisesRegex(ValueError, "Unverified quote refusal"):
                    store.new()
            elif error:
                with self.assertRaises(error) as caught:
                    store.new()
                self.assertEqual(caught.exception.name, self.name)
            else:
                self.assertEqual(store.new(), self.name)
        self.assertEqual(calls, list(case.ROLES))
        self.folder, self.receipts = store.paths(self.name)

    def read(self):
        before = app.inventory(self.root.parent)
        with ExitStack() as stack:
            for obj, key in [(case, "_policy"), (case, "_world"), (case, "reveal"), (case.trial, "run")]:
                stack.enter_context(patch.object(obj, key, side_effect=AssertionError))
            args = self.early, self.name, self.token
            code, short = first.inspect(*args)
            self.assertEqual(code, 0, short)
            _, long = context.describe(*args)
            code, later = transition.inspect(self.root, self.name, self.token)
            self.assertEqual(code, 0, later)
        self.assertEqual(before, app.inventory(self.root.parent))
        return short, long, later

    def test_quotes(self):
        baseline = None
        for quotes in ({}, {60: 61}, {70: 69}, {60: 59, 70: 71}):
            with self.subTest(quotes=quotes):
                self.capture(quotes, error=app.QuoteMismatch if quotes else None)
                journal = self.early / "sessions" / self.name / "plan" / "journal"
                facts = [(journal / p).read_bytes() for p in ("source", "minute")]
                if baseline is None:
                    baseline = facts
                self.assertEqual(baseline, facts)
                short, long, later = self.read()
                for text in (short, long):
                    self.assertEqual(text.count("цены расходятся"), len(quotes))
                    self.assertEqual(text.count("цены совпали"), 2 - len(quotes))
                    self.assertIn("не разрешение на вход", text)
                    self.assertNotIn("общий план не создан", text)
                for price, quote in quotes.items():
                    label = f"срез {price} · уровень {price} · котировка {quote}"
                    for text in (short, long, later):
                        self.assertIn(label, text)
                if quotes:
                    self.assertIn("общий план не создан", later)
                    self.assertIn(app.REFUSAL, later)
                    self.assertFalse((self.folder / "plan" / "journal" / "frozen").exists())
                else:
                    self.assertNotIn(app.REFUSAL, later)

    def test_expiry_of_other_role(self):
        for offset in (-1, 0, 1):
            def amend(role, reply):
                if role == "A":
                    reply[B]["expires_ms"] = case.D + offset
            self.capture({}, change=amend, error=app.ExpiredIdea if offset <= 0 else None)
            short, long, later = self.read()
            for text in (short, long):
                self.assertNotIn(app.EXPIRED, text)
            if offset <= 0:
                self.assertIn(f"A · {B} · срок истёк", later)
                self.assertIn(f"запас {offset} мс", later)
            else:
                self.assertNotIn(app.EXPIRED, later)

    def test_no_receipt_does_not_explain_the_interruption(self):
        import publishing_reply
        for mode, quotes in (("pass", {70: 71}), ("now", {70: 71}), ("now", {})):
            def amend(role, reply):
                if role == "local":
                    reply[A if mode == "pass" else B] = case.decision(mode, case.D, 71)
            self.capture(quotes, change=amend, error=ValueError)
            self.assertFalse(list(self.receipts.iterdir()))
            self.assertEqual(transition.inspect(self.root, self.name, self.token)[0], 2)
            code, text = publishing_reply.inspect(self.root, self.early, self.name, self.token)
            self.assertEqual(code, 0, text)
            self.assertIn("Общий план и исполнение не подтверждены", text)
            self.assertIn("цены расходятся", text)
            self.assertNotIn(app.REFUSAL, text)
            if mode == "pass":
                self.assertIn("Записан отказ", text)
                self.assertNotIn("срез 60 · уровень", text)
            else:
                self.assertIn("срез 70 · уровень 71 · котировка", text)

    def test_restart_and_lost_receipt(self):
        self.capture({60: 61}, error=app.QuoteMismatch)
        short, _, later = self.read()
        for module, root, expected in ((first, self.early, short), (transition, self.root, later)):
            proc = subprocess.run([sys.executable, "-I", "-B", module.__file__, self.name,
                                   str(root), self.token], capture_output=True, text=True)
            self.assertEqual((proc.returncode, proc.stdout), (0, expected + "\n"), proc.stderr)
        receipt = self.receipts / app.REFUSAL
        prior = app.digest(receipt.read_bytes())
        receipt.unlink()
        code, text = transition.refusal.inspect(self.root, self.name, prior)
        self.assertEqual(code, 2)
        self.assertIn("Совпадение", text)
        self.assertNotIn("котировка 61", text)
        self.assertEqual(transition.inspect(self.root, self.name, self.token)[0], 2)
        self.assertEqual(first.inspect(self.early, self.name, self.token), (0, short))
