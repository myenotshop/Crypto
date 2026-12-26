"""Independent clock, coverage and recovery cases for V03."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import speech
from test_integrity import make


def cue(start, stop, text="ні", number=1):
    return f"{number}\n00:00:0{start},000 --> 00:00:0{stop},000\n{text}\n\n".encode()


class Clock(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sub = self.root / "час.srt"
        self.sub.write_bytes(cue(2, 3))

    def test_delayed_picture(self):
        for ext in ("mp4", "webm"):
            path = make(self.root, "gap."+ext, "-f", "lavfi", "-i", "sine=d=7:r=48000",
                        "-vf", "setpts=PTS+1.5/TB", "-fps_mode", "passthrough")
            with self.assertRaisesRegex(speech.IntakeError, "caption_origin_required"):
                speech.prepare(path, self.root, captions=self.sub)
            for clock, expected in (("audio", 2), ("video", 3.5), ("container", 2), ("pts", 2)):
                _, data = speech.prepare(path, self.root, captions=self.sub, clock=clock)
                self.assertAlmostEqual(data["captions"]["rows"][0]["start_pts_s"], expected, delta=.02)
            self.sub.write_bytes(cue(0, 4))
            _, data = speech.prepare(path, self.root, captions=self.sub, clock="video")
            checks = data["review_by_track"]
            self.assertFalse(checks["video"])
            self.assertEqual(len(checks["audio"]), 2)
            for interval, target in zip(checks["audio"], [(0, 1.5), (5.5, 7)]):
                for key, value in zip(("from_pts_s", "to_pts_s"), target):
                    self.assertAlmostEqual(interval[key], value, delta=.03)
            self.sub.write_bytes(cue(2, 3))

    def test_flags(self):
        video = dict(first_pts_s=0, last_end_s=9, intervals=[dict(from_s=2, to_s=3)])
        data = speech.align(cue(0, 8)+cue(8, 9, number=2), ".srt", 0, video, None, 10)
        self.assertTrue({"manual_offset_unverified", "check_sparse_text", "video_discontinuity"}
                        <= set(data["rows"][0]["flags"]))
        self.assertNotIn("repeated_text", data["rows"][1]["flags"])
        self.assertEqual(speech.align(b"1\t0:02\tx", ".tsv", 0, video, None)["stamp_step_ms"], 1000)

    def test_unusable_output(self):
        path = make(self.root, "a.mp4", "-f", "lavfi", "-i", "sine=d=4")
        model, engine = self.root / "m.bin", self.root / "whisper-cli.exe"
        model.touch()
        engine.touch()
        real = speech.execute

        def stub(args, reason):
            if reason == "extract_failed":
                real(args, reason)
            elif raw is not None:
                Path(args[-1]+".srt").write_bytes(raw)

        for raw, status in [(None, "engine_output_missing"), (b"", "no_speech_reported"),
                            (cue(0, 1)+cue(1, 1, number=2), "invalid_engine_output"),
                            (cue(1, 2, ""), "invalid_engine_output")]:
            with patch("speech.execute", stub):
                folder, data = speech.prepare(path, self.root, model=model, cli=engine)
            self.assertEqual(data["asr"], status)
            self.assertIsNone(data["captions"])
            self.assertTrue(all(data["review_by_track"].values()))
            if raw is not None:
                self.assertEqual((folder / "speech.srt").read_bytes(), raw)
