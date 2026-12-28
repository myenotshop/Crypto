"""V48 synthetic junctions. Run directly to print the codec matrix."""
from unittest.mock import patch
import json
import unittest

import test_clip_shape as signals

ct, np, fx = signals.ct, signals.np, signals.fx


def spans(band, dense=True):
    rows = band["shape_blocks"] + (band["shape_10ms"] if dense else [])
    return [s for row in rows for s in row.get("changes_s", [])]


def hit(changes, at, size):
    return any(min(round(b*1000), at+size)-max(round(a*1000), at) >= size/2
               for a, b in changes)


def simulate(kind="noise", size=20, at=1430, seed=4801, **updates):
    src, cut = signals.sample(kind, size, at, seed)
    left = dict(start_s=.96, end_s=1.44, original_audio_s=2.88,
                original_video_s=2.88, source_channel="L")
    right = dict(start_s=1.44, end_s=1.92, original_audio_s=3.36,
                 original_video_s=3.36, source_channel="L")
    right.update(updates)
    track = ct.SimpleNamespace(start=0, end=3.84, rate=48000)
    with patch.object(ct, "native", side_effect=[cut[:, None], np.column_stack([src, src])]):
        return ct.upper_bands(["cut","src"], [track]*2, [([left, right], []), ([], [])])


@unittest.skipIf(np is None, "optional numpy")
class Joints(unittest.TestCase):
    def test_odd_rate(self):
        pcm = np.random.default_rng(48).normal(size=(10584, 1))
        dense = ct.spectra(pcm, 22050, 0, 0, dense=True)
        self.assertEqual(len(dense), 45)
        np.testing.assert_allclose(dense[::2], ct.spectra(pcm, 22050, 0, 0))

    def test_offsets(self):
        for size in (20, 40, 60):
            for delta in (-22, -7, 0, 13, 24):
                at = 1440-size//2+delta
                out = simulate(size=size, at=at)
                self.assertFalse(out["joints_unchecked"])
                band = out["pairs"][0]["bands"][2]
                self.assertTrue(hit(spans(band), at, size), (at, size))
                self.assertTrue(hit(band["shape_replay_s"], at, size))
        self.assertFalse(spans(simulate("control")["pairs"][0]["bands"][2]))

    def test_unsafe(self):
        for why, change in [
                ("gap", dict(start_s=1.92, end_s=2.4, original_audio_s=3.84)),
                ("channel_change", dict(source_channel="R")),
                ("original_audio_jump", dict(original_audio_s=3.36025)),
                ("original_video_jump", dict(original_video_s=3.3585)),
                ("uncertain_delay", dict(original_audio_s=3.36, end_s=1.92))]:
            if why == "uncertain_delay":
                with patch.object(ct, "spectra", return_value=None):
                    out = simulate(**change)
            else:
                out = simulate(**change)
            self.assertEqual(out["joints_unchecked"][0]["reason"], why)
            for pair in out["pairs"]:
                for band in pair["bands"]:
                    self.assertFalse(any(x["kind"]=="joint" for x in band.get("shape_10ms", [])))

    def test_file(self):
        fx.Channels.setUpClass()
        self.addCleanup(fx.Channels.doClassCleanups)
        for codec in ("flac", "128k"):
            report = media_trial(fx.Channels(), codec, "noise", 40, 4811)
            band = report["upper_bands"]["pairs"][0]["bands"][2]
            self.assertTrue(hit(spans(band), 1420, 40))
            self.assertFalse(report["review_credit"])


def media_trial(case, codec, kind, size, seed, shift=0):
    at = 1440-size//2
    src, cut = signals.sample(kind, size, at, seed)
    if shift:
        i = 1440*48
        cut[i:] = .72*src[fx.START+i+shift:fx.START+len(cut)+shift]
    original = case.mux("source", (src,), False, "flac")
    path = case.mux("clip", (cut,), True, "flac")
    if codec != "flac":
        dst = case.root/"aac.mp4"
        fx.fixtures.ff("-y", "-i", path, "-c:v", "copy", "-c:a", "aac", "-b:a", codec, dst)
        path = dst
    report = ct.compare(path, original)
    json.dumps(report, allow_nan=False)
    return report


def sweep():
    for size in (20, 40, 60):
        counts = [0]*4
        for seed in (483, 487, 493):
            for off in (-20, -10, 0, 10, 20):
                at = 1440-size//2+off
                for i, kind in enumerate(("noise", "control")):
                    band = simulate(kind, size, at, seed)["pairs"][0]["bands"][2]
                    for k in (0, 1):
                        changes = spans(band, k)
                        counts[2*i+k] += hit(changes, at, size) if not i else bool(changes)
        print(size, "hits V47/V48 and flagged controls V47/V48", counts)


if __name__ == "__main__":
    sweep()
    fx.Channels.setUpClass()
    try:
        for codec in ("flac", "128k", "64k", "32k"):
            for kind, size in [("noise",20), ("noise",40), ("tone",60), ("masked",40),
                               ("control",40), ("control",0)]:
                out = media_trial(fx.Channels(), codec, kind, size, 4823, 12 if not size else 0)
                up = out["upper_bands"]
                print(codec, kind, size, len(out["windows"]), end=" ")
                if up["state"] == "local_only":
                    band = up["pairs"][0]["bands"][2]
                    print(hit(spans(band, False),1440-size//2,size), spans(band),
                          up["joints_unchecked"], flush=True)
                else:
                    print(up["state"], flush=True)
    finally:
        fx.Channels.doClassCleanups()
