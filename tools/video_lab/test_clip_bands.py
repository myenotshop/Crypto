"""Synthetic audio only. Run directly for the V46 codec matrix."""
import unittest
from unittest.mock import patch

import test_clip_channels as fx

ct, np = fx.ct, fx.np


def signals(db=30, hz=9450, wide=False):
    rng = np.random.default_rng(46028)
    n = 8*48000
    x = rng.normal(size=n)
    if not wide:
        f = np.fft.rfftfreq(n, 1/48000)
        x = np.fft.irfft(np.fft.rfft(x)*((f > 350) & (f < 2900)))
    x *= .09/x.std()
    t = np.arange(n)/48000
    detail = np.cos(2*np.pi*hz*t+.65*np.sin(55*t))
    return x, detail*(x.std()/detail.std())*10**(-db/20)


def run(case, codec, action, hz=9450, db=30, wide=False, rate=48000):
    x, d = signals(db, hz, wide)
    cut = slice(fx.START, fx.START+fx.LENGTH)
    z = (x+d)[cut].copy()
    region = slice(67104, 71904)  # 1.398..1.498, crosses a 480 ms boundary
    if action == "all":
        z = x[cut].copy()
    elif action == "swap":
        z[region] = (x+signals(db, hz+600, wide)[1])[cut][region]
    elif action == "drop":
        z[region] = x[cut][region]
    elif action == "short":
        z[72000:72960] = x[cut][72000:72960]
    original = case.mux("original", (x+d,), False, "flac")
    path = case.mux("cut", (.75*z,), True, "flac")
    if codec != "flac" or rate != 48000:
        dest = case.root/"new.mp4"
        args = ["-c:a", "flac", "-strict", -2] if codec=="flac" else ["-c:a", "aac", "-b:a", codec]
        fx.fixtures.ff("-y", "-i", path, "-c:v", "copy", "-ar", rate, *args, dest)
        path = dest
    before = [ct.media.fingerprint(p) for p in (path, original)]
    out = ct.compare(path, original)
    assert before == [ct.media.fingerprint(p) for p in (path, original)]
    assert not out["review_credit"]
    return out


@unittest.skipIf(np is None, "optional numpy")
class Bands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fx.Channels.setUpClass()
        cls.addClassCleanup(fx.Channels.doClassCleanups)
        cls.case = fx.Channels()

    def test_local(self):
        for action in ("same", "drop", "all", "swap"):
            out = run(self.case, "flac", action)
            self.assertEqual(len(out["windows"]), 8)
            self.assertEqual({r["relative_ms"] for r in out["windows"]}, {0})
            item = out["upper_bands"]["pairs"][0]["bands"][2]
            if action == "all":
                self.assertEqual(item["state"], "overall_drop")
            elif action == "drop":
                self.assertTrue(any(a < 1.498 and b > 1.398 for a,b in item["drops_s"]))
                self.assertTrue(item["replay_s"])
            else:
                self.assertEqual(item["drops_s"], [])

    def test_rate(self):
        out = run(self.case, "flac", "drop", rate=16000)
        self.assertEqual(out["upper_bands"]["pairs"][0]["bands"][2]["unavailable"], ["clip"])

    def test_native_failure(self):
        with patch.object(ct, "native", side_effect=ValueError):
            out = run(self.case, "flac", "same")
        self.assertEqual(out["upper_bands"]["state"], "unavailable")
        self.assertEqual(len(out["windows"]), 8)
        self.assertEqual(ct.upper_bands([], [], [([], [])])["state"], "no_alignment")

    def test_stereo(self):
        x, d = signals()
        sl = slice(fx.START, fx.START+fx.LENGTH)
        z = (x+d)[sl].copy()
        z[24000:36000] = x[sl][24000:36000]
        out = self.case.run_pair((x+d, self.case.left), (self.case.left[sl], z))
        left, right = out["upper_bands"]["pairs"]
        self.assertEqual((left["original_channel"], right["original_channel"]), ("R", "L"))
        self.assertFalse(any(b.get("drops_s") for b in left["bands"]))
        self.assertTrue(right["bands"][2]["drops_s"])


if __name__ == "__main__":
    Bands.setUpClass()
    try:
        for codec in ("flac", "128k", "64k"):
            for hz, db, wide in ((9450, 30, False), (6300, 15, True), (14100, 40, False)):
                for action in ("same", "drop", "swap", "short", "all"):
                    out = run(Bands.case, codec, action, hz, db, wide)
                    pairs = out["upper_bands"].get("pairs", [])
                    bands = pairs[0]["bands"] if pairs else []
                    print(codec, hz, db, action, len(out["windows"]), len(out.get("listen_first_s", [])),
                          [(b["hz"][0], b["state"], b.get("drops_s")) for b in bands
                           if b.get("drops_s") or b["hz"][0] <= hz < b["hz"][1]], flush=True)
    finally:
        Bands.doClassCleanups()
