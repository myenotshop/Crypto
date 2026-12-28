import json
import subprocess
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import anchor_review as ar
import numpy as np


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = Path(tmp.name) / "Тест опоры.mp4"
        raw = np.full((30,270,320),128,"u1")
        raw[5:,40] = 180
        raw[11:14,:180:4] = 210
        raw[19,100] = 180
        raw[-1,130] = 180
        subprocess.run(["ffmpeg","-nostdin","-v","error","-f","rawvideo","-s","320x180",
                        "-pix_fmt","yuv420p","-r","25","-i","pipe:0","-f","lavfi","-i",
                        "anullsrc=r=48000:cl=mono","-t","1.2","-c:v","libx264","-crf","0",
                        "-threads","1","-c:a","aac",str(cls.path)],
                       input=raw.tobytes(),check=True,timeout=20)

    def test_real_decode(self):
        digest = ar.media.fingerprint(self.path)
        info = ar.media.inspect_media(self.path,expected_sha256=digest)
        bounds = ar.timing.decode(self.path,info).video_bounds
        before = ar.timing.source_lines(self.path,bounds)
        out = ar.review(self.path)
        self.assertEqual(out["state"],"local_only")
        self.assertEqual(out["source_lines"],before)
        self.assertEqual(ar.media.fingerprint(self.path),digest)
        rows = out["anchor_trace"]["rows"]
        self.assertEqual([r["frame"] for r in rows],list(range(30)))
        self.assertEqual([r["frame"] for r in rows if r["state"]=="overload"],[11,12,13])
        for i,y in [(19,100),(29,130)]:
            self.assertIn(y,[s["position"] for s in rows[i]["segments"]["long_lines"]])
        json.dumps(out,allow_nan=False)

    def test_late_failure(self):
        real = ar.timing.detail_reader
        ended = []
        @contextmanager
        def broken(*args):
            with real(*args) as read:
                yield read
            ended.append(True)
            if len(ended)==2:
                raise OSError("late decode failure")
        with patch.object(ar.timing,"detail_reader",broken):
            out = ar.review(self.path)
        self.assertEqual(len(ended),2)
        self.assertEqual(out["state"],"unavailable")
        self.assertNotIn("anchor_trace",out)

    def test_changed(self):
        real = ar.media.fingerprint
        original = ar.timing.segment_hints
        seen = []
        def locate(*args):
            seen.append(True)
            return original(*args)
        with patch.object(ar.timing,"segment_hints",locate), patch.object(
                ar.media,"fingerprint",lambda p:"0"*64 if seen else real(p)):
            out = ar.review(self.path)
        self.assertTrue(seen)
        self.assertEqual(out["state"],"unavailable")
        self.assertNotIn("anchor_trace",out)
