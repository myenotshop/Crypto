"""Synthetic clocks only. Run from tools/video_lab with FFmpeg 7.1."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from media import Track, inspect_media
from review import build
from screen import analyse
from verify import verify


def fragment(path, rate, scale, shift):
    raw = b"".join(bytes([40+i])*4096 for i in range(12))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo",
                    "-pix_fmt", "gray", "-s", "64x64", "-r", str(rate), "-i", "-",
                    "-c:v", "libx264", "-qp", "0", "-bf", "0", "-video_track_timescale",
                    str(scale), "-movflags", "empty_moov+frag_every_frame", str(path)],
                   input=raw, timeout=30, check=True)
    data = bytearray(path.read_bytes())
    # Version 1 tfdt boxes in our generated file only.
    marker = bytes.fromhex("000000147466647401000000")
    if data.count(marker) != 12:
        raise AssertionError("unexpected fragment layout")
    pos = 0
    for i in range(12):
        pos = data.index(marker, pos) + len(marker)
        value = int.from_bytes(data[pos:pos+8], "big")
        if value != i*scale//rate:
            raise AssertionError("unexpected decode clock")
        if i >= 6:
            data[pos:pos+8] = (value+shift).to_bytes(8, "big")
    path.write_bytes(data)


def rows(root, name):
    return list(map(json.loads, (root/name).read_bytes().splitlines()))


class VideoTicks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_fragments(self):
        for scale, shift, boundary in [(25, 0, "continuous"), (25, 1, "gap"),
                                       (2500, 1, "continuous"), (2500, -1, "continuous"),
                                       (2500, -2, "overlap"), (2500, 2, "gap")]:
            with self.subTest(scale=scale, shift=shift):
                path = self.root/f"f{scale}_{shift}.mp4"
                fragment(path, 25, scale, shift)
                folder, report = analyse(path, self.root, budget=0)
                frames = rows(folder, "frames.jsonl")
                self.assertEqual(len(frames), 12)
                self.assertEqual(frames[6]["prior_end_delta_ticks"], shift)
                self.assertEqual(frames[6]["boundary"], boundary)
                video = report["media"]["streams"][0]
                self.assertEqual(video["gaps"], int(boundary == "gap"))
                self.assertEqual(video["overlaps"], int(boundary == "overlap"))
                events = [e for e in rows(folder, "events.jsonl") if e["cell"] == 0]
                expected = [11] if boundary == "continuous" else [5, 11]
                self.assertEqual([e["last"] for e in events], expected)
                if boundary != "continuous":
                    self.assertNotIn("near_anchor_peak", frames[6])
                    self.assertEqual(report["media"]["timestamps"], "discontinuous")
                if scale == 25 and shift == 1:
                    ready = build(path, self.root, budget=0)
                    verify(ready, path)
                    for side in ("A", "B"):
                        for name in ("frames.jsonl", "events.jsonl"):
                            self.assertEqual((ready/side/"screen"/name).read_bytes(),
                                             (folder/name).read_bytes())

    def test_unknown_repeat_and_audio(self):
        v = Track(dict(index=0, codec_type="video", time_base="1/25"))
        v.add(dict(pts=0, duration="N/A"))
        v.add(dict(pts=5, duration=1))
        self.assertFalse(v.intervals)
        self.assertIn("unknown_frame_duration", v.flags)
        v.add(dict(pts=5, duration=1))
        self.assertIn("non_increasing_pts", v.flags)
        a = Track(dict(index=1, codec_type="audio", time_base="1/1000", sample_rate=48000))
        for pts in [0, 2, 5]:
            a.add(dict(pts=pts, nb_samples=48))
        self.assertEqual(a.gaps, 1)
        self.assertEqual(a.intervals, [dict(kind="gap", from_s=.003, to_s=.005)])

    def test_variable_steps(self):
        for mode, rate, filt in [
                ("round", "30000/1001", "null"),
                ("switch", "50", "select='gte(n,70)+not(mod(n,2))'"),
                ("isolated", "50", "select='if(lt(n,70),not(mod(n,2)),not(eq(n,83)))'")]:
            path = self.root/(mode+".mp4")
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi",
                            "-i", f"testsrc2=s=96x64:r={rate}:d=2", "-vf", filt,
                            "-fps_mode", "vfr", "-c:v", "libx264", "-bf", "0",
                            "-video_track_timescale", "1000", str(path)], check=True, timeout=30)
            report = inspect_media(path)
            self.assertFalse(report["streams"][0]["intervals"])
            if mode == "round":
                self.assertEqual(report["timestamps"], "no_gap_detected")
            else:
                self.assertIn("variable_frame_duration", report["flags"])
                self.assertEqual(report["timestamps"], "unknown")
