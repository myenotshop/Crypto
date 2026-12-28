import unittest
from itertools import product
from fractions import Fraction as F
from dataclasses import replace
from quality07 import Card,Outcome,audit

class Checks(unittest.TestCase):
    def fixed(self):
        cards=[Card(str(i),'A',2*i,2*i+1,1,920) for i in range(8)]
        clean=[Outcome(str(i),2*i+1,1) for i in range(6)]
        return cards,clean
    def test_two_indistinguishable_worlds(self):
        cards,obs=self.fixed()
        r=audit(cards,obs,17,17)['all']
        self.assertEqual(r['observed_accuracy'],1)
        self.assertEqual(r['full_accuracy'],(F(3,4),F(1)))
        self.assertEqual(r['gap'],(F(-8,100),F(17,100)))
        self.assertEqual(r['status'],'undetermined')
        bad=audit(cards,obs+[Outcome('6',18,0),Outcome('7',19,0)],17,20)['all']
        good=audit(cards,obs+[Outcome('6',18,1),Outcome('7',19,1)],17,20)['all']
        self.assertEqual(bad['gap'],(F(17,100),F(17,100)))
        self.assertEqual(good['gap'],(F(-8,100),F(-8,100)))
        self.assertEqual(bad['status'],'proved_excess')
        self.assertEqual(good['status'],'excluded_excess')
    def test_exhaustive_tight_bounds(self):
        # All two possible truths per unknown; varying confidence and direction.
        for n in range(1,6):
            cs=[Card(str(i),'A',2*i,2*i+1,i%2,550+100*(i%5)) for i in range(n)]
            for seen_mask in product((False,True),repeat=n):
                observed=[Outcome(str(i),2*i+1,(i+1)%2) for i in range(n) if seen_mask[i]]
                lost=[c for c in cs if not seen_mask[int(c.id)]]
                base=audit(cs,observed,20,20)['all']
                actual=[]
                for completion in product((0,1),repeat=len(lost)):
                    full=observed+[Outcome(c.id,20+j,y) for j,(c,y) in enumerate(zip(lost,completion))]
                    actual.append(audit(cs,full,20,40)['all'])
                for field in ('full_accuracy','gap','brier'):
                    self.assertEqual(base[field],(min(r[field][0] for r in actual),max(r[field][1] for r in actual)))
    def test_due_and_arrival_strict_and_fixed_membership(self):
        c=[Card('a','A',0,2,1,900),Card('b','A',0,3,0,800),Card('future','A',0,4,1,900)]
        o=[Outcome('a',3,1),Outcome('b',4,0),Outcome('future',5,0)]
        a=audit(c,o,3,3)['all'];self.assertEqual((a['total'],a['known_published']),(1,0))
        b=audit(c,o,3,10)['all'];self.assertEqual((b['total'],b['known_published']),(1,1))
        self.assertEqual(b['full_accuracy'],(1,1))
    def test_no_future_and_order_invariance(self):
        c,obs=self.fixed()
        future=[Outcome('6',17,0),Outcome('7',18,1)]
        self.assertEqual(audit(c,obs+future,17,17),audit(list(reversed(c)),list(reversed(obs)),17,17))
        self.assertEqual(audit(c,obs+future,17,20),audit(c,list(reversed(obs+future)),17,20))
        # A future bad payload is rejected only once it becomes visible.
        malformed=Outcome('orphan',17,True)
        self.assertEqual(audit(c,obs+[malformed],17,17),audit(c,obs,17,17))
        with self.assertRaises(ValueError): audit(c,obs+[malformed],17,18)
    def test_conflicts_and_duplicates(self):
        c,obs=self.fixed()
        self.assertEqual(audit(c,obs,17,17),audit(c+c,obs+obs,17,17))
        for mutated in [obs+[Outcome('0',1,0)],obs+[Outcome('orphan',1,0)],obs+[Outcome('7',0,0)],obs+[Outcome('7',16,True)]]:
            with self.assertRaises(ValueError): audit(c,mutated,17,17)
        with self.assertRaises(ValueError): audit(c+[replace(c[0],confidence=999)],obs,17,17)
    def test_held_separate_contexts_bins(self):
        cs=[Card('a','A',0,1,1,900),Card('b','B',0,1,0,800),Card('c','B',0,1,None,None)]
        r=audit(cs,[Outcome('a',1,1)],2,2)
        self.assertEqual(r['all']['total'],3)
        self.assertEqual(r['all']['published'],2)
        self.assertEqual(r['contexts']['A']['all']['full_accuracy'],(1,1))
        self.assertEqual(r['contexts']['B']['all']['full_accuracy'],(0,1))
        self.assertEqual(r['contexts']['B']['all']['held'],1)
        self.assertEqual(set(r['contexts']['B']['bins']),{16})
    def test_all_missing_all_held_and_formula(self):
        c,obs=self.fixed()
        r=audit(c,[],17,17)['all']
        self.assertEqual(r['full_accuracy'],(0,1))
        self.assertEqual(r['brier'],(F(8,100)**2,F(92,100)**2))
        self.assertIsNone(audit([Card('x','A',0,1,None,None)],[],2,2)['all']['full_accuracy'])
        self.assertEqual(audit([],[],2,2)['all']['status'],'no_published')
    def test_exact_threshold(self):
        c=[Card('x','A',0,1,1,500)]
        r=audit(c,[Outcome('x',1,0)],2,2,F(1,2))['all']
        self.assertEqual(r['status'],'proved_excess')

if __name__=='__main__': unittest.main()
