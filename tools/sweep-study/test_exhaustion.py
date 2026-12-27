import unittest
from exhaustion import forecast, label


class Boundaries(unittest.TestCase):
    def test_signal(self):
        a=(99,102,98,101)
        self.assertEqual(forecast(a,(101,102,98,101),100),(1,1))
        self.assertEqual(forecast(a,(101,102,97,101),100),(1,0))
        self.assertEqual(forecast(a,(101,102,97,99),100),(-1,-1))
        self.assertEqual(forecast(a,(101,102,97,100),100),(0,0))

    def test_both_unknown(self):
        self.assertEqual(label([(100,101,99,100)],1),'both')
        self.assertEqual(label([(100,100,100,100)],1),'neither')

    def test_first(self):
        self.assertEqual(label([(100,101,100,100),(100,110,90,100)],1),'fade')
        self.assertEqual(label([(100,100,99,100),(100,110,90,100)],1),'follow')
