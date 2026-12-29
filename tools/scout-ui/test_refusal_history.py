"""Only open local fixtures. python -B -m unittest test_refusal_history"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import refusal_history as h

app, case = h.app, h.case
MOTIVE = "Отказ на открытом примере"


class Attempts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.store = app.Episodes(self.root)

    def make(self, role="A", mode="absent"):
        original, run = case._policy, case.trial.run

        def policy(actor, candidates, values):
            reply = original(actor, candidates, values)
            if actor == "local":
                reply[case.A] = case.decision("pass", case.D, 60, MOTIVE)
            if actor == role:
                if mode == "absent":
                    del reply[case.B]
                if mode == "null":
                    reply[case.B] = None
            return reply

        def call(folder, pin, actor, callback):
            def fail(_):
                if mode == "timeout":
                    raise TimeoutError
                if mode == "error":
                    raise RuntimeError("private")
                return object()
            if actor == role:
                if mode in ("invalid", "error", "timeout"):
                    callback = fail
                if mode in ("unavailable", "interrupted"):
                    if mode == "interrupted":
                        case.trial.persist(folder / (role + ".started"),
                                           app.as_bytes(dict(role=role, pin=pin, began_ns=12)))
                    callback = None
            return run(folder, pin, actor, callback)

        gap = mode in ("absent", "null")
        with patch.object(case, "_policy", policy), patch.object(case.trial, "run", call), \
                self.assertRaises(app.DecisionMissing if gap else app.RoleFailure) as cm:
            self.store.new()
        self.name = cm.exception.name
        folder, anchors = self.store.paths(self.name)
        self.stage = folder / "plan"
        self.trial = self.stage / "journal" / "trial"
        self.anchor, = anchors.iterdir()
        self.pin = app.digest(self.anchor.read_bytes())

    def check(self, code=0, prior=None):
        before = app.inventory(self.root)
        with patch.object(case, "_policy", side_effect=AssertionError), \
                patch.object(case, "_world", side_effect=AssertionError), \
                patch.object(case.trial, "run", side_effect=AssertionError), \
                patch.object(case, "reveal", side_effect=AssertionError):
            status, text = h.inspect(self.root, self.name, prior)
        self.assertEqual(before, app.inventory(self.root))
        self.assertEqual(status, code, text)
        self.assertNotIn("выше OI", text)
        self.assertNotIn("Полный отказ", text)
        self.assertNotIn("private", text)
        if code:
            self.assertNotIn(MOTIVE, text)
            self.assertNotIn("записанный отказ", text)
        return text

    def test_partial_reply_and_explicit_pass(self):
        for role in case.ROLES:
            for mode, label in (("null", "значение пустое"), ("absent", "нет ключа")):
                with self.subTest(role=role, mode=mode):
                    self.make(role, mode)
                    old = app._episode_status(self.store, self.name)
                    self.assertEqual(old[0], "none")
                    self.assertNotIn(MOTIVE, old[1])
                    text = self.check(prior=self.pin)
                    self.assertIn(MOTIVE, text)
                    self.assertIn(f'«{h.LABELS[role]}» · нет решения по {case.B} · {label}', text)
                    self.assertNotIn(f'{h.LABELS[role]} · {case.B} · записанный отказ', text)

    def test_whole_role_failure(self):
        for role in case.ROLES:
            for mode, label in (("timeout", "истекло"), ("invalid", "JSON"),
                                ("error", "ошибкой"), ("unavailable", "вызова не было"),
                                ("interrupted", "след начала")):
                with self.subTest(role=role, mode=mode):
                    self.make(role, mode)
                    text = self.check()
                    self.assertIn(label, text)
                    self.assertEqual(MOTIVE in text, role != "local")
                    self.assertNotIn(f"{h.LABELS[role]} · TEST-", text)

    def test_loss_is_not_proof_of_interruption(self):
        for mode in ("null", "timeout"):
            self.make(mode=mode)
            self.assertIn(self.pin, self.check())
            self.anchor.unlink()
            self.assertIn("неразличимы", self.check(2))
            self.assertIn("Совпадение", self.check(2, self.pin))
            self.assertNotIn("Совпадение", self.check(2, "a"*64))
            (self.trial / "local.started").unlink()
            self.assertNotIn("Совпадение", self.check(2, self.pin))

    def test_missing_or_changed_files(self):
        self.make()
        for path in [self.anchor, *(p for p in self.stage.rglob("*") if p.is_file())]:
            with self.subTest(file=path.name):
                raw = path.read_bytes()
                path.unlink()
                self.check(2)
                path.write_bytes(raw + b" ")
                self.check(2)
                path.write_bytes(raw)
        self.check()

    def test_bad_marker_even_with_updated_inventory(self):
        self.make("local")
        (self.trial / "local.started").write_bytes(b"{}")
        receipt = json.loads(self.anchor.read_bytes())
        receipt[2] = app.inventory(self.stage)
        self.anchor.write_bytes(app.as_bytes(receipt))
        self.assertEqual("none", app._episode_status(self.store, self.name)[0])
        self.check(2)

    def test_extra_files_and_mismatched_attestation(self):
        self.make()
        other = self.pin
        self.make()
        self.check(2, other)
        for path in (self.anchor.parent / "plan", self.trial / "outcome.started",
                     self.stage.parent / "outcome", self.stage / "screen"):
            path.touch()
            self.check(2)
            path.unlink()
        (self.store.disclosures / self.name).mkdir(parents=True)
        self.check(2)

    def test_replaced_during_read(self):
        self.make()
        original = h._lines

        def swap(exc, cards):
            self.anchor.unlink()
            return original(exc, cards)

        with patch.object(h, "_lines", swap):
            code, text = h.inspect(self.root, self.name)
        self.assertEqual(2, code)
        self.assertNotIn(MOTIVE, text)

    def test_restart(self):
        self.make()
        cmd = [sys.executable, "-I", "-B", h.__file__, self.name, str(self.root), "--prior", self.pin]
        for code in (0, 2):
            expected = self.check(code, self.pin)
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (code, expected+"\n", ""))
            self.anchor.unlink(missing_ok=True)
