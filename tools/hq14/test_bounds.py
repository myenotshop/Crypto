"""Mathematical checks only. No client or video application."""
import json,os,unittest
from itertools import product
from bounds import stage_bound,budget,assess,HERE
class TestBounds(unittest.TestCase):
    def test_small(self):
        for tasks in ([1,2,7],[4,4,4,5],[5],[8,5,4,3,2]):
            for w in range(1,5):
                best=min(max(sum(t for t,i in zip(tasks,indices) if i==k) for k in range(w))
                         for indices in product(range(w),repeat=len(tasks)))
                self.assertLessEqual(stage_bound(tasks,w),best)
    def test_bad(self):
        for args in [([],1),([2,0],2),([1],False),([1],0),([float('nan')],2)]:
            with self.assertRaises(ValueError):stage_bound(*args)
        with self.assertRaises(ValueError):budget(100,50,30,10,-.1,20)
    def test_zero(self):
        self.assertIsNone(budget(100,50,30,10,.1,60)['required_speed_factor'])
        self.assertEqual(budget(100,50,30,10,.2,0)['spare_s'],0)
    @unittest.skipUnless(os.environ.get('L1_ARCHIVE'),'needs local receipts')
    def test_frozen(self):
        r=assess(os.environ['L1_ARCHIVE'])
        self.assertEqual(r,json.loads((HERE/'bounds.json').read_bytes()))
        for p in r['policies']:
            self.assertGreater(p['optimistic_min_s'],r['target_s'])
            for s in p['readers'].values():
                self.assertLessEqual(s['plain_division_s'],s['final_only_bound_s'])
                self.assertLessEqual(s['final_only_bound_s'],s['lower_s'])
                self.assertLessEqual(s['lower_s'],s['fifo_s'])
            for x,y in zip(p['scenarios'][::2],p['scenarios'][1::2]):
                self.assertAlmostEqual(x['max_prep_s']-y['max_prep_s'],600)
