"""Read-only comparison of synthetic stereo cuts. No lessons or devices."""
import tempfile
from pathlib import Path
import unittest

import clip_timing as ct
import media
import test_clip_timing as fixtures

np = ct.np
START = 92160
LENGTH = 184320


@unittest.skipIf(np is None, "optional numpy")
class Channels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.root = Path(folder.name)
        cls.video = cls.root / "base.mp4"
        fixtures.Timing.make(cls.video)
        cls.left, cls.right, cls.extra = np.random.default_rng(4413).uniform(
            -.54, .54, (3, 384000))

    def mux(self, name, streams, cut, codec):
        if cut:
            streams = [channel[:LENGTH] for channel in streams]
        raw = self.root / "channels.pcm"
        out = self.root / (name+".mp4")
        (np.column_stack(streams)*32767).astype("<i2").tofile(raw)
        fixtures.ff("-y", "-ss", 1.92 if cut else 0, "-i", self.video,
                    "-f", "s16le", "-ar", 48000, "-ac", len(streams), "-i", raw,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-t", 3.84 if cut else 8,
                    "-c:a", codec, "-b:a", "256k", "-strict", -2, out)
        return out

    def run_pair(self, original, cut, codec="flac"):
        files = (self.mux("cut", cut, True, codec), self.mux("source", original, False, "flac"))
        before = list(map(media.fingerprint, files))
        report = ct.compare(*files)
        self.assertEqual(before, list(map(media.fingerprint, files)))
        self.assertFalse(report["review_credit"])
        return report

    def expect(self, report, label, source, offset):
        channel = report["channels"][label]
        self.assertGreaterEqual(len(channel["windows"]), 3, report)
        for row in channel["windows"]:
            self.assertEqual(row["source_channel"], source)
            self.assertAlmostEqual(row["relative_ms"], offset, delta=.1)

    def test_quiet_swap(self):
        l, r = self.left, self.right/30
        for swap in (False, True):
            cut = (l[START:], r[START+11520:])
            result = self.run_pair((l, r), cut[::-1] if swap else cut)
            self.assertEqual(result["state"], "local_estimates", result)
            self.expect(result, "R" if swap else "L", "L", 0)
            self.expect(result, "L" if swap else "R", "R", 240)
            self.assertFalse(result["unmatched_original_channels"])

    def test_fraction(self):
        l, r = self.left, self.right
        a = l[START-1923:]
        mono = self.run_pair((l,), (a,))
        self.assertGreaterEqual(len(mono["windows"]), 3, mono)
        for row in mono["windows"]:
            self.assertAlmostEqual(row["relative_ms"], -40.0625, delta=.02)
        result = self.run_pair((l, r), (a, r[START:]), "aac")
        self.expect(result, "L", "L", -40.0625)
        self.expect(result, "R", "R", 0)

    def test_missing(self):
        l, r = self.left, self.right
        result = self.run_pair((l, r), (l[START:], r[START:]*0))
        self.assertEqual(result["state"], "unknown")
        self.assertEqual(result["unmatched_original_channels"], ["R"])
        self.expect(result, "L", "L", 0)
        self.assertFalse(result["channels"]["R"]["windows"])
        self.assertGreaterEqual(result["channels"]["R"]["unverified_s"][0][1], 3.84)

    def test_ambiguous(self):
        l, r = self.left, self.right
        for second in (l, -l, np.roll(l, 9600), l+.05*r):
            result = self.run_pair((l, second), (second[START:], l[START:]))
            self.assertEqual(result["unmatched_original_channels"], ["L", "R"], result)
        result = self.run_pair((l, r), (l[START:], l[START:]))
        self.assertEqual(result["unmatched_original_channels"], ["L", "R"])

    def test_change(self):
        l, r = self.left, self.right
        n = START + LENGTH//2
        result = self.run_pair((l, r), (np.r_[l[START:n], r[n:]], np.r_[r[START:n], l[n:]]))
        for label, other in ("LR", "RL"):
            rows = result["channels"][label]["windows"]
            self.assertEqual({x["source_channel"] for x in rows}, {"L", "R"})
            for row in rows:
                self.assertEqual(row["source_channel"], label if row["start_s"] < 1.92 else other)

    def test_mixed_layout(self):
        result = self.run_pair((self.left, self.right), (self.left[START:],))
        self.assertEqual(result["state"], "unknown")
        self.assertFalse(result["windows"])
