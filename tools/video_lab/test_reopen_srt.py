"""Synthetic late references. No real videos, network or desktop."""
import json
import shutil
import unittest
from unittest.mock import Mock

import own
import reopen
import test_own_srt
import verify


class Late(unittest.TestCase):
    def setUp(self):
        w = test_own_srt.Wizard()
        self.addCleanup(w.doCleanups)
        w.setUp()
        self.movie = w.movie
        self.full = w.sha
        w.sub.write_bytes(w.full.replace("Не ".encode(), b""))
        self.actual = own.fingerprint(w.sub)
        self.ready = own.run(w.ui("", ""), w.home, Mock()).parents[1]
        self.single = w.home / "single"
        shutil.copytree(self.ready/"B", self.single/"B")
        shutil.copyfile(self.ready/"receipt.json", self.single/"receipt.json")

    def attempt(self, root, answers, expected, *, pin=None, confirmed=True):
        receipt = root/"receipt.json"
        ui, launch = Mock(), Mock()
        ui.file.side_effect = [receipt, self.movie]
        ui.stamp.return_value = pin or own.fingerprint(receipt)
        ui.choice.side_effect = ["A", "pin" if confirmed else "legacy"]
        ui.confirm.return_value = confirmed
        ui.simple.askstring.side_effect = answers
        ui.reference.side_effect = lambda kind: own.Dialogs.reference(ui, kind)
        if isinstance(expected, str):
            side = "B" if root == self.single else "A"
            page = reopen.reopen(ui, launch)
            self.assertEqual(page, root/side/"index.html")
            launch.assert_called_once_with(str(page))
            message = ui.info.call_args.args[0]
            self.assertIn(expected, message)
            self.assertIn("Полнота речи", message)
        else:
            with self.assertRaises(expected):
                reopen.reopen(ui, launch)
            launch.assert_not_called()
        return ui

    def test_late(self):
        def snapshot():
            return {p: own.fingerprint(p) for root in (self.ready, self.single)
                    for p in root.rglob("*") if p.is_file()}

        before = snapshot()
        for root in (self.ready, self.single):
            for answers, result in [
                ((self.full, "3"), own.IntakeError),
                ((self.actual, "4"), own.IntakeError),
                (("", "2"), own.IntakeError),
                ((None,), own.Cancelled), (("", None), own.Cancelled),
                ((self.actual.upper(), "3"), "Число реплик подтверждено"),
                ((self.actual, ""), "SHA256 SRT совпал"),
                (("", "3"), "Текст не проверен"), (("", ""), "Полнота SRT не подтверждена")
            ]:
                with self.subTest(root=root.name, answers=answers):
                    self.attempt(root, answers, result).reference.assert_called_once_with("SRT")
        self.attempt(self.single, (), own.IntakeError, pin="0"*64).reference.assert_not_called()
        self.attempt(self.ready, (), own.Cancelled, confirmed=False).reference.assert_not_called()
        self.assertEqual(snapshot(), before)

    def test_receipt(self):
        for root in (self.ready, self.single):
            receipt = root/"receipt.json"
            legacy = json.loads(receipt.read_bytes())
            del legacy["srt"], legacy["external_text"]
            receipt.write_text(json.dumps(legacy), encoding="utf8")
            self.attempt(root, (self.actual, ""), "SHA256 SRT совпал")
            self.attempt(root, (self.full, ""), own.IntakeError)

            def replace(*args, **kwargs):
                receipt.write_bytes(receipt.read_bytes()+b" ")
                return ""

            self.attempt(root, replace, own.IntakeError)
        pin = own.fingerprint(self.single/"receipt.json")
        self.assertEqual(verify.verify_single(self.single, pin, srt_count=3)[0], "B")

    def test_saved_and_late(self):
        source = self.single.parent/"new.srt"
        source.write_bytes((self.ready/"A/speech/source.srt").read_bytes())
        saved = own.build(self.movie, self.single.parent, captions=source,
                          clock="video", srt_sha256=self.actual)
        self.attempt(saved, (self.full, ""), own.IntakeError)
        self.attempt(saved, ("", ""), "При этом открытии")
        self.attempt(saved, (self.actual, ""), "SHA256 SRT совпал")

    def test_no_text(self):
        ready = own.build(self.movie, self.single.parent)
        ui, launch = Mock(), Mock()
        ui.choice.side_effect = ["B", "legacy"]
        ui.confirm.return_value = True
        ui.file.side_effect = [ready/"receipt.json", self.movie]
        reopen.reopen(ui, launch)
        ui.reference.assert_not_called()
        launch.assert_called_once_with(str(ready/"B/index.html"))
        (ready/"A").rename(ready.parent/"unused")
        single = ready.rename(ready.parent/"single")
        with self.assertRaisesRegex(own.IntakeError, "нет внешнего SRT"):
            verify.verify_single(single, own.fingerprint(single/"receipt.json"), srt_count=3)
