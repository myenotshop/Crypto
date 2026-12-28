"""Synthetic external SRT, no network or model. Run from tools/video_lab."""
import hashlib
import json
import unittest
from unittest.mock import patch

import review
import speech
import test_srt_integrity as base
import verify
from media import IntakeError

RAW = base.RAW
SHA = hashlib.sha256(RAW).hexdigest()


class Reference(unittest.TestCase):
    setUp = base.Integrity.setUp
    build = base.Integrity.build

    def test_prefixes(self):
        outcomes = [0, 0, 0, 0]
        complete = speech.parse(RAW, ".srt")
        for stop in range(1, len(RAW)):
            part = RAW[:stop]
            try:
                rows = speech.parse(part, ".srt")
            except ValueError:
                outcomes[0] += 1
                continue
            digest = hashlib.sha256(part).hexdigest()
            with self.assertRaises(IntakeError):
                speech.srt_reference(digest, len(rows), SHA)
            if len(rows) != 2:
                outcomes[1] += 1
                with self.assertRaises(IntakeError):
                    speech.srt_reference(digest, len(rows), expected=2)
            else:
                outcomes[2 + int(rows == complete)] += 1
                speech.srt_reference(digest, len(rows), expected=2)
        self.assertEqual(outcomes, [91, 20, 11, 1])

    def test_strict(self):
        for value in [True, False, 2.0, -1, 0, 1, "2"]:
            with self.assertRaises(IntakeError):
                speech.srt_reference(SHA, 2, SHA, value)
        for value in [True, "", SHA+"\n", "x"*64, SHA[:-1], "0"*64]:
            with self.assertRaises(IntakeError):
                speech.srt_reference(SHA, 2, value, 2)
        for name in [None, "demo.tsv"]:
            with self.assertRaisesRegex(IntakeError, "SRT"):
                speech.prepare(self.movie, self.work, captions=name, srt_sha256=SHA)
        with self.assertRaisesRegex(IntakeError, "TSV"):
            self.build(tsv_count=2, srt_count=2)

    def test_lost_line(self):
        self.sub.write_bytes(RAW.replace("Вход\r\n".encode(), b""))
        with self.assertRaisesRegex(IntakeError, "SHA256"):
            self.build(srt_sha256=SHA, srt_count=2)
        self.assertFalse(list(self.work.glob("*/ready")))
        ready = self.build(srt_count=2)
        self.assertTrue(verify.verify(ready, self.movie, srt_count=2))
        with self.assertRaises(IntakeError):
            verify.verify(ready, self.movie, srt_sha256=SHA)

    def test_recovery(self):
        def stop(point, pin):
            self.saved = point, pin
            raise InterruptedError
        with self.assertRaises(InterruptedError):
            self.build(srt_sha256=SHA.upper(), srt_count=2, checkpoint=stop)
        self.sub.write_bytes(RAW[:-2])
        with self.assertRaises(IntakeError):
            review.resume(*self.saved, self.movie, self.sub)
        self.sub.write_bytes(RAW)
        ready = review.resume(*self.saved, self.movie, self.sub)
        self.assertTrue(verify.verify(ready, self.movie, srt_sha256=SHA, srt_count=2))
        path = ready/"receipt.json"
        data = json.loads(path.read_bytes())
        self.assertEqual(data["srt"]["reference"], dict(expected_count=2, reference_sha256=SHA))
        for key, bad in [("reference_sha256", None), ("expected_count", 2.0), ("expected_count", 3)]:
            changed = json.loads(self.saved[0].read_bytes())
            changed["srt"]["reference"][key] = bad
            path.write_text(json.dumps(changed))
            with self.assertRaises(IntakeError):
                verify.verify(ready, self.movie)

    def test_swap_before_read(self):
        def swap(*args, **kwargs):
            self.sub.write_bytes(RAW[:-2])
            try:
                return speech.prepare(*args, **kwargs)
            finally:
                self.sub.write_bytes(RAW)
        with patch.object(review, "prepare", swap), self.assertRaises(IntakeError):
            self.build(srt_sha256=SHA)
        self.assertFalse(list(self.work.glob("*/ready")))

    def test_no_srt(self):
        ready = review.build(self.movie, self.work, budget=0)
        with self.assertRaises(IntakeError):
            verify.verify(ready, self.movie, srt_count=2)
