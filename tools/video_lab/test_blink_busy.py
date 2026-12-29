"""Synthetic acceptance and optional in-memory codec comparison for V97."""
from collections import Counter
import subprocess
from time import perf_counter
import unittest

import numpy as np

import blink_busy as busy

SIZE = (192, 112)
LABEL = (16, 24, 28, 36)
ON = (116, 52, 128, 64)
OFF = (52, 80, 64, 92)
BASE = (106, 128, 128)


def free(label):
    x, y, r, b = label
    return (52, 80, 52+r-x, 80+b-y)


def draw(mode, channel=0, amplitude=64, seed=1, pos=ON, label=LABEL):
    w, h = SIZE
    rng = np.random.default_rng(seed)
    data = []
    for k, (z, base) in enumerate(zip((1, 2, 2), BASE)):
        p = np.full((h//z, w//z), base, 'u1')
        if mode != 'source':
            tile = p[8//z:104//z, 80//z:184//z]
            tile[:] = rng.integers(base-32, base+33, tile.shape)
        value = base + (amplitude if k == channel else 0)
        def paint(box, level):
            p[busy.panel._cut(box, z)] = level
        if mode in ('source', 'keep', 'both'):
            paint(label, value)
        if mode == 'fade':
            paint(label, (value+base)//2)
        if mode in ('on', 'both', 'two', 'fragment', 'faint', 'opposite'):
            level = {'faint': (value+base)//2, 'opposite': 2*base-value}.get(mode, value)
            if mode == 'fragment':
                x, y, r, b = pos
                paint((x, y, r+8, b), value)
                paint((r, y, r+8, b), base)
            paint(pos, level)
        if mode in ('off', 'two'):
            paint(free(label), value)
        if mode == 'many':
            for x in range(50, 171, 24):
                for y in (10, 38, 66, 90):
                    paint((x, y, x+12, y+12), value)
        data.append(p.tobytes())
    return b''.join(data)


def read(a, c, r, label=LABEL, module=busy):
    inputs = [([(0, 1)], [v]) for v in (a, c, r)]
    result = module.inspect(*inputs, SIZE, 1, {'m': (0, [label])})
    assert result['review_credit'] is False
    row = result['marks']['m'][0]
    if 'busy' in row:
        q = row['busy']
        assert q['full_review_required'] and q['hint'] in ('uncertain', 'possible_locations')
        expected = int(np.count_nonzero(np.frombuffer(c, 'u1') != np.frombuffer(r, 'u1')))
        assert expected == row['changed_samples'] == sum(q['changed_parts'].values())
    return row


class Accept(unittest.TestCase):
    def test_matrix(self):
        for k in range(3):
            for amp in (-64, 64):
                a = draw('source', k, amp)
                for mode, expected in [('erase', []), ('fade', []), ('keep', []),
                                       ('opposite', []), ('faint', []), ('both', [ON]),
                                       ('on', [ON]), ('off', [OFF]), ('two', [ON, OFF])]:
                    c = draw(mode, k, amp)
                    row = read(a, c, a)
                    q = row.pop('busy')
                    self.assertEqual(row, read(a, c, a, module=busy.panel))
                    self.assertCountEqual([p['box'] for p in q['places']], expected)
                    if not expected:
                        self.assertEqual(q['hint'], 'uncertain')

    def test_indistinguishable_icon_and_hidden_tail(self):
        a = draw('source')
        for mode in ('on', 'fragment', 'both'):
            q = read(a, draw(mode), a)['busy']
            self.assertEqual(q['hint'], 'possible_locations')
            self.assertEqual(q['places'][0]['box'], ON)
            self.assertNotIn('alike', q['places'][0])

    def test_control(self):
        a, c = draw('source'), draw('on')
        for i in (0, len(a)-1):
            r = bytearray(a)
            r[i] ^= 64
            q = read(a, c, bytes(r))['busy']
            self.assertIn('control_frame', q['reasons'])
            self.assertFalse(q['places'])
            self.assertEqual(q['changed_parts']['rest'], 0)
        self.assertFalse(read(a, c, draw('erase'))['busy']['places'])
        self.assertFalse(read(c, c, c)['busy']['places'])

    def test_gaps(self):
        a = draw('source')
        for i in range(3):
            args = [a]*3
            args[i] = None
            self.assertEqual(read(*args)['state'], 'missing')
        self.assertNotIn('busy', read(a, a, a, None))
        with self.assertRaises(ValueError):
            read(a, a[:-1], a)

    def test_cap_and_edges(self):
        a = draw('source')
        q = read(a, draw('many'), a)['busy']
        self.assertTrue(q['more'])
        self.assertEqual(len(q['places']), 8)
        q = read(a, draw('on', pos=(0, 80, 12, 92)), a)['busy']
        self.assertEqual(q['places'][0]['box'], (0, 80, 12, 92))
        self.assertTrue(q['places'][0]['clipped_ring'])


def codec(frames, crf):
    args = ['ffmpeg', '-loglevel', 'error', '-threads', '1']
    def pipe(options, data):
        return subprocess.run(args+options+['pipe:1'], input=data, stdout=subprocess.PIPE,
                              timeout=30, check=True).stdout
    stream = pipe(['-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', '192x112', '-i', 'pipe:0',
                   '-c:v', 'libx264', '-threads', '1', '-g', '1', '-crf', str(crf),
                   '-preset', 'veryfast', '-f', 'h264'], b''.join(frames))
    raw = pipe(['-f', 'h264', '-i', 'pipe:0', '-pix_fmt', 'yuv420p', '-f', 'rawvideo'], stream)
    n = len(frames[0])
    assert len(raw) == n*len(frames)
    return [raw[i:i+n] for i in range(0, len(raw), n)]


def bench():
    for label, pos in [(LABEL, ON), ((15, 19, 26, 32), (131, 37, 142, 50))]:
        cases, batch = [], []
        for k in range(3):
            for amplitude in (-48, 48):
                for seed in (77, 109, 819):
                    for mode in ('on', 'off', 'keep', 'erase', 'fade', 'opposite', 'faint', 'both'):
                        cases.append(mode)
                        batch.extend(draw(m, k, amplitude, seed, pos, label) for m in ('source', mode))
        for crf in (20, 37):
            decoded = codec(batch, crf)
            for module in (busy.panel, busy):
                stats = Counter()
                tick = perf_counter()
                for mode, a, c in zip(cases, decoded[::2], decoded[1::2]):
                    row = read(a, c, a, label, module)
                    boxes = ([p['box'] for p in row['busy']['places']] if module is busy else
                             row['matches'] if row['hint'] == 'flat_with_match' else [])
                    goal = free(label) if mode == 'off' else pos
                    distances = [max(abs(i-j) for i, j in zip(box, goal)) for box in boxes]
                    err = min(distances, default=999)
                    stats[mode, 'empty' if not boxes else 'exact' if not err else
                          'within2' if err <= 2 else 'wrong'] += 1
                    stats['extra'] += sum(d > 2 for d in distances)
                print(label, crf, module.__name__, round(perf_counter()-tick, 3), stats)


if __name__ == '__main__':
    unittest.main()
