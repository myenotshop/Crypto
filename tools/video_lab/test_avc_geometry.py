"""Synthetic MP4 regressions. No external media, no playback credit."""
import struct
import sys
import unittest
from unittest.mock import patch

import media
import test_review_geometry as pages
from action import export
from test_action_geometry import ff


class AVC(unittest.TestCase):
    setUp = pages.ReviewGeometry.setUp
    check_pair = pages.ReviewGeometry.check_pair

    def clip(self, name, segments, pasp=(1, 1)):
        path = self.root / (name + ".mp4")
        raw = path.with_suffix(".264")
        with raw.open("wb") as out:
            for frames, ratio in segments:
                out.write(ff("-f", "lavfi", "-i", "testsrc2=s=160x96:r=10,setsar=" + ratio,
                             "-frames:v", str(frames), "-c:v", "libx264", "-bf", "0",
                             "-g", "5", "-f", "h264", "-"))
        ff("-i", raw, "-c", "copy", path)
        buf = bytearray(path.read_bytes())
        pos = buf.rindex(b"pasp")
        if pasp is None:
            buf[pos:pos+4] = b"free"
        else:
            struct.pack_into(">II", buf, pos+4, *pasp)
        path.write_bytes(buf)
        return path

    def blocked(self, path, warning):
        digest = media.fingerprint(path)
        self.assertIn(warning, self.check_pair(path))
        dest = self.root / (path.stem + "-dest")
        dest.mkdir(exist_ok=True)
        with self.assertRaisesRegex(media.IntakeError, "pixel_aspect"):
            export(path, dest, 100, 200, 400, 800)
        self.assertFalse(list(dest.iterdir()))
        self.assertEqual(digest, media.fingerprint(path))

    def test_hidden(self):
        for n, parts in enumerate([[(10,"1"), (1,"3/2"), (9,"1")],
                                   [(19,"1"), (1,"1/2")], [(20,"16/15")]]):
            with self.subTest(n=n):
                path = self.clip(str(n), parts)
                stream = media.inspect_media(path)["streams"][0]
                self.assertEqual(stream["frames"], 20)
                expected = {"avc_aspect": "conflict"}
                if n == 2:
                    # The muxer set tkhd using 16:15 before we changed pasp.
                    expected["track_display"] = "conflict"
                self.assertEqual(stream["geometry"], expected)
                self.blocked(path, "разные пропорции")

    def test_b_frames(self):
        path = self.root / "reorder.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=160x96:r=10:d=2", "-bf", "3",
           "-c:v", "libx264", path)
        self.assertEqual(self.check_pair(path), "")
        export(path, self.root, 100, 200, 400, 800)
        data = bytearray(path.read_bytes())
        struct.pack_into(">II", data, data.rindex(b"pasp")+4, 2, 1)
        path.write_bytes(data)
        self.blocked(path, "разные пропорции")

    def test_controls(self):
        for n, pasp in enumerate([(2,2), None]):
            path = self.clip(str(n), [(10,"1"), (10,"0")], pasp)
            self.assertEqual(self.check_pair(path), "")
            export(path, self.root, 100, 200, 400, 800)
        path = self.clip("wide", [(20,"4/3")], (4,3))
        self.assertNotIn("avc_aspect", media.inspect_media(path)["streams"][0]["geometry"])

    def test_incomplete(self):
        path = self.clip("one", [(20,"1")])
        with patch("media.compare_stream", side_effect=OSError):
            self.blocked(path, "Не удалось сверить")
        data = bytearray(path.read_bytes())
        pos = data.index(b"stsd")+8
        struct.pack_into(">I", data, pos, 2)
        path.write_bytes(data)
        self.assertEqual(media.check_avc(path, 0, 20, media.LIMITS, 2), "unverified")
        # Duplicate the entire sample description in the trailing moov.
        entry = pos + 4
        size = int.from_bytes(data[entry:entry+4], "big")
        for tag in (b"moov", b"trak", b"mdia", b"minf", b"stbl", b"stsd"):
            offset = data.index(tag) - 4
            length = int.from_bytes(data[offset:offset+4], "big")
            struct.pack_into(">I", data, offset, length + size)
        data[entry:entry] = data[entry:entry+size]
        path.write_bytes(data)
        self.blocked(path, "Не удалось сверить")
        for size in (0, 1, 7, 0xffffffff):
            path.write_bytes(struct.pack(">I4s", size, b"moov"))
            self.assertEqual(media.check_avc(path, 0, 20, media.LIMITS, 2), "unverified")

    def test_processes(self):
        py = [sys.executable, "-c"]
        ok = "print('frame|sample_aspect_ratio=1:1')"
        for a, b, timeout in [
            ("exit(2)", ok, 5), ("pass", ok+";exit(3)", 5), ("pass", "pass", 5),
            ("pass", ok+";"+ok, 5), ("pass", "print('x'*70000)", 5),
            ("import sys;sys.stderr.write('x'*100000)", ok, 5),
            ("pass", ok+";import sys;sys.stderr.write('x')", 5),
            ("import time;time.sleep(10)", "import sys;sys.stdin.read()", 0.2)
        ]:
            with self.subTest(a=a, b=b):
                try:
                    result = media.compare_stream(py+[a], py+[b], 1, 1, timeout)
                except ValueError:
                    self.assertIn("70000", b)
                else:
                    self.assertEqual(result, "unverified")
