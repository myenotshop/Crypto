import unittest
from history import outcome
from stats import pnl

class Prices(unittest.TestCase):
    def setUp(self):
        self.bars=[(10000,10010,9999,10000)]*360
        self.bars[3]=(10000,10025,10000,10020)
        self.bars[4]=(10020,10025,10005,10010)
        self.bars[5:]=[(10010,10020,10005,10012)]*355

    def states(self):
        return outcome(self.bars,1)[0][3:]

    def test_equal(self):
        self.bars[6]=(10010,10020,10000,10010)
        self.assertEqual(self.states(),('end','end','expired','end'))

    def test_stop_during_wait(self):
        self.bars[4]=(10020,10021,9899,10010)
        self.assertEqual(self.states(),('stop','early','early','early'))

    def test_wait(self):
        self.bars[3]=(10000,10100,9990,10000)
        self.assertEqual(self.states(),('end','no_confirm','no_confirm','no_confirm'))

    def test_cross(self):
        self.bars[5]=(9999,10020,9999,10010)
        self.assertEqual(self.states(),('end','end','cross','cross'))

    def test_target_before_return(self):
        self.bars[7]=(10010,10301,10001,10300)
        self.assertEqual(self.states(),('target','target','target_first','target_first'))

    def test_stop_after_limit(self):
        self.bars[7]=(10010,10012,9890,9900)
        self.assertEqual(self.states(),('stop',)*4)

    def test_unknown_order(self):
        self.bars[7]=(10010,10301,9990,10300)
        self.assertEqual(self.states(),('target','target','order_unknown','order_unknown'))

    def test_both(self):
        self.bars[7]=(10010,10301,9890,10300)
        self.assertEqual(self.states(),('both',)*4)

    def test_expired(self):
        self.bars[10]=(10010,10012,9890,9900)
        self.assertEqual(self.states(),('stop','stop','expired','expired'))

    def test_gap(self):
        self.bars[11]=(9850,9860,9800,9850)
        self.assertEqual(outcome(self.bars,1)[0][2],985000)

    def test_reflect(self):
        flipped=[(20000-o,20000-l,20000-h,20000-c) for o,h,l,c in self.bars]
        self.assertEqual(self.states(),outcome(flipped,-1)[0][3:])

    def test_cost(self):
        x=dict(L=10000,next_open=10010,exit=1000000,side=1,A='end',B='end',C='end')
        self.assertEqual(pnl(x,'A'),-8)
        self.assertEqual(pnl(x,'A',5),-18)
        self.assertEqual(pnl(x,'C',5),-13)
        self.assertEqual(pnl(x,'B'),-18.004)
        self.assertIsNone(pnl(dict(x,B='both'),'B'))
        self.assertEqual(pnl(dict(x,C='expired'),'C'),0)

if __name__=='__main__':
    unittest.main()
