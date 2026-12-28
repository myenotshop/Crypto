"""V47. Run as a script for additional synthetic MP4 trials."""
import json
import unittest

import test_clip_bands as bands

fx = bands.fx
ct, np = bands.ct, bands.np


def sample(kind, length=100, at=1590, seed=479):
    x, tone = bands.signals(25, 9200)
    rng = np.random.default_rng(seed)
    def noise():
        z = np.fft.rfft(rng.standard_normal(x.size))
        z[:66400] = z[85760:] = 0
        n = np.fft.irfft(z)
        return n*(tone.std()/n.std())
    a, b = noise(), noise()
    if kind == "tone":
        a, b = tone, bands.signals(25, 9225)[1]
    elif kind == "mix":
        b = tone
    elif kind == "masked":
        a, b = a*3.2+tone, a*3.2+bands.signals(25, 9800)[1]
    elif kind == "half":
        b = (a+b)/np.sqrt(2)
    elif kind == "control":
        b = a
    elif kind != "noise":
        raise ValueError(kind)
    sl = slice(fx.START, fx.START+fx.LENGTH)
    src = x+a
    cut = src[sl].copy()
    region = slice(at*48, (at+length)*48)
    cut[region] = (x+b)[sl][region]
    return src, .72*cut


def trial(case, codec, *args):
    src, cut = sample(*args)
    original = case.mux("src", (src,), False, "flac")
    path = case.mux("excerpt", (cut,), True, "flac")
    if codec != "flac":
        dst = case.root/"converted.mp4"
        fx.fixtures.ff("-y", "-i", path, "-c:v", "copy", "-c:a", "aac", "-b:a", codec, dst)
        path = dst
    report = ct.compare(path, original)
    json.dumps(report, allow_nan=False)
    assert not report["review_credit"]
    if not report["windows"]:
        return [], [], ["no_alignment"]
    item = report["upper_bands"]["pairs"][0]["bands"][2]
    shapes = item["shape_blocks"]
    return (item.get("drops_s", []), [s for r in shapes for s in r.get("changes_s", [])],
            [r["state"] for r in shapes if r["state"] != "local_only"])


def block(kind, delay=0, length=100, at=1590):
    src, cut = sample(kind, length, at)
    pos = 69120
    def spec(z, offset):
        return ct.spectra(z[:, None], 48000, offset/48000, 0)
    return ct.shape_block(spec(cut, pos), spec(src, fx.START+pos+delay), 1.44)[2][2]


@unittest.skipIf(np is None, "optional numpy")
class Shape(unittest.TestCase):
    def test_delay(self):
        for delay in (0, 10, -24, 43, -43):
            self.assertEqual(block("control", delay)["changes_s"], [])
            item = block("noise", delay)
            self.assertLessEqual(abs(item["correction_us"]-delay/0.048), 5)
            self.assertTrue(any(a <= 1.61 and b >= 1.67 for a,b in item["changes_s"]))
        self.assertEqual(block("noise", 90)["state"], "uncertain_delay")

    def test_background(self):
        self.assertEqual(block("noise", length=480, at=1440)["state"], "high_background")
        silent = np.zeros((23, 961), complex)
        self.assertEqual(ct.shape_block(silent, silent, 0)[2][2]["state"], "uncertain_delay")

    def test_gap_and_rate(self):
        src, cut = sample("noise")
        def one(i):
            start = i*.48
            a = ct.spectra(cut[:, None], 48000, start, 0)
            b = ct.spectra(src[:, None], 48000, start+1.92, 0)
            return (start, *ct.shape_block(a, b, start))
        report = ct.band_report([one(2), one(4)], [48000]*2, 3.84)[2]
        self.assertEqual(report["shape_replay_s"], [])
        full = ct.band_report([one(2), one(3), one(4)], [48000]*2, 3.84)[2]
        self.assertEqual(full["shape_replay_s"], [[1.1, 2.18]])
        a = ct.spectra(cut[::3, None], 16000, 0, 0)
        b = ct.spectra(src[:, None], 48000, 1.92, 0)
        result = ct.band_report([(0, *ct.shape_block(a, b, 0))], [16000, 48000], .48)
        self.assertEqual(result[2]["state"], "outside_band")
        self.assertNotIn("shape_blocks", result[2])

    def test_mp4(self):
        fx.Channels.setUpClass()
        self.addCleanup(fx.Channels.doClassCleanups)
        case = fx.Channels()
        for codec in ("flac", "128k"):
            for kind in ("tone", "noise", "control"):
                drops, changes, refused = trial(case, codec, kind)
                self.assertFalse(drops or refused)
                if kind == "control":
                    self.assertFalse(changes)
                else:
                    self.assertTrue(any(a <= 1.61 and b >= 1.67 for a,b in changes))


if __name__ == "__main__":
    fx.Channels.setUpClass()
    try:
        for codec in ("flac", "128k", "64k", "32k"):
            for kind, length, at in [
                ("control", 100, 1590), ("tone", 100, 1590), ("noise", 100, 1590),
                ("mix", 100, 1590), ("half", 100, 1590), ("masked", 100, 1590),
                ("noise", 40, 1590), ("noise", 40, 1420), ("noise", 100, 1390)]:
                print(codec, kind, length, at, *trial(fx.Channels(), codec, kind, length, at), flush=True)
    finally:
        fx.Channels.doClassCleanups()
