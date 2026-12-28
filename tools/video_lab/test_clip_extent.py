"""V50. Synthetic source and independently edited clip. No files or media inputs."""
import json
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import clip_timing as ct

np = ct.np
RATE = 48000


def make_pair(seed, length, centre, db=-12, gain_step=False):
    rng = np.random.default_rng(seed)
    t = np.arange(8*23040)/RATE

    def layer(lo, hi):
        f = np.fft.rfftfreq(len(t), 1/RATE)
        spectrum = np.fft.rfft(rng.normal(size=len(t)))
        spectrum[(f < lo) | (f >= hi)] = 0
        signal = np.fft.irfft(spectrum)
        return signal/signal.std()

    common = .065*layer(420, 2990) + .035*layer(8000, 11000)
    amp = .035*10**(db/20)
    src = common + amp*layer(8620, 8770)
    cut = src.copy()
    region = abs(t-centre/1000) < length/2000
    cut[region] = (common + amp*layer(9770, 9950))[region]
    if gain_step:
        cut[76000:114400] *= 10**(.8/20)
    return src, .72*cut


def inspect(src, cut, split=None, mode=None):
    rows = [dict(start_s=round(.48*i, 2), end_s=round(.48*(i+1), 2),
                 original_audio_s=.48*i, original_video_s=.48*i, source_channel="L")
            for i in range(8)]
    if split is not None:
        for row in rows[split:]:
            if mode == "channel":
                row["source_channel"] = "R"
            elif mode == "video":
                row["original_video_s"] += .001
            elif mode == "audio":
                row["original_audio_s"] -= .001
        if mode == "gap":
            del rows[split]
    track = SimpleNamespace(start=0, end=3.84, rate=RATE)
    with patch.object(ct, "native", side_effect=[cut[:, None], np.column_stack((src, src))]):
        out = ct.upper_bands(["cut", "source"], [track, track], [(rows, [])])
    json.dumps(out, allow_nan=False)
    return out, [pair["bands"][2] for pair in out["pairs"]]


def scores(band, length, centre):
    wanted = set(range(centre-length//2, centre+length//2))
    scores = []
    for rows in ([r.get("masked", {}) for r in band["shape_10ms"]], band["neighbour_extent"]):
        actual = set()
        for row in rows:
            for a, b in row.get("changes_s", []):
                actual.update(range(round(a*1000), round(b*1000)))
        scores.extend([len(actual & wanted), len(actual - wanted)])
    return scores


@unittest.skipIf(np is None, "NumPy required")
class Extent(unittest.TestCase):
    def test_long_and_control(self):
        for length in (0, 480, 720, 960):
            for centre in (1680, 1920):
                _, bands = inspect(*make_pair(8115, length, centre))
                a, _, b, extra = scores(bands[0], length, centre)
                self.assertGreaterEqual(b, .8*length)
                self.assertLessEqual(extra, 120 if length else 0)
                if length == 960:
                    self.assertGreater(b, a)

    def test_cuts(self):
        pair = make_pair(8116, 960, 1440)
        for mode in ("channel", "video", "audio", "gap"):
            out, bands = inspect(*pair, 3, mode)
            self.assertTrue(out["joints_unchecked"])
            rows = [r for band in bands for r in band["neighbour_extent"]]
            self.assertTrue(all(r["state"] == "few_neighbours" for r in rows[:3]))
            self.assertEqual(rows[3]["neighbours"], 3)
            for r in rows:
                for a, b in r.get("changes_s", []):
                    self.assertTrue(r["start_s"] <= a < b <= r["end_s"])

    def test_local_replay_survives_contaminated_neighbours(self):
        _, bands = inspect(*make_pair(9100, 2400, 1680))
        band = bands[0]
        self.assertTrue(band["masked_replay_s"])
        self.assertGreater(scores(band, 2400, 1680)[0], 0)

    def test_silent_block_is_barrier(self):
        src, cut = make_pair(8117, 0, 1920)
        cut[3*23040:4*23040] = 0
        rows = inspect(src, cut)[1][0]["neighbour_extent"]
        self.assertEqual(rows[2]["state"], "few_neighbours")
        self.assertNotIn("changes_s", rows[3])
        self.assertEqual(rows[4]["neighbours"], 3)


def roundtrip(signal, codec):
    if codec == "pcm":
        return signal
    ff = ["ffmpeg", "-nostdin", "-v", "error"]
    fmt = "flac" if codec == "flac" else "adts"
    opts = ["-c:a", "flac"] if fmt == "flac" else ["-c:a", "aac", "-b:a", codec]
    data = subprocess.run(ff+["-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "-"]+
                          opts+["-f", fmt, "-"], input=signal.astype("<f4").tobytes(),
                          stdout=subprocess.PIPE, timeout=30, check=True).stdout
    raw = subprocess.run(ff+["-f", "flac" if fmt == "flac" else "aac", "-i", "-", "-f", "f32le", "-"],
                         input=data, stdout=subprocess.PIPE, timeout=30, check=True).stdout
    skip = 0 if fmt == "flac" else 1024
    return np.frombuffer(raw, "<f4")[skip:skip+signal.size].reshape(signal.shape)


def matrix(first=8200):
    # Include codec edges. Columns: wanted, local in/out, neighbour in/out, full misses A/B (ms or counts).
    for codec in ("pcm", "flac", "128k", "64k"):
        for db, lengths, step in [(-12, (480, 720, 960), False), (-20, (480, 720, 960), False),
                                  (-12, (0,), False), (-12, (0,), True), (-12, (2400,), False)]:
            result = []
            for i in range(4):
                centre = (1680, 1920, 1697, 1903)[i]
                for length in lengths:
                    src, cut = make_pair(first+i, length, centre, db, step)
                    band = inspect(src, roundtrip(cut, codec))[1][0]
                    s = scores(band, length, centre)
                    result.append([length, *s, int(length > 0 and not s[0]), int(length > 0 and not s[2])])
            print(codec, db, lengths, step, np.sum(result, axis=0).tolist(), flush=True)


def mp4_check():
    from pathlib import Path
    from tempfile import TemporaryDirectory

    def encode(path, audio, bitrate=None):
        opts = ["-c:a", "aac", "-b:a", bitrate] if bitrate else ["-c:a", "flac", "-strict", "-2"]
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                        "testsrc2=s=192x108:r=25:d=3.84", "-f", "f32le", "-ar", "48000",
                        "-ac", "1", "-i", "-", "-c:v", "mpeg4", "-bf", "0", *opts, str(path)],
                       input=audio.astype("<f4").tobytes(), check=True, timeout=60)

    with TemporaryDirectory() as directory:
        ref = Path(directory)/"original.mp4"
        src, cut = make_pair(9211, 720, 1920)
        encode(ref, src)
        for codec in (None, "128k", "64k"):
            for length, samples in [(0, .72*src), (720, cut)]:
                path = Path(directory)/f"{codec}-{length}.mp4"
                encode(path, samples, codec)
                result = ct.compare(str(path), str(ref))
                assert result["review_credit"] is False
                upper = result["upper_bands"]
                assert upper.get("extent_method") == "V50", (result.get("reason"), upper.get("state"))
                band = upper["pairs"][0]["bands"][2]
                print(codec, length, len(result["windows"]), scores(band, length, 1920))


if __name__ == "__main__":
    unittest.main()
