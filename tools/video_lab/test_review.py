"""Only generated material. No GUI, network, or external model required."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from media import IntakeError
from review import build, manifest
from verify import verify
from test_integrity import make
from test_screen import movie


class Review(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_twins(self):
        path = movie(self.root, "webm", True)
        path = path.rename(self.root / "тест & '#.webm")
        captions = self.root / "1 & 2.srt"
        payload = '</script><img src=x onerror="alert(1)"> Не 15, а 50'
        captions.write_bytes(f"1\n00:00:00,250 --> 00:00:00,375\n{payload}\n".encode())
        ready = build(path, self.root, captions=captions, clock="video")
        a, b = ready / "A", ready / "B"
        files = json.loads((ready / "receipt.json").read_bytes())["files"]
        self.assertEqual(files, manifest(a))
        self.assertEqual(files, manifest(b))
        self.assertFalse((a/"lesson.webm").samefile(b/"lesson.webm"))
        html = (a / "index.html").read_text(encoding="utf8")
        self.assertNotIn(payload, html)
        self.assertNotIn(path.name, html)
        data = json.loads(html.split('type="application/json">')[1].split("</script>")[0])
        row = data["speech"]["captions"]["rows"][0]
        self.assertEqual(row["text"], payload)
        self.assertEqual(row["start_pts_s"], data["frames"][2][0])
        self.assertEqual(data["frames"][2][2], "candidate")
        self.assertEqual(data["speech"]["media"]["audio"], "absent")
        self.assertEqual(verify(ready, path), len(files))
        (a/"index.html").write_bytes(b"private")
        with self.assertRaisesRegex(IntakeError, "changed_A"):
            verify(ready, path)
        self.assertEqual(manifest(b), files)

    def test_restart(self):
        path = make(self.root, "sound.mp4", "-f", "lavfi", "-i", "sine=d=4",
                    "-c:v", "libx264", "-c:a", "aac")
        with patch("review.shutil.copytree", side_effect=OSError("full")):
            with self.assertRaises(OSError):
                build(path, self.root, budget=0)
        self.assertFalse(list(self.root.glob("*/ready")))
        pending, = self.root.glob("*/pending")
        with self.assertRaisesRegex(IntakeError, "not_ready"):
            verify(pending, path)
        old = manifest(pending)
        ready = build(path, self.root, budget=0)
        self.assertEqual(manifest(pending), old)
        self.assertTrue((ready/"A/speech/sound.wav").exists())
        state = json.loads((ready/"B/speech/result.json").read_bytes())
        self.assertEqual(state["asr"], "model_missing")
        self.assertGreater(json.loads((ready/"A/screen/screen.json").read_bytes())["incomplete_pairs"], 0)

    def test_copy_guard(self):
        path = movie(self.root, "mp4")
        with patch("review.shutil.copyfile", side_effect=lambda src, dst: dst.write_bytes(b"x")):
            with self.assertRaisesRegex(IntakeError, "copy_changed"):
                build(path, self.root)
        self.assertFalse(list(self.root.glob("*/ready")))
