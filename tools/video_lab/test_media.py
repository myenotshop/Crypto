"""Synthetic recordings only. Requires FFmpeg with libx264, libvpx-vp9, AAC, libopus."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from media import IntakeError, Track, fingerprint, inspect_media, local_path


class MediaTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def make(self, name, *args):
        path = self.root / name
        subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", "-f", "lavfi",
                        "-i", "testsrc2=size=96x64:rate=10:duration=1", *args, str(path)],
                       check=True, timeout=30)
        return path

    def test_silent_repeat(self):
        path = self.make("- проба & 1.mp4", "-c:v", "libx264")
        h = fingerprint(path)
        r = inspect_media(path, expected_sha256=h)
        self.assertEqual(r["audio"], "absent")
        self.assertEqual(r["status"], "decoded")
        self.assertFalse(r["screen_checked"] or r["audio_checked"])
        self.assertEqual(r["streams"][0]["frames"], 10)
        self.assertAlmostEqual(r["streams"][0]["last_end_s"], 1)
        self.assertEqual(r, inspect_media(path, expected_sha256=h))
        self.assertEqual(h, fingerprint(path))
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_offset(self):
        path = self.make("delay.mp4", "-itsoffset", "0.3", "-f", "lavfi", "-i",
                         "sine=duration=0.5", "-c:v", "mpeg4", "-c:a", "aac")
        r = inspect_media(path)
        self.assertEqual(r["status"], "review")
        self.assertIn("av_offset", r["flags"])
        self.assertAlmostEqual(r["audio_minus_video_s"], 0.3, delta=0.03)
        self.assertLess(r["audio_end_minus_video_s"], -0.1)

    def test_webm(self):
        path = self.make("audio.webm", "-f", "lavfi", "-i", "sine=duration=1",
                         "-c:v", "libvpx-vp9", "-c:a", "libopus")
        r = inspect_media(path)
        self.assertEqual(r["audio"], "present")
        self.assertEqual(len(r["streams"]), 2)
        self.assertAlmostEqual(r["audio_minus_video_s"], 0, delta=0.01)
        self.assertAlmostEqual(r["duration_s"], 1, delta=0.02)
        self.assertGreater(r["streams"][1]["frames"], 1)

    def test_nonzero_variable(self):
        path = self.make("pts.webm", "-vf", "setpts=PTS+5+gte(N\\,5)*3",
                         "-fps_mode", "vfr", "-c:v", "libvpx-vp9")
        s = inspect_media(path)["streams"][0]
        self.assertEqual(s["frames"], 10)
        self.assertAlmostEqual(s["first_pts_s"], 0.5)
        self.assertAlmostEqual(s["last_pts_s"], 1.7)
        if s["last_end_s"] is None:
            self.assertIn("unknown_frame_duration", s["flags"])
        else:
            self.assertGreater(s["last_end_s"], s["last_pts_s"])

    def test_mp4_edit_list(self):
        # Some muxer versions advertise ten frames but expose nine for presentation.
        path = self.make("pts.mp4", "-vf", "setpts=PTS+5+gte(N\\,5)*3",
                         "-fps_mode", "vfr", "-c:v", "mpeg4")
        r = inspect_media(path)
        s = r["streams"][0]
        self.assertAlmostEqual(s["first_pts_s"], 0.5)
        if s["frames"] == 9:
            self.assertIn("frame_count_mismatch", r["flags"])
            self.assertEqual(r["status"], "review")
        else:
            self.assertEqual(s["frames"], 10)
            self.assertAlmostEqual(s["last_pts_s"], 1.7)

    def test_bad_payload(self):
        path = self.make("bad.mp4", "-movflags", "+faststart", "-c:v", "libx264")
        raw = path.read_bytes()
        pos = raw.index(b"mdat") + 4
        path.write_bytes(raw[:pos] + bytes(len(raw)-pos))
        with self.assertRaises(IntakeError):
            inspect_media(path)

    def test_truncated(self):
        for name, codec in [("cut.mp4", "mpeg4"), ("cut.webm", "libvpx-vp9")]:
            path = self.make(name, "-c:v", codec)
            path.write_bytes(path.read_bytes()[:path.stat().st_size * 2 // 3])
            with self.subTest(name=name), self.assertRaises(IntakeError):
                inspect_media(path)

    def test_source_version(self):
        path = self.make("version.mp4", "-c:v", "mpeg4")
        with self.assertRaisesRegex(IntakeError, "source_mismatch"):
            inspect_media(path, expected_sha256="0"*64)
        with patch("media.fingerprint", side_effect=["a", "b"]), self.assertRaisesRegex(
                IntakeError, "source_changed"):
            inspect_media(path)

    def test_clock(self):
        t = Track(dict(index=1, codec_type="video", time_base="1/1000"))
        for pts in [0, 100, 500, 500, "N/A"]:
            t.add(dict(pts=pts, duration=100))
        s = t.report()
        self.assertEqual(s["max_gap_s"], 0.3)
        self.assertEqual(s["overlaps"], 1)
        self.assertIn("non_increasing_pts", s["flags"])
        self.assertIn("missing_pts", s["flags"])
        self.assertIsNone(s["last_end_s"])

    def test_rejected_before_open(self):
        for name in ["https://example.invalid/a.mp4", "//server/share/a.mp4",
                     r"\\server\share\a.mp4", "a.m3u8"]:
            with self.subTest(name=name), self.assertRaises(IntakeError):
                local_path(name)


if __name__ == "__main__":
    unittest.main()
