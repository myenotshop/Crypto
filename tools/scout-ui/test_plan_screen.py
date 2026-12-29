"""Synthetic UI01, retained plan digest only. No real profiles."""
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import identity_demo
import plan_identity
import plan_screen as screen
import test_disclosure_history as base

app, first = base.app, base.demo.first
RECEIPT = "plan/journal/trial/local.receipt"


class Screen(base.Copies):
    def setUp(self):
        super().setUp()
        self.root, self.early, _, self.token, self.prior = self.args
        self.inputs = self.root, self.name, self.prior

    def show(self, ok=True, inputs=None):
        before = app.inventory(self.x.x.top)
        with patch.object(first, "_digest") as digest, patch.object(first, "_check") as check, \
                patch.object(app.Episodes, "read") as read, patch.object(app.Episodes, "reveal") as reveal, \
                patch.object(app.case.trial, "run") as run, patch.object(app.case, "_world") as world, \
                patch.object(app.case, "_policy") as policy:
            code, text = screen.inspect(*(inputs or self.inputs))
            for mock in (digest, check, read, reveal, run, world, policy):
                mock.assert_not_called()
        self.assertEqual(before, app.inventory(self.x.x.top))
        self.assertEqual(code, 0 if ok else 2)
        self.assertEqual("v39" in text, ok)
        self.assertIn(screen.WARNING, text)
        for key in (self.name, self.token, self.prior, base.demo.REASON, "Вторая монета", "SECRET"):
            self.assertNotIn(key, text)
        return text

    def test_lost_first_and_early_receipt(self):
        for missing in (False, True):
            if missing:
                (self.early / "sessions" / self.name / RECEIPT).unlink()
            for token in (self.token, None):
                with self.subTest(missing=missing, retained=bool(token)):
                    expected = 2 if missing or not token else 0
                    self.assertEqual(first.inspect(self.early, self.name, token)[0], expected)
                    self.assertEqual(base.fixture.check.inspect(
                        self.root, self.early, self.name, token, self.prior)[0], expected)
                    self.assertEqual(plan_identity.inspect(
                        self.root, self.name, token, self.prior)[0], 0 if token else 2)
                    self.show()

    def test_late_receipt_lost(self):
        (self.x.stage.parent / RECEIPT).unlink()
        self.assertEqual(first.inspect(self.early, self.name, self.token)[0], 0)
        self.assertEqual(base.fixture.check.inspect(*self.args)[0], 2)
        self.assertEqual(plan_identity.inspect(self.root, self.name, self.token, self.prior)[0], 2)
        self.show(False)
        (self.early / "sessions" / self.name / RECEIPT).unlink()
        self.show(False)

    def test_no_reissuance(self):
        # Omitting prior in the old command is an INITIAL check, not continuity.
        self.assertEqual(base.fixture.check.inspect(*self.x.args)[0], 0)
        for prior in (None, "", self.token, self.prior.upper(), "1"*64, self.prior+"\n"):
            self.show(False, (self.root, self.name, prior))
        for name in ("../bad", "00000000-000000-0000000000"):
            self.show(False, (self.root, name, self.prior))
        os.link(self.x.seal, self.root / "extra")
        self.show(False)
        self.x.seal.unlink()
        self.show(False)

    def test_reindex_does_not_fix_invocation(self):
        (self.x.stage / "journal/trial/local.started").write_bytes(b"SECRET")
        self.x.reindex()
        self.show(False)
        self.show(False, (self.root, self.name, app.digest(self.x.seal.read_bytes())))

    def test_reindex_does_not_fix_screen(self):
        (self.x.stage / "screen/before.svg").write_bytes(b"SECRET")
        self.x.reindex()
        self.show(False)
        self.show(False, (self.root, self.name, app.digest(self.x.seal.read_bytes())))

    def test_change_at_end(self):
        original = screen.checkpoint._plan
        def changed(*args):
            value = original(*args)
            self.marker.touch()
            return value
        with patch.object(screen.checkpoint, "_plan", changed):
            self.assertEqual(screen.inspect(*self.inputs)[0], 2)
        self.assertTrue(self.marker.exists())

    def test_disclosure_and_cli(self):
        expected = self.show()
        self.store.reveal(self.name)
        self.assertEqual(self.show(), expected)
        here = Path(__file__).resolve().parent
        audit = base.AUDIT.replace("import disclosure_history", "import plan_screen").replace(
            "history.inspect(root, early, name, token, prior)", "history.inspect(root, name, prior)")
        for args in (["-c", audit, here, *self.args],
                     [here / "plan_screen.py", self.name, self.root, "--prior", self.prior]):
            p = subprocess.run([sys.executable, "-I", "-B", *args], capture_output=True,
                               text=True, timeout=45)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip(), expected)
        self.x.seal.unlink()
        self.show(False)


class Versions(unittest.TestCase):
    def test_different_plans_same_first(self):
        with identity_demo.sample() as a, identity_demo.sample(legacy=True) as b:
            self.assertEqual(a[1:3], b[1:3])
            for root, name, _, prior in (a, b):
                code, text = screen.inspect(root, name, prior)
                self.assertEqual(code, 0)
                self.assertIn("v39 " if prior == a[-1] else "v1 ", text)
                self.assertEqual(screen.inspect(root, name, b[-1] if prior == a[-1] else a[-1])[0], 2)
