"""V54. Synthetic pictures only. No network or real recordings."""
from fractions import Fraction as F
from types import SimpleNamespace
import unittest

import clip_timing as ct


class Bounds(unittest.TestCase):
    def test_held_frame_repeat_and_unknown_tail(self):
        src = SimpleNamespace(video_bounds=[(F(1, 4), F(1)), (F(1), F(1))])
        clip = SimpleNamespace(start=0, audio_begin=F(0),
                               video_bounds=[(F(0), F(1, 4)), (F(12, 25), F(2))])
        matches = {0: [(0, 0)], ct.STEP: [(1, 0)]}
        rows = [dict(start_s=0), dict(start_s=.48)]
        out = ct.original_picture(clip, src, matches, [(rows, []), (rows, [])])
        self.assertEqual(out["anchor_frames"], 1)
        self.assertEqual(out["unmatched_s"], [[.73, 1.]])
        self.assertEqual(out["video_s"], [.25, None])
        self.assertEqual(out["tail"], "unknown")
        self.assertEqual(out["unanchored_frames"], [1])
        out = ct.original_picture(clip, src, matches, [(rows[:1], [])])
        self.assertEqual(out["unmatched_s"], [[.5, 1.]])

    def test_unavailable(self):
        self.assertEqual(ct.compare("invalid", "invalid")["original_picture"],
                         {"state": "unavailable"})


@unittest.skipIf(ct.np is None, "needs numpy")
class Picture(unittest.TestCase):
    def setUp(self):
        rng = ct.np.random.default_rng(94301)
        self.frames = rng.integers(30, 220, (144, ct.PIXELS)).astype("f")
        self.sound = rng.normal(0, .07, (144*320, 2))

    def track(self, frames, sound):
        return SimpleNamespace(frames=frames, times=ct.np.arange(len(frames))/25,
                               video_bounds=[(F(i, 25), F(i+1, 25)) for i in range(len(frames))],
                               audio_begin=F(0), pcm=sound, start=0, end=max(len(frames)/25, len(sound)/8000))

    def check_pair(self, clip, src):
        pairs = {}
        results = ct.evidence(clip, src, picture_anchors=pairs)
        self.assertEqual(results, ct.evidence(clip, src))
        return ct.original_picture(clip, src, pairs, results)

    def test_single_replacement_and_local_change(self):
        for channels in (1, 2):
            sound = self.sound[:, :channels]
            src = self.track(self.frames, sound)
            frames = self.frames.copy()
            frames[12] = frames[11]
            frames[47, :4] += 21
            frames[80, :4] += 19  # known miss, below the heuristic
            frames[-1] = frames[-2]
            out = self.check_pair(self.track(frames, sound), src)
            self.assertEqual(out["unanchored_frames"], [0, 12, 47, 143])
            self.assertEqual(out["unmatched_s"], [[0, .04], [.48, .52], [1.88, 1.92], [5.72, 5.76]])

    def test_cut_and_audio_end(self):
        src = self.track(self.frames, self.sound)
        clip = self.track(ct.np.delete(self.frames, slice(48, 96), 0),
                          ct.np.delete(self.sound, slice(48*320, 96*320), 0))
        self.assertEqual(self.check_pair(clip, src)["unmatched_s"], [[0, .04], [1.92, 3.84]])
        short = self.track(self.frames, self.sound[:96*320])
        self.assertEqual(self.check_pair(short, short)["unmatched_s"], [[0, .04], [3.84, 5.76]])
        long = self.track(self.frames[:96], self.sound)
        self.assertEqual(self.check_pair(long, long)["video_s"], [0, 3.84])

    def test_no_alignment(self):
        for frames, sound in [(self.frames*0, self.sound),
                              (ct.np.tile(self.frames[:12], (12, 1)), self.sound),
                              (self.frames, self.sound*0)]:
            src = self.track(frames, sound)
            out = self.check_pair(src, src)
            self.assertEqual(out["state"], "no_alignment")
            self.assertEqual(out["unmatched_s"], [[0, 5.76]])
