import unittest
from cashcheck import BASE, BUY, UNIT, bounds, inside, verify
from test_settlement import toy

class BoundsTests(unittest.TestCase):
    def test_all_ids(self):
        self.assertEqual(verify().encode('ascii'), (BASE/'skipped.csv').read_bytes())

    def test_rounding(self):
        self.assertTrue(inside((BUY,BUY),'1000.70000000'))
        self.assertFalse(inside((BUY,BUY),'1000.70000001'))
        self.assertFalse(inside((BUY,BUY),'1000.69999999'))

    def test_no_release_at_equality(self):
        many = [toy(str(i)) for i in range(10)]
        for delay in (0,60):
            late = bounds(many+[toy('late',2+delay)],delay)
            timely = bounds(many+[toy('late',3+delay)],delay)
            self.assertEqual((late['entries'],timely['entries']),(10,11))
            self.assertEqual(late['minimum'],(993*UNIT,993*UNIT))
            self.assertEqual(late['skip'][0][-1],'unavailable')

    def test_duplicate_symbol(self):
        self.assertEqual(bounds([toy('A'),toy('A',2)],0)['skip'][0][-1],'occupied')

