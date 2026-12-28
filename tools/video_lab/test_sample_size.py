"""Container dimensions vs actual picture. Temporary synthetic media only."""
import hashlib
import json
import struct
import unittest

import media
import screen
import test_track_display as display
from test_action_geometry import ff


class SampleSize(unittest.TestCase):
    setUp = display.Display.setUp
    check_pair = display.Display.check_pair
    check = display.Display.check

    def clip(self, name, declared, *, size=(160,96), matched=False,
             fragment=False, no_ratio=False, codec="libx264"):
        path = self.root / (name+".mp4")
        w, h = size
        graph = (f"color=black:s={w}x{h}:r=10:d=2,setsar=1,"
                 f"drawbox=x={w-4}:y=0:w=4:h=64:c=white:t=fill:enable='eq(n,6)',"
                 f"drawbox=x=0:y={h-4}:w=96:h=4:c=white:t=fill:enable='eq(n,15)'")
        flags = ["-movflags", "empty_moov+frag_keyframe"] if fragment else []
        ff("-f", "lavfi", "-i", graph, "-f", "lavfi", "-i",
           "sine=frequency=721:duration=2:sample_rate=48000", "-c:a", "flac",
           "-strict", "-2", "-c:v", codec, "-g", "10", "-bf", "0", *flags, path)
        data = bytearray(path.read_bytes())
        tag = b"avc1" if codec == "libx264" else b"vp09"
        pos = data.index(tag, data.index(b"stsd")) + 28
        self.assertEqual(struct.unpack_from(">HH", data, pos), size)
        struct.pack_into(">HH", data, pos, *declared)
        if matched:
            end = data.index(b"tkhd") - 4
            end += struct.unpack_from(">I", data, end)[0]
            struct.pack_into(">II", data, end-8, *(x << 16 for x in declared))
        if no_ratio:
            i = data.index(b"pasp", pos)
            data[i:i+4] = b"free"
        path.write_bytes(data)
        return path

    def signals(self, path):
        raw = path.with_suffix(".264")
        ff("-i", path, "-an", "-c:v", "copy", "-bsf:v", "h264_mp4toannexb", raw)
        gray = ff("-i", raw, "-pix_fmt", "gray", "-f", "rawvideo", "-")
        pcm = ff("-i", path, "-vn", "-f", "s16le", "-")
        self.assertEqual(len(pcm), 96000*2)
        self.assertEqual(len(gray), 160*96*20)
        self.assertGreater(gray[6*160*96+158], 200)
        self.assertGreater(gray[15*160*96+94*160], 200)
        return hashlib.sha256(gray).digest(), hashlib.sha256(pcm).digest()

    def test_edges(self):
        reference = self.clip("reference", (160,96))
        signals = self.signals(reference)
        self.check(reference, None)
        for n, (dims, opts) in enumerate([
                ((150,90), {}), ((150,90), dict(matched=True, no_ratio=True)),
                ((146,96), dict(matched=True, fragment=True))]):
            with self.subTest(n=n):
                path = self.clip(str(n), dims, **opts)
                self.assertEqual(self.signals(path), signals)
                folder, report = screen.analyse(path, self.root)
                self.assertEqual(report["frames"], 20)
                rows = [json.loads(row) for row in (folder/"frames.jsonl").read_bytes().splitlines()]
                self.assertEqual(len(rows), 20)
                observed = report["width"], report["height"]
                info = report["media"]["streams"][0]["geometry"]
                if observed == (160,96):
                    # A decoder ignoring the false description still needs a warning.
                    self.assertEqual(info["sample_size"], "conflict")
                    self.check(path, "Размер кадра в описании")
                else:
                    self.assertEqual(info["stream_dimensions"], (160,96))
                    self.assertEqual(info["decoded_dimensions"], observed)
                    self.check(path, "Неполная проверка экрана")

    def test_descriptions(self):
        for n, (dims, opts, note) in enumerate([
                ((320,192), {}, "Размер кадра в описании"),
                ((0,0), {}, "Не удалось сверить размер"),
                ((150,90), dict(codec="libvpx-vp9"), "Размер кадра в описании"),
                ((160,96), dict(size=(160,90)), None),
                ((160,94), dict(size=(160,90)), "Размер кадра в описании")]):
            with self.subTest(n=n):
                self.check(self.clip(str(n), dims, **opts), note)

    def test_hd(self):
        for dims, expected in [((1913,1076), "Неполная проверка экрана"),
                               ((1920,1088), None), ((1920,1080), None)]:
            with self.subTest(dims=dims):
                path = self.clip(str(dims[1]), dims, size=(1920,1080))
                if expected and media.inspect_media(path)["streams"][0]["geometry"].get(
                        "sample_size") == "conflict":
                    expected = "Размер кадра в описании"
                self.check(path, expected)

    def test_last_frame_without_pasp(self):
        import sys
        source = [sys.executable, "-c", "pass"]
        probe = [sys.executable, "-c",
                 "for w in (150,150,160): print(f'frame|width={w}|height=90|sample_aspect_ratio=N/A')"]
        geometry = {}
        self.assertIsNone(media.compare_stream(source, probe, 3, None, 10, (150,90), geometry))
        self.assertEqual(geometry["sample_size"], "stream_mismatch")
        self.assertEqual(geometry["stream_size_frame"], 2)
        self.assertEqual(geometry["stream_dimensions"], (160,90))
