"""Synthetic AAC. The reference is the requested movie interval, not packet count."""
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

import anchor_review
import clip_timing as ct
import media

np = ct.np


def source(path, rate):
    t = np.arange(rate*3)/rate
    x = .48*np.sin(2*np.pi*1200*t)*(((t >= 1.966) & (t < 1.987)) |
                                    ((t >= 2.0001) & (t < 2.041)))
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "f32le", "-ar", str(rate),
                    "-ac", "1", "-i", "pipe:0", "-f", "lavfi", "-i",
                    "color=s=128x80:r=25:d=1.8", "-map", "1:v", "-map", "0:a",
                    "-c:v", "libx264", "-bf", "0", "-threads", "1", "-c:a", "aac",
                    "-movie_timescale", "1000", str(path)], check=True, timeout=30,
                   input=x.astype("<f4").tobytes())


def edit(base, path, ms, skip=0):
    # Only our own fixed two-track fixture, version 0, one audio edit.
    data = bytearray(base.read_bytes())
    moov = data.index(b"moov")
    audio = data.rindex(b"trak", moov)
    elst = data.index(b"elst", audio)
    assert struct.unpack_from(">IIII", data, elst+4) == (0, 1, 3000, 1024)
    struct.pack_into(">II", data, elst+12, ms, 1024+skip)
    struct.pack_into(">I", data, data.index(b"tkhd", audio)+24, ms)
    struct.pack_into(">I", data, data.index(b"mvhd", moov)+20, max(1800, ms))
    path.write_bytes(data)


@unittest.skipIf(np is None, "NumPy")
class AudioEdit(unittest.TestCase):
    def test_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            for rate, joint in [(8000, 1920), (48000, 1984)]:
                base = Path(temp)/f"{rate}.mp4"
                source(base, rate)
                for ms, skip in [(2000, 0), (joint, 0), (2000, rate//20), (3000, 0)]:
                    with self.subTest(rate=rate, ms=ms, skip=skip):
                        path = Path(temp)/"sample.mp4"
                        edit(base, path, ms, skip)
                        digest = hashlib.sha256(path.read_bytes()).digest()
                        info = media.inspect_media(path)
                        track = ct.decode(path, info)
                        samples = ct.native(path, track)
                        report = anchor_review.clock_review(info, track)["mp4"]
                        count = ms*rate//1000
                        self.assertEqual(len(samples), count)
                        self.assertEqual(len(track.pcm), ms*8)
                        self.assertEqual(report["audio_s"], [0, ms/1000])
                        self.assertAlmostEqual(report["audio_end_minus_video_s"], ms/1000-1.8)
                        detail = report["audio_edit"]
                        self.assertEqual(detail["packet_overrun_samples"],
                                         min(3*rate-skip-count, (-count-skip) % 1024))
                        self.assertEqual(detail["decoded_samples"]-count,
                                         detail["excluded_decoded_samples"])
                        if ms == 2000 and not skip:
                            self.assertGreater(abs(samples[int(1.97*rate):int(1.98*rate)]).max(), .3)
                            # Resample only the authorised prefix in isolation.
                            ref = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le",
                                "-ar", str(rate), "-ac", "1", "-i", "pipe:0", "-ar", "8000",
                                "-f", "s16le", "-"], input=samples.tobytes(), check=True,
                                timeout=30, stdout=subprocess.PIPE).stdout
                            np.testing.assert_allclose(track.pcm[:, 0]*32768,
                                                       np.frombuffer(ref, "<i2"), atol=1)
                        self.assertEqual(digest, hashlib.sha256(path.read_bytes()).digest())
