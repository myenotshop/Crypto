"""V53. Local artificial signals only."""
import unittest
from types import SimpleNamespace as Track
from unittest.mock import patch

import clip_timing as ct


def windows(*items):
    return [dict(original_audio_s=t, source_channel=k) for k, t in items], []


class Coverage(unittest.TestCase):
    def test_union_per_source(self):
        source = Track(start=.5, samples=96001, rate=48000, end=12)
        a = windows(("R", 1.46), ("L", .98), ("R", .5), ("R", .5))
        b = windows(("L", .5), ("R", .74), ("L", .5))
        data = ct.original_coverage(source, [a, b])
        self.assertEqual(data["audio_s"], [.5, 2.500021])
        self.assertEqual(data["channels"]["L"]["unmatched_s"], [[1.46, 2.500021]])
        self.assertEqual(data["channels"]["R"]["unmatched_s"], [[1.22, 1.46], [1.94, 2.500021]])

    def test_edges_and_absent_channel(self):
        source = Track(start=.1, samples=48000, rate=48000)
        data = ct.original_coverage(source, [windows(("R", .05), ("R", .9)), windows()])
        self.assertEqual(data["channels"]["L"], dict(state="no_alignment", unmatched_s=[[.1, 1.1]]))
        self.assertEqual(data["channels"]["R"]["unmatched_s"], [[.53, .9]])
        with patch.object(ct, "np", None):
            report = ct.compare("", "")
        self.assertEqual(report["original_coverage"], {"state": "unavailable"})
        self.assertFalse(report["review_credit"])

    @unittest.skipIf(ct.np is None, "numpy")
    def test_cut_and_quiet_layer(self):
        np = ct.np
        rng = np.random.default_rng(5352)
        pcm = rng.normal(0, .08, (12*8000, 1))
        frames = rng.uniform(0, 255, (300, 576)).astype("f")

        def make(signal, images):
            return Track(start=0, samples=len(signal), rate=8000, end=len(signal)/8000,
                         pcm=signal, times=np.arange(len(images))/25, frames=images)

        def gaps(cut, src):
            result = ct.evidence(cut, src)
            return ct.original_coverage(src, result)["channels"]["mono"]["unmatched_s"]

        base = make(pcm, frames)
        for left, right in [(3.84, 5.76), (4.52, 6.52)]:
            def splice(x, rate):
                return np.concatenate([x[:round(rate*left)], x[round(rate*right):]])
            missing = gaps(make(splice(pcm, 8000), splice(frames, 25)), base)
            self.assertTrue(any(a <= left and b >= right for a, b in missing), missing)
            if left == 3.84:
                self.assertEqual(missing, [[left, right]])
        mix = pcm.copy()
        mix[24000:56000] += rng.normal(0, .008, (32000, 1))
        # Document a blind spot. Matching the dominant signal gives no credit.
        self.assertEqual(gaps(base, make(mix, frames)), [])

    @unittest.skipIf(ct.np is None, "numpy")
    def test_container(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from test_clip_timing import Timing, ff
        with TemporaryDirectory() as root:
            original, clip = (Path(root)/n for n in ("source.mp4", "cut.mp4"))
            Timing.make(original)
            ff("-i", original, "-c:v", "copy", "-af",
               "atrim=end=3.84,asetpts=N/SR/TB", "-c:a", "flac", "-strict", -2, clip)
            report = ct.compare(clip, original)
            self.assertFalse(report["review_credit"])
            data = report["original_coverage"]
            self.assertEqual(data["state"], "computed", report.get("reason"))
            self.assertEqual(data["channels"]["mono"]["unmatched_s"], [[3.84, 9]])
            reverse = ct.compare(original, clip)["original_coverage"]
            self.assertEqual(reverse["audio_s"], [0, 3.84])
            self.assertEqual(reverse["channels"]["mono"]["unmatched_s"], [])

    @unittest.skipIf(ct.np is None, "numpy")
    def test_swap_repeat_and_silence(self):
        np = ct.np
        rng = np.random.default_rng(5354)
        data = rng.normal(0, .08, (76800, 2))
        images = rng.uniform(0, 255, (240, 576)).astype("f")

        def track(x, y):
            return Track(start=0, samples=len(x), rate=8000, end=len(x)/8000,
                         pcm=x, frames=y, times=np.arange(len(y))/25)

        src = track(data, images)

        def gaps(x, y):
            rows = ct.evidence(track(x, y), src)
            channels = ct.original_coverage(src, rows)["channels"]
            return [channels[k]["unmatched_s"] for k in "LR"]

        self.assertEqual(gaps(data[:, ::-1], images), [[], []])
        x = data.copy()
        x[38400:, 0] = data[38400:, 1]
        x[38400:, 1] = 0
        self.assertEqual(gaps(x, images), [[[4.8, 9.6]], []])
        self.assertEqual(gaps(data*0, images), [[[0, 9.6]], [[0, 9.6]]])
        for order in ([1, 0], [0, 0, 1]):
            def reorder(a):
                return np.concatenate([np.split(a, 2)[i] for i in order])
            self.assertEqual(gaps(reorder(data), reorder(images)), [[], []])
