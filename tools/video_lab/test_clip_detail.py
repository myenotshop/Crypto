"""Synthetic local V55 checks. No downloads, no personal files."""
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import clip_timing as ct

np = ct.np


@unittest.skipIf(np is None, "needs NumPy")
class Detail(unittest.TestCase):
    def test_planes_edges_threshold(self):
        base = np.full((48, 32), 125, dtype="u1")
        for rect, change, expected in [
                ((0, slice(0, 9)), 24, (24, 0)),
                ((slice(23, 32), 31), -80, (80, 0)),
                ((31, slice(23, 32)), 20, (20, 0)),
                ((47, slice(27, 32)), -52, (0, 52))]:
            frame = base.copy()
            frame[rect] = 125 + change
            self.assertEqual(ct.detail_scores(base, frame, (32, 32)), expected)

    def test_no_pairs(self):
        self.assertEqual(ct.picture_detail([], [], [])["state"], "no_alignment")

    def test_size_and_error(self):
        pair = [SimpleNamespace(video_bounds=[(0, 1)])]*2
        with patch.object(ct, "detail_size", side_effect=[(16, 16), (18, 16)]):
            r = ct.picture_detail(["a", "b"], pair, [(0, 0)])
            self.assertEqual(r["reason"], "different_sizes")
            self.assertEqual(r["checked"], 0)
        with patch.object(ct, "detail_size", return_value=(16, 16)), \
                patch.object(ct.subprocess, "Popen", side_effect=OSError):
            r = ct.picture_detail(["a", "b"], pair, [(0, 0)])
            self.assertEqual(r["unchecked_pairs"], [(0, 0)])
            self.assertEqual(r["state"], "unavailable")


def scene():
    raw = np.full((96, 270, 320), 128, dtype="u1")
    rng = np.random.default_rng(55421)
    raw[:, :180] = rng.integers(40, 150, (96, 18, 32), dtype="u1").repeat(10, 1).repeat(10, 2)
    raw[:, 60:120, 40:180] = 90
    return raw


def marked(raw):
    out = raw.copy()
    out[10, 79, 55:155] += 80
    out[20, 79, 55:155] += 20
    out[30, 75:79, 70] += 150
    out[40, 180+37:180+44, 35:39] -= 60  # chroma only
    out[50, 76:84, 59:67] += 60
    out[60, 79, 55:155] -= 80
    return out


def encode(path, frames, crf):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p",
                    "-s", "320x180", "-r", "25", "-i", "pipe:0", "-f", "lavfi",
                    "-i", "anoisesrc=r=48000:d=3.84:s=555:a=0.1", "-c:a", "aac",
                    "-c:v", "libx264", "-threads", "1", "-crf", str(crf), str(path)],
                   input=frames.tobytes(), check=True, timeout=30)


@unittest.skipUnless(np is not None and shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "needs NumPy, FFmpeg with x264 and ffprobe")
class Stream(unittest.TestCase):
    def test_roundtrip_and_reorder(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = [Path(tmp)/name for name in ("a.mp4", "b.mp4")]
            raw = scene()
            encode(a, marked(raw), 18)
            encode(b, raw, 18)
            report = ct.compare(a, b)
            self.assertFalse(report["review_credit"])
            d = report["picture_detail"]
            hits = {x["clip_frame"] for x in d["changes"]}
            self.assertTrue({10, 40, 60} <= hits, d)
            self.assertFalse(d["high_background"])
            self.assertEqual(d["checked"], report["original_picture"]["anchor_frames"])
            pair = [SimpleNamespace(video_bounds=[(i/25, (i+1)/25) for i in range(96)])]*2
            r = ct.picture_detail([a, b], pair, [(10, 10), (11, 10), (12, 8), (13, 3)])
            self.assertEqual((r["state"], r["checked"], r["unchecked_pairs"]),
                             ("partial", 3, [(13, 3)]))
            self.assertTrue(r["high_background"])
            for count in (95, 97):
                bad = SimpleNamespace(video_bounds=pair[0].video_bounds+[(4, 5)])
                bad.video_bounds = bad.video_bounds[:count]
                r = ct.picture_detail([a, b], [bad, pair[1]], [(10, 10)])
                self.assertEqual((r["state"], r["checked"], r["changes"]), ("unavailable", 0, []))
