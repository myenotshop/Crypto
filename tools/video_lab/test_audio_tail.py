"""No external fixtures. Test packet-aligned edits and AAC decoder padding."""
from pathlib import Path
import subprocess
import tempfile
import unittest

import anchor_review
import clip_timing as ct
import media

np = ct.np


def make(path, rate, scale, count, tone):
    data = np.zeros(count, dtype="<f4")
    if tone:
        data[-960:-80] = .4*np.sin(2*np.pi*1330*np.arange(880)/rate)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                    "color=s=96x64:r=25:d=2.4", "-f", "f32le", "-ar", str(rate),
                    "-ac", "1", "-i", "pipe:0", "-c:v", "libx264", "-bf", "0",
                    "-threads", "1", "-c:a", "aac", "-b:a", "128k",
                    "-movie_timescale", str(scale), str(path)],
                   input=data.tobytes(), timeout=30, check=True)


@unittest.skipIf(np is None, "NumPy")
class AudioTail(unittest.TestCase):
    def test_stored_vs_decoded(self):
        with tempfile.TemporaryDirectory() as folder:
            for rate, n, scale, used, overrun in [
                    (32000, 78300, 10, 76800, 0),
                    (32000, 78300, 32000, 78300, 0),
                    (48000, 98300, 10, 96000, 256)]:
                for tone in (False, True):
                    with self.subTest(rate=rate, scale=scale, tone=tone):
                        path = Path(folder)/f"{rate}-{scale}-{tone}.mp4"
                        make(path, rate, scale, n, tone)
                        digest = media.fingerprint(path)
                        info = media.inspect_media(path)
                        track = ct.decode(path, info)
                        clock = anchor_review.clock_review(info, track)
                        edit = clock["mp4"]["audio_edit"]
                        self.assertEqual(track.samples, used)
                        self.assertEqual(edit["comparison_samples"], used)
                        self.assertEqual(edit["stored_after_start_samples"], n)
                        self.assertEqual(edit["packet_overrun_samples"], overrun)
                        self.assertEqual(edit["excluded_whole_packet_samples"], n-used-overrun)
                        self.assertEqual(edit["excluded_stored_samples"], n-used)
                        self.assertEqual(edit["excluded_decoded_samples"],
                                         edit["decoded_samples"]-used)
                        for report in (clock, info["edit_clock"]):
                            self.assertEqual("исключён хвост" in report["note"], n > used)
                            if n > used:
                                self.assertIn(f"{n-used} отсч.", report["note"])
                        self.assertEqual(digest, media.fingerprint(path))

    def test_pair(self):
        with tempfile.TemporaryDirectory() as folder:
            clip, original = (Path(folder)/name for name in ("a.mp4", "b.mp4"))
            make(clip, 32000, 10, 78300, True)
            make(original, 32000, 32000, 78300, True)
            result = ct.compare(clip, original)
            self.assertFalse(result["review_credit"])
            for key, count in [("clip", 1500), ("original", 0)]:
                edit = result["inputs"][key]["audio_edit"]
                self.assertEqual(edit["excluded_stored_samples"], count)
