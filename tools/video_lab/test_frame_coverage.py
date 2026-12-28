"""Frame coverage at edit boundaries. Only generated, numbered YUV clips."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import anchor_review as ar


def ff(*args, data=None):
    return subprocess.run(["ffmpeg", "-v", "error", "-nostdin", *map(str, args)],
                          check=True, input=data, stdout=subprocess.PIPE, timeout=30).stdout


def generate(path, rate=25, count=30, filt="null", g=1):
    frames = b"".join(bytes([30+i])*(160*96) + bytes([128])*(160*48) for i in range(count))
    ff("-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "160x96", "-r", rate, "-i", "pipe:0",
       "-f", "lavfi", "-i", f"sine=r=48000:d={count/rate+0.25}", "-vf", filt, "-fps_mode", "vfr",
       "-c:v", "libx264", "-g", g, "-bf", 0, "-crf", 0, "-threads", 1, "-c:a", "aac", path,
       data=frames)


class Coverage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)/"base.mp4"
        generate(self.base)

    def checked(self, path, ids):
        digest = hashlib.sha256(path.read_bytes()).digest()
        raw = ff("-i", path, "-map", "0:v", "-fps_mode", "passthrough",
                 "-pix_fmt", "yuv420p", "-f", "rawvideo", "-")
        self.assertEqual([x-30 for x in raw[::160*144]], list(ids))
        out = ar.review(path)
        self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), digest)
        self.assertEqual(out["state"], "local_only", out.get("note"))
        json.dumps(out, allow_nan=False)
        c = out["coverage"]
        self.assertEqual(c["rows"], len(ids))
        self.assertEqual(c["decoded_frames"], len(ids))
        self.assertEqual([r["frame"] for r in out["anchor_trace"]["rows"]], list(range(len(ids))))
        self.assertIn(c["note"], out["note"])
        return c

    def test_start(self):
        for start, first, overlap in [("0.20", 5, 0), ("0.21", 6, .03), ("0.23", 6, .01)]:
            with self.subTest(start=start):
                path = self.base.with_name(start+".mp4")
                ff("-ss", start, "-i", self.base, "-t", "0.8", "-c", "copy", path)
                c = self.checked(path, range(first, first+20))
                self.assertEqual(c["declared_frames"], first+15)
                self.assertEqual(c["stored_samples"], first+15)
                self.assertEqual(c["excluded_start"], first-5)
                self.assertEqual(c["excluded_start_overlap_s"], overlap)
                self.assertEqual(c["state"], "review" if overlap else "counts_match")
                self.assertEqual("пересекает" in c["note"], bool(overlap))

    def test_end(self):
        path = self.base.with_name("end.mp4")
        generate(path, 20, 32, "setpts='PTS+5*gte(N,12)'", 50)
        c = self.checked(path, range(31))
        self.assertEqual((c["declared_frames"], c["excluded_end"]), (32, 1))
        self.assertEqual(c["state"], "review")
        self.assertIn("в конце 1", c["note"])

    def test_unknown(self):
        report = ar.media.Track.report

        def absent(track):
            if not track.audio:
                track.info["nb_frames"] = "N/A"
            return report(track)

        with patch.object(ar.media.Track, "report", absent):
            c = self.checked(self.base, range(30))
        self.assertEqual(c["state"], "review")
        self.assertIsNone(c["declared_frames"])
        self.assertIn("неизвестно", c["note"])

    def test_missing_row(self):
        with patch.object(ar, "trace", return_value={"rows": []}):
            self.assertEqual(ar.review(self.base)["reason"], "trace")
