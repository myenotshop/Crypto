"""UI01. Only generated case1 copies, no real profiles."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import disclosure_history as history
import test_plan_checkpoint as fixture

app, demo = history.app, fixture.demo


class Copies(unittest.TestCase):
    def setUp(self):
        x = fixture.Registered()
        self.addCleanup(x.doCleanups)
        x.setUp()
        self.x = x
        self.args = *x.args, x.prior
        self.store, self.name = x.x.store, x.x.name
        self.claim = self.store.disclosures / self.name
        self.marker = x.seal.parent / app.START
        self.outcome = x.stage.parent / "outcome"
        self.final = x.seal.parent / "outcome"
        self.assertIn(x.prior, x.verify(True))

    def verify(self, ok=True, args=None):
        before = app.inventory(self.x.x.top)
        with patch.object(app.Episodes, "read", side_effect=AssertionError), \
                patch.object(app.Episodes, "reveal", side_effect=AssertionError), \
                patch.object(app.case, "_world", side_effect=AssertionError), \
                patch.object(app.case.trial, "run", side_effect=AssertionError):
            code, text = history.inspect(*(args or self.args))
        self.assertEqual(before, app.inventory(self.x.x.top))
        self.assertEqual(code, 0 if ok else 2, text)
        self.assertEqual(demo.REASON in text, ok)
        self.assertEqual("Вторая монета" in text, ok)
        self.assertIn("Исполнение неизвестно", text)
        self.assertIn("Не повторять", text)
        self.assertNotIn("SECRET", text)
        return text

    def interrupted(self, claim, expected):
        self.assertEqual(self.store._claim(self.name), self.claim if claim else None)
        before = app.inventory(self.x.x.top)
        with patch.object(app.case, "reveal", side_effect=AssertionError):
            for action in (self.store.read, self.store.reveal):
                with self.assertRaises(app.IncompleteSave):
                    action(self.name)
        self.assertEqual(fixture.check.inspect(*self.x.args, self.x.prior)[0], 2)
        self.assertEqual(demo.flow.inspect(self.args[0], self.name, self.args[3])[0], 0)
        self.assertIn(expected, self.verify())
        self.assertEqual(before, app.inventory(self.x.x.top))


class States(Copies):
    def test_order_and_native_guards(self):
        self.verify(False)
        self.claim.mkdir(parents=True)
        self.interrupted(True, "без started")
        self.claim.rmdir()
        self.marker.write_bytes(b"SECRET")
        self.interrupted(False, "только started")
        self.claim.mkdir()
        self.interrupted(True, "started и папка")
        self.outcome.mkdir()
        self.interrupted(True, "без итоговой")
        (self.outcome / "fragment").write_bytes(b"SECRET")
        self.interrupted(True, "без итоговой")

    def test_receipt_loss_and_substitution(self):
        self.marker.touch()
        seal = self.x.seal
        raw = seal.read_bytes()
        seal.unlink()
        self.assertIn("совпадают", self.verify(False))
        seal.write_bytes(b"SECRET")
        self.assertNotIn("совпадают", self.verify(False))
        seal.write_bytes(raw)
        self.verify()
        peer = self.x.stage / "journal/trial/B.started"
        peer.write_bytes(b"SECRET")
        self.x.reindex()
        self.verify(False)
        self.verify(False, (*self.x.args, app.digest(seal.read_bytes())))

    def test_binding(self):
        self.marker.touch()
        for index, bad in [(0, self.args[1]), (1, self.args[0]), (2, "../bad"),
                           (3, "1"*64), (4, None), (4, ""), (4, "0"*64)]:
            self.verify(False, (*self.args[:index], bad, *self.args[index+1:]))
        trial = self.args[1] / "sessions" / self.name / "plan/journal/trial"
        (trial / "local.json").write_bytes(b"SECRET")
        self.verify(False)

    def test_mixed_states(self):
        self.marker.touch()
        self.final.touch()
        self.verify(False)
        self.outcome.mkdir()
        self.verify(False)
        self.claim.mkdir(parents=True)
        self.verify()
        self.final.rename(self.final.parent / app.CONFLICT)
        self.verify()
        self.final.touch()
        self.verify(False)
        self.final.unlink()
        (self.final.parent / app.LEGACY_GUARD).touch()
        self.verify(False)

    def test_opaque_directories_and_links(self):
        self.marker.touch()
        self.claim.mkdir(parents=True)
        self.outcome.mkdir()
        for path in (self.claim, self.outcome, self.marker, self.x.seal):
            moved = self.x.x.top / "saved"
            path.rename(moved)
            path.symlink_to(moved, target_is_directory=moved.is_dir())
            self.assertEqual(history.inspect(*self.args)[0], 2)
            path.unlink()
            moved.rename(path)
        os.link(self.x.seal, self.outcome / "alias")
        self.assertEqual(history.inspect(*self.args)[0], 2)

    def test_boundary_changes(self):
        self.marker.touch()
        original = history._boundary
        def change(*args):
            result = original(*args)
            self.claim.mkdir(parents=True, exist_ok=True)
            return result
        with patch.object(history, "_boundary", change):
            self.assertEqual(history.inspect(*self.args)[0], 2)

    def test_completed_result_is_opaque(self):
        self.store.reveal(self.name)
        self.assertIsNotNone(self.store.read(self.name)[1])
        saved = self.verify()
        for path in (self.marker, self.final, self.claim / "complete"):
            path.write_bytes(b"SECRET")
        shutil.rmtree(self.outcome)
        self.outcome.mkdir()
        (self.outcome / "bad").write_bytes(b"SECRET")
        self.assertEqual(self.verify(), saved)
        with self.assertRaises(ValueError):
            self.store.read(self.name)


# The observer runs in its own interpreter. Record forbidden accesses even
# if the caller catches their exceptions. Ignore imports outside the copies.
AUDIT = r"""
import sys, os
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import disclosure_history as history
root, early, name, token, prior = sys.argv[2:]
root = Path(root)
allowed = root / 'sessions' / name / 'plan'
seal = root / 'receipts' / name / 'plan'
indices = {allowed.parent, seal.parent}
bad = []
def watch(event, args):
    if event not in ('open', 'os.listdir', 'os.scandir'):
        return
    if not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    path = Path(os.path.abspath(os.fsdecode(args[0])))
    if path.is_relative_to(root) and not path.is_relative_to(allowed):
        if not (path == seal and event == 'open' or path in indices and event != 'open'):
            bad.append((event, str(path)))
sys.addaudithook(watch)
code, text = history.inspect(root, early, name, token, prior)
if code or bad:
    raise SystemExit(str((code, bad)))
print(text)
"""


class Opaque(Copies):
    def test_no_open_or_listing(self):
        self.store.reveal(self.name)
        for target in (self.marker, self.final, self.claim / "complete"):
            target.write_bytes(b"SECRET")
        p = subprocess.run([sys.executable, "-I", "-B", "-c", AUDIT,
                            Path(__file__).resolve().parent, *self.args],
                           text=True, capture_output=True, timeout=45)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(demo.REASON, p.stdout)
        self.assertNotIn("SECRET", p.stdout)
