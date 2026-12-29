"""Independent copies of one case1 registration, no restoration or replay."""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import disclosure_compare as diff
import test_disclosure_history as base

app = base.app


class Pair(base.Copies):
    def setUp(self):
        super().setUp()
        self.other = self.x.x.top / "other"
        shutil.copytree(self.store.home, self.other)
        self.peer = app.Episodes(self.other)
        self.folder, self.anchors = self.peer.paths(self.name)

    def compare(self, code, reverse=False, prior=True):
        before = app.inventory(self.x.x.top)
        roots = (self.store.home, self.other)
        with patch.object(app.Episodes, "read", side_effect=AssertionError), \
                patch.object(app.Episodes, "reveal", side_effect=AssertionError), \
                patch.object(app.case, "_world", side_effect=AssertionError):
            status, text = diff.compare(*(roots[::-1] if reverse else roots),
                                        *self.args[1:4], self.args[4] if prior else None)
        self.assertEqual(app.inventory(self.x.x.top), before)
        self.assertEqual(code, status, text)
        self.assertNotIn(base.demo.REASON, text)
        self.assertNotIn("SECRET", text)
        self.assertIn("Не повторять", text)
        return text

    def test_older_copy_is_not_clearance(self):
        self.compare(2)
        self.marker.touch()
        self.assertEqual(base.fixture.check.inspect(self.other, *self.args[1:])[0], 0)
        self.assertEqual(app._episode_status(self.peer, self.name)[0], "plan")
        self.assertIn("Копия 2 · следов нет", self.compare(3))
        self.assertIn("Копия 1 · следов нет", self.compare(3, reverse=True))
        self.compare(2, prior=False)
        self.assertEqual(diff.compare(self.other, self.other, *self.args[1:])[0], 2)
        self.assertEqual(diff.compare(self.store.home, self.store.home, *self.args[1:])[0], 2)

    def test_claim_vs_marker(self):
        self.claim.mkdir(parents=True)
        (self.anchors / app.START).touch()
        self.assertIn("различаются", self.compare(3))
        self.marker.touch()
        (self.peer.disclosures / self.name).mkdir(parents=True)
        self.compare(0)
        (self.folder / "outcome").mkdir()
        self.compare(3)
        self.outcome.mkdir()
        self.compare(0)

    def test_same_names_different_contents(self):
        self.store.reveal(self.name)
        shutil.rmtree(self.other)
        shutil.copytree(self.store.home, self.other)
        (self.anchors / "outcome").write_bytes(b"SECRET")
        (self.peer.disclosures / self.name / "complete").unlink()
        self.assertIn("Содержимое раскрытия не проверялось", self.compare(0))
        (self.anchors / "outcome").rename(self.anchors / app.CONFLICT)
        self.assertIn("конфликта", self.compare(3))
        (self.anchors / "plan").unlink()
        self.compare(2)

    def test_reindex_and_replacement(self):
        self.marker.touch()
        self.compare(3)
        (self.folder / "plan/journal/trial/A.started").write_bytes(b"SECRET")
        self.compare(2)
        seal = self.anchors / "plan"
        fields = json.loads(seal.read_bytes())
        fields[2] = app.inventory(self.folder / "plan")
        seal.write_bytes(app.as_bytes(fields))
        self.compare(2)

    def test_change_while_comparing(self):
        self.marker.touch()
        original = diff._check
        def swap(root, *args):
            result = original(root, *args)
            if root == self.other:
                self.claim.mkdir(parents=True, exist_ok=True)
            return result
        with patch.object(diff, "_check", swap):
            self.assertEqual(diff.compare(self.store.home, self.other, *self.args[1:])[0], 2)

    def test_cli(self):
        self.marker.touch()
        script = Path(__file__).resolve().parent / "disclosure_compare.py"
        p = subprocess.run([sys.executable, "-I", "-B", script, self.name,
                            self.store.home, self.other, self.args[1], self.args[3],
                            "--prior", self.args[4]], text=True, capture_output=True, timeout=45)
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertIn("Следы различаются", p.stdout)
