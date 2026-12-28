"""Regression tests for public AUDIT07 boundaries; synthetic only."""
import sys
import unittest
import lab07a as L
from audit07 import Audit
from slow07 import passport

class Boundary(unittest.TestCase):
    def new(self):
        return Audit(passport('boundary', 1, 800, L.TIMES), 10, 'synthetic', L.LIMITS['800'])

    def test_future_requests_cannot_spend(self):
        a = self.new()
        with self.assertRaises(ValueError): a.requests(1000)
        self.assertEqual((a.step, a.next, len(a.asked)), (0, 0, 0))
        at, requests = a.advance()
        self.assertEqual((a.card(at)['asked'], requests), (0, []))

    def test_future_card_cannot_be_issued(self):
        a = self.new()
        for _ in range(8): a.advance()
        for at in (1000, 71, True, 70.0):
            with self.assertRaises(ValueError): a.card(at)

    def test_caller_mutations_cannot_change_claim(self):
        claim = passport('boundary', 1, 800, L.TIMES)
        limits = dict(L.LIMITS['800'])
        a = Audit(claim, 10, 'synthetic', limits)
        before = a.sha
        claim['p0'] = 900
        limits['H'] = 999
        self.assertEqual((a.claim['p0'], a.H, a.sha), (800, L.LIMITS['800']['H'], before))
        with self.assertRaises(ValueError): Audit(claim, 10, 'synthetic', limits)
        with self.assertRaises(TypeError): a.claim['p0'] = 900

    def test_public_attributes_read_only(self):
        a = self.new()
        for name in ('B','pi','method','H','Hw','clock','next','step','sha','secret','claim','known','asked','fate','answered'):
            with self.assertRaises(AttributeError): setattr(a, name, None)
        for name in ('known','asked','fate','answered'):
            with self.assertRaises(TypeError): getattr(a, name)[1] = 0

    def test_registered_requests_are_snapshots(self):
        a = self.new()
        while True:
            at, reqs = a.advance()
            if reqs: break
        expected = reqs[:]
        reqs.clear()
        a.requests(at).clear()
        a.advance()
        self.assertEqual(a.requests(at), expected)
        self.assertEqual(a.asked[expected[0]], at)

    def test_history_does_not_move(self):
        a = self.new()
        while True:
            at, reqs = a.advance()
            if reqs: break
        expected = a.card(at)
        a.card(at)['why'] = 'mutated'
        a.observe(reqs[0], at + 1, 0, True)
        nxt, _ = a.advance()
        self.assertEqual(a.card(at), expected)
        self.assertGreater(a.card(nxt)['known'], expected['known'])

    def test_bad_receipt_no_mutation(self):
        a = self.new()
        for t, flag in ((21.0, False),(21, 1),(21, 'audit')):
            with self.assertRaises(ValueError): a.observe(0,t,1,flag)
        self.assertEqual((a.clock, len(a.known)), (None, 0))

    def test_thresholds_bad(self):
        for H, Hw in ((float('nan'),1),(float('inf'),1),(0,0),(1,2),(True,1)):
            with self.assertRaises(ValueError):
                Audit(passport('s',1,800,L.TIMES),10,'synthetic',dict(H=H,Hw=Hw))

if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1])
