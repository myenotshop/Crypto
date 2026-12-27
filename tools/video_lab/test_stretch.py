"""Independent 12 fps source, continuous audio, known missing instants."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import screen
from test_journal import js
from review import build, manifest
from media import IntakeError


def example(root, lost, ext="mp4"):
    movie = root / f"sample{lost}.{ext}"
    codec = (["-c:v", "libx264", "-bf", "0", "-c:a", "aac"] if ext == "mp4"
             else ["-c:v", "libvpx-vp9", "-c:a", "libopus"])
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi",
                    "-i", "testsrc2=s=128x72:r=12:d=4", "-f", "lavfi", "-i",
                    "sine=frequency=620:duration=4:sample_rate=48000",
                    "-vf", f"select='lt(n,12)+gte(n,{12+lost})'",
                    "-fps_mode", "vfr", *codec, str(movie)], check=True, timeout=30)
    return movie


def lesson(root, lost, ext="mp4"):
    sub = root/"speech.srt"
    sub.write_text("1\n00:00:00,500 --> 00:00:00,900\nBefore\n\n"
                   "2\n00:00:00,880 --> 00:00:01,003\nAcross\n\n"
                   "3\n00:00:01,001 --> 00:00:01,050\nInside\n\n"
                   "4\n00:00:03,100 --> 00:00:03,500\nAfter\n", encoding="utf8")
    ready = build(example(root, lost, ext), root, captions=sub, clock="pts")
    return ready


class Stretch(unittest.TestCase):
    def test_media(self):
        for lost, ext in [(0,"mp4"),(1,"mp4"),(2,"mp4"),(14,"mp4"),(2,"webm")]:
            with self.subTest(lost=lost, ext=ext), tempfile.TemporaryDirectory() as tmp:
                ready = lesson(Path(tmp), lost, ext)
                a = ready/"A"
                self.assertEqual(manifest(a), manifest(ready/"B"))
                data = json.loads((a/"speech/result.json").read_text(encoding="utf8"))
                m = data["media"]
                rows = data["captions"]["rows"]
                if ext == "webm":
                    self.assertIn("timestamp_gap", m["flags"])
                    self.assertIn("video_discontinuity", rows[2]["flags"])
                    continue
                self.assertEqual(m["timestamps"], "unknown" if lost else "no_gap_detected")
                if lost:
                    self.assertIn("possible_short_hold" if lost < 3 else "possible_video_hold", m["flags"])
                self.assertEqual(["possible_video_hold" in r["flags"] for r in rows],
                                 [False, bool(lost), bool(lost), False])
                self.assertFalse(m["screen_checked"])
                if shutil.which("node"):
                    js(a/"index.html", """
el("cues").children[2].onclick();
assert.equal(stretches.length, %d);
assert.equal(holds.length, %d);
assert.equal(el("coverage").textContent.includes("Растянутых кадров"), stretches.length>0);
assert.equal(el("cues").children[2].textContent.includes("растянутый кадр"), holds.length+stretches.length>0);
""" % (int(lost in (1, 2)), int(lost == 14)))

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(screen, "FRAME_TIMEOUT", 0):
            root = Path(tmp)
            with self.assertRaisesRegex(IntakeError, "screen_timeout"):
                build(example(root, 1), root)
            self.assertFalse(list(root.rglob("ready")))
