"""Known silent sequence. Frame index is zero based."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import screen
from test_integrity import decoded


def movie(root, ext, gap=False):
    path = root / ("silent."+ext)
    # Pointer appears, moves one pixel and disappears. Then a line and a 2x chart.
    frames = bytearray()
    for n in range(16):
        scale = 2 if n >= 11 else 1
        for y in range(64):
            for x in range(96):
                level = 100 if (x//scale + y//scale) % 21 < 2 else 20
                if n in (2, 3) and x == 40+n and y == 30:
                    level = 255
                if n >= 7 and y == 17 and x < 65:
                    level = 180
                frames.append(level)
    codec = (["-c:v", "libx264", "-qp", "0", "-bf", "0"] if ext == "mp4" else
             ["-c:v", "libvpx-vp9", "-lossless", "1"])
    vf = ["-vf", "setpts=PTS+gte(N\\,8)*4+8"] if gap else []
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "gray",
                    "-video_size", "96x64", "-framerate", "8", "-i", "-", *vf,
                    "-fps_mode", "passthrough", *codec, str(path)], input=frames, check=True, timeout=30)
    return path


class Screen(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_events(self):
        for ext in ("mp4", "webm"):
            path = movie(self.root, ext)
            folder, data = screen.analyse(path, self.root)
            rows = [json.loads(line) for line in (folder / "frames.jsonl").read_bytes().splitlines()]
            self.assertEqual([r["from_s"] for r in rows], [i/8 for i in range(16)])
            self.assertEqual(data["media"]["audio"], "absent")
            self.assertFalse(data["screen_checked"])
            self.assertEqual([r["index"] for r in rows if r["status"] == "candidate"], [2, 3, 4, 7, 11])
            self.assertEqual(data["incomplete_pairs"], 0)
            raw = decoded(path, "-pix_fmt", "rgb24", "-f", "rawvideo")
            stride = 96*64*3
            for i in [2, 3, 4, 7, 11]:
                for field, index in (("before", i-1), ("after", i)):
                    evidence = decoded(folder / rows[i][field], "-pix_fmt", "rgb24", "-f", "rawvideo")
                    self.assertEqual(evidence, raw[index*stride:(index+1)*stride])

    def test_budget_and_clock(self):
        path = movie(self.root, "webm", True)
        folder, data = screen.analyse(path, self.root, budget=0)
        rows = [json.loads(line) for line in (folder / "frames.jsonl").read_bytes().splitlines()]
        self.assertEqual(data["incomplete_pairs"], 5)
        self.assertEqual(rows[0]["from_s"], 1)
        self.assertEqual(rows[8]["from_s"], 2.5)
        self.assertEqual(rows[8]["since_previous_s"], .625)
        self.assertIn(rows[8]["boundary"], ("gap", "unknown"))
        if rows[8]["boundary"] == "unknown":
            self.assertIsNone(rows[7]["to_s"])
        self.assertEqual(len(rows), 16)
        self.assertFalse(list(folder.glob("*.png")))

    def test_low_contrast(self):
        for backend in (screen.np, None):
            with patch.object(screen, "np", backend):
                self.assertEqual(screen.peak(bytes([0, 0, 255]), bytes([0, 6, 255])), 6)
                self.assertEqual(screen.peak(bytes([255]), bytes([0])), 255)

    def test_compressed(self):
        original = movie(self.root, "mp4")
        expected = {2, 3, 4, 7, 11}
        for crf in (23, 35):
            target = self.root / f"compressed-{crf}.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", "-i", str(original),
                            "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", str(crf),
                            str(target)], check=True, timeout=30)
            folder, data = screen.analyse(target, self.root)
            rows = (folder / "frames.jsonl").read_text(encoding="utf8").splitlines()
            selected = {r["index"] for r in map(json.loads, rows) if r["status"] == "candidate"}
            print(f"CRF {crf}: missed={sorted(expected-selected)}, extra={sorted(selected-expected)}, "
                  f"PNG bytes={data['png_bytes']}")
            self.assertFalse(expected-selected)
