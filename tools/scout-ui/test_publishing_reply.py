"""Probe real publication boundaries on open, temporary case1 data."""
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import publishing_reply as pub
import test_reply_transition as demo

app, case = pub.app, pub.app.case


class Publishing(unittest.TestCase):
    def setUp(self):
        self.x = demo.Transition()
        self.addCleanup(self.x.doCleanups)
        self.x.setUp()
        self.root = self.x.store.home

    def inspect(self, expected=0):
        x = self.x
        journal = x.store.paths(x.name)[0] / "plan" / "journal"
        allowed = set(pub.first._snapshot(x.early, x.name, True))
        opened = []
        original = Path.open

        def guard(path, *args, **kwargs):
            if path.is_relative_to(self.root) and (not path.is_relative_to(journal)
                    or path.relative_to(journal).as_posix() not in allowed):
                opened.append(path)
                raise AssertionError
            return original(path, *args, **kwargs)

        stamp = app.inventory(x.top)
        with patch.object(Path, "open", guard), patch.object(case, "_world", side_effect=AssertionError), \
                patch.object(case.trial, "run", side_effect=AssertionError), \
                patch.object(app, "_desktop_export", side_effect=AssertionError), \
                patch.object(case, "reveal", side_effect=AssertionError):
            code, text = pub.inspect(self.root, x.early, x.name, x.token)
        self.assertEqual(opened, [])
        self.assertEqual(stamp, app.inventory(x.top))
        self.assertEqual(code, expected, text)
        self.assertEqual(demo.REASON in text, expected == 0)
        self.assertNotIn("SECRET", text)
        return text

    def test_writer(self):
        link, rename, persist = os.link, Path.rename, case.trial.persist
        observed = []
        labels = set(pub.PAGES) | {Path(s).name for s in pub.BINDINGS}

        def probe(label):
            observed.append((label, self.inspect()))

        def watch_link(a, b):
            if b.name in labels or b.name in ("receipt", "plan"):
                probe("before " + b.name)
            link(a, b)
            if b.name in labels or b.name == "receipt":
                probe("linked " + b.name)
            if b.name == "plan":
                self.inspect(2)

        def watch_write(path, raw):
            persist(path, raw)
            if path.name in labels:
                probe("saved " + path.name)

        def move(source, dest):
            result = rename(source, dest)
            if dest.name in ("view", "screen"):
                probe("moved " + dest.name)
            return result

        with patch.object(os, "link", watch_link), patch.object(Path, "rename", move), \
                patch.object(case.trial, "persist", watch_write):
            self.x.capture()
        self.inspect(2)
        self.assertEqual(len(observed), 26)
        self.assertEqual(len({label for label, _ in observed}), 26)
        self.assertEqual(len({text for _, text in observed}), 1)
        self.assertEqual(demo.flow.inspect(self.root, self.x.name, self.x.token)[0], 0)

    def lost(self):
        self.x.capture()
        folder, anchors = self.x.store.paths(self.x.name)
        (anchors / "plan").unlink()
        self.stage = folder / "plan"
        self.journal = self.stage / "journal"
        self.trial = self.journal / "trial"
        self.screen = self.stage / "screen"
        self.anchors = anchors
        self.claim = self.x.store.disclosures / self.x.name

    def test_loss_is_ambiguous_and_drafts_are_opaque(self):
        self.lost()
        text = self.inspect()
        self.assertIn("неразличимы", text)
        for p in [self.trial / "A.json", self.trial / "B.receipt",
                  *(self.journal / n for n in pub.BINDINGS), *self.screen.iterdir()]:
            p.write_bytes(b"SECRET")
        self.assertEqual(self.inspect(), text)
        result = subprocess.run([sys.executable, "-I", "-B", pub.__file__, self.x.name,
                                 self.root, self.x.early, self.x.token], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), text)

    def test_losses_and_conflicts(self):
        self.lost()
        for p in [self.journal / n for n in pub.first._snapshot(self.x.early, self.x.name, True)]:
            raw = p.read_bytes()
            p.unlink()
            self.inspect(2)
            p.write_bytes(raw + b" ")
            self.inspect(2)
            p.write_bytes(raw)
        for p in [self.screen / "after.svg", self.stage / "outcome", self.stage.parent / "outcome",
                  self.anchors / app.START, self.anchors / "plan", self.trial / "seal.json"]:
            p.touch()
            self.inspect(2)
            p.unlink()
        self.claim.mkdir(parents=True)
        self.inspect(2)
        self.claim.rmdir()
        self.inspect()
        self.x.token = "0" * 64
        self.inspect(2)

    def test_invalid_order_and_links(self):
        self.lost()
        page = self.screen / "before.html"
        page.unlink()
        self.inspect(2)
        page.symlink_to(self.trial / "local.json")
        self.assertEqual(pub.inspect(self.root, self.x.early, self.x.name, self.x.token)[0], 2)
        page.unlink()
        os.link(self.trial / "local.json", page)
        self.inspect(2)
        page.unlink()
        self.screen.rename(self.x.top / "removed")
        self.inspect()
        (self.trial / "efficiency.json").unlink()
        self.inspect(2)

    def test_draft_prefix_and_wrong_alias(self):
        self.lost()
        outer = self.stage / "enot-0123456789ab-before-abcdefgh"
        draft = outer / ".partial-12345678" / "view"
        draft.parent.mkdir(parents=True)
        self.screen.rename(draft)
        self.inspect()
        (draft / "before.svg").unlink()
        self.inspect(2)
        (draft / "receipts.json").unlink()
        self.inspect()
        tmp = draft / "tmpabcd1234"
        tmp.mkdir()
        (tmp / "complete").touch()
        self.inspect()
        os.link(tmp / "complete", self.x.top / "foreign")
        self.inspect(2)

    def test_change(self):
        self.lost()
        original = pub._observe

        def change(*args):
            result = original(*args)
            (self.anchors / "plan").touch()
            return result

        with patch.object(pub, "_observe", change):
            code, text = pub.inspect(self.root, self.x.early, self.x.name, self.x.token)
        self.assertEqual(code, 2)
        self.assertNotIn(demo.REASON, text)
