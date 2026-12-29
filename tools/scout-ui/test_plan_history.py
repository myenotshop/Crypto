"""Synthetic UI01 copies. python -B -m unittest -v test_plan_history"""
from dataclasses import replace
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import plan_history as ph

app = ph.app


class History(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.top = Path(temp.name).resolve()
        self.a, self.b = (app.Episodes(self.top / x) for x in ("first", "second"))
        self.name = self.a.new()
        shutil.copytree(self.a.home, self.b.home)
        folder, anchors = self.b.paths(self.name)
        self.stage = folder / "plan"
        self.anchor = anchors / "plan"
        self.screen = self.stage / "screen"
        self.journal = self.stage / "journal"

    def refresh(self):
        fields = json.loads(self.anchor.read_bytes())
        fields[2] = app.inventory(self.stage)
        self.anchor.write_bytes(app.as_bytes(fields))

    def older(self):
        old = app.case.export(self.journal, json.loads(self.anchor.read_bytes())[0])
        shutil.rmtree(self.screen)
        old.rename(self.screen)
        old.parent.rmdir()
        self.refresh()

    def check(self):
        stamp = app.inventory(self.top)
        result = ph.inspect(self.name, self.a.home, self.b.home)
        self.assertEqual(app.inventory(self.top), stamp)
        return result

    def test_identical_no_future_or_new_policy(self):
        stop = AssertionError("future or recomputed decision")
        with patch.object(app.case, "_world", side_effect=stop), patch.object(
                app.case, "_policy", side_effect=stop), patch.object(app.case, "reveal", side_effect=stop):
            status, text = self.check()
        self.assertEqual(status, 0, text)
        self.assertIn("HTML плана совпадает", text)
        self.assertIn("SVG плана совпадает", text)
        self.assertEqual(text.count("· план входа ·"), 3)
        self.assertEqual(text.count("· отказ ·"), 3)
        self.assertEqual(text.count("· отсев до решения ·"), 1)
        self.assertIn("Без входа по правилу", text)

    def test_mixed_plan_same_outcome(self):
        self.older()
        self.assertEqual(app._compare_episode(self.a, self.b, self.name)[0], "pending")
        status, before = self.check()
        self.assertEqual(status, 0, before)
        for x in ("экран v39", "экран v1", "HTML плана различается", "SVG плана различается"):
            self.assertIn(x, before)
        for store in (self.a, self.b):
            store.reveal(self.name)
        status, old = app._compare_episode(self.a, self.b, self.name)
        self.assertEqual(status, "match")
        self.assertNotIn("выпуск 1", old)
        self.assertEqual(self.check(), (0, before))

    def test_version_only(self):
        path = self.screen / "receipts.json"
        path.write_bytes(path.read_bytes().replace(b'"version": 39', b'"version": 38'))
        self.refresh()
        status, text = self.check()
        self.assertEqual(status, 0, text)
        self.assertIn("экран v38", text)
        self.assertIn("HTML плана совпадает", text)
        self.assertIn("SVG плана совпадает", text)

    def test_registration_changes(self):
        for change in (patch.object(app.case, "PLAN", replace(app.case.PLAN, exit_wait_ms=999)),
                       patch.object(app.case, "_engine", return_value="0"*64)):
            with change:
                status, text = self.check()
                self.assertEqual(status, 2)
                self.assertIn("исходную версию", text)
                self.assertNotIn("TEST-A", text)
        self.assertEqual(self.check()[0], 0)

    def test_wrong_id_or_legacy_unbound(self):
        fields = json.loads(self.anchor.read_bytes())
        for wrong in (fields[:3], fields[:3] + ["different"]):
            self.anchor.write_bytes(app.as_bytes(wrong))
            self.assertEqual(self.check()[0], 2)
        self.assertEqual(ph.inspect(self.name, self.a.home, self.a.home)[0], 2)
        self.assertEqual(ph.inspect("../bad", self.a.home)[0], 2)

    def test_changed_html_even_with_matching_inventory_and_page_hash(self):
        page = self.screen / "before.html"
        page.write_bytes(page.read_bytes() + b" ")
        manifest = self.screen / "receipts.json"
        data = json.loads(manifest.read_bytes())
        data["files"]["before.html"] = app.digest(page.read_bytes())
        manifest.write_bytes((json.dumps(data, sort_keys=True, indent=2) + "\n").encode())
        self.refresh()
        self.assertEqual(self.check()[0], 2)

    def test_stale_display(self):
        expected = ph.read_plan(self.b.home, self.name)
        self.older()
        self.assertEqual(ph.inspect(self.name, self.b.home, self.a.home, expected)[0], 2)

    def test_cli(self):
        run = subprocess.run([sys.executable, "-I", "-B", ph.__file__, self.name, self.a.home,
                              self.b.home], cwd=self.top, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(b"TEST-A", run.stdout)

    def test_future_file_rejected_before_read(self):
        future = self.journal / "released"
        future.write_bytes(b"never read")
        original = Path.read_bytes
        def guarded(path):
            self.assertNotEqual(path, future)
            return original(path)
        with patch.object(Path, "read_bytes", guarded):
            self.assertEqual(ph.inspect(self.name, self.b.home)[0], 2)

    def test_other_world_not_read(self):
        expected = self.check()
        with patch.object(app.case, "reveal", wraps=app.case.reveal) as reveal:
            run = reveal._mock_wraps
            reveal.side_effect = lambda journal, pin, _: run(journal, pin, "reverse")
            self.b.reveal(self.name)
        original = Path.read_bytes
        def guarded(path):
            self.assertNotIn("outcome", path.parts)
            self.assertNotIn("disclosures", path.parts)
            return original(path)
        with patch.object(Path, "read_bytes", guarded):
            self.assertEqual(ph.inspect(self.name, self.a.home, self.b.home), expected)
