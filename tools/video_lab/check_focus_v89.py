"""V89 synthetic acceptance. Audit a proposed replacement offline, never edit focus."""
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipIf
from unittest.mock import patch
import subprocess
import unittest

import clip_timing as ct
from test_mark_review import render

np = ct.np
SIZE = (320, 180)
GRID = [(Fraction(i, 25), Fraction(i+1, 25)) for i in range(100)]


def automaton(path, crf, mark):
    scene = "cellauto=rule=110:scroll=1:seed=41:s=160x90:r=25,scale=320:180:flags=bicubic"
    overlay = "format=yuv420p"
    if mark:
        overlay += ",drawbox=269:62:8:8:white@0.15:fill:enable='between(n,32,35)'"
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi", "-i",
                    scene, "-frames:v", "100", "-vf", overlay, "-vcodec", "libx264",
                    "-threads:v", "1", "-bf", "0", "-g", "24", "-sc_threshold", "0",
                    "-crf", str(crf), str(path)], check=True, timeout=30)


def residuals(paths, count):
    # Offline oracle for 320x180 only. Store tile scores, no video on return.
    maps = np.empty((count, 44, 79))
    with ct.detail_reader(paths[0], SIZE, 100) as a, ct.detail_reader(paths[1], SIZE, 100) as b:
        for i in range(count):
            delta = np.frombuffer(a(i), 'u1').astype('i2') - np.frombuffer(b(i), 'u1')
            planes = np.split(delta, [57600, 72000])
            def windows(channel, step):
                tiles = abs(channel.reshape(45, step, 80, step).mean(axis=(1, 3)))
                return np.lib.stride_tricks.sliding_window_view(tiles, (2, 2)).mean(axis=(-1, -2))
            maps[i] = np.maximum.reduce([windows(p, k) for p, k in zip(planes, (4, 2, 2))])
    return maps


def simulate(events, maps):
    trails = []
    previous = []
    for start, end, hits in events:
        available = [t for t in previous if t[-1][1] == start]
        previous = []
        for power, box in hits:
            def gap(t):
                x, y = t[-1][3][:2]
                return max(abs(x-box[0]), abs(y-box[1]))
            trace = min(available, key=gap, default=None)
            if trace is not None and gap(trace) <= 16:
                available.remove(trace)
            else:
                trace = []
                trails.append(trace)
            trace.append((start, end, power, box))
            previous.append(trace)

    def apex(t):
        return max(t, key=lambda h: h[2])

    def contrast(t):
        means = []
        for point, step in [(t[0], -1), (t[-1], 1)]:
            x, y = (v//4 for v in point[3][:2])
            i = round(point[0]*25)
            indices = [j for j in (i+step, i+2*step, i+3*step) if 0 <= j < len(maps)]
            if indices:
                region = maps[indices, max(0, y-1):y+2, max(0, x-1):x+2]
                means.append(region.max(axis=(1, 2)).mean())
        return apex(t)[2] - min(means, default=0)

    trails.sort(key=lambda t: apex(t)[2], reverse=True)
    scores = list(map(contrast, trails))
    slots = list(range(min(24, len(trails))))
    for i, j in zip(sorted(slots[12:], key=scores.__getitem__),
                    sorted(range(24, len(trails)), key=lambda k: -scores[k])):
        if scores[j] - scores[i] < 4:
            break
        slots.remove(i)
        slots.append(j)
    peaks = [apex(t) for t in trails]
    return peaks, [peaks[i] for i in slots]


def audit(paths, target, count=96):
    start, duration, x, y, size = target
    with patch.object(ct, "_focus_order", wraps=ct._focus_order) as record:
        focus = ct._review_places(paths, GRID, SIZE, count)["focus"]
    record.assert_called_once()
    events = record.call_args.args[0]
    peaks, proposed = simulate(events, residuals(paths, count))
    actual = [(p["peak_s"], p["peak"], p["box"]) for p in focus["places"] if p["source"] == "V88"]
    if actual != [(a, v, rect) for a, _, v, rect in peaks[:24]]:
        raise ValueError("oracle and production disagree")

    def rank(items):
        for pos, (a, _, _, (l, top, r, bottom)) in enumerate(items, 1):
            if (start/25 <= a < (start+duration)/25 and l < x+size and r > x
                    and top < y+size and bottom > y):
                return pos
        return None

    return rank(peaks), rank(proposed), focus


@skipIf(np is None, "requires NumPy")
class Shortlist(TestCase):
    """Opt-in codec fixture, reference FFmpeg 7.1.6 Debian, libx264 medium."""

    def test_displacement(self):
        with TemporaryDirectory() as folder:
            paths = [Path(folder)/p for p in ("copy.mp4", "source.mp4")]
            automaton(paths[0], 32, False)
            automaton(paths[1], 0, True)
            old, new, focus = audit(paths, (32, 4, 269, 62, 8), 100)
            self.assertEqual((old, new), (16, None))
            self.assertTrue(focus["overloaded"])
            self.assertFalse(focus["review_credit"])
            self.assertEqual(len(focus["places"]), 24)

    def test_motion(self):
        with TemporaryDirectory() as folder:
            for k, x, w, q, d in [(38,29,6,31,2), (81,41,4,34,1), (54,17,8,29,1), (29,23,6,35,3)]:
                source, copy, check = [Path(folder)/f"{k}-{i}.mp4" for i in range(3)]
                for path, frame, crf in [(source,k,10), (copy,200,q), (check,k,q)]:
                    render(path, frame, crf, x, d, True, w)
                for path in (check, copy):
                    old, new, focus = audit([path, source], (k, d, x, 27, w))
                    expected = {38: (36, 23), 54: (1, 1)} if path == copy else {}
                    self.assertEqual((old, new), expected.get(k, (None, None)))
                    self.assertEqual(focus["unmeasured_s"], [[3.84, 4.]])
                    self.assertTrue(focus["overloaded"])
                    self.assertFalse(focus["review_credit"])
                    self.assertEqual(len(focus["places"]), 24)


    def test_saturated_list(self):
        # 25 isolated impulses, with a busy neighborhood around number 16.
        events = [(2*i/25, (2*i+1)/25, [(40-i, [8, 8, 16, 16])]) for i in range(25)]
        scores = np.zeros((50, 5, 5))
        scores[27:34] = 20  # broad, non-isolated residual
        for i in range(25):
            scores[2*i, 2, 2] = 40-i
        before, after = simulate(events, scores)
        self.assertIn(before[24], after)
        self.assertNotIn(before[15], after)
        focus = ct._focus_order(events, [], [], 2.)
        self.assertEqual([p["peak_s"] for p in focus["places"]], [a for a, *_ in before[:24]])
        self.assertEqual(focus["overflow_s"], [[48/25, 49/25]])
        self.assertTrue(focus["overloaded"])
        self.assertFalse(focus["review_credit"])


if __name__ == "__main__":
    unittest.main()
