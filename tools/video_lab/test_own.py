"""V07. Synthetic media, no UI, ASR executable or browser launched."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import own
from pilot import fixture
from verify import verify


class Own(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="Мої уроки & 100% (1)! ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sub = self.root / "другой урок.srt"
        self.sub.write_text("1\n00:00:00,300 --> 00:00:00,700\nНе та фраза\n", encoding="utf8")
        self.launch = Mock()

    def ui(self, video, mode="sub", clock="video"):
        ui = Mock()
        ui.file.side_effect = [video, self.sub]
        ui.choice.side_effect = [mode, clock]
        ui.reference.return_value = (None, None)
        ui.offset.return_value = 0
        ui.confirm.return_value = True
        return ui

    def test_unrelated_and_restart(self):
        movie = fixture(self.root, "reference.mp4").rename(self.root / "Мій урок & 100%! (2).MP4")
        other = fixture(self.root, "edge.webm")
        original = own.fingerprint(movie)
        pages = []
        for src, mode in [(movie, "sub"), (other, "none"), (movie, "none")]:
            ui = self.ui(src, mode)
            page = own.run(ui, self.root, self.launch)
            pages.append(page)
            self.launch.assert_called_with(str(page))
            self.assertTrue(verify(page.parents[1], src))
            msg = ui.confirm.call_args.args[0]
            self.assertIn(own.fingerprint(src)[:12], msg)
            data = json.loads((page.parent / "speech/result.json").read_bytes())
            self.assertEqual(data["media"]["sha256"], own.fingerprint(src))
            if mode == "sub":
                self.assertIn(self.sub.name, msg)
                self.assertEqual(data["captions"]["rows"][0]["flags"], ["external_timing_unverified"])
                self.assertIn("Начало WAV этой подготовки", ui.choice.call_args.args[1]["audio"])
                self.assertFalse(data["external_timing"]["verified"])
                self.assertIn("Соответствие текста звуку не проверено", page.read_text(encoding="utf8"))
            else:
                self.assertIsNone(data["captions"])
                self.assertEqual(data["asr"], "no_audio" if src == other else "model_missing")
        self.assertEqual(len(set(pages)), 3)
        self.assertEqual(own.fingerprint(movie), original)
        with patch("own.check_contents", side_effect=own.IntakeError("changed_B")):
            with self.assertRaisesRegex(own.IntakeError, "changed_B"):
                own.run(self.ui(movie), self.root, self.launch)
        self.assertEqual(self.launch.call_count, 3)
        self.assertEqual(len(list(self.root.rglob("ready"))), 3)

    def test_cancel(self):
        movie = fixture(self.root, "edge.webm")
        report = own.inspect_media(movie)
        with patch("own.inspect_media", return_value=report):
            for files, modes, offset in [([""], [], 0), ([movie], [None], 0),
                    ([movie, ""], ["sub"], 0), ([movie, self.sub], ["sub", None], 0),
                    ([movie, self.sub], ["sub", "video"], None), ([movie], ["none"], 0)]:
                ui = self.ui(movie)
                ui.file.side_effect, ui.choice.side_effect = files, modes
                ui.offset.return_value = offset
                ui.confirm.return_value = False
                with self.assertRaises(own.Cancelled):
                    own.run(ui, self.root, self.launch)
        self.assertFalse((self.root / "EnotVideo").exists())
        self.launch.assert_not_called()

    def test_dependencies(self):
        for name in ("ffmpeg", "ffprobe"):
            with patch("own.shutil.which", side_effect=lambda k: k != name):
                with self.assertRaisesRegex(own.IntakeError, name):
                    own.run(Mock(), self.root, self.launch)
        self.launch.assert_not_called()

    def test_bad_input(self):
        movie = fixture(self.root, "edge.webm")
        report = own.inspect_media(movie)
        raw = self.sub.read_bytes()
        with patch("own.inspect_media", return_value=report):
            for bad in [raw.decode().encode("cp1251"), b"0"+raw[1:], raw.replace(b"00,700", b"08,700")]:
                self.sub.write_bytes(bad)
                with self.assertRaises(own.IntakeError):
                    own.run(self.ui(movie), self.root, self.launch)
            self.sub.write_bytes(raw)
            with patch("own.shutil.disk_usage", return_value=Mock(free=1)):
                with self.assertRaisesRegex(own.IntakeError, "места"):
                    own.run(self.ui(movie), self.root, self.launch)
            ui = self.ui(movie)
            ui.confirm.side_effect = lambda _: self.sub.write_bytes(b"changed")
            with self.assertRaisesRegex(own.IntakeError, "изменился"):
                own.run(ui, self.root, self.launch)
        self.launch.assert_not_called()
        self.assertFalse((self.root / "EnotVideo").exists())
