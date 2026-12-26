"""Independent lossless fixtures: one noisy tile, a ramp and a late marker."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import screen


def scene(root, ext="mp4", flash=True):
    raw = bytearray()
    for i in range(60):
        img = bytearray([20])*64**2
        img[0] = 235 if flash and i % 2 else 20
        img[30*64+30] = 20 + i*2
        if i == 54:
            img[62*64+60] = 250
        raw.extend(img)
    path = root / ("tiles."+ext)
    opts = (["-c:v", "libx264", "-qp", "0"] if ext == "mp4" else
            ["-c:v", "libvpx-vp9", "-lossless", "1"])
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo",
                    "-pix_fmt", "gray", "-s", "64x64", "-r", "30", "-i", "-",
                    *opts, str(path)], input=raw, check=True, timeout=30)
    return path


def read(path, **kw):
    root, data = screen.analyse(path, path.parent, **kw)
    rows = list(map(json.loads, (root / "frames.jsonl").read_bytes().splitlines()))
    return root, data, rows


class Regions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_late(self):
        root, data, rows = read(scene(self.root), budget=4000)
        self.assertEqual(rows[54]["status"], "candidate")
        self.assertGreater(data["incomplete_pairs"], 0)
        self.assertLessEqual(data["png_bytes"], 4000)
        self.assertEqual(sum(p.stat().st_size for p in root.glob("*.png")), data["png_bytes"])
        self.assertEqual(set(x[0] for x in rows[54]["cells"]), {0, 5, 15})
        self.assertEqual(len(rows), 60)
        for r in rows[1:]:
            self.assertEqual(bool(r["before"]), bool(r["after"]))
            if r["before"]:
                self.assertTrue(all((root/r[k]).is_file() for k in ("before", "after")))
        events = list(map(json.loads, (root/"events.jsonl").read_bytes().splitlines()))
        self.assertIn((15, 53, 55), [(e["cell"], e["before"], e["last"]) for e in events])

    def test_ramp_and_rounding(self):
        path = scene(self.root, "webm", False)
        for backend in (screen.np, None):
            with patch.object(screen, "np", backend):
                _, data, rows = read(path, threshold=30)
                self.assertTrue(any(r["status"] == "candidate" for r in rows[1:50]))
                self.assertFalse(any(r.get("boundary") == "gap" for r in rows))
                self.assertTrue(any(r["status"] == "below_threshold" for r in rows))
