import unittest
from compare import compare,decide,aggregate,outcome
from basket_coverage import schedule,observe

class Matched(unittest.TestCase):
    hist=[96,97,98,99,100]
    def test_long_short(self):
        for d in (1,-1):
            a=[100+(i-100)*d for i in self.hist]
            self.assertEqual(decide(d,a,100-d,100+d),'enter')
    def test_equal(self):
        self.assertEqual(decide(1,self.hist,100,101),'no_pullback')
        self.assertEqual(decide(1,self.hist,96,101),'cancelled')
        self.assertEqual(decide(1,self.hist,99,100),'unconfirmed')
    def test_timing(self):
        a=compare(1,self.hist,[99,101,103,120,105])
        self.assertEqual(a['A'],outcome(1,101,105))
        self.assertEqual(a['B'],outcome(1,103,105))
        self.assertEqual(a['D'],a['B'])
        self.assertEqual(compare(1,self.hist,[99,101,107,95,96])['status'],a['status'])
    def test_missing_not_skip(self):
        a=compare(1,self.hist,[99,101,103,120])
        b=compare(1,self.hist,[102,103,104,105,106])
        c=aggregate([a,b])
        self.assertEqual((c['pending'],c['n'],c['entries']),(1,1,0))
        self.assertEqual(c['means']['B'],0)
        self.assertIsNone(c['matched']['B'])
    def test_invalid(self):
        with self.assertRaises(ValueError): decide(-1,self.hist,101,float('nan'))
        with self.assertRaises(ValueError): outcome(1,0,1)
    def test_costs(self):
        self.assertAlmostEqual(outcome(-1,100,100),-.14)
        self.assertAlmostEqual(outcome(-1,100,99),.8607)
    def test_first_plan(self):
        x=compare(-1,[.07801,.07762,.07767,.07656,.07638],[.07768,.07995,.07872,.07912,.079])
        self.assertEqual(x['status'],'unconfirmed')
        self.assertAlmostEqual(x['A'],1.0490744215)
        self.assertLess(x['D'],0)

class Groups(unittest.TestCase):
    def test_missing_entire_group(self):
        a=observe(range(18),range(18,22),range(18))
        self.assertTrue(a['current_threshold'])
        self.assertFalse(a['research_coverage_ok'])
        self.assertEqual(a['rotation_only'],(0,4))
    def test_held_symbol_does_not_reenter(self):
        a=observe(['A'],['B'],['A','B','Z'],'Z')
        self.assertEqual(a['ranking_pool'],['A','B'])
        self.assertTrue(a['current_observed'])
    def test_overlaps(self):
        a=observe(['A','A'],['A','B'],['A','B'],'A')
        self.assertEqual(a['overall'],(2,2))
        self.assertEqual(a['rotation_only'],(1,1))
        self.assertEqual(a['monitor_only'],(0,0))
    def test_interleave(self):
        q=schedule(list(range(1,19)),list(range(19,23)),23)
        self.assertEqual(q[0],23)
        self.assertEqual(sorted(q),list(range(1,24)))
        self.assertEqual(len(set(q[:15])&set(range(19,23))),4)
    def test_no_rotate(self):
        a=observe(['A'],['A'],['A'])
        self.assertTrue(a['research_coverage_ok'])
        self.assertFalse(observe([],[],['Z'],'Z')['research_coverage_ok'])

if __name__=='__main__':
    unittest.main()
