"""V57. Local synthetic transitions only."""
from contextlib import nullcontext
from fractions import Fraction as F
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from test_clip_lines import ct, np, scene, levels, encode


def times(n):
    return [(F(i, 25), F(i+1, 25)) for i in range(n)]


def trace(values, bounds=None):
    def frame(i):
        a = np.full((128, 128), 90, dtype='u1')
        a[50, 7:107] += values[i]
        return a.tobytes()
    with patch.object(ct, 'detail_size', return_value=(128, 128)), \
            patch.object(ct, 'detail_reader', return_value=nullcontext(frame)):
        return ct.source_lines(None, bounds or times(len(values)))


@unittest.skipIf(np is None, 'NumPy')
class Source(unittest.TestCase):
    def test_ramp_and_hold(self):
        r = trace([0, 4, 8, 12, 16]+[20]*80+[16, 12, 8, 4, 0])
        self.assertFalse(r['edges'])
        self.assertTrue(r['high_background'])
        self.assertEqual(r['differences'], [dict(first=3, last=86, anchor=0,
                         anchor_s=0, first_s=.12, end_s=3.48)])

    def test_clock(self):
        r = trace([20, 0, 0, 20], [(1, 3), (3, 4), (6, 7), (7, 7.5)])
        self.assertEqual([x['original_s'] for x in r['edges']], [3, 7])
        self.assertEqual([x['end_s'] for x in r['differences']], [4, 7.5])
        self.assertEqual(r['checked_transitions'], 2)
        self.assertEqual(r['breaks'], [dict(frame=2, original_s=6)])
        self.assertEqual(trace([0, 20], [(0, 1), (1, 1)])['state'], 'unavailable')

    def test_busy(self):
        r = trace([0, 20]*5+[20]*20+[0, 20])
        self.assertEqual(r['busy'], [dict(first=0, last=9, first_s=0, end_s=.4)])
        self.assertEqual([x['frame'] for x in r['edges']], list(range(1, 10))+[30, 31])
        self.assertEqual([x['last'] for x in r['differences']], [1, 3, 30])

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg')
    def test_pause(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder)/'a.mp4', Path(folder)/'b.mp4'
            raw = scene()
            raw[32:64] = raw[32]
            encode(a, raw, 18)
            encode(b, levels(raw), 18)
            r = ct.compare(a, b)
            self.assertFalse(r['review_credit'])
            # Failure in the last reader must not affect either paired scan.
            reader = ct.detail_reader
            def fail_last(path, size, count):
                if path == b and fail_last.seen == 2:
                    raise OSError()
                fail_last.seen += int(path == b)
                return reader(path, size, count)
            fail_last.seen = 0
            with patch.object(ct, 'detail_reader', side_effect=fail_last):
                bad = ct.compare(a, b)
            self.assertEqual(bad.pop('source_lines')['state'], 'unavailable')
            self.assertEqual({k: v for k, v in r.items() if k != 'source_lines'}, bad)
            self.assertEqual(r['source_lines']['checked_transitions'], 95)
            self.assertTrue({39, 40, 55, 56} <= {x['frame'] for x in r['source_lines']['edges']})
            self.assertEqual(r['faint_lines']['unchecked_original_frames'], 33)
            self.assertEqual(ct.source_lines(b, times(97))['state'], 'unavailable')


def benchmark():
    with tempfile.TemporaryDirectory() as folder:
        for preset in ('medium', 'veryfast'):
            for crf in (18, 23, 28):
                for kind in ('clean', 'flash', 'hold', 'ramp'):
                    raw = scene()
                    raw[:] = raw[0]
                    if kind == 'flash':
                        raw = levels(raw)
                    elif kind == 'hold':
                        raw[19:79, 73, 57:157] = 110
                    elif kind == 'ramp':
                        raw[10:90, 73, 57:157] += np.minimum(20, 4*np.arange(1, 81, dtype='u1'))[:, None]
                    p = Path(folder)/f'{preset}{crf}{kind}.mp4'
                    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt',
                                    'yuv420p', '-s', '320x180', '-r', '25', '-i', 'pipe:0',
                                    '-c:v', 'libx264', '-threads', '1', '-preset', preset,
                                    '-crf', str(crf), str(p)], input=raw.tobytes(), check=True, timeout=30)
                    r = ct.source_lines(p, times(96))
                    assert r['checked_transitions'] == 95
                    print(preset, crf, kind, [x['frame'] for x in r['edges']],
                          [(x['first'], x['last']) for x in r['differences']])


if __name__ == '__main__':
    benchmark()
