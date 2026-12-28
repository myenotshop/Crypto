"""Synthetic MP4 controls for the first audio timestamp and refusal reasons."""
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

import clip_timing
import media


def make(path, rate, delay, fragmented=False):
    extra = ["-movflags", "frag_keyframe+empty_moov"] if fragmented else []
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
        "color=s=96x64:r=25:d=1.2", "-itsoffset", delay, "-f", "lavfi", "-i",
        f"sine=frequency=920:duration=1:sample_rate={rate}", "-af",
        "volume='between(t,0.2,0.3)':eval=frame", "-c:v", "libx264",
        "-threads", "1", "-bf", "0", "-g", "10", "-c:a", "aac",
        "-movie_timescale", "1000", *extra, str(path)], check=True, timeout=30)


class AudioOrigin(unittest.TestCase):
    def test_first_edit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for i, (rate, delay, reason) in enumerate([
                    (48000, "0", None), (48000, "0.06", None),
                    (44100, "0.06", "fractional_empty_edit"),
                    (48000, "0", "edit_rate"), (48000, "0", "fragmented")]):
                with self.subTest(reason=reason, delay=delay):
                    path = root / f"{i}.mp4"
                    make(path, rate, delay, reason == "fragmented")
                    if reason == "edit_rate":
                        # Only our own v0 single-entry audio edit.
                        data = bytearray(path.read_bytes())
                        pos = data.index(b"elst", data.rindex(b"trak"))
                        self.assertEqual(struct.unpack_from(">II", data, pos+4), (0, 1))
                        self.assertEqual(struct.unpack_from(">I", data, pos+20), (65536,))
                        struct.pack_into(">I", data, pos+20, 131072)
                        path.write_bytes(data)
                    digest = media.fingerprint(path)
                    info = media.inspect_media(path)
                    clock = info["edit_clock"]
                    self.assertEqual(clock["state"], "unknown" if reason else "aligned")
                    self.assertEqual(clock.get("reason"), reason)
                    if reason:
                        self.assertIn("mp4_clock_unknown", info["flags"])
                        with self.assertRaises(media.IntakeError) as exc:
                            clip_timing.decode(path, info)
                        self.assertIn(clock["note"], str(exc.exception))
                        if reason == "fractional_empty_edit":
                            self.assertIn("1587 + 3/5", clock["note"])
                            self.assertIn("звука", clock["note"])
                    self.assertEqual(digest, media.fingerprint(path))
