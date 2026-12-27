"""Synthetic WebM and local Node test with a simulated DOM."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from media import IntakeError, fingerprint, inspect_media
from review import build
from speech import prepare



def sample(root):
    path = root / "case.webm"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n",
                    "-f", "lavfi", "-i", "color=s=64x64:r=8:d=2",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=2",
                    "-f", "lavfi", "-i", "sine=f=523:r=48000:d=2",
                    "-map", "0:v", "-map", "1:a", "-map", "2:a",
                    "-disposition:a:0", "0", "-disposition:a:1", "default",
                    "-metadata:s:a:1", "language=ukr", "-metadata:s:a:1", "title=Voice <b>",
                    "-filter:a:1", "asetpts=PTS*1.012", "-c:v", "libvpx", "-c:a", "libopus",
                    str(path)], check=True)
    return path


class Scope(unittest.TestCase):
    def test_altered(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = sample(root)
            pin = fingerprint(path)
            _, clean = prepare(path, root)
            packets = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-select_streams", "a:1", "-show_packets",
                "-show_entries", "packet=pos,size", "-of", "json", str(path)]))["packets"]
            with path.open("r+b") as stream:
                for p in packets[40:45]:
                    stream.seek(int(p["pos"]) + 30)
                    stream.write(bytes(int(p["size"]) - 46))
            with self.assertRaisesRegex(IntakeError, "source_mismatch"):
                inspect_media(path, expected_sha256=pin)
            _, damaged = prepare(path, root)
            self.assertNotEqual(clean["audio_tracks"][1]["sound"]["sha256"],
                                damaged["audio_tracks"][1]["sound"]["sha256"])
            voice = damaged["media"]["streams"][2]
            print("skew", voice["max_sample_skew_s"], "gaps", voice["gaps"], voice["flags"])
            self.assertIsNone(damaged["media"]["reference_match"])
            self.assertIn("sample_clock_drift", voice["flags"])
            self.assertIn("opus_unverified", voice["flags"])

    @unittest.skipUnless(shutil.which("node"), "Node required for UI logic")
    def test_page(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            ready = build(sample(root), root)
            subprocess.run(["node", str(Path(__file__).with_name("track_scope.js")),
                            str(ready / "A/index.html")], check=True)
