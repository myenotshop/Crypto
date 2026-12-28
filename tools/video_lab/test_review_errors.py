import errno
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import anchor_review as ar
from test_frame_changes import movie


class Errors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = Path(tmp.name)/"private.mp4"
        movie(cls.path)

    def check(self, result, code):
        self.assertEqual(set(result), {"state", "reason", "stage", "note"})
        self.assertEqual(result["state"], "unavailable")
        self.assertEqual(result["reason"], code)
        self.assertNotIn("private", json.dumps(result))

    def test_diagnostics(self):
        for err, code in [(ar.media.IntakeError("source_mismatch"), "changed"),
                          (ar.media.IntakeError("private"), "intake"),
                          (subprocess.TimeoutExpired("private", 1), "timeout"),
                          (MemoryError(), "memory")]:
            with self.subTest(code=code), patch.object(ar.media,"inspect_media",side_effect=err):
                self.check(ar.review(self.path), code)
        with patch.object(ar.tempfile, "TemporaryDirectory", side_effect=OSError(errno.ENOSPC,"private")):
            self.check(ar.review(self.path), "disk")

    def test_duration(self):
        with patch.object(ar.timing, "LIMIT", 1):
            self.check(ar.review(self.path), "limit")

    def test_deadline(self):
        timer = ar.timing.threading.Timer
        def shorten(seconds, callback):
            return timer(0 if seconds == 180 else seconds, callback)
        with patch.object(ar.timing.threading, "Timer", shorten):
            result = ar.review(self.path)
            self.check(result, "timeout")
            self.assertEqual(result["stage"], "lines")

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"private.mp4"
            path.write_bytes(b"private")
            proc = subprocess.run([sys.executable, "-B", ar.__file__, str(path)],
                                  capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(proc.stderr, b"")
            self.check(json.loads(proc.stdout), "intake")
