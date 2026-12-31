from copy import deepcopy
import unittest
from paired71 import assess,seal_first
from test_check import sample,plan
from test_first69 import pack

def time_at(hm):
    return '2026-12-01T'+hm+':00Z'

def point(t,p):
    return dict(open=time_at(t),price=p)

def decision(tf,label='NONE'):
    return dict(tf=tf,label=label)

def item(k):
    c=sample(str(k)+'-000',k)
    if k==9:
        expected=dict(origin=point('01:00','100'),peak=point('02:00','110'),
                      pullback=point('03:00','106'),part=4,whole=10)
    if k==10:
        c['before']=time_at('03:30')
        expected=dict(first=decision('15m','WAIT'),later=c['reviews'][0]['expected'])
    if k==12:
        c['periods']=['15m','1h']
        expected=dict(periods={tf:decision(tf) for tf in c['periods']},conclusion='uncertain')
    for t in c['reviews']:t['expected']=deepcopy(expected)
    r=dict(id=c['id'],first=deepcopy(expected),extra=[])
    seal=dict(session='simulation',locked={})
    if k==10:seal['locked'][c['id']]=seal_first('simulation',c['id'],c['before'],expected['first'])
    return c,r,seal

def score(c,r,s):
    return assess(*pack(plan(c)),*pack([r]),*pack(s))['total']

class Paired(unittest.TestCase):
    def test_all(self):
        for k in [9,10,12]:self.assertEqual(score(*item(k))['correct'],1)
    def test_depth(self):
        c,r,s=item(9)
        r['first'].update(part=2,whole=5)
        self.assertEqual(score(c,r,s)['correct'],1)
        r['first']['peak']['open']=time_at('01:15')
        self.assertEqual(score(c,r,s)['replacement'],1)
    def test_wrong_depth(self):
        c,r,s=item(9)
        for v in [0,-1,'1',True,11]:
            r['first']['whole']=v
            self.assertEqual(score(c,r,s)['replacement'],1)
    def test_wait(self):
        c,r,s=item(9)
        for x in c['reviews']:x['expected']=dict(wait='no_origin')
        r['first']=dict(wait='no_origin')
        self.assertEqual(score(c,r,s)['correct'],1)
        r['first']=dict(wait='no_peak')
        self.assertEqual(score(c,r,s)['correct'],0)
    def test_receipt(self):
        c,r,s=item(10)
        r['first']['first']=decision('15m')
        with self.assertRaises(ValueError):score(c,r,s)
        with self.assertRaises(ValueError):score(c,r,dict(session='x',locked={}))
    def test_pair_one_failure(self):
        c,r,s=item(10)
        r['first']['later']['price']='114'
        t=score(c,r,s)
        self.assertEqual((t['replacement'],t['denominator']),(1,1))
    def test_future(self):
        c,r,s=item(10)
        for t in c['reviews']:t['expected']['first']=t['expected']['later']
        with self.assertRaises(ValueError):score(c,r,s)
    def test_missing_scale(self):
        c,r,s=item(12)
        del r['first']['periods']['1h']
        self.assertEqual(score(c,r,s)['replacement'],1)
    def test_open_hour(self):
        c,r,s=item(12)
        r['first']['periods']['1h']=dict(tf='1h',label='HH',point=time_at('03:00'),confirm=time_at('04:00'),price='100')
        for t in c['reviews']:t['expected']=r['first']
        with self.assertRaises(ValueError):score(c,r,s)
    def test_wrong_conclusion(self):
        c,r,s=item(12)
        r['first']['conclusion']='up'
        self.assertEqual(score(c,r,s)['replacement'],1)

    def test_retracement_outside(self):
        c,r,s=item(9)
        r['first']['pullback']['open']=time_at('02:45')
        self.assertEqual(score(c,r,s)['replacement'],1)
        for t in c['reviews']:t['expected']=r['first']
        with self.assertRaises(ValueError):score(c,r,s)
    def test_downward(self):
        c,r,s=item(9)
        a=r['first']
        a['origin']['price']='115'
        a['peak']['price']='105'
        a['pullback']['price']='109'
        for t in c['reviews']:t['expected']=deepcopy(a)
        a.update(part=2,whole=5)
        self.assertEqual(score(c,r,s)['correct'],1)
        a.update(part=4,whole=105)
        self.assertEqual(score(c,r,s)['replacement'],1)
