"""Listening priorities, synthetic MP4. Run directly for codec measurements."""
from collections import Counter
from types import SimpleNamespace
import unittest

import test_clip_channels as fixture
from test_clip_channels import ct, np, START, LENGTH


@unittest.skipIf(np is None, "optional numpy")
class Residual(unittest.TestCase):
    def test_bounds(self):
        rows = [dict(start_s=i*.48, end_s=(i+1)*.48, listen="first")
                for i in (0, 1, 4, 9)]
        self.assertEqual(ct.listen_first(rows, 4.85), [[0, 2.88], [3.84, 4.85]])
        self.assertEqual(ct.listen_first([], 1), [])

    def test_guardrails(self):
        samples = np.random.default_rng(827).normal(size=(8*ct.STEP, 2))
        def labels(data, n=8, offset=0):
            rows = [dict(start_s=i*.48, original_audio_s=i*.48+offset,
                         source_channel="R") for i in range(n)]
            ct.listening_hints(rows, SimpleNamespace(pcm=data, start=0),
                               SimpleNamespace(pcm=samples, start=0), 0)
            return [r["listen"] for r in rows]
        swap = samples[:, ::-1]*.6+.1
        self.assertEqual(labels(swap), ["full"]*8)
        self.assertEqual(labels(swap, 4), ["few_samples"]*4)
        self.assertEqual(labels(swap, offset=.5/ct.RATE), ["unmeasured"]*8)
        self.assertEqual(labels(swap+.14*samples), ["high_background"]*8)
        self.assertEqual(labels(swap[:7*ct.STEP]), ["full"]*7+["unmeasured"])

    def test_local_loss(self):
        for edit in ("same", "drop", "move", "short"):
            rows = trial("flac", 20, edit)
            self.assertEqual(len(rows), 8)
            self.assertEqual([i for i, r in enumerate(rows) if r["listen"] == "first"],
                             dict(same=[], drop=[3, 4], move=[3, 4], short=[3])[edit])
            self.assertTrue(all(r["relative_ms"] == 0 for r in rows))


def trial(codec, db, edit, hz=None):
    fixture.Channels.setUpClass()
    try:
        c = fixture.Channels()
        t = np.arange(len(c.left))/48000
        tone = np.sin(2*np.pi*(hz or 310)*t + 3*np.sin(77*t))
        tone *= .65+.35*np.cos(39*t)
        weak = tone*(c.left.std()/tone.std())*10**(-db/20)
        signal = c.left+weak
        cut = signal[START:START+LENGTH].copy()
        begin = 3*LENGTH//8
        end = begin+(7200 if edit == "short" else LENGTH//4)
        if edit != "same":
            sl = slice(START+begin, START+end)
            cut[begin:end] = c.left[sl]
            if edit == "move":
                cut[begin:end] += weak[sl.start+9600:sl.stop+9600]
        src = c.mux("source", (signal,), False, "flac")
        path = c.mux("excerpt", (cut*.87,), True, "flac")
        if codec != "flac":
            dest = c.root/"compressed.mp4"
            fixture.fixtures.ff("-i", path, "-c:v", "copy", "-c:a", "aac", "-b:a", codec, dest)
            path = dest
        before = [ct.media.fingerprint(p) for p in (path, src)]
        out = ct.compare(path, src)
        assert not out["review_credit"] and before == [ct.media.fingerprint(p) for p in (path, src)]
        return out["windows"]
    finally:
        fixture.Channels.doClassCleanups()


if __name__ == "__main__":
    for codec in ("flac", "256k", "128k", "64k"):
        for db in (20, 30):
            for edit in ("same", "drop", "move", "short"):
                rows = trial(codec, db, edit)
                print(codec, db, edit, Counter(r["listen"] for r in rows),
                      [r["start_s"] for r in rows if r["listen"] == "first"],
                      {r["relative_ms"] for r in rows}, flush=True)
