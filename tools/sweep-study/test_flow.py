import unittest
from dataclasses import replace
from flow import Minute, MINUTE as M, measure

class TestFlow(unittest.TestCase):
    def setUp(self):
        self.i=1440*M
        self.b={j*M:Minute(j*M,(j+1)*M,100,101,99,100,50,50) for j in range(1445)}
        for k,(o,c) in enumerate([(100,102),(102,104),(104,104),(104,105),(105,105)]):
            self.setbar(k,open=o,close=c,low=o,high=c,buy_quote=60,sell_quote=40)
    def setbar(self,k,**kw):
        t=self.i+k*M
        self.b[t]=replace(self.b[t],**kw)
    def read(self):
        return measure(self.b,self.i,self.i+5*M)
    def test_measure(self):
        out=self.read()
        self.assertAlmostEqual(out['z'],1.25)
        self.assertEqual(out['first'],dict(d=2,q=1.2,c=.8))
        self.setbar(4,close=109,high=109)
        self.assertLess(self.read()['z'],0)
    def test_mirror(self):
        a=self.read()
        self.b={t:replace(b,open=200-b.open,close=200-b.close,low=200-b.high,high=200-b.low,
                           buy_quote=b.sell_quote,sell_quote=b.buy_quote) for t,b in self.b.items()}
        b=self.read()
        for k in ('first','mid','last','z','depth','close','returned'):
            self.assertEqual(a[k],b[k])
    def test_future_and_delay(self):
        a=self.read()
        self.b[self.i+5*M]=object()
        self.assertEqual(a,self.read())
        with self.assertRaisesRegex(ValueError,'not_yet_closed'):
            measure(self.b,self.i,self.i+5*M-1)
        self.setbar(4,available_ms=self.i+5*M+1)
        with self.assertRaisesRegex(ValueError,'unavailable'):self.read()
    def test_flow(self):
        self.setbar(4,buy_quote=0)
        self.assertIsNone(self.read()['z'])
        self.setbar(4,buy_quote=90)
        self.assertIsNone(self.read()['refusal'])
        self.setbar(4,buy_quote=91)
        self.assertEqual(self.read()['refusal'],'different_flow')
        self.setbar(4,buy_quote=None)
        with self.assertRaisesRegex(ValueError,'bad_data'):self.read()
    def test_boundaries(self):
        self.setbar(-61,high=102)
        with self.assertRaisesRegex(ValueError,'no_break'):self.read()
        self.setbar(-61,high=101)
        self.setbar(-60,high=101.5)
        with self.assertRaisesRegex(ValueError,'no_break'):self.read()
        self.setbar(-60,high=101)
        self.setbar(0,low=98)
        with self.assertRaisesRegex(ValueError,'both'):self.read()
        del self.b[self.i-M]
        with self.assertRaisesRegex(ValueError,'minute_gap'):self.read()
