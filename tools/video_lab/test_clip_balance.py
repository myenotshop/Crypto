"""V52. Synthetic band imbalance, no user media."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import clip_timing as ct
from test_clip_extent import np, inspect, roundtrip, make_pair


def sounds(seed, length, db=-35, low=1, high=0):
    rng = np.random.default_rng(seed)
    ms = np.arange(8*23040)//48
    def noise(lo, hi):
        f = np.fft.rfftfreq(len(ms), 1/48000)
        z = np.fft.rfft(rng.normal(size=len(ms)))
        z[(f < lo) | (f >= hi)] = 0
        wave = np.fft.irfft(z)
        return wave/wave.std()
    bed = .075*(low*noise(320, 3100) + high*noise(8200, 10700))
    event = .075*10**(db/20)*noise(9200, 9800)
    return bed, bed+event*(abs(ms-1919.5) < length/2)


def times(band, key):
    return {t for row in band["balance"] for a, b in row[key]
            for t in range(round(a*1000), round(b*1000))}


C, O, U = "clip_stronger_s", "original_stronger_s", "unmeasured_s"


@unittest.skipIf(np is None, "NumPy")
class Balance(unittest.TestCase):
    def test_sides(self):
        for length in (60, 100, 3840):
            src, cut = sounds(5240, length)
            for a, b, key, other in ((src, cut, C, O), (cut, src, O, C)):
                band = inspect(a, .65*b)[1][0]
                self.assertTrue(set(range(1920-length//2, 1920+length//2)) <= times(band, key))
                self.assertFalse(times(band, other))
                self.assertEqual(len(band["balance"]), 8)
                for row in band["balance"]:
                    for first, last in row[key]:
                        self.assertLessEqual(row["clip_start_s"], first)
                        self.assertLessEqual(last, row["clip_start_s"]+.480001)
                if key == C:
                    self.assertEqual(band["state"], "insufficient_signal")
                elif length == 3840:
                    self.assertEqual(band["state"], "overall_drop")

    def test_control_and_pause(self):
        for low, high in ((0, 0), (1, 0), (1, .3), (.001, 0)):
            a, b = sounds(5241, 3840, low=low, high=high)
            band = inspect(a, .6*(a if low == 1 else b))[1][0]
            self.assertFalse(times(band, C) | times(band, O))
            self.assertEqual(len(times(band, U)), 0 if low == 1 else 3840)
        self.assertTrue(inspect(*make_pair(20260, 100, 1920))[1][0]["masked_replay_s"])

    def test_source_clock_channel_and_skip(self):
        a, b = sounds(5242, 3840)
        rows = [dict(start_s=.48*i, end_s=round(.48*i+.48, 2), original_audio_s=.48*(i+1),
                     original_video_s=.48*(i+1), source_channel="L" if i < 4 else "R")
                for i in range(8)]
        track = SimpleNamespace(start=0, end=3.84, rate=48000)
        stereo = np.column_stack((a, b))
        with patch.object(ct, "native", side_effect=[a[:, None], np.roll(stereo, 23040, axis=0)]):
            out = ct.upper_bands(["a", "b"], [track]*2, [(rows, [])])
        l, r = out["pairs"]
        self.assertFalse(times(l["bands"][2], O))
        self.assertEqual(times(r["bands"][2], O), set(range(1920, 3360)))
        self.assertEqual(r["bands"][2]["balance"][0]["original_start_s"], 2.4)
        self.assertEqual(r["skipped_s"], [[3.36, 3.84]])
        self.assertIn("channel_change", {j["reason"] for j in out["joints_unchecked"]})


def matrix():
    for codec in ("pcm", "64k", "48k"):
        for length, db, high in [(0, -35, 0), (0, -35, .2), (100, -35, 0),
                                 (3840, -35, 0), (3840, -51, 0), (960, -35, .2)]:
            truth = set(range(1920-length//2, 1920+length//2))
            for reverse in (False, True):
                total = np.zeros(4, int)
                for seed in range(5251, 5254):
                    a, b = sounds(seed, length, db, high=high)
                    if reverse:
                        a, b = b, a
                    band = inspect(a, roundtrip(.65*b, codec))[1][0]
                    yes, no = (O, C) if reverse else (C, O)
                    found = times(band, yes)
                    total += [len(truth-found), len(found-truth), len(times(band, no)), len(times(band, U))]
                print(codec, length, db, high, yes, *total)


if __name__ == "__main__":
    matrix()


def mp4_check():
    import subprocess
    from pathlib import Path
    from tempfile import TemporaryDirectory

    def encode(path, audio, codec):
        opts = ["-c:a", "flac", "-strict", "-2"] if codec == "flac" else ["-c:a", "aac", "-b:a", codec]
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                        "testsrc2=s=192x108:r=25:d=3.84", "-f", "f32le", "-ar", "48000",
                        "-ac", "1", "-i", "-", "-c:v", "mpeg4", "-bf", "0", *opts, str(path)],
                       input=audio.astype("<f4").tobytes(), check=True, timeout=60)

    with TemporaryDirectory() as directory:
        for codec in ("flac", "64k"):
            for length in (0, 100, 3840):
                a, b = sounds(5261, length)
                for key, src, cut in ((C, a, b), (O, b, a)):
                    prefix = Path(directory)/f"{codec}-{length}-{key}"
                    orig, clip = prefix.with_suffix(".orig.mp4"), prefix.with_suffix(".cut.mp4")
                    encode(orig, src, "flac")
                    encode(clip, .65*cut, codec)
                    report = ct.compare(str(clip), str(orig))
                    assert report["review_credit"] is False
                    assert report["windows"], report.get("reason")
                    band = report["upper_bands"]["pairs"][0]["bands"][2]
                    print(codec, length, key, band["state"], len(times(band, C)), len(times(band, O)))
                    assert bool(times(band, key)) == bool(length)
                    assert not times(band, O if key == C else C)
