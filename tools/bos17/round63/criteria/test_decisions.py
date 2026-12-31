import unittest
from itertools import permutations
from decisions import single,unordered
A,B,C,H,X,Y=[('HL','up',i) for i in (4,9,5)]+[('HH','up',7),('BOS','down',9),('NONE',)]
class Order(unittest.TestCase):
    def test_order(self):
        self.assertEqual(single(A,A,[X]),(1,0,0,1))
        self.assertEqual(single(A,X,[A]),(0,1,0,1))
        self.assertEqual(single(Y,Y,[X]),(0,1,0,0))
        self.assertEqual(single(Y,X,[Y]),(0,1,0,0))
        with self.assertRaises(ValueError):single(A,None,[A])
    def test_sets(self):
        for sample,answer in [([A,B,H],(3,0,0,0)),([B,C,H],(2,1,0,0)),([B,H],(2,0,1,0)),
                              ([A,H,X],(2,0,1,1)),([],(0,0,3,0)),([A,A,H],(2,0,1,1))]:
            for perm in permutations(sample):
                self.assertEqual(unordered([A,B,H],perm,True),answer)
    def test_empty(self):
        self.assertEqual(unordered([Y],[],True),(0,0,1,0))
        self.assertEqual(unordered([Y],[Y],True),(1,0,0,0))
        self.assertEqual(unordered([Y],[X,Y],True),(0,1,0,1))
        with self.assertRaises(ValueError):unordered([],[],True)
        with self.assertRaises(ValueError):unordered([A],[A],False)
