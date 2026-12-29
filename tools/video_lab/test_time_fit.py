"""Independent V93 fixtures. Run directly for an optional in-memory codec probe."""
from collections import Counter
from fractions import Fraction
from time import perf_counter
import subprocess
import unittest

import time_fit as fit

SIZE = 128, 72
N = 12
BASE = bytes([98])*(128*72) + bytes([128])*(128*36)
PATH = [(7+8*i, 9+i, 16+8*i, 18+i) for i in range(N)]


def draw(box, power=47, base=BASE):
    out = bytearray(base)
    x, y, r, b = box
    for line in range(y, b):
        out[line*128+x:line*128+r] = bytes([98+power])*(r-x)
    return bytes(out)


def delay(seq, d):
    return [seq[min(len(seq)-1, max(0, j-d))] for j in range(len(seq))]


def run(src, trial, ref=None, path=PATH, first=0, count=N, times=None, bound=None):
    if times is None:
        times = [(i, i+1) for i in range(len(src))]
    result = fit.inspect((times, src), (times, trial), (times, src if ref is None else ref),
                         SIZE, count, {'tip': (first, path)}, bound)
    assert result['review_credit'] is False and result['unmeasured'] == len(src)-count
    row = result['marks']['tip']
    for group in row['shifts'].values():
        assert sorted(sum(group.values(), [])) == list(range(count))
    return row


GOOD = list(map(draw, PATH))


@unittest.skipIf(fit.np is None, 'requires NumPy')
class Timing(unittest.TestCase):
    def test_offsets(self):
        for d in range(-6, 7):
            r = run(GOOD, delay(GOOD, d))
            self.assertEqual((r['verdict'], r['possible']), ('shift', [d]))
            self.assertEqual(r['shifts'][d]['outside'],
                             [i for i in range(N) if not 0 <= i-d < N])
            self.assertEqual(r['scope'], 'unknown')

    def test_holes(self):
        for i in range(N):
            copy = GOOD.copy()
            copy[i] = BASE
            r = run(GOOD, copy)
            self.assertEqual(r['verdict'], 'shift_with_blanks')
            self.assertEqual(r['shifts'][0]['blank'], [i])
        self.assertEqual(run(GOOD, [BASE]*N)['verdict'], 'blank_everywhere')
        for d in (-3, 2):
            copy = delay(GOOD, d)
            copy[5:7] = [BASE]*2
            r = run(GOOD, copy)
            self.assertEqual(r['possible'], [d])
            self.assertEqual(r['shifts'][d]['blank'], [5, 6])

    def test_period(self):
        for period in (1, 2, 3, 5):
            boxes = [PATH[i % period] for i in range(N)]
            src = list(map(draw, boxes))
            r = run(src, src, path=boxes)
            self.assertEqual(r['possible'], [i for i in range(-6, 7) if i % period == 0])
            self.assertEqual(r['verdict'], 'ambiguous')

    def test_two_causes(self):
        src = [BASE]*4 + [GOOD[1]]*8
        trial = delay(src, 1)
        self.assertEqual(trial, src[:4]+[BASE]+src[5:])
        r = run(src, trial, path=[PATH[1]]*8, first=4)
        self.assertEqual(r['verdict'], 'ambiguous')
        self.assertTrue({0, 1}.issubset(r['possible']))
        self.assertEqual(r['shifts'][0]['blank'], [4])

    def test_repeat_and_bounds(self):
        trial = GOOD.copy()
        trial[8] = trial[7]
        self.assertEqual(run(GOOD, trial)['verdict'], 'no_fit')
        self.assertEqual(run(GOOD, delay(GOOD, 4), bound=2)['possible'], [])
        self.assertEqual(run(GOOD, GOOD, count=2, bound=0)['verdict'], 'weak')

    def test_uncertain(self):
        path = PATH.copy()
        path[3] = None
        r = run(GOOD, GOOD, path=path)
        self.assertEqual(r['verdict'], 'partial')
        self.assertEqual(r['shifts'][0]['open'], [3])
        ref = GOOD.copy()
        ref[3] = BASE
        self.assertEqual(run(GOOD, GOOD, ref)['control_off'], [3])
        self.assertEqual(run(GOOD, GOOD, path=[None]*N)['verdict'], 'unknown')
        self.assertEqual(run(GOOD, GOOD, path=[PATH[9]], first=9, count=5)['verdict'], 'unknown')

    def test_bad_tail_never_read(self):
        class Guard(list):
            def __getitem__(self, i):
                if i >= N:
                    raise AssertionError('tail read')
                return super().__getitem__(i)
        frames = Guard(GOOD + [None])
        times = Guard([(i, i+1) for i in range(N)] + [None])
        self.assertEqual(run(frames, frames, times=times, path=Guard(PATH+[0])), run(GOOD, GOOD))

    def test_seconds(self):
        ticks = [Fraction(i*i, 100) for i in range(N+1)]
        r = run(GOOD, delay(GOOD, -1), times=list(zip(ticks, ticks[1:])))
        self.assertEqual(r['seconds'][-1], sorted(Fraction(-2*i-1, 100) for i in range(N-1)))

    def test_background(self):
        def scene(seq):
            return [draw((6*i, 48, 6*i+7, 55), 25, f) for i, f in enumerate(seq)]
        self.assertEqual(run(scene(GOOD), scene(delay(GOOD, 2)))['scope'], 'background_conflict')

    def test_invalid_recovery(self):
        for kwargs in [dict(bound=True), dict(bound=7), dict(count=0), dict(path=[]),
                       dict(path=[(-1, 0, 1, 1)]), dict(times=[(0, 1)]*N), dict(ref=[b'']*N)]:
            with self.assertRaises(ValueError):
                run(GOOD, GOOD, **kwargs)
        self.assertEqual(run(GOOD, GOOD)['possible'], [0])


def recode(seq, q):
    def pipe(args, data):
        return subprocess.run(['ffmpeg', '-v', 'error', '-threads', '1', *args, 'pipe:1'],
                              input=data, check=True, timeout=20, stdout=subprocess.PIPE).stdout
    data = pipe(['-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', '128x72', '-i', 'pipe:0',
                 '-c:v', 'libx264', '-threads', '1', '-crf', str(q), '-f', 'h264'], b''.join(seq))
    raw = pipe(['-f', 'h264', '-i', 'pipe:0', '-pix_fmt', 'yuv420p', '-f', 'rawvideo'], data)
    stride = len(BASE)
    assert len(raw) == N*stride
    return [raw[i:i+stride] for i in range(0, len(raw), stride)]


if __name__ == '__main__':
    start = perf_counter()
    for q in (19, 27, 34):
        stats = Counter()
        for power in (21, 47):
            seq = [draw(b, power) for b in PATH]
            src, ref = recode(seq, 8), recode(seq, q)
            for d, gap in [(-2, []), (0, []), (3, []), (0, [0]), (0, [6]), (0, [11])]:
                trial = delay(seq, d)
                for j in gap:
                    trial[j] = BASE
                row = run(src, recode(trial, q), ref)
                stats[row['verdict']] += 1
                if row['verdict'].startswith('shift'):
                    stats['wrong'] += int(row['possible'] != [d] or row['shifts'][d]['blank'] != gap)
                stats['false_blank'] += sum(f['blank'] is True and f['frame'] not in gap for f in row['frames'])
                stats['hidden'] += len(set(gap) & set(row['shifts'][d]['match']))
        print(q, dict(stats))
    print('seconds', round(perf_counter()-start, 3))
