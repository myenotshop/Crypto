import unittest
from unittest.mock import patch
from decimal import Decimal as D
from replay import START, M, Trial
from settlement import simulate

def toy(symbol, at=0):
    t = START+at*M
    return Trial(symbol,t,10000,t+2*M,t+2*M,True,9900,9910,9920,9910)

def book(xs, delay=0, cash='1500'):
    q = {}
    for x in reversed(xs):
        q[x.symbol,x.t+M] = x.entry,x.close
        q[x.symbol,x.t+2*M] = x.open,9850
        q[x.symbol,x.t+3*M] = x.late,x.late
    with patch('settlement.INITIAL',D(cash)):
        return simulate(xs,q,delay)

class BookTests(unittest.TestCase):
    def test_unsettled_credit_not_spent(self):
        r = book([toy('A')])
        self.assertEqual((r['final'],r['fees']),('1490.60000000','1.40000000'))
        self.assertEqual(r['min_available'],'499.30000000')
        self.assertEqual(r['max_unpaid'],'991.30000000')
        self.assertEqual(r['max_dd_units'],'15.70000000')
        self.assertEqual(r['outstanding_at_end'],'0.00000000')

    def test_same_boundary_cannot_fund(self):
        r = book([toy('A'),toy('B',2)])
        self.assertEqual(r['skip_reasons'],{'unavailable':1})
        self.assertEqual(r['entries'],1)

    def test_occupied_even_with_cash(self):
        for offset in (1,2):
            r = book([toy('A'),toy('A',offset)],cash='5000')
            self.assertEqual(r['skip_reasons'],{'occupied':1})

    def test_strict_delay(self):
        for delay in (0,1,60):
            a = book([toy('A'),toy('B',2+delay)],delay)
            b = book([toy('A'),toy('B',3+delay)],delay)
            self.assertEqual(a['entries'],1)
            self.assertEqual(b['entries'],2)
            self.assertEqual(b['final'],'1481.20000000')

    def test_order_does_not_follow_arrival(self):
        self.assertEqual(book([toy('B'),toy('A')]),book([toy('A'),toy('B')]))
        self.assertEqual(book([toy('B'),toy('A')])['first_skip'][0][0],'B')

    def test_boundary_amount_and_fee(self):
        self.assertEqual(book([toy('A')],cash='1000.70')['entries'],1)
        self.assertEqual(book([toy('A')],cash='1000.69')['entries'],0)

    def test_bad_state(self):
        for delay in (True,None,-1,1.5):
            with self.assertRaises(ValueError):
                book([toy('A')],delay)
        with self.assertRaises((KeyError,ValueError)):
            simulate([toy('A')],{},0)

