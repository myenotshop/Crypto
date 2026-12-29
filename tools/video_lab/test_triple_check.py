"""Independent V92 inputs. Run directly for a separate libx264 probe."""
from collections import Counter
from fractions import Fraction
from time import perf_counter
import subprocess
import unittest

import triple_check as tc
from test_mark_loss import SIZE, frame

np = tc.np
A = (80, 80, 88, 88)
B = (128, 80, 136, 88)
EMPTY = frame() if np is not None else None


def clock(n):
    return [(Fraction(i, 25), Fraction(i+1, 25)) for i in range(n)]


def paint(data, box=A, strength=40):
    x, y, r, b = box
    out = np.frombuffer(data, 'u1').reshape(270, 320).copy()
    out[y:b, x:r] += strength
    return out.tobytes()


def probe(source, copy, control, labels, count=None):
    n = len(source)
    triples = [(clock(n), frames) for frames in (source, copy, control)]
    result = tc.inspect(*triples, SIZE, n if count is None else count, {'m': (0, labels)})
    assert result['review_credit'] is False
    return result['marks']['m']


@unittest.skipIf(np is None, 'needs NumPy')
class Checks(unittest.TestCase):
    def setUp(self):
        self.k = paint(EMPTY)

    def test_touch(self):
        small = (80, 80, 82, 82)
        kept = paint(EMPTY, small)
        source = paint(kept, (82, 80, 90, 88), 32)
        for copy, reading in [(EMPTY, 'changed_at_peak'), (kept, 'hint_unsupported')]:
            row, = probe([source], [copy], [kept], [small])
            self.assertEqual(row['reading'], reading)
            for side in ('copy', 'control'):
                self.assertEqual(row[side]['peaks'], [1])
                self.assertEqual(row[side]['gate'], 'reached')

    def test_other_object(self):
        both = paint(self.k, B)
        copy = paint(EMPTY, B)
        triple = [(clock(1), [v]) for v in (both, copy, both)]
        report = tc.inspect(*triple, SIZE, 1, {'left': (0, [A]), 'right': (0, [B])})
        self.assertEqual([r[0]['local'] for r in report['marks'].values()], ['differs', 'quiet'])

    def test_track_is_not_peak(self):
        rows = probe([self.k]*3, [EMPTY]*3, [self.k]*3, [A]*3)
        self.assertEqual([r['copy']['state'] for r in rows], ['kept']*3)
        self.assertEqual([r['copy']['peaks'] for r in rows], [[1], [], []])
        self.assertEqual(rows[-1]['reading'], 'changed_without_peak')

    def test_moving_delay(self):
        marks = [A, B, A, B]
        original = [paint(EMPTY, box) for box in marks]
        rows = probe(original, original[::-1], original, marks)
        self.assertTrue(all(r['lag_candidates'] and r['reading']=='undecided' for r in rows))

    def test_partial(self):
        rows = probe([self.k]*3, [EMPTY]*3, [self.k]*3, [None, A, A], 2)
        self.assertEqual([r['local'] for r in rows], ['unknown', 'differs', 'unknown'])
        self.assertEqual(rows[1]['copy']['state'], 'peak_unknown')
        self.assertTrue(all(r['reading']=='undecided' for r in rows))

    def test_cancellation(self):
        board = bytearray(self.k)
        for x in range(80, 88):
            for y in range(80, 88):
                board[320*y+x] += 22*(-1)**(x+y)
        row, = probe([self.k], [bytes(board)], [self.k], [A])
        self.assertEqual((row['signal'], row['absolute'], row['local']), (0, 22, 'grey'))
        row, = probe([self.k], [EMPTY], [bytes(board)], [A])
        self.assertEqual(row['local'], 'control_off')

    def test_chroma_edge(self):
        pixel = (81, 81, 82, 82)
        source = paint(EMPTY, pixel)
        changed = bytearray(source)
        changed[320*180+40*160+40] += 50
        row, = probe([source], [bytes(changed)], [source], [pixel])
        self.assertEqual(row['local'], 'grey')

    def test_local_states(self):
        for a, c, k, state in [(EMPTY, self.k, EMPTY, 'flat'),
                               (self.k, self.k, EMPTY, 'control_off'),
                               (self.k, paint(EMPTY, (88,80,96,88), 85), self.k, 'beside')]:
            row, = probe([a], [c], [k], [A])
            self.assertEqual((row['local'], row['reading']), (state, 'undecided'))

    def test_bad_input_and_recovery(self):
        v = (clock(1), [self.k])
        for bad in [([(0, 1)], [EMPTY]), ([(0, .04)], [EMPTY]), (clock(1), []),
                    (clock(1), [EMPTY[:-1]]), (clock(1), [bytearray(EMPTY)])]:
            with self.assertRaises(ValueError):
                tc.inspect(v, bad, v, SIZE, 1, {'m': (0, [A])})
        self.assertEqual(probe([self.k], [self.k], [self.k], [A])[0]['local'], 'quiet')


def recode(sequence, quality):
    cmd = ['ffmpeg', '-v', 'error', '-threads', '1']
    payload = subprocess.check_output(cmd + ['-f','rawvideo','-s','320x180','-pix_fmt','yuv420p',
        '-r','25','-i','pipe:0','-c:v','libx264','-threads','1','-crf',str(quality),
        '-f','h264','pipe:1'], input=b''.join(sequence), timeout=20)
    raw = subprocess.check_output(cmd + ['-f','h264','-i','pipe:0','-pix_fmt','yuv420p',
        '-f','rawvideo','pipe:1'], input=payload, timeout=20)
    step = len(EMPTY)
    assert len(raw) == len(sequence)*step
    return [raw[i:i+step] for i in range(0, len(raw), step)]


def experiment():
    y, x = np.indices((180, 320))
    for q in (23, 32):
        for missing in (False, True):
            stats, readings = Counter(), Counter()
            for side in (4, 7, 9):
                labels, originals, copies = [], [], []
                for i in range(10):
                    base = (80+((x+3*i)//13 + y//11)%5*7).astype('u1').tobytes()+EMPTY[57600:]
                    left = 61+2*i
                    box = (left, 71, left+side, 71+side)
                    labels.append(box)
                    originals.append(paint(base, box, 34))
                    copies.append(paint(base if missing else originals[-1],
                                        (box[2], 71, box[2]+7, 78), 53))
                rows = probe(recode(originals, 9), recode(copies, q), recode(originals, q), labels)
                stats.update(r['local'] for r in rows)
                readings.update(r['reading'] for r in rows)
            print(q, missing, dict(stats), dict(readings))


if __name__ == '__main__':
    t = perf_counter()
    experiment()
    print(round(perf_counter()-t, 3))
