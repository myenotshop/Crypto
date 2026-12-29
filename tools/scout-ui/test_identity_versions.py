"""Controlled registration differences on disposable copies, no archive."""
from pathlib import Path
import subprocess
import shutil
import json
import test_plan_versions as formats
import test_plan_checkpoint as checkpoint
import sys
import unittest
from unittest.mock import patch

import identity_demo as demo

app, versions = demo.app, demo.versions


class Versions(unittest.TestCase):
    def setUp(self):
        self.a = self.enterContext(demo.sample())

    def other(self, **kwargs):
        b = self.enterContext(demo.sample(**kwargs))
        self.assertEqual(self.a[1:3], b[1:3])
        return b

    def check(self, b, expected, reverse=False):
        a, b = (b, self.a) if reverse else (self.a, b)
        def snapshot():
            return app.inventory(a[0]), app.inventory(b[0])
        before = snapshot()
        with patch.object(app.Episodes, "reveal") as reveal, \
                patch.object(app.case, "_policy") as call, \
                patch.object(app.case, "_world") as future:
            code, text = versions.compare(a[0], b[0], *a[1:], b[3])
            for probe in (reveal, call, future):
                probe.assert_not_called()
        self.assertEqual(snapshot(), before)
        self.assertEqual(code, expected, text)
        for reason in ("OTHER_PEER", "Отказ от первой монеты", "Вторая монета", "SECRET"):
            self.assertNotIn(reason, text)
        self.assertIn(versions.identity.WARNING, text)
        if code == 2:
            self.assertNotIn("экран", text)
            self.assertNotIn(a[1], text)
        return text

    def test_screen_only_and_cli(self):
        a, b = self.a, self.other(legacy=True)
        self.assertNotEqual(a[3], b[3])
        self.assertEqual(versions.identity.inspect(*b[:3], a[3])[0], 2)
        self.assertEqual(versions.identity.inspect(*a[:3], b[3])[0], 2)
        text = self.check(b, 3)
        self.assertIn("Журнал плана совпал", text)
        self.assertIn("Копия 2 · экран v1 ", text)
        self.assertIn("Копия 1 · экран v1 ", self.check(b, 3, True))
        self.check((*b[:3], a[3]), 2)
        cmd = [sys.executable, "-I", "-B", Path(__file__).with_name("plan_versions.py"),
               a[1], a[0], b[0], *a[2:], b[3]]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertEqual(p.stdout.strip(), text)

    def test_identical_pages_do_not_prove_the_version(self):
        sample = checkpoint.Registered()
        self.addCleanup(sample.doCleanups)
        sample.setUp()
        pin = json.loads(sample.seal.read_bytes())[0]
        # Prepare both registrations before losing the one common archive.
        left = sample.args[0]
        right = left.parent / "v38"
        shutil.copytree(left, right)
        _, early, name, first = sample.args
        stage, seals = app.Episodes(right).paths(name)
        formats.stage_version(stage / "plan", seals / "plan", pin, 38)
        old = app.digest((seals / "plan").read_bytes())
        for root, prior in ((left, sample.prior), (right, old)):
            code, message = checkpoint.check.inspect(root, early, name, first)
            self.assertEqual(code, 0)
            self.assertTrue(message.endswith(prior))
        shutil.rmtree(early)
        status, text = versions.compare(left, right, name, first, sample.prior, old)
        self.assertEqual(status, 3, text)
        self.assertIn("экран v38", text)
        self.assertIn("экран v39", text)
        self.assertIn("только receipts.json", text)
        for page in ("before.html", "before.svg"):
            self.assertEqual((sample.stage / "screen" / page).read_bytes(),
                             (stage / "plan/screen" / page).read_bytes())
        self.assertEqual(versions.compare(left, right, name, first, old, sample.prior)[0], 2)

    def test_peer_wording(self):
        b = self.other(other_peer=True)
        self.assertNotEqual(self.a[3], b[3])
        text = self.check(b, 3)
        self.assertIn("Общий план не подтверждён", text)
        self.assertEqual(text.count("экран v39"), 2)

        self.assertIn("Роль B · различаются поля · текст причины", text)
        self.assertNotIn("время вызова", text)
        self.assertNotIn("другие поля", text)

    def test_time_only_and_combined(self):
        b = self.other(later=True)
        text = self.check(b, 3)
        self.assertIn("Роль A · различаются поля · время вызова", text)
        self.assertNotIn("текст причины", text)
        self.assertNotIn("другие поля", text)
        both = self.check(self.other(later=True, other_peer=True), 3, True)
        self.assertIn("Роль A · различаются поля · время вызова", both)
        self.assertIn("Роль B · различаются поля · текст причины", both)

    def test_same_registration_different_attempts(self):
        b = self.other()
        self.assertEqual(self.a[3], b[3])
        self.assertIn("квитанция плана совпали", self.check(b, 0))
        anchors = app.Episodes(b[0]).paths(b[1])[1]
        (anchors / app.START).write_bytes(b"SECRET")
        self.assertIn("признаки раскрытия различаются", self.check(b, 3))
        (anchors / "plan").unlink()
        self.check(b, 2)
        self.check(b, 2, True)

    def test_no_splicing_or_alias(self):
        self.check(self.a, 2)
        b = self.other()
        (app.Episodes(b[0]).paths(b[1])[1] / "plan").unlink()
        (app.Episodes(self.a[0]).paths(b[1])[0] / "plan/screen/before.html").unlink()
        self.check(b, 2)

    def test_mutation_between_copies(self):
        b = self.other()
        read = versions.identity._verify
        def change(root, *args):
            proof = read(root, *args)
            if root == b[0]:
                (app.Episodes(self.a[0]).paths(b[1])[1] / app.START).touch()
            return proof
        with patch.object(versions.identity, "_verify", change):
            status, text = versions.compare(self.a[0], b[0], *self.a[1:], b[3])
        self.assertEqual(status, 2)
        self.assertNotIn("экран", text)
