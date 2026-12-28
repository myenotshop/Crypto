import itertools
import math
import unittest
from budget07 import Budget, DeadlineAudit

def direct(seq,h,alts=(.65,.5,.1),p0=.8):
    w=(1.,) if h==1 else (.5,)+(.5/(h-1),)*(h-1)
    return math.fsum(w[s]/len(alts)*math.prod(
        q/p0 if y else (1-q)/(1-p0) for y in seq[s:]) for s in range(h) for q in alts)

def make(seq,h):
    b=Budget(horizon=h)
    for i,x in enumerate(seq):b.append(i,x)
    return b

class Tests(unittest.TestCase):
    def test_exhaustive_reference_and_missing(self):
        # Each possible partially observed sequence and every compatible full completion.
        for h in range(1,8):
            for seq in itertools.product((0,1,None),repeat=h):
                b=make(seq,h)
                full=[1 if x is None else x for x in seq]
                for j,r in enumerate(b.history()):
                    self.assertTrue(math.isclose(r.mixture,direct(full[:j+1],h),rel_tol=1e-12,abs_tol=1e-12))
                missing=[i for i,x in enumerate(seq) if x is None]
                for vals in itertools.product((0,1),repeat=len(missing)):
                    obs=list(seq)
                    for i,x in zip(missing,vals):obs[i]=x
                    oracle=make(obs,h)
                    for a,z in zip(b.history(),oracle.history()):
                        self.assertLessEqual(a.mixture,z.mixture+1e-12*max(1,z.mixture))
                        if a.alert:self.assertTrue(z.alert)
    def test_unknown_not_hit(self):
        r=make((None,1,0),3).history()[-1]
        self.assertEqual((r.observed,r.hits,r.unknown),(2,1,1))
    def test_all_missing_never_alerts(self):
        b=make((None,)*80,80)
        self.assertIsNone(b.first_alert)
        self.assertEqual(b.history()[-1].unknown,80)
    def test_order_and_types(self):
        b=Budget(2)
        for i,v in [(1,1),(True,1),(0,True),(0,2)]:
            with self.assertRaises(ValueError):b.append(i,v)
        b.append(0,1)
        with self.assertRaises(ValueError):b.append(0,0)
        b.append(1,0)
        with self.assertRaises(ValueError):b.append(2,0)
    def test_bad_params(self):
        for kw in [dict(horizon=0),dict(horizon=True),dict(alts=(.8,)),dict(alts=(.5,.5)),dict(p0=True),dict(alpha=0),dict(alts=(float("nan"),))]:
            with self.assertRaises(ValueError):Budget(**kw)
    def test_arrival_exact_deadline_late(self):
        a=DeadlineAudit(3,grace=2)
        self.assertFalse(a.receive(0,2,0))
        self.assertEqual(a.budget.history()[0].outcome,None)
        self.assertEqual(a.late,1)
    def test_early_arrival_and_finalization(self):
        a=DeadlineAudit(3,grace=3)
        self.assertTrue(a.receive(0,1,0))
        self.assertFalse(a.receive(0,1,0))
        self.assertEqual(len(a.budget.history()),0)
        a.advance(3)
        self.assertEqual(a.budget.history()[0].outcome,0)
    def test_out_of_order_before_deadline(self):
        a=DeadlineAudit(3,grace=4)
        a.receive(1,2,1);a.receive(0,3,0);a.advance(6)
        self.assertEqual([r.outcome for r in a.budget.history()],[0,1,None])
    def test_late_never_rewrites(self):
        a=DeadlineAudit(3,grace=2);a.advance(3)
        old=a.budget.history()
        self.assertFalse(a.receive(0,4,0))
        self.assertEqual(a.budget.history()[:len(old)],old)
    def test_conflict_no_mutation(self):
        a=DeadlineAudit(3,grace=2);a.receive(0,1,0);old=(a.clock,dict(a.pending),a.budget.history())
        with self.assertRaises(ValueError):a.receive(0,3,1)
        self.assertEqual((a.clock,a.pending,a.budget.history()),old)
    def test_no_future_and_backdating(self):
        a=DeadlineAudit(3,grace=2)
        with self.assertRaises(ValueError):a.receive(2,2,0)
        a.advance(4)
        with self.assertRaises(ValueError):a.receive(0,3,0)
    def test_replay(self):
        events=[(0,1,1),(1,3,0),(3,4,1),(2,10,0)]
        histories=[]
        for _ in range(2):
            a=DeadlineAudit(4,grace=5)
            for i,t,y in events:a.receive(i,t,y)
            a.advance(10);histories.append((a.budget.history(),a.late))
        self.assertEqual(histories[0],histories[1])
    def test_mixed_start_weight(self):
        b=Budget(80)
        self.assertTrue(math.isclose(sum(b.weights),1.))
        self.assertEqual(b.weights[0],.5)

if __name__=="__main__":unittest.main()
