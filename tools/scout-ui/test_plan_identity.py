"""Loss of the early archive after an independent checkpoint on case1."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

import plan_identity as identity
import test_disclosure_history as base

app = base.app


class Lost(base.Copies):
    def setUp(self):
        super().setUp()
        root, early, name, first, prior = self.args
        self.inputs = root, name, first, prior
        shutil.rmtree(early)

    def show(self, ok=True, inputs=None):
        before = app.inventory(self.x.x.top)
        with patch.object(app.Episodes, "read") as read, \
                patch.object(app.Episodes, "reveal") as reveal, \
                patch.object(app.case, "_world") as world, \
                patch.object(app.case, "_policy") as policy, \
                patch.object(app.case.trial, "run") as run, \
                patch.object(identity.history.reply_context, "describe") as archive:
            code, text = identity.inspect(*(inputs or self.inputs))
            for mock in (read, reveal, world, policy, run, archive):
                mock.assert_not_called()
        self.assertEqual(app.inventory(self.x.x.top), before)
        self.assertEqual(code, 0 if ok else 2, text)
        self.assertEqual("экран v39" in text, ok)
        self.assertEqual(self.name in text, ok)
        self.assertIn(identity.WARNING, text)
        for key in (base.demo.REASON, "Вторая монета", "SECRET", *self.inputs[2:]):
            self.assertNotIn(key, text)
        return text


class Identity(Lost):
    def test_comparison(self):
        for attempt in (False, True):
            if attempt:
                self.marker.write_bytes(b"SECRET")
            self.assertEqual(base.fixture.check.inspect(*self.args)[0], 2)
            self.assertEqual(base.history.inspect(*self.args)[0], 2)
            code, text = base.demo.flow.inspect(*self.inputs[:3])
            self.assertEqual(code, 0)
            self.assertIn(base.demo.REASON, text)
            self.assertIn("не проверяются", text)
            self.assertIn("started" if attempt else "следов нет", self.show())

    def test_external_anchors(self):
        for index, bad in [(0, "."), (1, "../bad"), (2, None), (3, ""), (2, "0"*64),
                           (3, "1"*64), (3, self.inputs[2]), (2, self.inputs[3])]:
            self.show(False, (*self.inputs[:index], bad, *self.inputs[index+1:]))
        self.x.seal.unlink()
        self.show(False)

    def test_each_first_file_is_bound(self):
        files = identity.transition._first_files(self.x.stage)
        self.assertEqual(len(files), 7)
        for key in files:
            wrong = dict(files, **{key: "0"*64})
            other = identity.history.first._digest(self.name, wrong)
            self.show(False, (*self.inputs[:2], other, self.x.prior))

    def test_changed_peer_even_with_local_reindex(self):
        (self.x.stage / "journal/trial/A.started").write_bytes(b"SECRET")
        self.x.reindex()
        self.assertEqual(base.demo.flow.inspect(*self.inputs[:3])[0], 0)
        self.show(False)
        self.show(False, (*self.inputs[:3], app.digest(self.x.seal.read_bytes())))

    def test_links_and_replaced_screen(self):
        link = self.x.x.top / "extra"
        os.link(self.x.seal, link)
        self.show(False)
        link.unlink()
        screen = self.x.stage / "screen/before.html"
        screen.rename(link)
        screen.symlink_to(link)
        self.assertEqual(identity.inspect(*self.inputs)[0], 2)
        self.assertEqual(screen.readlink(), link)
        screen.unlink()
        screen.write_bytes(b"SECRET")
        self.x.reindex()
        self.show(False)
        self.show(False, (*self.inputs[:3], app.digest(self.x.seal.read_bytes())))

    def test_changed_during_read(self):
        verify = identity.checkpoint._registration
        def change(*args):
            result = verify(*args)
            self.marker.touch()
            return result
        with patch.object(identity.checkpoint, "_registration", change):
            self.assertEqual(identity.inspect(*self.inputs)[0], 2)
        self.assertTrue(self.marker.exists())

    def test_opaque_and_cli(self):
        self.store.reveal(self.name)
        saved = self.show()
        for path in (self.marker, self.final, self.claim / "complete"):
            path.write_bytes(b"SECRET")
        self.assertEqual(self.show(), saved)
        here = Path(__file__).resolve().parent
        root, name, token, prior = self.inputs
        cli = [sys.executable, "-I", "-B", here / "plan_identity.py", name, root, token, "--prior"]
        for expected, pin in [(0, prior), (2, token)]:
            p = subprocess.run([*cli, pin], capture_output=True, text=True, timeout=45)
            self.assertEqual(p.returncode, expected, p.stderr)
            self.assertEqual(p.stdout.strip(), saved if not expected else self.show(
                False, (root, name, token, pin)))
        audit = base.AUDIT.replace("import disclosure_history", "import plan_identity").replace(
            "history.inspect(root, early,", "history.inspect(root,")
        p = subprocess.run([sys.executable, "-I", "-B", "-c", audit, here, *self.args],
                           text=True, capture_output=True, timeout=45)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.strip(), saved)
