"""Generated fixtures only. The reference comes from the encoder before stsd damage."""
from hashlib import sha256
import json
import struct
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from action import export
import edge_recovery as edge
from media import IntakeError, fingerprint
from test_action_geometry import ff
import test_review_geometry as pages


class Edges(unittest.TestCase):
    setUp = pages.ReviewGeometry.setUp
    check_pair = pages.ReviewGeometry.check_pair

    def sample(self, fragment=False, cut=False, variable=True):
        base = self.root/"base.mp4"
        clip = self.root/"clip.mp4"
        graph = ("color=s=192x112:r=12:d=2,drawbox=188:0:4:70:white:fill:enable='eq(n,5)',"
                 "drawbox=0:108:80:4:white:fill:enable='eq(n,21)'")
        if cut:
            graph = "color=s=192x112:r=10:d=6,drawbox=0:0:60:60:white:fill:enable='gte(n,43)'"
        select = "not(between(n,4,42))" if cut else "not(between(n,8,9))" if variable else "1"
        flags = ["-movflags", "empty_moov+frag_keyframe"] if fragment else []
        ff("-f", "lavfi", "-i", graph, "-f", "lavfi", "-i",
           "sine=frequency=319:r=48000:d=" + ("6" if cut else "2"),
           "-vf", "select='" + select + "'", "-fps_mode", "vfr",
           "-c:v", "libx264", "-bf", "0" if cut else "3", "-g", "120",
           "-c:a", "flac", "-strict", "-2", *flags, base)
        if cut:
            trimmed = self.root/"trimmed.mp4"
            ff("-ss", "1.5", "-i", base, "-c", "copy", "-strict", "-2", trimmed)
            base = trimmed
        data = bytearray(base.read_bytes())
        offset = data.index(b"avc1", data.index(b"stsd")) + 28
        self.assertEqual(struct.unpack_from(">HH", data, offset), (192, 112))
        struct.pack_into(">HH", data, offset, 180, 104)
        clip.write_bytes(data)
        return base, clip

    def test_exact(self):
        base, clip = self.sample()
        digest = fingerprint(clip)
        path = edge.recover(clip, self.root)
        self.assertEqual(fingerprint(clip), digest)
        with ZipFile(path) as archive:
            info = json.loads(archive.read("index.json"))
            self.assertEqual(info["original"]["sha256"], digest)
            self.assertEqual(info["original"]["streams"][0]["geometry"]["sample_size"], "stream_mismatch")
            self.assertEqual(info["status"], "recovered_unreviewed")
            self.assertEqual(len(archive.namelist()), 23)
            self.assertEqual(info["time_base"], "1/12288")
            self.assertEqual([r["pts"] for r in info["frames"]],
                             [1024*i for i in range(24) if i not in (8, 9)])
            pcm = ff("-i", base, "-map", "0:a", "-f", "s32le", "-")
            self.assertEqual(info["pcm_s32le_sha256"], sha256(pcm).hexdigest())
            self.assertEqual(sum(info["audio_samples"]), 96000)
            pixels = ff("-i", base, "-map", "0:v", "-fps_mode", "passthrough",
                        "-pix_fmt", "rgb24", "-f", "rawvideo", "-")
            stride = 192*112*3
            for i, row in enumerate(info["frames"]):
                picture = archive.read(row["file"])
                self.assertEqual(sha256(picture).hexdigest(), row["sha256"])
                self.assertEqual(picture, edge.png(pixels[i*stride:(i+1)*stride], 192, 112))
            self.assertGreater(pixels[5*stride+190*3], 220)
            self.assertGreater(pixels[19*stride+110*192*3], 220)

    def test_odd_height(self):
        _, clip = self.sample()
        data = bytearray(clip.read_bytes())
        pos = data.index(b"avc1", data.index(b"stsd")) + 28
        struct.pack_into(">HH", data, pos, 180, 105)
        clip.write_bytes(data)
        with ZipFile(edge.recover(clip, self.root)) as archive:
            info = json.loads(archive.read("index.json"))
            self.assertEqual(info["visible"], [180, 105])
            self.assertEqual(info["full"], [192, 112])

    def test_keep_warning(self):
        base, clip = self.sample(variable=False)
        with self.assertRaises(IntakeError):
            edge.recover(base, self.root)
        edge.recover(clip, self.root)
        self.assertTrue(self.check_pair(clip))
        with self.assertRaisesRegex(IntakeError, "pixel_aspect"):
            export(clip, self.root, 100, 200, 300, 400)

    def test_edit(self):
        _, clip = self.sample(cut=True)
        with self.assertRaisesRegex(IntakeError, "edit_or_duplicate"):
            edge.recover(clip, self.root)
        self.assertFalse(list(self.root.glob("edges-*")))

    def test_fragments(self):
        _, clip = self.sample(fragment=True)
        with self.assertRaisesRegex(IntakeError, "fragmented"):
            edge.recover(clip, self.root)

    def test_cleanup(self):
        _, clip = self.sample()
        with self.assertRaisesRegex(IntakeError, "space"):
            edge.recover(clip, self.root, budget=1)
        with patch.object(edge, "png", side_effect=OSError):
            with self.assertRaises(OSError):
                edge.recover(clip, self.root)
        with patch.object(edge, "fingerprint", return_value="changed"):
            with self.assertRaisesRegex(IntakeError, "source_changed"):
                edge.recover(clip, self.root)
        target = self.root/("edges-" + fingerprint(clip) + ".zip")
        target.write_bytes(b"previous")
        with self.assertRaises(FileExistsError):
            edge.recover(clip, self.root)
        self.assertEqual(target.read_bytes(), b"previous")
        self.assertEqual(len(list(self.root.iterdir())), 3)

    def test_corrupt_tables_and_planes(self):
        with self.assertRaises(IntakeError):
            edge.expand(struct.pack(">IIII", 0, 1, 2**31, 1))
        with self.assertRaisesRegex(IntakeError, "visible_pixels"):
            edge.compare_planes(bytes(5)+b"x", bytes(12), (2, 2), (4, 2), 1)
