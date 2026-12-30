from portfolio import *
from price import path
import unittest

def ex(sym,t,marks):
    bars=[(10000,max(10000,q),min(10000,q),q,1) for q in marks]
    entry,z,u,stop,g,adverse=path({t+i*M:b for i,b in enumerate(bars,1)},t,1)
    bars=bars[:(u-t)//M]
    return dict(symbol=sym,t=t,entry=entry,exit=z,exit_ms=u+M,stop=stop,gross=g,
        adverse=adverse,first_touch=len(bars) if stop else 0,bars=bars)

class Checks(unittest.TestCase):
    def test_replay(self):
        a=ex('A',START,[9970])
        b=ex('B',START,[10010]*5)
        c=ex('A',START+M,[10010]*5)
        r=simulate([a,b,c],START,MID)
        self.assertEqual(r['peak_concurrent'],2)
        self.assertEqual(r['final'],10994.8)
        self.assertEqual(r['needs_credit'],0)
        self.assertEqual(r['gross'],-1)
        self.assertAlmostEqual(r["cash_low"],11000-2*1000.7+996.3-1000.7)
    def test_mark(self):
        a=ex('A',START,[10000,10010,10015,10020,9960])
        a['bars'][0]=(10000,10000,9800,10000,1)
        r=simulate([a],START,MID)
        self.assertGreater(r['intrabar_stress_pct'],r['max_drawdown_pct'])
        self.assertEqual(r['final'],10994.6)
        self.assertEqual(r['max_drawdown_abs'],6.7)

if __name__=='__main__':unittest.main()
