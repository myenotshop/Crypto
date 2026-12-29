"""Synthetic case1. Exercise the link boundary and receipt continuity."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import plan_checkpoint as check
import publishing_reply as pub
import test_reply_transition as demo

app = pub.app


class Registered(unittest.TestCase):
    def setUp(self):
        x = demo.Transition()
        self.addCleanup(x.doCleanups)
        x.setUp()
        x.capture()
        self.x = x
        self.args = (x.store.home, x.early, x.name, x.token)
        folder, anchors = x.store.paths(x.name)
        self.stage = folder / "plan"
        self.seal = anchors / "plan"
        self.prior = app.digest(self.seal.read_bytes())

    def verify(self, success, prior=None):
        before = app.inventory(self.x.top)
        with patch.object(app.case, "_world", side_effect=AssertionError), \
                patch.object(app.case, "reveal", side_effect=AssertionError), \
                patch.object(app.case.trial, "run", side_effect=AssertionError):
            code, text = check.inspect(*self.args, prior)
        self.assertEqual(app.inventory(self.x.top), before)
        self.assertEqual(code, 0 if success else 2, text)
        self.assertEqual(demo.REASON in text, success)
        self.assertEqual(self.prior in text, success)
        return text

    def reindex(self):
        raw = json.loads(self.seal.read_bytes())
        raw[2] = app.inventory(self.stage)
        self.seal.write_bytes(app.as_bytes(raw))

    def test_retained_digest_and_loss(self):
        text = self.verify(True)
        self.assertEqual(text, self.verify(True, self.prior))
        self.verify(False, "0"*64)
        self.seal.unlink()
        self.assertNotIn("совпадают", self.verify(False))
        self.assertIn("совпадают", self.verify(False, self.prior))
        (self.stage / "screen" / "before.svg").write_bytes(b"wrong")
        self.assertNotIn("совпадают", self.verify(False, self.prior))

    def test_peer_start_mismatch_even_on_first_read(self):
        for role in ("A", "B"):
            path = self.stage / "journal" / "trial" / (role + ".started")
            original = path.read_bytes()
            path.write_bytes(b"changed")
            self.reindex()
            self.assertEqual(app._episode_status(self.x.store, self.x.name)[0], "plan")
            self.assertEqual(demo.flow.inspect(self.args[0], self.x.name, self.x.token)[0], 0)
            self.verify(False)
            path.write_bytes(original)
            self.reindex()
        self.verify(True, self.prior)

    def test_reindexed_view(self):
        (self.stage / "screen" / "before.html").write_bytes(b"changed")
        self.reindex()
        self.verify(False)

    def test_other_links(self):
        other = self.x.top / "outside"
        os.link(self.seal, other)
        self.verify(False)
        self.assertEqual(pub.inspect(*self.args)[0], 2)
        code, text = pub.inspect(*self.args, linked=True)
        self.assertEqual(code, 0)
        self.assertIn("Источник второй неизвестен", text)
        self.assertIn(demo.REASON, text)
        other.write_bytes(b"SECRET")
        self.assertEqual(pub.inspect(*self.args, linked=True), (code, text))
        os.link(other, self.x.top / "third")
        self.assertEqual(pub.inspect(*self.args, linked=True)[0], 2)

    def test_foreign_and_unstable(self):
        self.assertEqual(check.inspect(*self.args[:3], "1"*64)[0], 2)
        original = check._state

        def change(*args):
            state = original(*args)
            self.seal.unlink()
            return state

        with patch.object(check, "_state", change):
            code, text = check.inspect(*self.args)
        self.assertEqual(code, 2)
        self.assertNotIn(demo.REASON, text)

    def test_no_disclosure(self):
        claim = self.x.store.disclosures / self.x.name
        claim.mkdir(parents=True)
        self.verify(False)
        claim.rmdir()
        (self.seal.parent / app.START).touch()
        self.verify(False)
        (self.seal.parent / app.START).unlink()
        (self.stage.parent / "outcome").mkdir()
        self.verify(False)


# Kill only this disposable child between link and cleanup. Its parent owns
# both synthetic copies and captures the early digest over stdout before exit.
CHILD = """
import sys, os
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import test_reply_transition as demo
from unittest.mock import patch
x = demo.Transition()
x.top = Path(sys.argv[2])
x.store = demo.app.Episodes(x.top / 'live')
x.early = x.top / 'cut'
link = os.link
def crash(source, target):
    link(source, target)
    if target.name == sys.argv[3]:
        print(x.name, x.token, flush=True)
        os._exit(77)
with patch.object(os, 'link', crash):
    x.capture()
"""


class Crash(unittest.TestCase):
    def test_restart(self):
        for stop in ("cohort.json", "before.svg", "receipt", "plan"):
            with self.subTest(stop=stop), tempfile.TemporaryDirectory() as tmp:
                top = Path(tmp).resolve()
                proc = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD,
                                       str(Path(__file__).resolve().parent), top, stop],
                                      text=True, capture_output=True, timeout=45)
                self.assertEqual(proc.returncode, 77, proc.stderr)
                name, token = proc.stdout.split()
                args = top / "live", top / "cut", name, token
                stamp = app.inventory(top)
                code, text = pub.inspect(*args, linked=stop == "plan")
                self.assertEqual(code, 0, text)
                self.assertIn(demo.REASON, text)
                self.assertEqual(check.inspect(*args)[0], 2)
                if stop == "plan":
                    self.assertEqual(app._episode_status(app.Episodes(args[0]), name)[0], "plan")
                    self.assertEqual(demo.flow.inspect(args[0], name, token)[0], 2)
                    self.assertIn("две ссылки", text)
                self.assertEqual(app.inventory(top), stamp)
