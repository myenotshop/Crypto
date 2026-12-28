"""Reproduce via python3 -B -m unittest test_shadow07 and python3 -B test_shadow07.py."""
from itertools import product
import json
from random import Random
import unittest
from test_delivery07 import K, decision, settle, replay, measures, ScoredBrain, PASS
from shadow07 import bounds, inspect_gap, note


def series(flip, missing=(20,), side=1):
    b = ScoredBrain(K, ':memory:')
    seen = []
    try:
        for i in range(32):
            c = decision(b,i,True,side)
            t = c['radar']['at']
            snap = inspect_gap(b,t)
            seen.append((t,snap))
            if i not in missing:
                settle(b,c,int(not flip or i<20))
            if i >= 20:
                other = decision(b,i,True,-side,t+K.DAY)
                settle(b,other,1)
        for t,d in seen:
            if inspect_gap(b,t) != d:
                raise AssertionError('historical warning changed')
        return [d for t,d in seen]
    finally:
        b.close()


def stress(q, trials=1000):
    # An already fixed anchor, then one missing result and 30 further trials.
    rng = Random(78119)
    alarms = windows = any_alarm = 0
    for _ in range(trials):
        ys = [None]+[int(rng.random()<q) for i in range(30)]
        hits = sum(bounds(1,ys[i:i+5])['status']=='conflict' for i in range(27))
        alarms += hits
        windows += 27
        any_alarm += int(hits>0)
    return dict(windows=windows, flagged=alarms, trials=trials, trials_flagged=any_alarm)


class CheckBounds(unittest.TestCase):
    def test_exhaustive(self):
        for anchor in (0,1):
            for ys in product((0,1,None), repeat=5):
                scores = []
                for fill in product((0,1), repeat=ys.count(None)):
                    missing = iter(fill)
                    scores.append(sum((next(missing) if y is None else y)!=anchor for y in ys))
                b = bounds(anchor,ys)
                self.assertEqual((b['min_conflicts'],b['max_conflicts']),(min(scores),max(scores)))
                self.assertEqual(b['status']=='conflict',all(x>=4 for x in scores))
                self.assertEqual(b['status']=='below',all(x<4 for x in scores))

    def test_flip_keeps_veto(self):
        for direction in (1,-1):
            res = series(True,side=direction)
            self.assertNotIn('shadow',res[20])
            self.assertEqual(res[24]['shadow']['status'],'short')
            self.assertEqual(res[25]['shadow']['min_conflicts'],4)
            self.assertIn('4 из 5',note(res[25]))
            self.assertEqual(res[26]['shadow']['min_conflicts'],5)
            for view in res[21:]:
                self.assertEqual((view['answer'],view['confidence']),(PASS,None))

    def test_stable_two_gaps_and_ambiguous(self):
        self.assertTrue(all(not note(x) for x in series(False)))
        res = series(True,(20,22))
        self.assertEqual(res[25]['shadow']['status'],'uncertain')
        self.assertIn('от 3 до 5',note(res[25]))
        self.assertEqual(res[26]['shadow']['status'],'conflict')

    def test_exact_boundary_and_late_arrival(self):
        b = ScoredBrain(K, ':memory:')
        self.addCleanup(b.close)
        for i in range(25):
            c = decision(b,i)
            if i == 20:
                saved = c
            elif i != 24:
                settle(b,c,int(i<20))
        due = c['radar']['at'] + 3*K.M5
        settle(b,c,0)
        boundary = decision(b,25,at=due)
        self.assertEqual(inspect_gap(b,due)['shadow']['status'],'short')
        settle(b,boundary,0)
        at = due + K.DAY
        settle(b,saved,0,at-saved['radar']['at']-3*K.M5)
        decision(b,26,at=at)
        self.assertEqual(inspect_gap(b,at)['shadow']['status'],'conflict')
        clean = decision(b,27,at=at+K.DAY)
        self.assertEqual(clean['monitor']['epoch'],1)
        self.assertEqual(inspect_gap(b,at+K.DAY)['shadow']['status'],'no_anchor')
        self.assertEqual(inspect_gap(b,at)['shadow']['status'],'conflict')


if __name__ == '__main__':
    out = {str(q):stress(q) for q in (.5,.8)}
    for name,missing,release in [('normal',(),None),('late',(20,),28),('lost',(20,),None)]:
        out[name] = measures(replay(missing,release,n=80))
    print(json.dumps(out,indent=2))
