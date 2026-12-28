"""Run from tools/video_lab with Python and local ffmpeg/ffprobe."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import review
import verify
from media import IntakeError, fingerprint
from speech import parse

RAW = ("\ufeff1\r\n00:00:00,250 --> 00:00:00,951\r\nВход\r\n</script> & 😀\r\n\r\n"
       "2\r\n00:00:00,250 --> 00:00:00,251\r\nНет, отмена!\r\n").encode()


class Integrity(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.movie = self.work / "clip.mp4"
        self.sub = self.work / "text.srt"
        self.sub.write_bytes(RAW)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                        "-i", "testsrc2=size=128x96:rate=10:duration=2", "-c:v",
                        "libx264", "-bf", "0", str(self.movie)], check=True)

    def build(self, **kw):
        return review.build(self.movie, self.work, captions=self.sub, clock="video",
                            offset_ms=-15, budget=0, **kw)

    def test_before_manifest(self):
        page = review.page
        def faulty(folder, speech, screen):
            speech["captions"]["rows"].pop()
            return page(folder, speech, screen)
        with patch.object(review, "page", faulty), self.assertRaises(IntakeError):
            self.build()
        self.assertFalse(list(self.work.glob("*/ready")))

    def test_control(self):
        ready = self.build()
        self.assertTrue(verify.verify(ready, self.movie))
        pin = fingerprint(ready/"receipt.json")
        self.assertEqual(review.resume(ready.parent/"recover.json", pin,
                                       self.movie, self.sub), ready)
        single = self.work/"single"
        single.mkdir()
        shutil.copyfile(ready/"receipt.json", single/"receipt.json")
        shutil.copytree(ready/"B", single/"B")
        self.assertEqual(verify.verify_single(single, pin)[0], "B")
        for side in "AB":
            root = ready/side
            self.assertEqual((root/"speech/source.srt").read_bytes(), RAW)
            rows = json.loads((root/"speech/result.json").read_bytes())["captions"]["rows"]
            self.assertEqual(rows[1]["end_pts_s"], .236)
            self.assertEqual(rows[0]["text"], "Вход\n</script> & 😀")
        (ready/"B/index.html").write_text("bad")
        with self.assertRaisesRegex(IntakeError, "changed_B"):
            verify.verify(ready, self.movie)

    def test_resealed(self):
        ready = self.build()
        receipt = ready/"receipt.json"
        info = json.loads(receipt.read_bytes())
        for name, old, new in [("index.html", '"end_pts_s":0.236', '"end_pts_s":0.237'),
                               ("speech/result.json", "Нет, отмена!", "Да"),
                               ("speech/result.json", '"number": 1', '"number": true')]:
            with self.subTest(name=name, field=old):
                data = (ready/"A"/name).read_text(encoding="utf8")
                self.assertIn(old, data)
                for side in "AB":
                    (ready/side/name).write_text(data.replace(old, new), encoding="utf8")
                info["files"] = review.manifest(ready/"A")
                receipt.write_text(json.dumps(info))
                with self.assertRaises(IntakeError):
                    verify.verify(ready, self.movie)
                for side in "AB":
                    (ready/side/name).write_text(data, encoding="utf8")

    def test_prefix(self):
        short = RAW.split("отмена".encode())[0]
        self.assertEqual(parse(short, ".srt")[-1]["text"], "Нет, ")
        self.sub.write_bytes(short)
        self.assertTrue(verify.verify(self.build(), self.movie))

    def test_binding_and_legacy(self):
        ready = self.build()
        path = ready/"receipt.json"
        original = path.read_bytes()
        for block, key, value in [("srt", "clock", "pts"), ("srt", "offset_ms", 0),
                                  ("external_text", "sha256", "0"*64)]:
            changed = json.loads(original)
            changed[block][key] = value
            path.write_text(json.dumps(changed))
            with self.assertRaises(IntakeError):
                verify.verify(ready, self.movie)
        legacy = json.loads(original)
        del legacy["srt"]
        path.write_text(json.dumps(legacy))
        self.assertTrue(verify.verify(ready, self.movie))

    def test_interrupted(self):
        def interrupt(point, pin):
            self.saved = point, pin
            raise InterruptedError
        with self.assertRaises(InterruptedError):
            self.build(checkpoint=interrupt)
        ready = review.resume(*self.saved, self.movie, self.sub)
        self.assertTrue(verify.verify(ready, self.movie))

    def test_tsv(self):
        self.sub = self.work/"text.tsv"
        self.sub.write_bytes(b"1\t0:00\tTest\n")
        self.assertTrue(verify.verify(self.build(), self.movie, self.sub))

    def test_no_text(self):
        ready = review.build(self.movie, self.work, budget=0)
        self.assertTrue(verify.verify(ready, self.movie))
