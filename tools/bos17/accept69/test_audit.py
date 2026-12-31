import unittest
from audit import N, spans, within

class TestAudit(unittest.TestCase):
    def test_outside(self):
        for a,b in ((-1,1),(0,N+1),(4,0),(0,0)):
            with self.assertRaises(ValueError):spans([(a,b)])
    def test_last(self):
        self.assertFalse(within(0,N,spans([(0,N-1)])))
    def test_overlap(self):
        self.assertEqual(spans([(5,9),(2,8),(3,4),(7,9),(9,N)]),[[2,N]])
    def test_gap(self):
        self.assertFalse(within(1,3,spans([(0,2),(3,5)])))
    def test_full(self):
        self.assertTrue(within(0,N,spans([(2,N),(0,2)])))
