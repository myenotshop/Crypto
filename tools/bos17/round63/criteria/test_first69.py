import unittest,json
from hashlib import sha256
from test_check import sample,plan,send
from first69 import review

def pack(value):
    data=json.dumps(value).encode()
    return data,sha256(data).hexdigest()

class First(unittest.TestCase):
    def setUp(self):
        self.c=sample()
        self.p=plan(self.c)
        self.right=send(self.c)['marks'][0]
        self.wrong=dict(self.right,price='114')
    def audit(self,first,*extra):
        row=dict(id='1',first=first,extra=list(extra))
        return review(*pack(self.p),*pack([row]))
    def test_second_cannot_erase_first(self):
        a=self.audit(self.wrong,self.right)['total']
        self.assertEqual((a['correct'],a['replacement'],a['extra']),(0,1,1))
    def test_duplicate(self):
        a=self.audit(self.right,self.right)['total']
        self.assertEqual((a['correct'],a['denominator']),(1,2))
    def test_contradiction(self):
        a=self.audit(self.right,dict(label='WAIT',tf='15m'))['total']
        self.assertEqual((a['replacement'],a['denominator']),(1,1))
    def test_missing(self):
        self.assertEqual(self.audit(None)['total']['omission'],1)
        with self.assertRaises(ValueError):review(*pack(self.p),*pack([]))
        with self.assertRaises(ValueError):self.audit(None,self.right)
    def test_repeat(self):
        row=dict(id='1',first=self.right,extra=[])
        with self.assertRaises(ValueError):review(*pack(self.p),*pack([row,row]))
    def test_lock(self):
        p,d=pack(self.p)
        with self.assertRaises(ValueError):review(p+b' ',d,*pack([]))
        with self.assertRaises(ValueError):review(p,d,b'[]','changed')
    def test_min(self):
        a=self.audit(self.right)
        self.assertTrue(a['incomplete'])
        self.assertEqual(len(a['below_min']),12)
        self.assertEqual(len(a['below_99_or_empty']),11)
    def test_no_reclassification(self):
        for r in self.c['reviews']:
            r.pop('expected')
            r['state']='disputed'
        a=self.audit(self.wrong)['total']
        self.assertEqual((a['disputed'],a['denominator']),(1,0))
    def test_exact(self):
        cases=[sample(i,i//100+1) for i in range(1200)]
        log=[dict(id=str(i),first=self.right,extra=[]) for i in range(1200)]
        log[0]['first']=self.wrong
        self.assertTrue(review(*pack(plan(*cases)),*pack(log))['by_skill']['1']['at_least_99'])
        log[1]['first']=self.wrong
        a=review(*pack(plan(*cases)),*pack(log))
        self.assertTrue(a['total']['at_least_99'])
        self.assertEqual(a['below_99_or_empty'],['1'])
