"""Run from tools/hyp01 with python3 -B test_radar.py /path/to/path6h.py"""
import random
from pathlib import Path
import sys
import unittest

from hyp01 import load_core
from radar import read_radar
from demo import sample, delay


def setUpModule():
    global k, T
    path = Path(__file__).with_name("path6h.py")
    k = load_core(globals().get("core_path", path))
    T = 2*k.DAY


class TestRadar(unittest.TestCase):
    def setUp(self):
        self.s = list(sample(k))

    def read(self, s=None):
        return read_radar(k, self.s if s is None else s, T)

    def test_same_last_30(self):
        first = list(sample(k, None))
        self.assertEqual(first[-30:], self.s[-30:])
        self.assertEqual(self.read(first).verdict, 'FIRST')
        self.assertEqual(self.read().reason, 'up_after_break')
        self.assertEqual(self.read(sample(k, -30, -1)).reason, 'down_after_break')
        self.assertEqual(self.read(sample(k, -5)).verdict, 'CLUSTER')
        self.assertEqual(self.read(sample(k, -360)).verdict, 'FIRST')

    def test_missed_break(self):
        delay(self.s, -31, 1)
        result = self.read()
        self.assertEqual(result.reconstructed, ('REPEAT', 'up_after_break'))
        self.assertEqual(result.reason, 'missed_deadline')
        self.assertEqual(result.witnessed_spikes, ())
        self.assertEqual(result.missed_closes, (T-30*k.MIN,))

    def test_missed_quiet_period(self):
        s = list(sample(k, None))
        delay(s, -36, 1)
        self.assertEqual(self.read(s).reconstructed[0], 'FIRST')
        self.assertEqual(self.read(s).verdict, 'UNKNOWN')

    def test_arrival_boundary(self):
        delay(self.s, -32, k.MIN)
        self.assertEqual(self.read().verdict, 'REPEAT')
        delay(self.s, -32, 1)
        self.assertEqual(self.read().verdict, 'UNKNOWN')

    def test_day_expiry(self):
        delay(self.s, -1795, 1794*k.MIN)
        self.assertEqual(self.read().missed_closes, (T-355*k.MIN,))
        self.assertEqual(self.read().witnessed_spikes, (T-30*k.MIN,))

    def test_visible_only(self):
        original = self.read()
        self.s.extend([(T, T+k.MIN, None), (T-k.MIN, T+1, None)])
        self.assertEqual(self.read(reversed(self.s)), original)
        delay(self.s, -3, 1)
        self.assertEqual(self.read().verdict, 'UNKNOWN')

    def test_invalid(self):
        for stream in [self.s[:-1], self.s + self.s[:1], [], [(0,)],
                       self.s + [(T-1, float('nan'), None)]]:
            self.assertEqual(self.read(stream).verdict, 'UNKNOWN')
        with self.assertRaises(ValueError):
            read_radar(k, [], T+1)

    def test_no_current_spike(self):
        s = self.s
        t,a,r = s[-1]
        s[-1] = (t,a,r[:4]+(r[4]-1,))
        self.assertEqual(self.read().verdict, 'NONE')

    def test_all_deadlines(self):
        for j in range(-355, 0, 5):
            s = self.s.copy()
            delay(s, j-1, 1)
            r = self.read(s)
            self.assertEqual(r.missed_closes, (T+j*k.MIN,))
            self.assertEqual(r.verdict, 'UNKNOWN')

    def test_vs_slow_oracle(self):
        rng = random.Random(812)
        for _ in range(16):
            s = self.s.copy()
            for i in rng.sample(range(-1795,-1), 8):
                delay(s, i, rng.randint(1, min(50,-i-1)*k.MIN))
            rng.shuffle(s)
            missing, known = [], []
            for close in range(T-k.REPEAT+k.M5,T,k.M5):
                rows = {t:b for t,a,b in s if close-k.DAY <= t < close and a <= close}
                raw = k.status_at(k.Bars(rows),close)[0]
                if raw in k.NO_DATA:
                    missing.append(close)
                if raw in k.SIGNALS:
                    known.append(close)
            r = self.read(s)
            self.assertEqual((r.missed_closes, r.witnessed_spikes),
                             (tuple(missing), tuple(known)))


if __name__ == '__main__':
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        core_path = sys.argv.pop(1)
    unittest.main()
