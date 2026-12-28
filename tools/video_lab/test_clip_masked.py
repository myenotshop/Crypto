"""V49. Synthetic PCM only. Run directly for the optional FFmpeg matrix."""
import json
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import clip_timing as ct

np = ct.np
RATE = 48000


def fixture(seed, db, size, center=480):
    rng = np.random.default_rng(seed)
    t = np.arange(3*23040)/RATE

    def noise(lo, hi):
        spec = np.fft.rfft(rng.standard_normal(t.size))
        hz = np.fft.rfftfreq(t.size, 1/RATE)
        spec[(hz < lo) | (hz >= hi)] = 0
        signal = np.fft.irfft(spec)
        return signal/signal.std()

    common = .07*noise(300, 3050) + .04*noise(8000, 11000)
    amp = .04*np.sqrt(2)*10**(db/20)
    tone = amp*np.sin(2*np.pi*(9130*t+49*t*t))
    other = amp*np.cos(2*np.pi*(10177*t-53*t*t))
    first = (center-size//2)*48
    mask = np.zeros_like(t)
    mask[first:first+48*size] = 1
    mask = np.convolve(mask, np.ones(144)/144, mode="same")
    return common+tone, common+tone+mask*(other-tone)


def report(src, cut, jump=0):
    rows = [dict(start_s=i*.48, end_s=(i+1)*.48, original_audio_s=i*.48+(jump if i else 0),
                 original_video_s=i*.48, source_channel="mono") for i in range(3)]
    track = SimpleNamespace(rate=RATE, start=0, end=1.44)
    with patch.object(ct, "native", side_effect=[cut[:, None], src[:, None]]):
        out = ct.upper_bands(["cut", "src"], [track, track], [(rows, [])])
    json.dumps(out, allow_nan=False)
    return out, out["pairs"][0]["bands"][2]


def marks(band):
    old = band.get("drops_s", []) + [p for r in band["shape_blocks"]+band["shape_10ms"]
                                     for p in r.get("changes_s", [])]
    new = [p for r in band["shape_10ms"] for p in r.get("masked", {}).get("changes_s", [])]
    return old, new


def covers(spans, center, size):
    lo, hi = center-size/2, center+size/2
    return any(min(1000*b, hi)-max(1000*a, lo) >= size/2-1e-6 for a, b in spans)


@unittest.skipIf(np is None, "NumPy")
class Masked(unittest.TestCase):
    def test_joint_and_block(self):
        for pos in (480, 710):
            x, y = fixture(4937, -20, 60, pos)
            _, band = report(x, .68*y)
            old, new = marks(band)
            self.assertFalse(old)
            self.assertTrue(covers(new, pos, 60))
            self.assertTrue(band["masked_replay_s"])
            self.assertFalse(marks(report(x, .68*x)[1])[1])

    def test_jump(self):
        x, y = fixture(4938, -12, 80)
        out, band = report(x, y, .00025)
        self.assertEqual(out["joints_unchecked"][0]["reason"], "original_audio_jump")
        self.assertFalse(any(a < .48 < b for a, b in marks(band)[1]))

    def test_unrelated(self):
        x, _ = fixture(4939, -12, 60)
        y, _ = fixture(4940, -12, 60)
        out, band = report(x, y)
        self.assertFalse(out["pairs"][0]["bands"][2]["masked_replay_s"])
        self.assertTrue(all("masked" not in r for r in band["shape_10ms"]))

    def test_drift(self):
        x, _ = fixture(4941, -12, 60)
        index = np.arange(len(x))
        y = np.interp(index*1.0002, index, x)
        _, band = report(x, y)
        self.assertFalse(band["masked_replay_s"])
        self.assertTrue(any(r.get("masked", {}).get("state") == "unstable_delay"
                            for r in band["shape_10ms"]))

    def test_silence(self):
        z = np.zeros(69120)
        self.assertFalse(marks(report(z, z)[1])[1])


def codec(arr, rate):
    if not rate:
        return arr
    ff = ["ffmpeg", "-nostdin", "-loglevel", "error"]
    def pipe(opts, data):
        return subprocess.run(ff+opts, input=data, stdout=subprocess.PIPE,
                              timeout=60, check=True).stdout
    data = pipe(["-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                 "-c:a", "aac", "-b:a", rate, "-f", "adts", "-"], arr.astype("<f4").tobytes())
    raw = pipe(["-f", "aac", "-i", "-", "-f", "f32le", "-"], data)
    return np.frombuffer(raw, "<f4")[1024:1024+arr.size].reshape(arr.shape)


def matrix(first=4980):
    for rate in ("", "128k", "64k"):
        for db in (-12, -20, -30):
            cases = [(s, c, *fixture(seed, db, s, c)) for s in (40, 100, 240)
                     for seed in range(first, first+4) for c in (480, 725)]
            pairs = codec(.72*np.array([[x, y] for _, _, x, y in cases]), rate)
            counts = np.zeros((3, 6), int)
            for (size, pos, x, _), (control, changed) in zip(cases, pairs):
                old, new = marks(report(x, changed)[1])
                ctrl, ref = report(x, control)
                a, b = marks(ref)
                counts[(40, 100, 240).index(size)] += [
                    covers(old, pos, size), covers(new, pos, size), bool(a), bool(b),
                    any(l*1000 > pos+size/2 or h*1000 < pos-size/2 for l, h in new),
                    any(t.get("masked_replay_s") for t in ctrl["pairs"][0]["bands"])]
            print(rate or "PCM", db, counts.tolist(), flush=True)


if __name__ == "__main__":
    matrix()


def mp4_check():
    from pathlib import Path
    from tempfile import TemporaryDirectory

    def encode(path, samples, opts):
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
               "testsrc2=size=160x90:rate=25:duration=4.32", "-f", "f32le",
               "-ar", str(RATE), "-ac", "1", "-i", "-", "-c:v", "mpeg4",
               "-bf", "0", *opts, str(path)]
        subprocess.run(cmd, input=samples.astype("<f4").tobytes(), check=True, timeout=60)

    with TemporaryDirectory() as tmp:
        ref = Path(tmp)/"source.mp4"
        x, y = fixture(4990, -12, 100)
        lead, _ = fixture(4991, -20, 40)
        tail, _ = fixture(4992, -20, 40)
        encode(ref, np.r_[lead, x, tail], ["-c:a", "flac", "-strict", "-2"])
        for name in ("flac", "128k", "64k"):
            for k, mid in enumerate((x, y)):
                dest = Path(tmp)/f"cut-{name}-{k}.mp4"
                opts = (["-c:a", "flac", "-strict", "-2"] if name == "flac"
                        else ["-c:a", "aac", "-b:a", name])
                encode(dest, .72*np.r_[lead, mid, tail], opts)
                r = ct.compare(str(dest), str(ref))
                assert r["review_credit"] is False and r["method"] == "V49"
                if not r["upper_bands"].get("pairs"):
                    raise AssertionError((r.get("reason"), r["upper_bands"]))
                band = r["upper_bands"]["pairs"][0]["bands"][2]
                old, new = marks(band)
                print(name, k, len(r["windows"]), covers(old, 1920, 100),
                      covers(new, 1920, 100), new)


def long_check():
    for size in (240, 360, 480, 720, 960):
        rows = []
        for seed in range(5000, 5008):
            x, y = fixture(seed, -20, size, 720)
            a, b = marks(report(x, .72*y)[1])
            rows.append([covers(a, 720, size), covers(b, 720, size), bool(b)])
        print(size, np.sum(rows, axis=0))
