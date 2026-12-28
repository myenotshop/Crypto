"""Synthetic H.264 timing regressions. No personal recordings or network."""
from pathlib import Path
import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import anchor_review
import clip_timing
import media


def fixture(path, bframes, rate, ticks):
    selection = "+".join(f"eq(n,{t})" for t in ticks)
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
        f"testsrc2=s=144x96:r={rate}:d=2.6", "-f", "lavfi", "-i",
        "sine=f=610:r=48000:d=2", "-vf", f"select='{selection}'",
        "-fps_mode", "vfr", "-video_track_timescale", "1000",
        "-c:v", "libx264", "-threads", "1", "-bf", str(bframes),
        "-x264-params", "b-adapt=0", "-c:a", "aac", str(path)
    ], check=True, timeout=30)
    frames = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v",
        "-show_entries", "frame=pts,pict_type:stream=duration_ts",
        "-of", "json", str(path)
    ], timeout=30))
    return frames["frames"], frames["streams"][0]["duration_ts"]


add_frame = media.Track.add


def without_duration(track, row):
    # Reproduce probes with missing video duration, retaining real PTS and audio.
    if not track.audio:
        row = {k: v for k, v in row.items() if k not in ("duration", "pkt_duration")}
    add_frame(track, row)


class VideoBounds(unittest.TestCase):
    def test_steps(self):
        media._check_video_steps([4, 4], [8, 0])
        media._check_video_steps([4, 8], [0, 0])
        for durations, offsets in [([4, 0], [0, 0]), ([4, 8], [8, 0]), ([0], [0])]:
            with self.assertRaises(media.IntakeError):
                media._check_video_steps(durations, offsets)

    @unittest.skipIf(clip_timing.np is None, "optional numpy")
    def test_presentation(self):
        with tempfile.TemporaryDirectory() as root:
            for b, rate, alt, pause in [(2, 20, 0, 0), (0, 100, 1, 25),
                                        (2, 100, 1, 25), (2, 100, 0, 0)]:
                with self.subTest(b=b, rate=rate, alt=alt, pause=pause):
                    path = Path(root) / f"{b}-{rate}-{alt}-{pause}.mp4"
                    ticks = [i*(rate//20)-alt*(i%2)+pause*(i >= 21) for i in range(40)]
                    frames, end = fixture(path, b, rate, ticks)
                    expected = [t*1000//rate for t in ticks]
                    self.assertEqual([f["pts"] for f in frames], expected)
                    self.assertEqual(any(f["pict_type"] == "B" for f in frames), bool(b))
                    digest = media.fingerprint(path)
                    with patch.object(media.Track, "add", without_duration):
                        info = media.inspect_media(path)
                        self.assertIn("unknown_frame_duration", info["flags"])
                        self.assertEqual(info["edit_clock"]["state"], "aligned")
                        if b and rate == 100:
                            out = anchor_review.review(path)
                            self.assertEqual(out["state"], "unavailable")
                            self.assertEqual(out["reason"], "video_bounds")
                            self.assertNotIn("source_lines", out)
                            self.assertNotIn("anchor_trace", out)
                        else:
                            bounds = clip_timing.decode(path, info).video_bounds
                            self.assertEqual([a*1000 for a, _ in bounds], expected)
                            self.assertEqual([z*1000 for _, z in bounds], expected[1:]+[end])
                    self.assertEqual(media.fingerprint(path), digest)
