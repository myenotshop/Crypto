"""Synthetic screen events, no footage required."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
from anchor_review import review
from anchor_trace import trace


def movie(path, variant=0):
    data = np.full((36, 360, 400), 128, np.uint8)
    data[2:5, 60:130, 15:195] = 201
    data[6, 260:265, 7:14] = 127  # chroma only
    for i in range(7, 11):
        data[i, 30:46, i*5:i*5+12] = 16
    data[12:, :240:5] = 216
    data[24+variant, 103] = 30
    data[-1, 133] = 30
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "rawvideo",
                    "-pix_fmt", "yuv420p", "-s", "400x240", "-r", "24", "-i", "-",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1.5",
                    "-c:a", "aac", "-c:v", "libx264", "-threads", "1", "-crf", "0",
                    str(path)], input=data.tobytes(), timeout=25, check=True)


class FrameChanges(unittest.TestCase):
    def test_screen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "зона.mp4"
            movie(path)
            report = review(path)
        rows = report["anchor_trace"]["rows"]
        self.assertEqual(len(rows), 36)
        self.assertEqual(rows[1]["state"], "empty")
        self.assertEqual(rows[2]["previous_delta"]["y"], 12600)
        self.assertEqual(rows[3]["previous_delta"]["y"], 0)
        self.assertEqual(rows[3]["anchor_delta"]["y"], 12600)
        self.assertEqual(rows[5]["state"], "changed")
        self.assertEqual(rows[6]["previous_delta"], dict(y=0, u=35, v=0))
        for i in range(7, 11):
            self.assertGreater(rows[i]["previous_delta"]["y"], 0)
        self.assertEqual([r["frame"] for r in rows if r["edge"] is not None],
                         [e["frame"] for e in report["source_lines"]["edges"]])
        for i in (24, 35):
            self.assertEqual(rows[i]["state"], "overload")
            self.assertIsNotNone(rows[i]["edge"])
            self.assertEqual(rows[i]["previous_delta"]["y"], 400)
        self.assertAlmostEqual(rows[-1]["end_s"], 1.5)

    def test_no_bridge(self):
        source = dict(state="local_only", checked_transitions=2, edges=[],
                      breaks=[dict(frame=1)], busy=[dict(first=1, last=2)])
        rows = trace([(0,1),(2,3),(3,4),(4,5)], source, lambda i: bytes([i])*6,
                     (2,2), lambda *_: {})["rows"]
        self.assertIsNone(rows[1]["previous_delta"])
        self.assertIsNone(rows[2]["anchor_delta"])
        self.assertEqual(rows[2]["previous_delta"]["y"], 4)
        self.assertEqual(rows[3]["anchor"], 2)

    def test_replaced_between_passes(self):
        from contextlib import contextmanager
        from unittest.mock import patch
        import clip_timing
        real = clip_timing.detail_reader
        visits = []
        with tempfile.TemporaryDirectory() as tmp:
            a, b, saved = [Path(tmp)/(name+".mp4") for name in ("a","b","saved")]
            movie(a)
            movie(b, 3)
            expected = review(a)
            self.assertEqual(expected["state"], "local_only")

            @contextmanager
            def switched(path, *args):
                visits.append(path)
                swap = len(visits) == 2
                if swap:
                    a.rename(saved)
                    b.rename(a)
                try:
                    with real(path, *args) as read:
                        yield read
                finally:
                    if swap:
                        a.rename(b)
                        saved.rename(a)

            with patch.object(clip_timing, "detail_reader", switched):
                self.assertEqual(review(a), expected)
            self.assertEqual(len(visits), 2)
            self.assertFalse(any(path.exists() for path in visits))

    def test_still_then_flash(self):
        values = [3, 3, 3, 200, 3, 3]
        source = dict(state="local_only", checked_transitions=5, edges=[], breaks=[], busy=[])
        rows = trace([(i, i+1) for i in range(6)], source,
                     lambda i: bytes([values[i]])*4 + bytes(2),
                     (2,2), lambda *_: {})["rows"]
        self.assertEqual([r["state"] for r in rows],
                         ["reference","empty","empty","changed","changed","empty"])
