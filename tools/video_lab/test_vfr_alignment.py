"""Synthetic variable presentation times with independent audio offsets."""
from pathlib import Path
import tempfile
import unittest

import anchor_review
import clip_timing as ct
import media
import test_clip_timing as fixtures


def make(path, expression, skip):
    # One extra end sample: some muxers give it zero duration at the
    # edit boundary. Count only displayed samples, never infer the tail.
    fixtures.Timing.make(
        path, image="testsrc2=s=192x128:r=25:d=6.04",
        audio=("anoisesrc=color=pink:r=48000:d=8:seed=488,"
               f"atrim=start_sample={skip}:end_sample={skip+288000},asetpts=PTS-STARTPTS"),
        extra=("-vf", "settb=1/50000,setpts=2000*N+" + expression,
               "-fps_mode", "passthrough", "-enc_time_base:v", "1/50000",
               "-video_track_timescale", "50000", "-movie_timescale", "50000"))


@unittest.skipIf(ct.np is None, "optional numpy")
class VariableClock(unittest.TestCase):
    def test_close_frames(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "close.mp4"
            make(path, r"1999*eq(N\,75)", 0)
            result = anchor_review.review(path)
            self.assertEqual(result["state"], "local_only", result.get("reason"))
            clock, coverage = result["timing"], result["coverage"]
            self.assertIn("variable_frame_duration", clock["intake"]["flags"])
            rows = result["anchor_trace"]["rows"]
            self.assertEqual(len(rows), coverage["stored_samples"] - coverage["excluded_end"])
            self.assertGreaterEqual(len(rows), 150)
            self.assertEqual([row["first_s"] for row in rows],
                             [(2000*i + 1999*(i == 75))/50000 for i in range(len(rows))])
            self.assertIn(74, [h["frame"] for h in clock["holds"]])
            info = media.inspect_media(path)
            for flag in ("timestamp_gap", "timestamp_overlap", "non_increasing_pts"):
                with self.assertRaises(media.IntakeError):
                    ct.decode(path, dict(info, flags=info["flags"]+[flag]))

    def test_offsets(self):
        with tempfile.TemporaryDirectory() as root:
            for i, expr in enumerate((r"500*mod(N\,2)", r"mod(N*1477\,1921)")):
                with self.subTest(expr=expr):
                    a, b = [Path(root)/f"{i}-{n}.mp4" for n in (0, 1)]
                    make(a, expr, 0)
                    make(b, expr, 9600)
                    for clip, src, expected in [(b, a, 200), (a, b, -200)]:
                        out = ct.compare(clip, src)
                        self.assertFalse(out["review_credit"])
                        self.assertEqual(out["state"], "local_estimates", out.get("reason"))
                        self.assertIn("variable_frame_duration", out["inputs"]["clip"]["flags"])
                        self.assertGreaterEqual(len(out["windows"]), 8)
                        for row in out["windows"]:
                            self.assertAlmostEqual(row["relative_ms"], expected, delta=1)
                            self.assertAlmostEqual(row["original_video_s"], row["start_s"], places=6)
                        self.assertEqual(out["picture_detail"]["state"], "local_only")
                        self.assertEqual(out["faint_lines"]["state"], "local_only")

    def test_missing_frames_inside_and_across_windows(self):
        with tempfile.TemporaryDirectory() as root:
            original = Path(root)/"original.mp4"
            fixtures.Timing.make(original)
            for last in (77, 101):
                with self.subTest(last=last):
                    cut = Path(root)/f"cut-{last}.mp4"
                    fixtures.Timing.make(cut, extra=(
                        "-vf", f"select='not(between(n,77,{last}))'", "-fps_mode", "vfr"))
                    out = ct.compare(cut, original)
                    self.assertFalse(out["review_credit"])
                    self.assertTrue(out["windows"])
                    self.assertIn("original_picture.unmatched_s", out["note"])
                    gaps = out["original_picture"]["unmatched_s"]
                    self.assertTrue(any(a <= 77/25 and b >= (last+1)/25 for a, b in gaps))
                    if last == 101:
                        self.assertTrue(any(a <= 3.08 and b >= 4.08 for a, b in out["unverified_s"]))
