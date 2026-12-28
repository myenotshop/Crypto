"""No external media, model, or service required."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import wave

import speech
from media import IntakeError, fingerprint
from test_integrity import make

SRT = ("1\r\n00:00:00,010 --> 00:00:00,250\r\n0,705\r\n\r\n"
       "2\r\n00:00:00,010 --> 00:00:00,300\r\nні,\r\n0,750\r\n\r\n"
       "3\r\n00:00:01,100 --> 00:00:01,500\r\nприклад\r\n").encode()
TSV = "1\t0:00\t0,705\n2\t0:00\tні, 0,750\n3\t0:02\tкінець\n".encode()


class SpeechTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def sound(self, ext="mp4", delay=0):
        signal = ("aevalsrc='sin(2*PI*700*t)*(between(t,0.5,0.6)+"
                  "between(t,3.5,3.6))':s=48000:d=4")
        return make(self.root, "a."+ext, "-itsoffset", str(delay), "-f", "lavfi",
                    "-i", signal, "-af", "aselect='lt(t,1)+gte(t,2)'", "-c:a",
                    "aac" if ext == "mp4" else "libopus")

    def test_pulses(self):
        for ext in ("webm", "mp4"):
            with self.subTest(ext=ext):
                path = self.sound(ext)
                folder, r = speech.prepare(path, self.root)
                self.assertEqual(r["asr"], "model_missing")
                self.assertTrue(r["sound"]["gap_fill_requested"])
                self.assertAlmostEqual(r["sound"]["duration_s"], 4, delta=.025)
                with wave.open(str(folder / "sound.wav")) as f:
                    values = [abs(x[0]) for x in struct.iter_unpack("<h", f.readframes(f.getnframes()))]
                for start in (.5, 3.5):
                    i = int((start-.1)*16000)
                    first = next(j for j in range(i, len(values)) if values[j] > 4000)
                    self.assertAlmostEqual(first/16000, start, delta=.004)
                self.assertLess(max(values[20000:28000]), 100)
                self.assertLess(max(values[40000:41500]), 100)

    def test_repeat(self):
        path = self.sound()
        digest = fingerprint(path)
        sub = self.root / "число.srt"
        sub.write_bytes(SRT)
        a, r = speech.prepare(path, self.root, captions=sub, clock="video", offset_ms=-20)
        b, other = speech.prepare(path, self.root, captions=sub, clock="video", offset_ms=-20)
        self.assertNotEqual(a, b)
        self.assertEqual(r, other)
        self.assertEqual(json.loads((b / "result.json").read_bytes()), r)
        self.assertEqual((a / "source.srt").read_bytes(), SRT)
        self.assertEqual(digest, fingerprint(path))
        rows = r["captions"]["rows"]
        self.assertEqual(rows[1]["text"], "ні,\n0,750")
        self.assertEqual(rows[0]["start_ms"], 10)
        self.assertEqual(rows[0]["video_s"], -.01)
        self.assertIn("outside_video", rows[0]["flags"])
        self.assertIn("same_start", rows[1]["flags"])
        self.assertIn("audio_discontinuity", rows[2]["flags"])
        self.assertEqual([x["kind"] for x in r["captions"]["review"]], ["no_caption", "tail"])

    def test_no_sound(self):
        path = make(self.root, "a.mp4", "-c:v", "mpeg4")
        folder, r = speech.prepare(path, self.root)
        self.assertEqual(r["asr"], "no_audio")
        self.assertFalse((folder / "sound.wav").exists())
        sub = self.root / "t.tsv"
        sub.write_bytes(TSV)
        _, r = speech.prepare(path, self.root, captions=sub, clock="video")
        self.assertEqual(r["media"]["audio"], "absent")
        data = r["captions"]
        self.assertEqual(len(data["rows"]), 3)
        self.assertIsNone(data["rows"][-1]["end_pts_s"])
        self.assertEqual(data["review"][-1]["kind"], "tail_unknown")
        self.assertIn("no_audio", data["rows"][0]["flags"])
        self.assertIsNone(r["external_timing"]["origins_pts_s"]["audio"])
        self.assertTrue(all("external_timing_unverified" in row["flags"] for row in data["rows"]))

    def test_missing_weights(self):
        _, r = speech.prepare(self.sound(), self.root, model=self.root / "absent.bin",
                              cli=self.root / "whisper-cli")
        self.assertEqual(r["asr"], "engine_or_model_missing")
        self.assertIsNone(r["captions"])

    def test_local_adapter_contract_only(self):
        path = self.sound(delay=.4)
        model, engine = self.root / "model.bin", self.root / "whisper-cli.exe"
        model.touch()
        engine.touch()
        real = speech.execute

        def stub(args, reason):
            if reason == "extract_failed":
                return real(args, reason)
            self.assertEqual(args[0], str(engine))
            self.assertEqual(args[2], str(model))
            Path(args[-1]+".srt").write_bytes(SRT)

        with patch("speech.execute", stub):
            _, r = speech.prepare(path, self.root, model=model, cli=engine)
        self.assertAlmostEqual(r["sound"]["origin_pts_s"], .4, delta=.03)
        self.assertAlmostEqual(r["captions"]["rows"][0]["video_s"],
                               r["media"]["audio_minus_video_s"]+.01)
        self.assertFalse(r["captions"]["speech_verified"])
        self.assertNotIn("external_timing", r)
        self.assertFalse(any("external_timing_unverified" in row["flags"] for row in r["captions"]["rows"]))

    def test_video_clock(self):
        video = dict(first_pts_s=2.5, last_end_s=6.5)
        data = speech.align(SRT, ".srt", 2.5, video, None, 230)
        self.assertAlmostEqual(data["rows"][0]["start_pts_s"], 2.74)
        self.assertAlmostEqual(data["rows"][0]["video_s"], .24)
        self.assertIn("overlap", data["rows"][1]["flags"])
        self.assertEqual(data["review"][0]["from_pts_s"], 2.5)

    def test_invalid(self):
        for raw in (b"", SRT.replace(b"2\r", b"3\r"), SRT.replace(b"250", b"001"),
                    SRT.replace(b",010", b".010"), SRT.replace(b"\r\n\r\n", b"\r\n")):
            with self.assertRaises(IntakeError):
                speech.parse(raw, ".srt")
        with self.assertRaises(IntakeError):
            speech.local("//server/share/a.srt", (".srt",))
        with self.assertRaises(IntakeError):
            speech.prepare("x", self.root, model="x", captions="x")

    def test_bad_pcm(self):
        audio = dict(index=1, first_pts_s=0, last_end_s=2, flags=[], overlaps=0)
        path = self.root / "short.wav"
        with wave.open(str(path), "wb") as f:
            f.setparams((1, 2, 16000, 0, "NONE", ""))
            f.writeframes(bytes(32000))
        with patch("speech.execute"), self.assertRaisesRegex(IntakeError, "wav_duration"):
            speech.extract(None, audio, path)
