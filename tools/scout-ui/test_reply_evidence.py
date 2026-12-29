"""Check loss on either copy, both external anchors and conflicting pairs."""
from datetime import datetime
import itertools
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
import uuid

import reply_evidence as evidence
import test_disclosure_history as base
from test_plan_screen import RECEIPT

app = base.app


class Pair(base.Copies):
    def setUp(self):
        super().setUp()
        self.root, self.early, _, self.token, self.prior = self.args
        self.a, self.b = (root / "sessions" / self.name / RECEIPT
                          for root in (self.early, self.root))

    def show(self, ok=False, args=None):
        before = app.inventory(self.x.x.top)
        with patch.object(app.Episodes, "read") as read, patch.object(app.Episodes, "reveal") as reveal, \
                patch.object(app.case.trial, "run") as run, patch.object(app.case, "_world") as world, \
                patch.object(app.case, "_policy") as policy:
            code, text = evidence.inspect(*(args or self.args))
            for mock in (read, reveal, run, world, policy):
                mock.assert_not_called()
        self.assertEqual(before, app.inventory(self.x.x.top))
        self.assertEqual(code, 0 if ok else 2, text)
        self.assertEqual("Семь файлов совпали" in text, ok)
        self.assertIn(evidence.WARNING, text)
        for key in (self.name, self.token, self.prior, base.demo.REASON, "Вторая монета", "SECRET"):
            self.assertNotIn(key, text)
        return text

    def test_loss_matrix(self):
        # Only delete files on disposable copies, never put them back.
        import shutil
        for a, b in itertools.product((True, False), repeat=2):
            late, early = (self.x.x.top / f"{a}-{b}-{i}" for i in range(2))
            for src, target, keep in ((self.early, early, a), (self.root, late, b)):
                shutil.copytree(src, target)
                if not keep:
                    (target / "sessions" / self.name / RECEIPT).unlink()
            for first, prior in itertools.product((self.token, None), (self.prior, None)):
                with self.subTest(early=a, late=b, first=bool(first), prior=bool(prior)):
                    text = self.show(all((a, b, first, prior)), (late, early, self.name, first, prior))
                    left, right = text.splitlines()[1:3]
                    self.assertEqual("нет local.receipt" in left, not a)
                    self.assertEqual("нет local.receipt" in right, not b)
                    self.assertEqual("сверена по FIRST" in left, a and bool(first))
                    self.assertEqual("экран v39" in right, b and bool(prior))
                    self.assertEqual("нет FIRST" in left, not first)
                    self.assertEqual("нет PLAN" in right, not prior)

    def test_never_derive_first(self):
        with patch.object(evidence.first, "_digest") as digest, \
                patch.object(evidence.screen.transition, "_first_files") as files:
            self.assertIn("экран v39", self.show(args=(*self.args[:3], None, self.prior)))
            digest.assert_not_called()
            files.assert_not_called()
        self.assertIn("неверный формат FIRST", self.show(args=(*self.args[:3], "", self.prior)))
        self.assertNotIn("экран", self.show(args=(*self.args[:3], self.prior, self.token)))

    def test_other_valid_first_same_name(self):
        # Two genuine first snapshots, same ID, different call times.
        other = base.fixture.Registered()
        self.addCleanup(other.doCleanups)
        with patch.object(app, "datetime") as clock, \
                patch.object(app.uuid, "uuid4", return_value=uuid.UUID(hex=self.name[-10:]+"0"*22)), \
                patch.object(app.case.trial.time, "time_ns", side_effect=range(10,16)):
            clock.now.return_value = datetime.strptime(self.name[:15], "%Y%m%d-%H%M%S")
            other.setUp()
        self.assertEqual(other.args[2], self.name)
        self.assertNotEqual(other.args[3], self.token)
        text = self.show(args=(self.root, *other.args[1:], self.prior))
        self.assertIn("сверена по FIRST", text)
        self.assertIn("экран v39", text)
        self.assertIn("Расхождение", text)

    def test_unstable_and_overlap(self):
        original = evidence._pair
        def change(*args):
            result = original(*args)
            self.a.unlink(missing_ok=True)
            return result
        with patch.object(evidence, "_pair", change):
            self.assertIn("Копии не проверены", evidence.inspect(*self.args)[1])
        for archive in (self.root, self.root.parent, self.root / "sessions"):
            self.assertIn("Копии не проверены", self.show(args=(self.root, archive, *self.args[2:])))

    def test_corrupt_and_link(self):
        self.a.write_bytes(b"SECRET")
        self.assertIn("проверка по FIRST не пройдена", self.show())
        self.a.unlink()
        self.a.symlink_to(self.b)
        code, text = evidence.inspect(*self.args)
        self.assertEqual(code, 2)
        self.assertIn("тип файла не подтверждён", text)
        self.assertNotIn("нет local.receipt", text)
        self.assertIn("экран v39", text)

    def test_no_outcome_and_cli(self):
        self.store.reveal(self.name)
        saved = self.show(True)
        here = Path(__file__).resolve().parent
        audit = base.AUDIT.replace("import disclosure_history", "import reply_evidence")
        for args in (["-c", audit, here, *self.args],
                     [here / "reply_evidence.py", self.name, self.root, self.early,
                      "--first", self.token, "--prior", self.prior]):
            p = subprocess.run([sys.executable, "-I", "-B", *args], capture_output=True,
                               text=True, timeout=45)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip(), saved)
        self.b.unlink()
        self.assertNotIn("экран", self.show())
