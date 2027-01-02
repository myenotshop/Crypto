import unittest
from bridge import review
from truth import fingerprint,trace
from test_truth import note
class Bridge(unittest.TestCase):
    def setUp(self):
        self.a={'kind':'observe','id':'e1','family':'toy','skill':'color','split':'learn','at':2,'available':1,'x':{'size':1}}
        self.f={'kind':'feedback','id':'e1','field':'label','at':4}
        self.fields={'label':dict(sources=['sample'],claim=fingerprint(['synthetic-v1',['size'],self.a,4,0]),clear=True)}
        self.sources={'sample':b'synthetic'}
        binding=trace(self.fields,self.sources)['label']['binding']
        self.notes=[note(self.sources,who,'label',who,binding) for who in ('Л','С')]
    def check(self):
        return review([self.a,self.f],self.fields,self.sources,self.notes,['size'])
    def test_only_documented(self):
        res=self.check()
        self.assertFalse(res['execution'])
        self.assertFalse(res['accepted'])
        self.assertIsNotNone(res['receipt'])
        self.notes.pop()
        self.assertIsNone(self.check()['receipt'])
    def test_changed_input(self):
        self.a['x']['size']=2
        self.assertIsNone(self.check()['receipt'])
    def test_changed_source(self):
        self.sources['sample']=b'edited'
        self.assertIsNone(self.check()['receipt'])
    def test_feedback_leak(self):
        self.f['at']=3
        self.assertIsNone(self.check()['receipt'])
        self.f['y']=1
        with self.assertRaises(ValueError):self.check()
    def test_no_holdout(self):
        self.a['split']='probe'
        with self.assertRaises(ValueError):self.check()
