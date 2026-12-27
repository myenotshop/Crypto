"""Local interruption and publication boundaries. No personal files."""
import errno
from pathlib import Path
import subprocess
import tempfile
import sys
import unittest
from unittest.mock import patch

from media import IntakeError, fingerprint
from review import build, resume
from verify import verify


class Recovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.movie = self.root / "short.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi",
                        "-i", "color=s=64x64:r=8:d=1.5", "-c:v", "libx264", str(self.movie)],
                       check=True, timeout=30)

    def test_interruption(self):
        old = build(self.movie, self.root)
        journal = old.parent / "journal.json"
        journal.write_bytes(b'{"old":true}')
        saved = [fingerprint(p) for p in (journal, old/"A/index.html", old/"receipt.json")]
        folder = self.root / "new"
        folder.mkdir()
        text = self.root / "input.tsv"
        text.write_bytes(b"1\t0:00\tStart\n2\t0:01\tEnd\n")
        with patch("review.shutil.copytree", side_effect=OSError(errno.ENOSPC, "full")):
            with self.assertRaises(OSError):
                build(self.movie, folder, captions=text, clock="video")
        point, = folder.glob("review-*/recover.json")
        root = point.parent
        pin = fingerprint(point)
        args = point, pin, self.movie, text
        with self.assertRaisesRegex(IntakeError, "untrusted_checkpoint"):
            resume(point, "0"*64, self.movie, text)
        for target, reason in [(self.movie, "wrong_source"), (text, "caption_changed"),
                               (root/"pending/A/index.html", "checkpoint_A_changed"),
                               (point, "untrusted_checkpoint")]:
            original = target.read_bytes()
            target.write_bytes(original[:-1]+bytes([original[-1]^1]))
            with self.assertRaisesRegex(IntakeError, reason):
                resume(*args)
            target.write_bytes(original)
        with patch("review.shutil.disk_usage") as usage:
            usage.return_value.free = 0
            with self.assertRaisesRegex(IntakeError, "места"):
                resume(*args)
        with patch("review.shutil.copytree", side_effect=OSError(errno.ENOSPC, "full")):
            with self.assertRaises(OSError):
                resume(*args)
        self.assertFalse((root/"ready").exists())
        with patch("review.prepare", side_effect=AssertionError), patch("review.analyse", side_effect=AssertionError):
            ready = resume(*args)
            self.assertEqual(ready, resume(*args))
        cli = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("recover.py")),
                             str(point), str(self.movie), "--captions", str(text), "--sha256", pin],
                             capture_output=True, check=True, timeout=30)
        self.assertIn(pin.encode(), cli.stdout)
        verify(ready, self.movie, text)
        self.assertEqual(fingerprint(ready/"receipt.json"), pin)
        self.assertEqual(fingerprint(root/"pending/A/index.html"), fingerprint(ready/"B/index.html"))
        self.assertEqual(saved, [fingerprint(p) for p in (journal, old/"A/index.html", old/"receipt.json")])
        (ready/"B/index.html").write_bytes(b"changed")
        with self.assertRaisesRegex(IntakeError, "B/index.html · блок данных"):
            resume(*args)
        self.assertEqual((ready/"B/index.html").read_bytes(), b"changed")

    def test_final_check(self):
        def corrupt(stage):
            (stage/"B/index.html").write_bytes(b"tampered")
        with self.assertRaisesRegex(IntakeError, "changed_B"):
            build(self.movie, self.root, before_publish=corrupt)
        self.assertFalse(list(self.root.glob("review-*/ready")))
        point, = self.root.glob("review-*/recover.json")
        ready = resume(point, fingerprint(point), self.movie)
        verify(ready, self.movie)
