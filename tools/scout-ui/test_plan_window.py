"""Headless controls on disposable copies. No real user profile."""
import sys
import tempfile
import shutil
from pathlib import Path
import unittest
from unittest.mock import patch

import fake_tk
import plan_window as ui

app = ui.history.app


class Body(fake_tk.Widget):
    def delete(self, first, last):
        self.options["text"] = ""

    def insert(self, start, text):
        self.options["text"] += text


class Controls(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.top = Path(temp.name).resolve()
        self.a, self.b = (app.Episodes(self.top / n) for n in ("a", "b"))
        self.name = self.a.new()
        shutil.copytree(self.a.home, self.b.home)
        self.enterContext(patch.dict(sys.modules))
        self.tk = fake_tk.install()
        self.tk.Text = Body
        self.root = self.tk.Tk()
        self.window = ui.Inspector(self.root, self.a.home, self.name)
        self.button, = fake_tk.buttons(self.root, ui.COMPARE)
        self.reload, = fake_tk.buttons(self.root, ui.RELOAD)
        self.tk.filedialog.askdirectory = lambda **kw: str(self.b.home)

    def text(self):
        return self.window.body.cget("text")

    def test_compare_and_cancel(self):
        old = self.text()
        stamp = app.inventory(self.top)
        self.assertIn("Без входа по правилу", old)
        self.assertEqual(self.window.body.cget("state"), "disabled")
        self.assertFalse(fake_tk.buttons(self.root, "Раскрыть"))
        self.button.invoke()
        self.assertIn("HTML плана совпадает", self.text())
        self.tk.filedialog.askdirectory = lambda **kw: ""
        self.button.invoke()
        self.assertEqual(self.text(), old)
        self.assertEqual(app.inventory(self.top), stamp)

    def test_changed_while_choosing(self):
        def choose(**kw):
            self.assertEqual(self.reload.cget("state"), "disabled")
            self.button.invoke()
            (self.a.paths(self.name)[1] / "plan").unlink()
            return ""
        self.tk.filedialog.askdirectory = choose
        self.button.invoke()
        self.assertNotIn("TEST-A", self.text())
        self.assertEqual(self.button.cget("state"), "disabled")
        self.assertIsNone(self.window.plan)

    def test_changed_dataset_and_return(self):
        self.button.invoke()
        with patch.object(app.case, "_engine", return_value="a" * 64):
            self.reload.invoke()
            self.assertIn("исходная версия", self.text())
            self.assertNotIn("TEST-A", self.text())
            self.assertEqual(self.button.cget("state"), "disabled")
        self.reload.invoke()
        self.assertIn("TEST-A", self.text())
        self.assertNotIn("совпадает", self.text())

    def test_second_copy_invalid(self):
        self.button.invoke()
        self.assertIn("SVG плана совпадает", self.text())
        (self.b.paths(self.name)[0] / "plan/screen/before.svg").unlink()
        self.button.invoke()
        self.assertNotIn("совпадает", self.text())
        self.assertNotIn("TEST-A", self.text())
        self.reload.invoke()
        self.assertIn("TEST-A", self.text())

    def test_same_pages_different_registration(self):
        # Recreate a distinct valid run with the SAME externally supplied episode ID.
        # Both individual records pass. The same pixels cannot prove the same source.
        original = self.window.plan
        with patch.object(app, "datetime") as clock, patch.object(app, "uuid") as ids:
            clock.now.return_value.strftime.return_value = self.name[:-10]
            ids.uuid4.return_value.hex = self.name[-10:]
            shutil.rmtree(self.b.home)
            self.assertEqual(self.b.new(), self.name)
        alternative = ui.history.read_plan(self.b.home, self.name)
        self.assertEqual(original.pages, alternative.pages)
        self.assertEqual(original.reasons, alternative.reasons)
        self.assertNotEqual(original.pin, alternative.pin)
        self.button.invoke()
        self.assertIn("не подтверждено", self.text())
        self.assertNotIn("TEST-A", self.text())
