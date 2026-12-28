"""Synthetic track headers only. No player or lesson completion claim."""
import struct
import unittest
from fractions import Fraction

import media
import test_review_geometry as pages
from action import export, verify_action
from test_action_geometry import ff


def resize(data, tag, delta):
    index = data.index(tag) - 4
    size, = struct.unpack_from(">I", data, index)
    struct.pack_into(">I", data, index, size + delta)


class Display(unittest.TestCase):
    setUp = pages.ReviewGeometry.setUp
    check_pair = pages.ReviewGeometry.check_pair

    def make(self, name, width, height, *, codec="libx264", audio_first=False,
             fragment=False, version=0, no_ratio=False, description=False, aperture=False):
        path = self.root / (name + ".mp4")
        order = ["1:a", "0:v"] if audio_first else ["0:v", "1:a"]
        flags = ["-movflags", "frag_keyframe+empty_moov"] if fragment else []
        source = "color=s=160x96:r=10:d=2,drawbox=56:24:48:48:white:fill,setsar=1"
        if aperture:
            source += ",drawbox=0:24:6:24:white:fill:enable='eq(n,8)'"
        ff("-f", "lavfi", "-i", source,
           "-f", "lavfi", "-i", "sine=frequency=513:sample_rate=48000:duration=2",
           "-map", order[0], "-map", order[1], "-c:a", "flac", "-strict", "-2",
           "-c:v", codec, "-bf", "0", "-g", "5", *flags, path)
        data = bytearray(path.read_bytes())
        pos = data.rindex(b"tkhd") if audio_first else data.index(b"tkhd")
        self.assertEqual(data[pos-4:pos], struct.pack(">I", 92))
        self.assertEqual(struct.unpack_from(">II", data, pos+80), (160<<16, 96<<16))
        struct.pack_into(">II", data, pos+80, int(width*65536), int(height*65536))
        if no_ratio:
            i = data.rindex(b"pasp")
            data[i:i+4] = b"free"
        if description:
            i = data.index(b"avc1", data.index(b"stsd"))
            struct.pack_into(">HH", data, i+28, 320, 96)
        if version == 1:
            for tag in (b"moov", b"trak", b"tkhd"):
                resize(data, tag, 12)
            data[pos+4] = 1
            for off in (24, 12, 8):
                data[pos+off:pos+off] = bytes(4)
        if aperture:
            for tag in (b"moov", b"trak", b"mdia", b"minf", b"stbl", b"stsd"):
                resize(data, tag, 40)
            entry = data.index(b"avc1", data.index(b"stsd")) - 4
            size, = struct.unpack_from(">I", data, entry)
            struct.pack_into(">I", data, entry, size+40)
            data[entry+size:entry+size] = struct.pack(">I4s8I", 40, b"clap", 144,1,96,1,0,1,0,1)
        path.write_bytes(data)
        return path

    def check(self, path, expected):
        digest = media.fingerprint(path)
        tracks = {s["kind"]:s for s in media.inspect_media(path)["streams"]}
        self.assertEqual(tracks["video"]["frames"], 20)
        self.assertEqual(tracks["audio"]["codec"], "flac")
        warning = self.check_pair(path)
        dest = self.root / (path.stem+"-dest")
        dest.mkdir()
        if expected:
            self.assertIn(expected, warning)
            with self.assertRaisesRegex(media.IntakeError, "pixel_aspect"):
                export(path, dest, 100, 200, 400, 800)
            self.assertFalse(list(dest.iterdir()))
        else:
            self.assertEqual(warning, "")
            ready, receipt = export(path, dest, 100, 200, 400, 800)
            self.assertEqual(verify_action(ready, receipt)["frames"], 7)
        self.assertEqual(digest, media.fingerprint(path))

    def test_conflicts(self):
        for i, (w,h,opts) in enumerate([
                (320,96,{}), (160,192,dict(codec="libvpx-vp9")), (161,96,dict(version=1)),
                (160.5,96,dict(audio_first=True)), (320,96,dict(fragment=True)),
                (320,96,dict(description=True, no_ratio=True))]):
            with self.subTest(i=i):
                self.check(self.make("bad"+str(i),w,h,**opts), "Размер показа MP4")

    def test_controls(self):
        for i, opts in enumerate([{}, dict(codec="libvpx-vp9"), dict(no_ratio=True), dict(version=1)]):
            with self.subTest(i=i):
                self.check(self.make("ok"+str(i),320,192,**opts), None)

    def test_unknown(self):
        for i, (w,h,opts) in enumerate([(0,0,{}),(0,96,{}),(160,96,dict(aperture=True))]):
            with self.subTest(i=i):
                self.check(self.make("unknown"+str(i),w,h,**opts), "Не удалось проверить размер показа")

    def test_rounding(self):
        for w,h,x,y,a,b,ok in [
                (213,96,160,96,4,3,True), (214,96,160,96,4,3,False),
                (854,480,1920,1080,1,1,True), (426,240,1920,1080,1,1,True),
                (853,480,720,480,32,27,True), (1920,1080,1920,1088,1,1,False),
                (160.5,96,160,96,1,1,False), (1921,1080,1920,1080,1,1,False),
                (160.5,96.3,160,96,1,1,True)]:
            dims = round(w*65536), round(h*65536)
            with self.subTest(w=w,h=h):
                self.assertEqual(media.matches_display(dims,(x,y),Fraction(a,b)), ok)

    def test_hidden_edge(self):
        import json
        import screen
        path = self.make("edge", 160, 96, aperture=True)
        folder, result = screen.analyse(path, self.root)
        self.assertEqual((result["width"], result["height"], result["frames"]), (160,96,20))
        rows = [json.loads(line) for line in (folder/"frames.jsonl").read_bytes().splitlines()]
        self.assertEqual(len(rows), 20)
        for number in (8, 9):
            self.assertEqual(rows[number]["status"], "candidate")
            image = ff("-i", folder/rows[number]["after"], "-pix_fmt", "gray", "-f", "rawvideo", "-")
            self.assertEqual(len(image), 160*96)
            self.assertEqual(image[160*32+2] > 128, number == 8)
