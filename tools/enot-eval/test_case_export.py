"""Cross-case and sibling-world checks of the offline screen."""
import json
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import case_export
import case_screen as app


class Exports(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a = self.root/"a"
        self.pin = app.prepare(self.a)
        self.fork = copytree(self.a,self.root/"fork")
        self.rc = app.reveal(self.a,self.pin,"demo")
        self.reverse = app.reveal(self.fork,self.pin,"reverse")

    def test_world_receipts_in_both_formats(self):
        original = app.export(self.a,self.pin,self.rc)
        other = app.export(self.fork,self.pin,self.reverse)
        self.assertNotEqual(self.rc,self.reverse)
        self.assertNotEqual(original,other)
        for ext in ("html","svg"):
            before = "before."+ext
            after = "after."+ext
            self.assertEqual((original/before).read_bytes(),(other/before).read_bytes())
            for folder,token in [(original,self.rc),(other,self.reverse)]:
                self.assertIn(self.pin,(folder/before).read_text())
                self.assertNotIn(token,(folder/before).read_text())
                self.assertIn(token,(folder/after).read_text())
                self.assertIn(self.pin,(folder/after).read_text())
            bad = copytree(original,self.root/ext)
            (bad/after).write_bytes((other/after).read_bytes())
            # Even a matching replacement manifest cannot authorize foreign bytes.
            (bad/"receipts.json").write_bytes((other/"receipts.json").read_bytes())
            with self.assertRaises(ValueError):
                app.export(self.a,self.pin,self.rc,bad)

    def test_wrong_before_or_added_after(self):
        b = self.root/"b"
        pin = app.prepare(b)
        self.assertNotEqual(self.pin,pin)
        old = app.export(b,pin)
        fresh = app.export(self.a,self.pin,self.rc)
        (fresh/"before.html").write_bytes((old/"before.html").read_bytes())
        with self.assertRaises(ValueError):
            app.export(self.a,self.pin,self.rc,fresh)
        (old/"after.svg").write_bytes((fresh/"after.svg").read_bytes())
        with self.assertRaises(ValueError):
            app.export(b,pin,check=old)

    def test_stale_inside_source_is_not_published(self):
        for ext in ("html","svg"):
            (self.a/("after."+ext)).write_text("stale")
        current = app.export(self.a,self.pin,self.rc)
        for ext in ("html","svg"):
            self.assertEqual((self.a/("after."+ext)).read_text(),"stale")
            self.assertIn(self.rc,(current/("after."+ext)).read_text())
        checked = app.export(self.a,self.pin,self.rc,current)
        self.assertEqual(current,checked)
        self.assertEqual(json.loads((checked/"receipts.json").read_text())["outcome"],self.rc)

    def test_no_partial_on_write_error(self):
        old = app.export(self.a,self.pin,self.rc)
        baseline = set(self.root.iterdir())
        real = case_export.trial.persist
        def fail(path,raw):
            if path.name=="after.svg":
                raise OSError("simulated disk failure")
            return real(path,raw)
        with patch.object(case_export.trial,"persist",fail), self.assertRaises(OSError):
            app.export(self.a,self.pin,self.rc)
        self.assertEqual(set(self.root.iterdir()),baseline)
        self.assertEqual(app.export(self.a,self.pin,self.rc,old),old)

    def test_refusal_never_prints_a_view_path(self):
        old = app.export(self.a,self.pin,self.rc)
        def refuse(rc):
            cmd = [sys.executable,"-I","-B","-c",
                   "import sys,runpy;sys.path.insert(0,'.');runpy.run_module('case_screen',run_name='__main__')",
                   "read",str(self.a),self.pin,rc]
            result = subprocess.run(cmd,text=True,capture_output=True,cwd=Path(__file__).parent)
            self.assertNotEqual(result.returncode,0)
            self.assertFalse(result.stdout)
            self.assertIn("Проверка не пройдена",result.stderr)
            self.assertNotIn("verified",result.stderr)
            self.assertNotIn(str(old),result.stderr)
        refuse(self.reverse)
        (self.a/"released").unlink()
        refuse(self.rc)

    def test_copy_gap_and_mismatched_set(self):
        b = self.root/"gap"
        token = app.prepare(b)
        gap = app.reveal(b,token,"gap")
        first = app.export(b,token,gap)
        new = copytree(b,self.root/"relocated")
        second = app.export(new,token,gap)
        self.assertEqual(app.export(new,token,gap,first),first)
        for name in ("before.svg","after.html","after.svg","receipts.json"):
            self.assertEqual((first/name).read_bytes(),(second/name).read_bytes())
        self.assertIn("Итог неизвестен",(second/"after.svg").read_text())
        (second/"after.html").unlink()
        with self.assertRaises(ValueError):
            app.export(new,token,gap,second)
