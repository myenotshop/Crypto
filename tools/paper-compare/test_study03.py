"""python3 test_study03.py, no internet or user data required."""
import unittest
from study03 import alternate, paired, profile, rotate, split, sweep, unique
from basket_coverage import observe

class Tests(unittest.TestCase):
    def test_reproduce_basket(self):
        items=[dict(symbol='A%dUSDT'%i,status='TRADING',contractType='PERPETUAL',quoteAsset='USDT',
                    underlyingType='COIN') for i in range(38)]
        rows=[dict(symbol=x['symbol'],closeTime=60000,highPrice=2+i,lowPrice=1,
                    quoteVolume=50-i,count=10*i) for i,x in enumerate(items)]
        rows[0]['closeTime']=240000
        order,leaders,rot,top,cash,acts=split(dict(symbols=items),rows,60000)
        self.assertEqual(len(order),37)
        self.assertNotIn('A0USDT',order)
        self.assertEqual(rot,order[5:10])
        self.assertEqual(len(leaders),18)
        self.assertEqual(len(alternate(top,cash,rot,acts)),len(unique(leaders+rot)))

    def test_same_universe_and_named_failure(self):
        old=list(range(18))
        for k,a,b in paired(old,[16,18,19,20,21],22):
            self.assertEqual(len(a),len(b))
            if k in ('complete','one_symbol'): self.assertEqual(set(a),set(b))

    def test_synthetic_complete_and_truncation(self):
        x=sweep(list(range(50)),list(range(18)),{})
        a=x['complete']
        self.assertEqual(a['old_rotation'],a['new_rotation'])
        self.assertEqual(a['old_leaders'],a['new_leaders'])
        b=x['limit_20']
        self.assertGreater(b['new_rotation'],b['old_rotation'])
        self.assertLess(b['new_leaders'],b['old_leaders'])

    def test_position_failure_not_named_failure(self):
        q=sweep(list(range(50)),list(range(18)),{})
        for k in ('one_slot','one_symbol'):
            self.assertEqual(q[k]['old_leaders'],q[k]['new_leaders'])
            self.assertEqual(q[k]['old_rotation'],q[k]['new_rotation'])

    def test_missing_entire_group(self):
        a=observe(range(18),range(18,22),range(18))
        self.assertTrue(a['current_threshold'])
        self.assertFalse(a['research_coverage_ok'])

    def test_held_pair(self):
        x=sweep(list(range(35)),list(range(18)),{},True)
        self.assertGreater(x['complete']['old_watch_only_in_pool'],0)
        self.assertEqual(x['complete']['new_watch_only_in_pool'],0)
        self.assertEqual(x['limit_5']['new_watch_present'],35)

    def test_equal_budget_when_sources_overlap(self):
        a=list(range(12))
        b=list(range(4,10))
        c=[11,12,13,14,15]
        for n in (16,17,30):
            alt=alternate(a,b,c,list(reversed(range(n))))
            self.assertEqual(len(alt),16)
            self.assertTrue(set(b+c)<=set(alt))
            self.assertEqual(len(set(alt)),16)

    def test_watch_not_auto_excluded_if_naturally_selected(self):
        self.assertIn('A',observe(['A'],[],['A'],'A')['ranking_pool'])

    def test_wrap(self):
        self.assertEqual(rotate(list(range(10)),8),[8,9,0,1,2])

    def test_rank(self):
        self.assertEqual(profile(['A','B','C'],dict(A=dict(group='down',score=3),
                         B=dict(group='down',score=4)))['down'],['B','A'])

if __name__=='__main__':unittest.main()
