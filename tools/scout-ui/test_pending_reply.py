"""Interrupt writes by the second and third roles, without revealing anything."""
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

import pending_reply as pending
import test_first_reply as demo

app, case = demo.app, demo.case


class Pending(unittest.TestCase):
    def setUp(self):
        self.cut = demo.Early()
        self.addCleanup(self.cut.doCleanups)
        self.cut.setUp()
        self.token = self.cut.write()
        self.archive = self.cut.top / "early"
        shutil.copytree(self.cut.root, self.archive)
        self.peer = []

    def check(self, expected=0):
        original = Path.open
        opened = []

        def guard(path, *args, **kwargs):
            if path in self.peer:
                opened.append(path)
                raise AssertionError
            return original(path, *args, **kwargs)

        stamp = app.inventory(self.cut.top)
        with patch.object(Path, "open", guard), patch.object(case.trial, "run", side_effect=AssertionError), \
                patch.object(case, "_world", side_effect=AssertionError), \
                patch.object(case, "_policy", side_effect=AssertionError):
            code, text = pending.inspect(self.cut.root, self.archive, self.cut.name, self.token)
        self.assertEqual(stamp, app.inventory(self.cut.top))
        self.assertEqual(opened, [])
        self.assertEqual(code, expected, text)
        self.assertEqual(demo.REASON in text, expected == 0)
        self.assertNotIn("peer-only", text)
        return text

    def test_six_publication_boundaries(self):
        self.check(2)
        original = case.trial.persist
        messages = []

        def watch(path, raw):
            original(path, raw)
            self.peer.append(path)
            self.assertEqual(demo.fr.inspect(self.cut.root, self.cut.name, self.token)[0], 2)
            messages.append(self.check())

        def reply(_):
            return {s: case.decision("pass", case.D, 60, "peer-only") for s in (case.A, case.B)}

        with patch.object(case.trial, "persist", watch):
            for role in ("A", "B"):
                case.trial.run(self.cut.trial, self.cut.pin, role, reply)
        self.assertEqual(len(messages), 6)
        self.assertEqual(len(set(messages)), 1)
        self.peer[1].write_bytes(b"damaged peer-only")
        self.assertEqual(self.check(), messages[0])
        self.peer[0].unlink()
        self.check(2)

    def test_loss_mismatch_and_future(self):
        marker = self.cut.trial / "A.started"
        marker.touch()
        self.peer.append(marker)
        self.check()
        for path in (self.cut.trial / "local.receipt", self.cut.trial / "local.json",
                     self.cut.journal / "source"):
            raw = path.read_bytes()
            path.unlink()
            self.check(2)
            path.write_bytes(raw + b" ")
            self.check(2)
            path.write_bytes(raw)
        for path in (self.cut.anchors / "plan", self.cut.folder / "outcome",
                     self.cut.trial / "outcome.started"):
            path.touch()
            self.check(2)
            path.unlink()
        self.check()
        self.token = "0"*64
        self.check(2)

    def test_change_during_comparison(self):
        (self.cut.trial / "A.started").touch()
        original = pending._prefix

        def changed(*args):
            result = original(*args)
            (self.cut.trial / "A.json").touch()
            return result

        with patch.object(pending, "_prefix", changed):
            code, text = pending.inspect(self.cut.root, self.archive, self.cut.name, self.token)
        self.assertEqual(code, 2)
        self.assertNotIn(demo.REASON, text)
