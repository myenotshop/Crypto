"""Synthetic, local-only checks of the source_lines navigation overlay."""
from contextlib import nullcontext
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from test_source_lines import ct, np, times


def frames(kind, marks=True, w=320, h=180):
    raw = np.full((48, h*3//2, w), 128, 'u1')
    data = raw[:, :h]
    data[:] = 96
    for i, y in enumerate(data):
        t = i//3 if kind == 'step' else min(i, 17) if kind == 'pause' else i
        row, col = 15+t, 23+t
        if marks and i in (0, 8, 19, 25, 36, 47):
            if i % 2:
                y[70:170, 245] = 76
            else:
                y[144, 118:218] = 116
        if kind == 'level' and 8 <= i < 15:
            y[140] = 116
        if kind == 'hidden' and i == 12:
            y[row, 110:210] = 120
        end = 112 if kind == 'panel' else None
        step = 2 if kind == 'dash' else 1
        y[row, :end:step] = 156
        y[:end:step, col] = 156
    return raw


def scan(raw, clock=None):
    n, height, w = raw.shape
    with patch.object(ct, 'detail_size', return_value=(w, height*2//3)), \
            patch.object(ct, 'detail_reader', return_value=nullcontext(lambda i: raw[i].tobytes())):
        return ct.source_lines(None, clock or times(n))


def hits(nav):
    expected = set()
    for i in (0, 8, 19, 25, 36, 47):
        axis, pos, sign = ('column', 245, -1) if i%2 else ('row', 144, 1)
        for j, direction in ((i, sign), (i+1, -sign)):
            if 0 < j < 48:
                expected.add((j, axis, pos, direction))
    got = {(e['frame'], s['axis'], s['position'], s['sign'])
           for e in nav['isolated'] for s in e['segments']}
    return len(expected & got), len(got-expected)


@unittest.skipIf(np is None, 'NumPy')
class Motion(unittest.TestCase):
    def test_location(self):
        for w, h in ((320, 180), (640, 360)):
            for kind in ('full', 'panel', 'dash', 'step', 'pause'):
                with self.subTest(kind=kind, width=w):
                    base = scan(frames(kind, False, w, h))
                    report = scan(frames(kind, True, w, h))
                    nav = report['navigation']
                    self.assertFalse(base['navigation']['isolated'])
                    self.assertEqual(hits(nav), (10, 0))
                    self.assertEqual([x['first'] for x in nav['boundaries']], [0, 47])
                    for e in nav['isolated']:
                        self.assertEqual(e['original_s'], e['frame']/25)
                    if kind == 'panel':
                        self.assertEqual(len(nav['possible_motion']), 47)
                        self.assertEqual(base['edges'], report['edges'])
                        self.assertEqual(len(report['edges']), 47)

    def test_level_hidden(self):
        nav = scan(frames('level', False))['navigation']
        self.assertEqual([e['frame'] for e in nav['long_lines']
                          if any(s['position'] == 140 and not s['paired']
                                 for s in e['segments'])], [8, 15])
        self.assertTrue(np.array_equal(frames('hidden', False), frames('full', False)))

    def test_break(self):
        nav = scan(frames('panel')[:4], [(0, 1), (1, 2), (3, 4), (4, 6)])['navigation']
        self.assertEqual([x['original_s'] for x in nav['possible_motion']], [1, 4])
        self.assertEqual([x['first'] for x in nav['boundaries']], [0, 1, 2, 3])

    def test_limits(self):
        raw = frames('panel')[:2].copy()
        raw[1, :180:4] = 250
        self.assertEqual(scan(raw)['navigation']['uncertain'], [dict(frame=1, original_s=.04)])
        good = scan(raw)
        with patch.object(ct, 'segment_hints', side_effect=MemoryError):
            bad = scan(raw)
        self.assertEqual(bad.pop('navigation')['state'], 'unavailable')
        good.pop('navigation')
        self.assertEqual(good, bad)


def compress(path, raw, crf):
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'yuv420p',
                    '-s', '320x180', '-r', '25', '-i', 'pipe:0', '-c:v', 'libx264',
                    '-threads', '1', '-preset', 'veryfast', '-crf', str(crf), str(path)],
                   input=raw.tobytes(), check=True, timeout=30)
    with ct.detail_reader(path, (320, 180), len(raw)) as read:
        return np.frombuffer(b''.join(read(i) for i in range(len(raw))), 'u1').reshape(raw.shape)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder:
        for q in (18, 23, 28):
            for kind in ('full', 'panel', 'dash', 'step', 'pause'):
                clean, marked = [scan(compress(Path(folder)/f'{q}-{kind}-{k}.mp4',
                                               frames(kind, k), q))['navigation'] for k in (0, 1)]
                print(q, kind, len(clean['isolated']), hits(marked))
