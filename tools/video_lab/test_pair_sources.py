"""Only synthetic files. Exercise the same package through the window and CLI."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import Mock

from media import IntakeError, fingerprint
from reopen import reopen
import test_reopen_tsv
from verify import verify, verify_single


class PairSources(unittest.TestCase):
    def setUp(self):
        case = test_reopen_tsv.LateTSV
        self.addCleanup(case.doClassCleanups)
        case.setUpClass()
        self.case = case
        self.ready = case.ready
        self.video = self.ready/"B/lesson.mp4"
        self.tsv = self.ready/"A/speech/source.tsv"
        case.text.write_bytes(case.lost)
        self.before = self.snapshot()
        self.addCleanup(lambda: self.assertEqual(self.before, self.snapshot()))

    def snapshot(self):
        return {p: fingerprint(p) for root in self.case.roots
                for p in root.rglob("*") if p.is_file()}

    def check(self, movie, text, error=None):
        ui, launch = Mock(), Mock()
        ui.file.side_effect = [self.ready/"receipt.json", movie, text]
        ui.confirm.return_value = True
        ui.choice.side_effect = ["B", "legacy", "external"]
        ui.reference.return_value = (None, None)
        cli = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("verify.py")),
                              self.ready, movie, "--tsv", text], timeout=20,
                             env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                             capture_output=True, encoding="utf-8")
        with self.subTest(interface="cli"):
            self.assertEqual(cli.returncode, 2 if error else 0, cli.stdout + cli.stderr)
            self.assertIn(error or "Происхождение", cli.stdout)
        with self.subTest(interface="window"):
            if error:
                with self.assertRaisesRegex(IntakeError, error):
                    reopen(ui, launch)
                launch.assert_not_called()
            else:
                reopen(ui, launch)
                launch.assert_called_once()
                self.assertIn("Происхождение", ui.info.call_args.args[0])

    def test_paths(self):
        c = self.case
        self.check(self.video, c.text, "видео вне")
        self.check(c.movie, self.ready/"B/../A/speech/source.tsv", "TSV вне")
        self.check(c.movie, c.text)
        duplicate = shutil.copyfile(self.video, c.movie.parent/"other.mp4")
        self.check(duplicate, c.single/"A/speech/source.tsv")
        with self.assertRaises(IntakeError):
            verify(self.ready, duplicate, c.text, c.full)
        self.assertEqual(verify_single(c.single, fingerprint(c.single/"receipt.json"))[0], "A")

    def test_aliases(self):
        c = self.case
        directory = c.movie.parent/"alias"
        link = c.movie.parent/"indirect.tsv"
        try:
            directory.symlink_to(self.ready, target_is_directory=True)
            link.symlink_to(self.tsv)
        except OSError as exc:
            self.skipTest(str(exc))
        self.check(directory/"B/lesson.mp4", c.text, "видео вне")
        self.check(c.movie, link, "TSV вне")

    def test_identity(self):
        c = self.case
        for original in (self.video, self.tsv):
            alias = c.movie.parent/original.name
            try:
                alias.hardlink_to(original)
            except OSError as exc:
                self.skipTest(str(exc))
            try:
                if original == self.video:
                    self.check(alias, c.text, "видео вне")
                else:
                    self.check(c.movie, alias, "TSV вне")
            finally:
                alias.unlink()
