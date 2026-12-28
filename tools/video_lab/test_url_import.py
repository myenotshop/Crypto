import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import own
from media import IntakeError
from url_import import canonical_youtube, download, command_args

URL = "https://www.youtube.com/watch?v=AbCdEf123_-"
ID = "AbCdEf123_-"


class ImportTests(unittest.TestCase):
    def test_single_canonical(self):
        for value in (URL, "https://youtu.be/"+ID+"?t=20",
                      "https://m.youtube.com/watch?v="+ID+"&list=abc",
                      "https://www.youtube.com/shorts/"+ID, "https://youtube.com/live/"+ID):
            self.assertEqual(canonical_youtube(value), URL)

    def test_reject_unsafe(self):
        for value in ("file:///C:/x.mp4", "http://youtube.com/watch?v="+ID,
                      "https://youtube.com.evil.example/watch?v="+ID,
                      "https://youtube.com@evil.example/watch?v="+ID,
                      "https://user@youtube.com/watch?v="+ID,
                      "https://localhost/watch?v="+ID,
                      "https://www.youtube.com/playlist?list=X",
                      "https://youtu.be/"+ID+"/extra",
                      "https://www.youtube.com/watch?v="+ID+"&v=AAAABBBBCCC",
                      "https://www.youtube.com:443/watch?v="+ID,
                      "https://www.youtube.com/watch?v=invalid",
                      "--exec=x", "https://youtu.be/"+ID+"\nanything"):
            with self.subTest(value=value), self.assertRaises(IntakeError):
                canonical_youtube(value)

    def test_command(self):
        cmd = command_args(["yt-dlp"], URL, Path("a path"), 12345)
        self.assertEqual(cmd[-2:], ["--", URL])
        self.assertIn("--ignore-config", cmd)
        self.assertIn("--no-cookies-from-browser", cmd)
        self.assertIn("--abort-on-unavailable-fragments", cmd)
        self.assertIn("--no-playlist", cmd)
        self.assertEqual(cmd[cmd.index("--output")+1], str(Path("a path")/"source.%(ext)s"))

    def _run(self, root, files, fail=False):
        def runner(args, *, cwd, check, timeout, shell):
            self.assertFalse(shell)
            self.assertTrue(check)
            self.assertEqual(args[-1], URL)
            for filename, content in files.items():
                (cwd/filename).write_bytes(content)
            if fail:
                raise subprocess.CalledProcessError(1, args)
        with patch("url_import.shutil.disk_usage", return_value=type("Free", (), {"free": (10*1024**3)})()):
            return download(URL, root, execute=runner, downloader=lambda: ["test-downloader"])

    def test_success_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            movie = self._run(tmp, {"source.mp4": b"fake-content"})
            self.assertEqual(movie.read_bytes(), b"fake-content")
            receipt = json.loads((movie.parent/"source.json").read_text())
            self.assertEqual(receipt["url"], URL)
            self.assertEqual(receipt["sha256"], hashlib.sha256(movie.read_bytes()).hexdigest())
            self.assertFalse(receipt["original_bytes_verified"])
            self.assertFalse(receipt["all_audio_tracks_verified"])

    def test_failure_receipt_not_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(IntakeError):
                self._run(tmp, {"source.mp4.part": b"partial"}, fail=True)
            self.assertFalse(list(Path(tmp).rglob("source.json")))

    def test_fail_closed_partial(self):
        for files in ({}, {"source.mp4": b""}, {"source.mp4": b"123", "source.webm": b"456"},
                      {"source.mp4": b"123", "source.mp4.part": b"partial"},
                      {"source.mkv": b"123"}):
            with tempfile.TemporaryDirectory() as tmp, self.subTest(files=files):
                with self.assertRaises(IntakeError):
                    self._run(tmp, files)
                self.assertFalse(list(Path(tmp).rglob("source.json")))

    def test_low_disk(self):
        with tempfile.TemporaryDirectory() as tmp, patch("url_import.shutil.disk_usage",
             return_value=type("Free", (), {"free": 10})()):
            with self.assertRaises(IntakeError):
                download(URL, tmp, execute=lambda *a, **k: self.fail("network invoked"),
                         downloader=lambda: ["test-downloader"])

    def test_link_cancel_no_download(self):
        class UI:
            def source(self): return "youtube"
            def link(self): return URL
            def confirm(self, text): return False
        with tempfile.TemporaryDirectory() as tmp, patch("own.dependencies"), \
             patch("own.resolve_downloader", return_value=["test"]), \
             patch("own.download", side_effect=AssertionError("download called")):
            with self.assertRaises(own.Cancelled):
                own.run(UI(), tmp, lambda p: None)

    def test_file_mode_old_ui(self):
        class UI:
            def source(self): return "file"
        with tempfile.TemporaryDirectory() as tmp, patch("own.dependencies"), \
             patch("own.plan", side_effect=own.Cancelled) as plan, \
             patch("own.download", side_effect=AssertionError("download called")):
            with self.assertRaises(own.Cancelled):
                own.run(UI(), tmp, lambda p: None)
            plan.assert_called_once()

    def test_complete_pipeline_fake_download(self):
        class UI:
            def source(self): return "youtube"
            def link(self): return URL
            def confirm(self, text): return True
            def choice(self, title, modes): return "none"
            def info(self, text): pass
            def show_stamp(self, value): self.stamp = value
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            fixture = home/"fixture.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                "testsrc2=size=160x96:rate=5", "-t", "0.8", "-c:v", "libx264",
                "-pix_fmt", "yuv420p", str(fixture)], check=True)
            def fake_import(url, dest, downloader):
                def runner(args, *, cwd, check, timeout, shell):
                    (cwd/"source.mp4").write_bytes(fixture.read_bytes())
                return download(url, dest, execute=runner, downloader=downloader)
            ui = UI()
            with patch("own.resolve_downloader", return_value=["test"]), patch("own.download", side_effect=fake_import):
                page = own.run(ui, home, lambda p: None)
            self.assertTrue(page.is_file())
            self.assertTrue((page.parent.parent/"B/index.html").is_file())
            receipts = list(home.rglob("source.json"))
            self.assertEqual(len(receipts), 1)
            self.assertEqual(json.loads(receipts[0].read_text())["sha256"],
                             hashlib.sha256(fixture.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
