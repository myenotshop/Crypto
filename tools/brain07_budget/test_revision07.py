import itertools
import random
import unittest
from dataclasses import FrozenInstanceError
from budget07 import Budget, DeadlineAudit
from revision07 import RevisedAudit

def oracle(values,**kw):
    b=Budget(**kw)
    for i,y in enumerate(values):
        b.append(i,y)
    return b

def drive(ys,times,horizon=None,grace=5):
    a=RevisedAudit(horizon=len(ys) if horizon is None else horizon,grace=grace)
    for t in range(a.cutoff+1):
        for i,r in enumerate(times):
            if r==t:
                a.receive(i,t,ys[i])
        a.advance(t)
    return a

class Checks(unittest.TestCase):
    def test_late_loss(self):
        n=20; ys=[0]*n; times=[i+7 for i in range(n)]
        old=DeadlineAudit(n)
        for i,t in enumerate(times):
            old.receive(i,t,0)
        old.advance(max(old.clock,n+4))
        self.assertIsNone(old.budget.first_alert)
        new=drive(ys,[t if t<=n+4 else None for t in times])
        self.assertIsNotNone(new.history()[-1].first_alert_tick)

    def test_strict_boundary_and_immutable(self):
        a=RevisedAudit(horizon=8)
        a.advance(5)
        a.receive(0,5,0)
        self.assertEqual(a.advance(5).unknown,1)
        row=a.advance(6)
        self.assertEqual((row.observed,row.hits,row.unknown),(1,0,1))
        self.assertEqual(a.history()[0].unknown,1)
        with self.assertRaises(FrozenInstanceError):
            row.hits=9

    def test_same_tick_receipt_order(self):
        def go(before):
            a=RevisedAudit(horizon=7)
            a.advance(5)
            if before:a.receive(0,6,0)
            v=a.advance(6)
            if not before:a.receive(0,6,0)
            return v,a.advance(7)
        self.assertEqual(go(True),go(False))

    def test_earlier_late_updates_counts(self):
        a=RevisedAudit(horizon=8)
        a.receive(1,2,1)
        x=a.advance(6)
        a.receive(0,7,0)
        y=a.advance(7)
        z=a.advance(8)
        self.assertEqual((x.observed,y.observed,z.observed,z.hits),(1,1,2,1))
        self.assertAlmostEqual(z.mixture,oracle((0,1,None,None),horizon=8).hist[-1].mixture)

    def test_future_invariant(self):
        a=drive([0]*12,[i+7 if i+7<=16 else None for i in range(12)])
        b=drive([0]*5+[1]*7,[i+7 if i+7<=16 else None for i in range(12)])
        self.assertEqual(a.history()[:13],b.history()[:13])

    def test_idempotency_and_conflict(self):
        a=RevisedAudit(horizon=8)
        self.assertTrue(a.receive(0,4,1))
        a.advance(8)
        self.assertFalse(a.receive(0,4,1))
        before=a.history()
        for event in ((0,4,0),(0,5,1),(1,4,0),(2,2,1),(True,8,1),(2,8,True),(2,13,1)):
            with self.assertRaises(ValueError):a.receive(*event)
        self.assertEqual(before,a.history())

    def test_cutoff(self):
        a=RevisedAudit(horizon=3)
        with self.assertRaises(ValueError):a.advance(8)
        a.receive(2,7,1)
        self.assertEqual(a.advance(7).observed,0)
        with self.assertRaises(ValueError):a.receive(1,8,1)

    def test_exhaustive_lower_bound(self):
        for ys in itertools.product((0,1),repeat=5):
            full=oracle(ys,horizon=5)
            for mask in itertools.product((False,True),repeat=5):
                a=drive(ys,[i+1 if v else None for i,v in enumerate(mask)])
                for row in a.history():
                    if row.due:
                        o=full.hist[row.due-1]
                        self.assertLessEqual(row.mixture,o.mixture+1e-12*max(1,o.mixture))
                        if row.first_alert_tick is not None:self.assertTrue(o.alert)

    def test_random_late_no_future_and_evidence_position(self):
        rng=random.Random(9323)
        for _ in range(160):
            ys=[rng.randrange(2) for _ in range(16)]
            times=[i+1+rng.randrange(9) if rng.random()>.2 else None for i in range(len(ys))]
            times=[t if t is not None and t<=20 else None for t in times]
            a=drive(ys,times)
            full=oracle(ys,horizon=16)
            first=None
            for r in a.history():
                if not r.due:continue
                vals=tuple(y if times[i] is not None and times[i]<r.tick else None for i,y in enumerate(ys[:r.due]))
                expect=oracle(vals,horizon=16)
                self.assertEqual(r.observed,len([v for v in vals if v is not None]))
                self.assertEqual(r.unknown,vals.count(None))
                self.assertAlmostEqual(r.mixture,expect.hist[-1].mixture)
                self.assertLessEqual(r.max_mixture,max(1.,*(x.mixture for x in full.hist[:r.due]))+1e-10)
                if first is None and expect.first_alert is not None:first=(r.tick,expect.first_alert)
                self.assertEqual((r.first_alert_tick,r.first_alert_position),first or (None,None))

    def test_no_late_identical_original(self):
        rng=random.Random(9)
        for _ in range(100):
            ys=[rng.randrange(2) for _ in range(15)]
            times=[i+1 if rng.random()<.8 else None for i in range(15)]
            a=drive(ys,times)
            b=oracle([y if t is not None else None for y,t in zip(ys,times)],horizon=15)
            self.assertEqual(a.history()[-1].first_alert_tick,None if b.first_alert is None else b.first_alert+5)
            self.assertAlmostEqual(a.history()[-1].mixture,b.hist[-1].mixture)
if __name__=='__main__':unittest.main()
