"""V104. In-memory YUV420 selection controls. Run as script for codec checks."""
import subprocess
import unittest
from collections import Counter
from itertools import combinations
from time import perf_counter

import numpy as np
import blink_busy as busy

W, H = 320, 192
SITE = (36, 52)
PANEL = [(88+24*i, 32+26*j) for i in range(7) for j in range(5)]
EDGES = [(0, 0), (304, 176), (0, 116), (304, 80), (140, 0), (222, 176)]
LONE = (36, 146)
STRIDE = W*H*3//2


def frame(points, value, damage=(), seed=None):
    y = np.full((H, W), 76, 'u1')
    if seed is not None:
        y[:] = np.random.default_rng(seed).integers(68, 85, y.shape)
    for x, t in points:
        y[t:t+16, x:x+16] = value
    for x, t in damage:
        y[t+4:t+12, x+3:x+13] = 76
    return y.tobytes() + bytes([128])*(W*H//2)


def inspect(a, b, sparse=False, module=busy):
    inputs = [([(0, 1)], [v]) for v in (a, b, a)]
    opts = {'prefer_sparse': True} if sparse else {}
    return module.inspect(*inputs, (W, H), 1, {'m': (0, [(*SITE, 52, 68)])}, **opts)


def compare(old, new):
    shown = []
    for result in (old, new):
        row = result['marks']['m'][0]
        q = row['busy']
        extras = q.pop('separate')
        shown.append([p['box'] for p in q['places']+extras])
        for a, b in combinations(shown[-1]+[p['box'] for p in q['set_aside']], 2):
            assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]
        assert sum(q['changed_parts'].values()) == row['changed_samples']
        assert q['full_review_required'] and len(extras) <= 8
    assert old == new and len(shown[0]) == len(shown[1])
    assert len(set(shown[0])-set(shown[1])) <= 2
    return shown


def hits(boxes, point):
    x, y = point
    return sum(max(abs(a-x), abs(b-y), abs(c-x-16), abs(d-y-16)) <= 2
               for a, b, c, d in boxes)


class Sparse(unittest.TestCase):
    def test_two_and_cost(self):
        a = frame([SITE], 180)
        for edge in EDGES:
            pair = [edge, LONE]
            b = frame(PANEL+pair, 180, pair)
            old, new = compare(inspect(a, b), inspect(a, b, True))
            self.assertEqual([hits(old, p) for p in pair], [0, 0])
            self.assertEqual([hits(new, p) for p in pair], [1, 1])
            self.assertEqual(len(set(old)-set(new)), 2)
            self.assertTrue(all(box[:2] in PANEL for box in set(old)-set(new)))

    def test_negative_and_protected(self):
        a = frame([SITE], 180)
        for points in ([], PANEL, [LONE], PANEL+[LONE]):
            b = frame(points, 180)
            self.assertEqual(inspect(a, b), inspect(a, b, True))

    def test_extended_regions_stay_reserved(self):
        a = bytearray(frame([SITE], 180))
        a[51*W+36] += 11
        a = bytes(a)
        b = frame(PANEL+[LONE, (272, 64), (280, 64)], 180)
        old, new = inspect(a, b), inspect(a, b, True)
        self.assertTrue(old['marks']['m'][0]['busy']['set_aside'])
        compare(old, new)

    def test_no_truthy_strings(self):
        a = frame([SITE], 180)
        with self.assertRaises(ValueError):
            busy.inspect(None, None, None, None, None, None, prefer_sparse='False')


def codec(data, crf, period):
    def run(args, payload):
        return subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', *args, 'pipe:1'],
                              input=payload, capture_output=True, check=True, timeout=30).stdout
    encoded = run(['-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', '320x192', '-i', 'pipe:0',
                   '-c:v', 'libx264', '-threads', '1', '-g', str(period), '-sc_threshold', '0',
                   '-crf', str(crf), '-f', 'h264'], data)
    result = run(['-f', 'h264', '-i', 'pipe:0', '-pix_fmt', 'yuv420p', '-f', 'rawvideo'], encoded)
    assert len(result) == len(data)
    return result


def cases():
    for seed in range(4):
        for value in (109, 131, 193):
            for edge in EDGES+[None]:
                a = frame([SITE], value, seed=seed)
                pts = PANEL+([LONE, edge] if edge else [])
                yield edge, a+frame(pts, value, seed=seed+10)


def bench(reference=None):
    rows = list(cases())
    for crf, period in [(31, 1), (36, 1), (38, 1), (36, 2)]:
        data = codec(b''.join(pair for _, pair in rows), crf, period)
        stats = Counter()
        for i, (edge, _) in enumerate(rows):
            start = i*2*STRIDE
            a, b = data[start:start+STRIDE], data[start+STRIDE:start+2*STRIDE]
            results = {}
            for mode in (bool(i%2), not bool(i%2)):
                tick = perf_counter()
                results[mode] = inspect(a, b, mode)
                stats['ms'+str(int(mode))] += (perf_counter()-tick)*1000
            if reference:
                assert results[False] == inspect(a, b, module=reference)
            q = results[False]['marks']['m'][0]['busy']
            if edge and not q['searched']:
                stats[tuple(q['reasons'])] += 1
            old, new = compare(results[False], results[True])
            for j, boxes in enumerate((old, new)):
                if not edge:
                    stats['negative'+str(j)] += len(boxes)
                    continue
                stats['other'+str(j)] += len(boxes)-hits(boxes, edge)-hits(boxes, LONE)
                for name, point in [('edge', edge), ('lone', LONE)]:
                    stats[name+str(j)] += hits(boxes, point)
                    if j and hits(old, point) and not hits(new, point):
                        stats[name+'lost'] += 1
        print(crf, period, stats)


if __name__ == '__main__':
    bench()
