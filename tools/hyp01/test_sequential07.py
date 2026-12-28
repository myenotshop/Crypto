"""Compare once per series, not once per overlapping window."""
from random import Random
from statistics import median
import unittest
import json
from test_delivery07 import K, decision, settle, ScoredBrain, PASS
from sequential07 import check_gap, first_cross
from shadow07 import bounds


def trial(mode, count, seed):
    r = Random(seed)
    crossed = []
    flagged = 0
    for _ in range(count):
        if mode == 'late':
            ys = [1]*10 + [0]*20
        elif mode == 'blocks':
            ys = [y for y in (r.randrange(2) for _ in range(5)) for _ in range(6)]
        else:
            ys = [int(r.random() < mode) for _ in range(30)]
        n = first_cross(1,ys)
        if n is not None:
            crossed.append(n)
        slots = [None]+ys
        flagged += any(bounds(1,slots[i:i+5])['status']=='conflict' for i in range(27))
    return dict(series=count, four_in_five=flagged, sequential=len(crossed),
                median_if_detected=median(crossed) if crossed else None)


class Sequential(unittest.TestCase):
    def test_counterexamples(self):
        for side in (0,1):
            bad = [1-side]
            self.assertIsNone(first_cross(side,bad*5))
            self.assertEqual(first_cross(side,bad*6),6)
            self.assertIsNone(first_cross(side,[side]*10+bad*20))
            self.assertIsNone(first_cross(side,[None]+bad*7))
            self.assertEqual(first_cross(side,[None]+bad*8),9)

    def test_gap_isolation_and_replay(self):
        b = ScoredBrain(K,':memory:')
        self.addCleanup(b.close)
        for i in range(28):
            c = decision(b,i)
            t = c['radar']['at']
            d = check_gap(b,t)
            if i == 20:
                saved = c
            else:
                settle(b,c,int(i<20))
            if i>20:
                self.assertEqual(d['review'],i==27)
                self.assertEqual(d['after_gap'],i-21)
                self.assertEqual((d['answer'],d['confidence']),(PASS,None))
                other = decision(b,i,False,1,t+K.DAY)
                settle(b,other,0)
        self.assertEqual(len(d['support']),6)
        end = t+K.DAY+3*K.M5
        settle(b,saved,0,end-saved['radar']['at']-3*K.M5)
        self.assertEqual(check_gap(b,t),d)
        fresh = decision(b,28)
        self.assertNotIn('review',check_gap(b,fresh['radar']['at']))

    def test_original_controls(self):
        self.assertEqual(trial(.5,1000,78119)['four_in_five'],880)
        self.assertEqual(trial(.8,1000,78119)['four_in_five'],93)


if __name__ == '__main__':
    print(json.dumps({str(seed):{str(mode):trial(mode,n,seed) for mode in
          (.5,.8,0,.1,.4,'late','blocks')} for seed,n in ((78119,1000),(735142,5000))},indent=2))
