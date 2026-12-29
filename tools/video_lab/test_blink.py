"""Independent V94 fixtures. Direct invocation adds a synthetic codec probe."""
from collections import Counter
from time import perf_counter
import unittest

import blink
from test_time_fit import BASE, N, PATH, SIZE, draw, recode, run

CLOCK = [(i, i+1) for i in range(N)]
SEQ = [draw(box, 38) for box in PATH]


def probe(seq, trial, ref, path=PATH, count=N):
    result = blink.inspect((CLOCK, seq), (CLOCK, trial), (CLOCK, ref), SIZE,
                           count, {'dot': (0, path)})
    assert result['review_credit'] is False and result['unmeasured'] == N-count
    return result['marks']['dot']


class Blink(unittest.TestCase):
    def test_limits(self):
        for i in (0, 7, N-1):
            trial = SEQ.copy()
            trial[i] = BASE
            row = probe(SEQ, trial, SEQ)[i]
            self.assertEqual((row['state'], row['bounded'], row['span']),
                             ('candidate', i == 7, (i, i+1)))

    def test_changed(self):
        for frame in (draw(PATH[7], 9), draw((90, 25, 99, 34), 28),
                      draw((63, 16, 67, 25), 38), draw((63, 16, 64, 17), 38)):
            trial = SEQ.copy()
            trial[7] = frame
            self.assertEqual(probe(SEQ, trial, SEQ)[7]['state'], 'uncertain')

    def test_near_flat(self):
        trial = [draw((63, 16, 65, 18), 1)]*N
        self.assertEqual(probe(SEQ, trial, SEQ)[7]['state'], 'uncertain')

    def test_control(self):
        self.assertEqual(probe(SEQ, [BASE]*N, [BASE]*N)[5]['state'], 'control')
        self.assertEqual(probe(SEQ, SEQ, SEQ)[5]['state'], 'same_pixels')
        busy = [draw((0, 50, 8, 58), 25, f) for f in SEQ]
        self.assertEqual(probe(busy, [BASE]*N, busy)[5]['state'], 'background')

    def test_chroma(self):
        for start in (128*72, 128*90):
            frame = bytearray(BASE)
            for y in range(4, 8):
                pos = start + y*64 + 4
                frame[pos:pos+4] = bytes([85])*4
            src = [bytes(frame)]*N
            self.assertEqual(probe(src, [BASE]*N, src, [(8,8,16,16)]*N)[1]['state'],
                             'candidate')

    def test_prefix(self):
        class Prefix:
            def __len__(self):
                return N

            def __getitem__(self, i):
                assert 0 <= i < 2
                return SEQ[i]
        rows = probe(Prefix(), [BASE]*N, Prefix(), [None, PATH[1]], 2)
        self.assertEqual(rows[0]['state'], 'unknown')
        self.assertFalse(rows[1]['bounded'])

    def test_invalid(self):
        for times, frames in [(CLOCK, [b'']*N), ([(0,2)]*N, SEQ)]:
            with self.assertRaises(ValueError):
                blink.inspect((CLOCK, SEQ), (times, frames), (CLOCK, SEQ), SIZE,
                              N, {'dot': (0, PATH)})
        self.assertEqual(len(probe(SEQ, SEQ, SEQ)), N)


def bench(path, power, i, levels):
    seq = [draw(b, power) for b in path]
    src = recode(seq, 8)
    stats, elapsed = Counter(), Counter()
    for q in levels:
        ref = recode(seq, q)
        x, y, r, b = path[i]
        for mode, replacement in [('keep', seq[i]), ('gap', BASE),
                                  ('weak', draw(path[i], 9)),
                                  ('move', draw((x,y+18,r,b+18), power)),
                                  ('part', draw((x,y,x+3,b), power)),
                                  ('codec', seq[i])]:
            trial = seq.copy()
            trial[i] = replacement
            copy = recode(trial, q+5 if mode == 'codec' else q)
            start = perf_counter()
            old = run(src, copy, ref, path)
            mid = perf_counter()
            rows = probe(src, copy, ref, path)
            elapsed['new'] += perf_counter()-mid
            elapsed['old'] += mid-start
            for j, row in enumerate(rows):
                label = mode if i == j else 'other'
                stats[label, 'total'] += 1
                if j in old['shifts'][0]['blank']:
                    stats[label, 'old'] += 1
                stats['states',row['state']] += 1
                if row['state'] == 'candidate':
                    stats[label, 'new'] += 1
                    stats[label, 'bounded'] += int(row['bounded'])
                if i == j:
                    stats[label, row['state']+'@'+str(q)] += 1
    print(stats, elapsed)


if __name__ == '__main__':
    bench(PATH, 38, 7, (17,23,31))
    bench([(98-7*i, 26-i, 106-7*i, 34-i) for i in range(N)], -45, 4, (16,24,29,37))
