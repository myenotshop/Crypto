"""Interrupt the real open fixture just before any policy runs."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import first_reply as fr

app, case = fr.app, fr.case
REASON = "Отказ по тестовому правилу"


class Cut(Exception):
    pass


class Early(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.top = Path(tmp.name).resolve()
        self.root = self.top / "copy"
        self.store = app.Episodes(self.root)
        with patch.object(case, "_policy", side_effect=Cut), self.assertRaises(Cut):
            self.store.new()
        self.name, = self.store.names()
        self.folder, self.anchors = self.store.paths(self.name)
        self.journal = self.folder / "plan" / "journal"
        self.trial = self.journal / "trial"
        self.pin = app.digest((self.trial / "plan.json").read_bytes())
        self.calls = []

    def answer(self, raw):
        self.calls.append(raw)
        packet = json.loads(raw)
        self.assertEqual(set(packet), {"at_ms", "decision_ms", "limits", "needs", "candidates"})
        self.assertEqual(packet["decision_ms"], case.D)
        self.assertEqual([x["symbol"] for x in packet["candidates"]], [case.A, case.B])
        return {case.A: case.decision("pass", case.D, 60, REASON),
                case.B: case.decision("now", case.D, 70, "Второй кандидат")}

    def write(self):
        return fr.run_first(self.root, self.name, self.pin, self.answer)

    def read(self, token, expected=2):
        before = app.inventory(self.top)
        with patch.object(case.trial, "run", side_effect=AssertionError), \
                patch.object(case, "_world", side_effect=AssertionError), \
                patch.object(case, "reveal", side_effect=AssertionError), \
                patch.object(case, "_policy", side_effect=AssertionError):
            code, text = fr.inspect(self.root, self.name, token)
        self.assertEqual(code, expected, text)
        self.assertEqual(before, app.inventory(self.top))
        self.assertEqual(REASON in text, code == 0)
        return text

    def test_restart_without_future_or_recall(self):
        self.read(None)
        token = self.write()
        self.assertEqual("failed", app._episode_status(self.store, self.name)[0])
        text = self.read(token, 0)
        self.assertIn(case.A + " · отказ", text)
        self.assertIn(case.B + " · идея входа", text)
        self.assertNotIn("выше OI", text)
        result = subprocess.run([sys.executable, "-I", "-B", fr.__file__, self.name,
                                 str(self.root), token], text=True, capture_output=True)
        self.assertEqual((result.returncode, result.stdout), (0, text+"\n"), result.stderr)
        self.read(None)
        self.read("0"*64)
        with self.assertRaises(ValueError):
            self.write()
        self.assertEqual(len(self.calls), 1)

    def test_loss_change_and_extra(self):
        token = self.write()
        for path in [p for p in self.journal.rglob("*") if p.is_file()]:
            with self.subTest(file=path.name):
                raw = path.read_bytes()
                path.unlink()
                self.read(token)
                path.write_bytes(raw + b" ")
                self.read(token)
                path.write_bytes(raw)
        for path in (self.trial / "A.started", self.trial / "outcome.json",
                     self.folder / "outcome", self.anchors / "plan", self.journal / "listings"):
            path.touch()
            self.read(token)
            path.unlink()
        self.read(token, 0)

    def test_id_binding(self):
        token = self.write()
        other = self.name[:-10] + "0123456789"
        shutil.copytree(self.folder, self.folder.parent / other)
        (self.anchors.parent / other).mkdir()
        self.assertEqual(2, fr.inspect(self.root, other, token)[0])

    def test_bad_pin_or_capture_prevents_call(self):
        with self.assertRaises(ValueError):
            fr.run_first(self.root, self.name, "1"*64, self.answer)
        capture, = self.journal.glob("*.capture")
        capture.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.write()
        self.assertFalse(self.calls)

    def test_interrupted_publication_no_retry(self):
        persist = case.trial.persist

        def stop(path, raw):
            if path.name == "local.receipt":
                raise Cut
            persist(path, raw)

        with patch.object(case.trial, "persist", stop), self.assertRaises(Cut):
            self.write()
        self.read(None)
        with self.assertRaises(ValueError):
            self.write()
        self.assertEqual(len(self.calls), 1)

    def test_failure_not_a_pass(self):
        with self.assertRaises(ValueError):
            fr.run_first(self.root, self.name, self.pin, lambda _: {})
        self.read(None)
        with self.assertRaises(ValueError):
            self.write()
        self.assertFalse(self.calls)

    def test_injected_packet_never_reaches_role(self):
        run = case.trial.run

        def inject(folder, pin, role, callback):
            def changed(raw):
                obj = json.loads(raw)
                obj["answer"] = "hint"
                obj["future"] = [0, 1]
                return callback(app.as_bytes(obj))
            return run(folder, pin, role, changed)

        with patch.object(case.trial, "run", inject), self.assertRaises(ValueError):
            self.write()
        self.assertFalse(self.calls)
        self.read(None)
