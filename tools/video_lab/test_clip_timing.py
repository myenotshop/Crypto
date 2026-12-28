"""Synthetic local MP4 fixtures for V43."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import clip_timing as ct
import media


def ff(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *map(str, args)], check=True)


@unittest.skipIf(ct.np is None, "optional numpy")
class Timing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.base = cls.root/"урок.mp4"
        cls.make(cls.base)

    @staticmethod
    def make(path, audio="anoisesrc=color=pink:seed=947:r=48000:d=9",
             image="testsrc2=s=160x120:r=25:d=9", extra=()):
        ff("-f", "lavfi", "-i", image, "-f", "lavfi", "-i", audio, *extra,
           "-c:v", "libx264", "-g", 24, "-sc_threshold", 0, "-bf", 0,
           "-c:a", "flac", "-strict", -2, path)

    def trim(self, v, a, codec="aac"):
        out = self.root/f"trim-{v}-{a}-{codec}.mp4"
        ff("-i", self.base, "-vf", f"trim=start={v}:duration=4,setpts=PTS-STARTPTS",
           "-af", f"atrim=start={a}:duration=4,asetpts=PTS-STARTPTS",
           "-c:v", "libx264", "-crf", 23, "-c:a", codec, "-strict", -2, out)
        return out

    def check(self, cut, expected, base=None):
        src = base or self.base
        pair = cut, src
        before = list(map(media.fingerprint, pair))
        result = ct.compare(*pair)
        self.assertEqual(before, list(map(media.fingerprint, pair)))
        self.assertFalse(result["review_credit"])
        if expected is None:
            self.assertEqual(result["state"], "unknown", result)
            self.assertFalse(result["windows"])
        else:
            self.assertGreaterEqual(len(result["windows"]), 3, result)
            for row in result["windows"]:
                self.assertAlmostEqual(row["relative_ms"], expected, delta=1)
        return result

    def test_reencode(self):
        for video, audio, expected in [(2, 2, 0), (2, 1.94, -60), (2, 2.3, 300)]:
            with self.subTest(audio=audio):
                result = self.check(self.trim(video, audio), expected)
                self.assertIn([3.84, 4.0], result["unverified_s"])

    def test_packet_copy(self):
        for v, a, delta in [(.96, .96, 0), (.96, 1.92, 960), (1.92, .96, -960)]:
            cut = self.root/f"copy-{v}-{a}.mp4"
            ff("-ss", v, "-i", self.base, "-ss", a, "-i", self.base, "-map", "0:v",
               "-map", "1:a", "-c", "copy", "-t", 2.88, "-use_editlist", 0, "-strict", -2, cut)
            self.check(cut, delta)

    def test_silence_repeat_static(self):
        for name, kwargs in [("silence", dict(audio="anullsrc=r=48000:cl=mono:d=9")),
                             ("still", dict(image="color=black:s=160x120:r=25:d=9")),
                             ("loop", dict(extra=("-vf", "loop=loop=12:size=20:start=0", "-t", 8)))]:
            src = self.root/(name+".mp4")
            self.make(src, **kwargs)
            self.check(src, None, src)

    def test_wrong_audio(self):
        src = self.root/"other.mp4"
        self.make(src, audio="anoisesrc=color=pink:seed=23:r=48000:d=9")
        self.check(self.base, None, src)

    def test_no_overlap(self):
        src = self.root/"apart.mp4"
        self.make(src, extra=("-vf",
                             "trim=end=3,tpad=stop_mode=clone:stop_duration=6",
                             "-af", "volume=0:enable='lt(t,5)'"))
        self.check(src, None, src)

    def test_changed(self):
        real = media.fingerprint
        with patch.object(ct, "evidence", return_value=([{}], [])), patch.object(
                ct, "decode", return_value=None), patch.object(
                media, "fingerprint", side_effect=[real(self.base)]*6+["changed", "changed"]):
            report = ct.compare(self.base, self.base)
        self.assertFalse(report["windows"])
        self.assertNotIn("inputs", report)
        self.assertEqual(report["reason"], "Файлы изменились")

    def test_clock(self):
        src = self.root/"hold.mp4"
        self.make(src, extra=("-vf", "select='not(between(n,51,109))'", "-fps_mode", "vfr"))
        cut = self.root/"hold-cut.mp4"
        ff("-ss", 3, "-i", src, "-c", "copy", "-strict", -2, cut)
        result = self.check(cut, 0, src)
        self.assertEqual(result["inputs"]["clip"]["edit_clock"]["video_delta_s"], "-7/5")

        again = self.root/"reencoded.mp4"
        ff("-i", cut, "-c:v", "libx264", "-bf", 0, "-c:a", "copy", "-strict", -2, again)
        self.check(again, -1400, src)
        self.check(again, -1400, cut)

    def test_renumbered_silence(self):
        src, cut = self.root/"quiet.mp4", self.root/"late.mp4"
        self.make(src, extra=("-af", "volume=0:enable='lt(t,5)'"))
        ff("-ss", 1.92, "-i", src, "-c:v", "copy", "-c:a", "flac", "-strict", -2, cut)
        result = self.check(cut, 0, src)
        self.assertGreaterEqual(result["windows"][0]["start_s"], 2.88)

    def test_jump(self):
        cut = self.root/"jump.mp4"
        ff("-i", self.base, "-c:v", "copy", "-af",
           "aselect='not(between(t,3.84,4.25))',asetpts=N/SR/TB",
           "-c:a", "flac", "-strict", -2, cut)
        result = ct.compare(cut, self.base)
        offsets = {r["relative_ms"] for r in result["windows"]}
        self.assertEqual(offsets, {0, 480}, result)

    def test_refusal(self):
        with patch.object(ct, "np", None):
            self.check(self.base, None)
        with patch.object(media, "CLOCK_LIMIT", 1):
            self.check(self.base, None)
        self.assertFalse(ct.compare("https://example.invalid/movie.mp4", self.base)["windows"])
