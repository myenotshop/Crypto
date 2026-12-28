"""SRT wizard safeguards with synthetic media and simulated dialogs."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import own
from pilot import fixture
from verify import verify


class Wizard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.movie = fixture(self.home, "reference.mp4")
        self.sub = self.home / "пример.SRT"
        self.full = ("1\n00:00:00,150 --> 00:00:00,550\nНе закрывай\n\n"
                     "2\n00:00:01,120 --> 00:00:01,420\nПауза\n\n"
                     "3\n00:00:01,120 --> 00:00:01,420\nПовтор\n").encode()
        self.sub.write_bytes(self.full)
        self.sha = own.fingerprint(self.sub)
        self.launch = Mock()

    def ui(self, *answers):
        ui = Mock()
        ui.file.side_effect = [self.movie, self.sub]
        ui.choice.side_effect = ["sub", "video"]
        ui.offset.return_value = 0
        ui.confirm.return_value = True
        ui.reference.side_effect = lambda *a: own.Dialogs.reference(ui, *a)
        ui.simple.askstring.side_effect = answers
        return ui

    def test_missing_word(self):
        self.sub.write_bytes(self.full.replace("Не ".encode(), b""))
        ui = self.ui(self.sha, "3")
        with self.assertRaises(own.IntakeError):
            own.run(ui, self.home, self.launch)
        self.launch.assert_not_called()
        ui.confirm.assert_not_called()
        self.assertFalse((self.home / "EnotVideo").exists())

    def test_dialog(self):
        ui = self.ui("g"*64, self.sha[:63], " "+self.sha+" ", "0", "-1", "３", "3.0", "9"*5000, "3")
        self.assertEqual(ui.reference("SRT"), (self.sha, 3))
        self.assertEqual(ui.info.call_count, 7)
        self.assertEqual(self.ui("", "").reference(), (None, None))

    def test_stop(self):
        for answers, error in [((None,), own.Cancelled), (("", None), own.Cancelled),
                               ((self.sha, "4"), own.IntakeError), (("0"*64, ""), own.IntakeError)]:
            ui = self.ui(*answers)
            with self.assertRaises(error):
                own.run(ui, self.home, self.launch)
            ui.confirm.assert_not_called()
        ui = self.ui(self.sha, "3")
        ui.confirm.return_value = False
        with self.assertRaises(own.Cancelled):
            own.run(ui, self.home, self.launch)
        self.assertFalse((self.home / "EnotVideo").exists())
        self.launch.assert_not_called()

    def test_binding(self):
        movie, opts, expected, _ = own.plan(self.ui(self.sha, "3"))
        opts.pop("srt_sha256")
        checkpoint = Mock()
        with self.assertRaisesRegex(own.IntakeError, "selection_changed"):
            own.build(movie, self.home, selected=expected, checkpoint=checkpoint, **opts)
        checkpoint.assert_not_called()

    def test_choices(self):
        for digest, total, note in [(self.sha.upper(), "3", "Число реплик подтверждено"),
                                    (self.sha, "", "SHA256 SRT совпал"),
                                    ("", "3", "Текст не проверен"),
                                    ("", "", "Полнота SRT не подтверждена")]:
            with self.subTest(note=note):
                if not digest:
                    self.sub.write_bytes(self.full.replace("Не ".encode(), b""))
                ui = self.ui(digest, total)
                page = own.run(ui, self.home, self.launch)
                ui.reference.assert_called_once_with("SRT")
                for message in (ui.confirm.call_args.args[0], ui.info.call_args.args[0]):
                    self.assertIn(note, message)
                    self.assertIn("Полнота речи", message)
                root = page.parents[1]
                ref = dict(reference_sha256=digest.lower() or None,
                           expected_count=int(total) if total else None) if digest or total else None
                self.assertEqual(json.loads((root/"receipt.json").read_bytes())["srt"]["reference"], ref)
                self.assertTrue(verify(root, self.movie, srt_sha256=digest or None,
                                       srt_count=int(total) if total else None))
