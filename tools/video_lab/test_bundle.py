"""Extracted program, not the working tree. Only generated media."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock
from zipfile import ZipFile

from media import IntakeError, fingerprint
from pack_pilot import build_zip, NAME
from pilot import fixture
from release import package
from reopen import reopen
from review import build


class Bundle(unittest.TestCase):
    def test_commands_and_corruption(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            arc = build_zip(root)
            package(root/"alternate.zip")
            self.assertEqual(arc.read_bytes(), (root/"alternate.zip").read_bytes())
            with ZipFile(arc) as z:
                z.extractall(root)
            app = root/NAME

            def ok():
                return subprocess.run([sys.executable, "-I", "-B", app/"check_bundle.py"],
                                      cwd=root, capture_output=True, timeout=10).returncode == 0

            self.assertTrue(ok())
            for cmd, script in zip(("Own","Verify","Recover","Pilot"), ("own","reopen","recover","pilot")):
                data = (app/(cmd+".cmd")).read_text(encoding="utf8")
                self.assertLess(data.index("check_bundle.py"), data.index(script+".py"))
                self.assertIn("exit /b 2", data.split("check_bundle.py")[1].split(script+".py")[0])
            for name in ("review.py", "compare.html", "SHA256SUMS.txt"):
                path = app/name
                data = path.read_bytes()
                path.unlink()
                self.assertFalse(ok())
                path.write_bytes(data[:-1]+b"!")
                self.assertFalse(ok())
                path.write_bytes(data)
                self.assertTrue(ok())

    def test_detached(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ready = build(fixture(root, "edge.webm"), root)
            pin = fingerprint(ready/"receipt.json")
            for side in "AB":
                single = root/side/"single"
                single.mkdir(parents=True)
                shutil.copyfile(ready/"receipt.json", single/"receipt.json")
                shutil.copytree(ready/side, single/side)
                ui, launch = Mock(), Mock()
                ui.file.return_value = single/"receipt.json"
                ui.stamp.return_value = "0"*64
                with self.assertRaises(IntakeError):
                    reopen(ui, launch)
                launch.assert_not_called()
                ui.stamp.return_value = pin
                self.assertEqual(reopen(ui, launch), single/side/"index.html")
                launch.assert_called_once_with(str(single/side/"index.html"))
