"""Display geometry on synthetic local clips. No media fixtures required."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from action import export, verify_action
from media import IntakeError


def ff(*args):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", *args],
                                   timeout=30)


class Geometry(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "out"
        self.out.mkdir()
        self.source = self.root / "source.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=size=128x72:rate=10:duration=1.5",
           "-c:v", "libx264", "-g", "5", self.source)

    def test_control(self):
        ready, digest = export(self.source, self.out, 200, 400, 700, 1100)
        receipt = verify_action(ready, digest)
        self.assertEqual((receipt["first_frame"], receipt["frames"]), (2, 9))
        args = ["-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
        original = ff("-i", self.source, *args)
        stride = 128 * 72 * 3
        self.assertEqual(ff("-i", ready / "single/%d.png", *args),
                         original[2*stride:11*stride])

    def reject(self, name, reason, before=(), after=()):
        path = self.root / (name + ".mp4")
        ff(*before, "-i", self.source, "-c", "copy", *after, path)
        with self.assertRaisesRegex(IntakeError, reason):
            export(path, self.out, 200, 400, 700, 1100)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_container(self):
        for angle in (0, 90, 180, 270):
            for mirror in (False, True):
                if angle == 0 and not mirror:
                    continue
                with self.subTest(angle=angle, mirror=mirror):
                    args = ["-display_rotation", str(angle)]
                    if mirror:
                        args.append("-display_vflip")
                    self.reject(f"clip{angle}{mirror}", "display_transform", before=args)

    def test_frame(self):
        for i, change in enumerate(("rotate=90", "rotate=180", "flip=vertical", "flip=horizontal")):
            with self.subTest(change=change):
                self.reject(f"side{i}", "display_transform", after=[
                    "-bsf:v", "h264_metadata=display_orientation=insert:" + change])

    def test_proportions(self):
        self.reject("wide", "pixel_aspect", after=["-aspect", "32:9"])
