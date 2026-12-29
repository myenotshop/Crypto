"""V95. unittest for raw cases. Direct execution compares synthetic codecs."""
from collections import Counter
from fractions import Fraction
import subprocess
from time import perf_counter
import unittest

import numpy as np
import blink
import blink_local

SIZE = W, H = 144, 88
N, G = 9, 4
CLOCK = [(Fraction(i*i, 90), Fraction((i+1)**2, 90)) for i in range(N)]
BOX = (24, 26, 36, 36)


def picture(box=BOX, strength=44, plane=0, noise=0):
    frame = np.full(W*H*3//2, 128, 'u1')
    y = frame[:W*H].reshape(H, W)
    p = y if not plane else frame[W*H:].reshape(2, H//2, W//2)[plane-1]
    s = 2 if plane else 1
    l, t, r, b = box
    p[t//s:b//s, l//s:r//s] = 128+strength
    y[64:76, 96:120] = 128+noise
    return frame.tobytes()


def check(src, trial, ref, box=BOX, count=N, module=blink_local):
    return module.inspect((CLOCK, src), (CLOCK, trial), (CLOCK, ref),
                          SIZE, count, {'m': (0, [box]*N)})


class Local(unittest.TestCase):
    def test_noise(self):
        for k in range(3):
            source = [picture(plane=k)]*N
            for level in (1, 3, 9):
                trial = [picture(strength=0, noise=level)]*N
                self.assertEqual(check(source, trial, source, module=blink)
                                 ['marks']['m'][G]['state'], 'uncertain')
                result = check(source, trial, source)
                self.assertFalse(result['review_credit'])
                row = result['marks']['m'][G]
                self.assertEqual((row['state'], row['remote_peak']), ('candidate', level))

    def test_counterexamples(self):
        a = [picture()]*N
        blank = [picture(strength=0)]*N
        dot = bytearray(a[G])
        dot[28*W+26] = 128
        for frame, ref, reason in [
                (bytes(dot), a, 'residual'), (picture(), a, 'equal_to_control'),
                (picture(strength=11), a, 'residual'),
                (picture((64, 44, 76, 54)), a, 'remote_change'),
                (picture((38, 26, 42, 36)), a, 'nearby'),
                (blank[G], blank, 'control'), (picture(plane=1), a, 'other_plane')]:
            row = check(a, [frame]*N, ref)['marks']['m'][G]
            self.assertEqual(row['state'], 'uncertain')
            self.assertIn(reason, row['reasons'])
            if frame == bytes(dot):
                self.assertEqual(row['changed_samples'], 1)

    def test_gaps(self):
        a = [picture()]*N
        for k in range(3):
            inputs = [a]*3
            inputs[k] = [None]*N
            self.assertEqual(check(*inputs)['marks']['m'][0]['state'], 'missing')
        self.assertEqual(check(a, a, a, None)['marks']['m'][0]['state'], 'unknown')
        tail = a[:-1]+[b'']
        self.assertEqual(check(a, tail, a, count=N-1)['unmeasured'], 1)
        with self.assertRaises(ValueError):
            check(a, tail, a)
        with self.assertRaises(ValueError):
            blink_local.inspect((CLOCK, a), (CLOCK[::-1], a), (CLOCK, a),
                                SIZE, N, {'m': (0, [BOX]*N)})


def codec(seq, enc, crf):
    common = ['ffmpeg', '-v', 'error', '-nostdin', '-threads', '1']
    def pipe(args, data):
        return subprocess.run(common+args, input=data, stdout=subprocess.PIPE,
                              timeout=15, check=True).stdout
    raw = ['-f', 'rawvideo', '-pix_fmt', 'yuv420p']
    opts = ['-b:v', '0'] if enc == 'libvpx-vp9' else []
    packed = pipe(raw+['-s', f'{W}x{H}', '-r', '10', '-i', '-', '-threads', '1',
                       '-c:v', enc, '-crf', str(crf), *opts, '-f', 'matroska', '-'],
                  b''.join(seq))
    data = pipe(['-f', 'matroska', '-i', '-', '-fps_mode', 'passthrough', *raw, '-'], packed)
    step = W*H*3//2
    if len(data) != N*step:
        raise ValueError('frame count')
    return [data[i:i+step] for i in range(0, len(data), step)]


def bench(box, level):
    for enc, rates in [('libx264', (19, 31, 39)), ('libvpx-vp9', (25, 38, 47))]:
        tally, seconds = Counter(), Counter()
        for rate in rates:
            for plane, strength in enumerate((level, -level, 20)):
                def make(value, site=box, noise=37):
                    return picture(site, value, plane, noise)
                raw = [make(strength, noise=30+i) for i in range(N)]
                src = codec(raw, enc, rate)
                ref = codec(src, enc, rate)
                for tag, frame in [('erase', make(0)), ('intact', src[G]),
                                   ('half', make(strength//2)), ('quarter', make(strength//4)),
                                   ('move', make(strength, (72, 20, 84, 30))),
                                   ('panel', make(0, noise=-40))]:
                    seq = src.copy()
                    seq[G] = frame
                    trial = codec(seq, enc, rate)
                    tally['equal', tag] += int(trial[G] == ref[G])
                    for mod in (blink, blink_local):
                        start = perf_counter()
                        rows = check(src, trial, ref, box, module=mod)['marks']['m']
                        seconds[mod.__name__] += perf_counter()-start
                        tally[mod.__name__, tag] += int(rows[G]['state'] == 'candidate')
                        tally[mod.__name__, 'other'] += sum(
                            row['state'] == 'candidate' for i, row in enumerate(rows) if i != G)
        print(box, enc, dict(tally), dict(seconds))


if __name__ == '__main__':
    bench(BOX, 44)
    bench((50, 14, 58, 20), -28)
