"""Synthetic local pairs. Never open a page or use the real desktop."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

import reopen
import review
import test_reopen_tsv
import verify
from media import IntakeError, fingerprint
from own import Cancelled


class Receipt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = test_reopen_tsv.LateTSV
        cls.addClassCleanup(c.doClassCleanups)
        c.setUpClass()
        c.text.write_bytes(c.lost)
        cls.movie, cls.text, cls.first = c.movie, c.text, c.ready
        cls.pin = fingerprint(cls.first/"receipt.json")
        saved = []
        cls.second = review.build(c.movie, c.text.parent, captions=c.text, clock="video",
                                  offset_ms=1000, checkpoint=lambda _, pin: saved.append(pin))
        cls.other, = saved

    def window(self, root, mode, pin, error=None, confirm=True):
        ui, launch = Mock(), Mock()
        ui.file.side_effect = [root/"receipt.json", self.movie, self.text]
        ui.choice.side_effect = ["A", mode, "external"]
        ui.reference.return_value = (None, None)
        ui.confirm.return_value = confirm
        ui.stamp.return_value = pin
        if error:
            with self.assertRaises(error):
                reopen.reopen(ui, launch)
            launch.assert_not_called()
        else:
            reopen.reopen(ui, launch)
            launch.assert_called_once_with(str(root/"A/index.html"))
            message = ui.info.call_args.args[0]
            self.assertIn(fingerprint(root/"receipt.json"), message)
            self.assertIn("не сверена" if mode == "legacy" else "совпала с заданным", message)
        self.assertEqual(ui.confirm.call_count, int(mode == "legacy"))
        self.assertEqual(ui.stamp.call_count, int(mode == "pin"))

    def test_shift(self):
        self.assertNotEqual(self.pin, self.other)
        self.assertEqual(self.other, fingerprint(self.second/"receipt.json"))
        self.window(self.first, "pin", " " + self.pin.upper() + " ")
        self.window(self.second, "pin", self.pin, IntakeError)
        self.window(self.second, "pin", self.other)
        self.window(self.second, "legacy", None)
        self.window(self.second, "legacy", None, Cancelled, False)

    def test_no_fallback(self):
        self.window(self.first, None, None, Cancelled)
        for pin in (None, "", " ", "1", "0"*64):
            self.window(self.first, "pin", pin, Cancelled if not pin else IntakeError)

    def test_command(self):
        for pin, code in ((None, 0), (self.pin, 2), ("", 2), (self.other.upper(), 0)):
            args = [] if pin is None else ["--receipt-sha256", pin]
            p = subprocess.run([sys.executable, "-B", verify.__file__, self.second, self.movie,
                                "--tsv", self.text, *args], capture_output=True, timeout=30,
                               encoding="utf8", env=dict(os.environ, PYTHONIOENCODING="utf8"))
            self.assertEqual(p.returncode, code, (p.stdout, p.stderr))
            if code:
                self.assertIn("не совпал", p.stdout)
            else:
                self.assertIn(self.other, p.stdout)
                self.assertIn("не сверена" if pin is None else "совпала с заданным", p.stdout)

    def test_without_recovery_version(self):
        receipt = self.first/"receipt.json"
        raw = receipt.read_bytes()
        self.addCleanup(receipt.write_bytes, raw)
        info = json.loads(raw)
        info.pop("recovery_version")
        receipt.write_bytes(json.dumps(info).encode())
        self.window(self.first, "legacy", None)
        self.window(self.first, "pin", self.pin, IntakeError)

    def test_same_bytes_checked_and_parsed(self):
        receipt = self.first/"receipt.json"
        read = Path.read_bytes
        with patch.object(Path, "read_bytes", lambda p: read(p) + (b" " if p == receipt else b"")):
            with self.assertRaisesRegex(IntakeError, "changed_receipt"):
                verify.verify(self.first, self.movie, trusted=self.pin)

    def test_late_change(self):
        receipt = self.first/"receipt.json"
        raw = receipt.read_bytes()
        self.addCleanup(receipt.write_bytes, raw)
        for module, name in ((verify, "check_set"), (reopen, "verify")):
            original = getattr(module, name)

            def change(*args, **kwargs):
                result = original(*args, **kwargs)
                receipt.write_bytes(raw + b" ")
                return result

            receipt.write_bytes(raw)
            with patch.object(module, name, change):
                self.window(self.first, "pin", self.pin, IntakeError)
