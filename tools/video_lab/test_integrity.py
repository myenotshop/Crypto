"""Small deterministic counterexamples for the intake report."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from media import inspect_media, fingerprint, IntakeError


def make(root, name, *options):
    target = root / name
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "lavfi",
                    "-i", "testsrc2=s=160x96:r=8:d=4", *options, str(target)],
                   check=True, timeout=30)
    return target


def decoded(path, *options):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i",
                                    str(path), *options, "-"], timeout=30)


class Integrity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_prefix(self):
        original = make(self.root, "a.mp4", "-c:v", "libx264", "-bf", "0", "-g", "8",
                        "-movflags", "+empty_moov+frag_keyframe")
        data = original.read_bytes()
        prefix = self.root / "b.mp4"
        boundary = data.index(b"moof", data.index(b"moof") + 4) - 4
        prefix.write_bytes(data[:boundary])
        r = inspect_media(prefix)
        self.assertEqual(r["streams"][0]["frames"], 8)
        with self.assertRaisesRegex(IntakeError, "source_mismatch"):
            inspect_media(prefix, expected_sha256=fingerprint(original))
        self.assertIsNone(r["end_confirmed"])
        self.assertIsNone(r["reference_match"])

    def test_mutation(self):
        src = make(self.root, "a.webm", "-c:v", "libvpx-vp9", "-threads", "1")
        raw = bytearray(src.read_bytes())
        dst = self.root / "b.webm"
        raw[len(raw)//2] ^= 8
        dst.write_bytes(raw)
        with self.assertRaisesRegex(IntakeError, "source_mismatch"):
            inspect_media(dst, expected_sha256=fingerprint(src))
        try:
            report = inspect_media(dst)
            self.assertIsNone(report["reference_match"])
        except IntakeError:
            return
        # If decoding succeeds, differing pixels alone need not trigger a decoder error.
        if decoded(src, "-f", "rawvideo") != decoded(dst, "-f", "rawvideo"):
            self.assertIsNone(report["end_confirmed"])

    def test_tracks(self):
        for ext, enc in [("mp4", "aac"), ("webm", "libopus")]:
            path = make(self.root, "whole."+ext, "-f", "lavfi", "-i",
                        "sine=r=48000:d=4", "-c:a", enc)
            r = inspect_media(path)
            if ext == "webm":
                self.assertEqual(r["status"], "review")
                self.assertIn("opus_unverified", r["flags"])
            else:
                self.assertEqual(r["status"], "decoded")
            self.assertTrue(r["versions"]["ffprobe"])

    def test_metadata(self):
        path = make(self.root, "clock.mp4", "-timecode", "01:00:00:00")
        self.assertEqual(inspect_media(path)["unprocessed"][0]["kind"], "data")

    def test_hole(self):
        path = make(self.root, "gap.mp4", "-f", "lavfi", "-i", "sine=d=4:r=48000",
                    "-af", "aselect='lt(t,1)+gte(t,2)'", "-c:a", "aac")
        r = inspect_media(path)
        n = len(decoded(path, "-vn", "-ar", "16000", "-ac", "1", "-f", "s16le"))
        self.assertLess(n/32000, 3.1)
        gap, = r["streams"][1]["intervals"]
        self.assertAlmostEqual(gap["from_s"], 1, delta=.04)
        self.assertAlmostEqual(gap["to_s"], 2, delta=.04)
