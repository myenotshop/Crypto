"""Synthetic media only. Compare decoded intake and MP4 presentation separately."""
import json
from fractions import Fraction as F
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import anchor_review as ar
from test_video_bounds import fixture, without_duration, add_frame


def sample(path, audio, shift=0, fragmented=False, crf=0):
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-itsoffset", str(shift),
        "-f", "lavfi", "-i", "color=gray:s=160x96:r=20:d=2",
        "-f", "lavfi", "-i", f"sine=r=48000:d={audio}",
        "-vf", "drawbox=x=16:y=16:w=4:h=4:c=white:t=fill:enable='gte(n,24)'",
        "-c:v", "libx264", "-crf", str(crf), "-bf", "0", "-threads", "1",
        "-c:a", "aac", *(["-movflags", "frag_keyframe+empty_moov"] if fragmented else []),
        str(path)], check=True, timeout=20)


def inspect(path, mode=add_frame):
    before = ar.media.fingerprint(path)
    with patch.object(ar.media.Track, "add", mode):
        info = ar.media.inspect_media(path)
        result = ar.review(path)
    if before != ar.media.fingerprint(path):
        raise AssertionError("input changed")
    json.dumps(result, allow_nan=False)
    return info, result


class ReviewClock(unittest.TestCase):
    def test_edges_and_thresholds(self):
        from types import SimpleNamespace
        info = dict(flags=[], timestamps="unknown", streams=[], edit_clock=None,
                    audio_minus_video_s=None, audio_end_minus_video_s=None)
        for lengths, expected in [
                ([151, 50, 50, 75, 50, 150, 50, 76], [0, 5, 7]),
                ([1000, 1000, 1001], [2]), ([40, 60, 40, 61], [3])]:
            start = F(1, 3)
            bounds = []
            for length in lengths:
                bounds.append((start, start + F(length, 1000)))
                start = bounds[-1][1]
            audio = SimpleNamespace(video_bounds=bounds, audio_begin=F(0), samples=48000,
                                    rate=48000, audio_edit={})
            clock = ar.clock_review(info, audio)
            self.assertEqual([h["frame"] for h in clock["holds"]], expected)
            self.assertIsNone(clock["intake"]["audio_end_minus_video_s"])
            if lengths[0] == 151:
                self.assertEqual([h["flag"] for h in clock["holds"]],
                                 ["possible_video_hold"] + ["possible_short_hold"]*2)

    @unittest.skipIf(ar.timing.np is None, "optional numpy")
    def test_spans(self):
        with tempfile.TemporaryDirectory() as root:
            for i, (audio, shift) in enumerate([(2, 0), (3.5, 0), (0.8, 0), (2, 0.3)]):
                path = Path(root) / f"частный-{i}.mp4"
                sample(path, audio, shift)
                info, out = inspect(path)
                self.assertNotIn("частный", json.dumps(out, ensure_ascii=False))
                clock = out["timing"]
                self.assertEqual(clock["holds"], [])
                for key in ("flags", "timestamps", "audio_minus_video_s",
                            "audio_end_minus_video_s", "edit_clock"):
                    self.assertEqual(clock["intake"][key], info[key])
                mp4 = clock["mp4"]
                self.assertEqual(mp4["audio_s"], [0, audio])
                self.assertEqual(mp4["video_s"], [shift, shift+2])
                self.assertEqual(mp4["audio_minus_video_s"], -shift)
                self.assertAlmostEqual(mp4["audio_end_minus_video_s"], audio-shift-2)
                self.assertEqual([r["first_s"] for r in out["anchor_trace"]["rows"]],
                                 [(round(shift*20)+i)/20 for i in range(40)])

    @unittest.skipIf(ar.timing.np is None, "optional numpy")
    def test_pause_and_refusal(self):
        with tempfile.TemporaryDirectory() as root:
            for b in (0, 2):
                path = Path(root) / f"{b}.mp4"
                ticks = [5*i-i%2+25*(i >= 21) for i in range(40)]
                frames, end = fixture(path, b, 100, ticks)
                self.assertEqual([f["pts"] for f in frames], [t*10 for t in ticks])
                for mode in (add_frame, without_duration):
                    info, out = inspect(path, mode)
                    if b:
                        self.assertEqual(out["state"], "unavailable")
                        self.assertIn(out["reason"], ("gap", "video_bounds", "warnings"))
                        self.assertNotIn("anchor_trace", out)
                        continue
                    clock = out["timing"]
                    self.assertEqual(clock["intake"]["flags"], info["flags"])
                    if mode is without_duration:
                        self.assertIsNone(clock["intake"]["audio_end_minus_video_s"])
                        self.assertIn("unknown_frame_duration", clock["intake"]["flags"])
                    self.assertEqual(clock["holds"], [dict(frame=20, first_s=1, end_s=1.29,
                                                          flag="possible_video_hold")])
                    self.assertEqual(clock["mp4"]["video_s"], [0, end/1000])
                    self.assertEqual([r["first_s"] for r in out["anchor_trace"]["rows"]],
                                     [t/100 for t in ticks])
            path = Path(root) / "fragmented.mp4"
            sample(path, 2, fragmented=True)
            _, out = inspect(path)
            self.assertEqual(out["reason"], "clock")
            self.assertNotIn("source_lines", out)
