"""V19 trust and copy boundaries. Synthetic file, no desktop."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import own
import recover
import review
from media import IntakeError, fingerprint
from pilot import fixture


class Restart(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Обрыв ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.movie = fixture(self.home, "reference.mp4")
        self.ui = Mock()
        self.ui.file.return_value = self.movie
        self.ui.choice.return_value = "none"
        self.ui.confirm.return_value = True
        with patch("review.reserve", side_effect=OSError("test-full")):
            with self.assertRaises(OSError):
                own.run(self.ui, self.home, Mock())
        self.point, = self.home.rglob("recover.json")
        self.a = self.point.parent/"pending/A"
        self.pin = fingerprint(self.point)

    def test_internal(self):
        log = self.a/"screen/events.jsonl"
        log.write_bytes(log.read_bytes()+b"{}\n")
        meta = json.loads(self.point.read_bytes())
        meta["files"]["screen/events.jsonl"] = fingerprint(log)
        self.point.write_text(json.dumps(meta), encoding="utf8")
        with self.assertRaisesRegex(IntakeError, "untrusted_checkpoint"):
            review.resume(self.point, self.pin, self.movie)
        with self.assertRaisesRegex(IntakeError, "evidence_changed"):
            review.resume(self.point, fingerprint(self.point), self.movie)
        self.assertFalse(list(self.home.rglob("retry-*")))

    def test_dialog(self):
        stamp, = (self.home/"EnotVideoPins").glob("*.sha256")
        self.assertEqual(stamp.read_text().strip(), self.pin)
        extra = self.a/"empty"
        extra.mkdir()
        with self.assertRaises(IntakeError):
            review.resume(self.point, self.pin, self.movie)
        self.assertFalse(list(self.home.rglob("retry-*")))
        extra.rmdir()
        self.ui.file.side_effect = [self.point, stamp, self.movie]*2
        self.ui.choice.return_value = "none"
        ready = recover.dialog(self.ui)
        self.assertEqual(recover.dialog(self.ui), ready)
        self.assertEqual(fingerprint(ready/"receipt.json"), self.pin)
        self.assertEqual((ready/"B/index.html").read_bytes(), (self.a/"index.html").read_bytes())
