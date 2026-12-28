import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from brain06 import PASS, STOP, CONTINUE
from brain07 import AwareBrain, Monitor, explain07
from durable07 import Durable, DurableBrain
from demo import delay
from experiment06 import episode, settle
from hyp01 import load_core


def setUpModule():
    global k
    k = load_core(Path(__file__).with_name("path6h.py"))


def feed(state, outcomes, start=0):
    for t, y in enumerate(outcomes, start):
        state.resolve(t,y,state.forecast())
    return state.forecast()


class Mechanism(unittest.TestCase):
    def test_one_miss(self):
        for factory in (Monitor,Durable):
            m = factory()
            feed(m,[1]*14)
            r = feed(m,[0,1,1,1],14)
            self.assertFalse(r['warning'])
            self.assertIsNone(r['alarm'])
            self.assertEqual(r['anchor'],1)

    def test_alert_and_renewal(self):
        for factory,n in ((Monitor,3),(Durable,4)):
            for y in [0,1]:
                m = factory()
                self.assertIsNone(feed(m,[y]*7)['anchor'])
                self.assertEqual(feed(m,[y],7)['anchor'],y)
                r=feed(m,[1-y,1-y],8)
                self.assertEqual(r['reason'],'warning')
                self.assertEqual(r['answer'],PASS)
                r=feed(m,[1-y]*(n-2),10)
                self.assertEqual(r['alarm']['old'],y)
                self.assertEqual((r['anchor'],r['epoch'],r['n']),(None,1,0))
                self.assertEqual(feed(m,[1-y]*7,8+n)['answer'],PASS)
                self.assertEqual(feed(m,[1-y],15+n)['anchor'],1-y)

    def test_confidence_does_not_vanish(self):
        m=Durable()
        r=feed(m,[1]*11+[0]*4)
        self.assertIsNone(r['anchor'])
        self.assertTrue(r['long_warning'])
        self.assertGreaterEqual(r['long_count'],8)
        self.assertEqual(r['checked'],[])
        self.assertLess(r['long_hits'],r['long_count'])

    def test_just_under_threshold(self):
        r=feed(Durable(),[1]*12+[0]*4)
        self.assertAlmostEqual(r['long_gap'],.1446888254136153)
        self.assertFalse(r['long_warning'])
        self.assertEqual(r['long_count'],14)

    def test_timing_order_with_late_old_prediction(self):
        m=Durable()
        prior=feed(m,[1]*10)
        now=feed(m,[0]*4,10)
        self.assertEqual(m.resolve(14,0,prior),'stale')
        self.assertEqual(m.forecast()['n'],0)
        self.assertEqual(m.forecast()['long_count'],now['long_count']+1)

    def test_no_reversal_by_adjustment(self):
        for factory in (Monitor,Durable):
            m=factory()
            for t,y in enumerate([1]*15+[0,0,1,0]*32+[0]*15):
                r=m.forecast()
                p,q=r['raw_p'],r['corrected_p']
                self.assertTrue(min(.5,p)<=q<=max(.5,p)+1e-12)
                m.resolve(t,y,r)


class Integration(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=str(Path(tmp.name)/'episodes.sqlite')
        self.b=DurableBrain(k,self.path)
        self.addCleanup(self.b.close)

    def get(self,i,g=1,d=1,at=None):
        t,s=episode(k,i,g,d,at=at)
        return self.b.decide('e'+str(i),t,s)

    def test_parity_and_restart(self):
        m=Durable()
        for i,y in enumerate([1]*13+[0]*14+[1]*3):
            c=self.get(i)
            r=m.forecast()
            self.assertEqual(c['monitor'],json.loads(json.dumps(dict(r, first_missing=None))))
            self.assertEqual(c['answer'],r['answer'])
            self.assertTrue(explain07(c))
            settle(self.b,c,y)
            m.resolve(c['radar']['at'],y,r)
        expected=self.get(30)
        self.b.close()
        script="""from durable07 import DurableBrain
from hyp01 import load_core
from experiment06 import episode
import json,sys
k=load_core('path6h.py')
b=DurableBrain(k,sys.argv[1])
t,s=episode(k,31,1,1)
print(json.dumps([b.recall(t-2*k.DAY),b.decide('e31',t,s)]))
b.close()
"""
        old,new=json.loads(subprocess.check_output([sys.executable,'-B','-c',script,self.path],
                          cwd=Path(__file__).parent))
        self.assertEqual(old,expected)
        self.assertEqual(new['monitor']['first_missing'],expected['radar']['at'])
        self.assertEqual(new['why'],'awaiting')
        self.assertEqual(new['monitor']['alarm'],old['monitor']['alarm'])

    def test_independent_contexts(self):
        for i in range(8):
            settle(self.b,self.get(i),1)
        self.assertEqual(self.get(8,d=-1)['why'],'cold')
        self.assertEqual(self.get(9,g=0)['why'],'cold')
        self.assertEqual(self.get(10)['answer'],CONTINUE)

    def test_out_of_order(self):
        a=self.get(0)
        b=self.get(1)
        settle(self.b,b,1)
        c=self.get(2)
        self.assertEqual(c['why'],'awaiting')
        self.assertEqual(c['monitor']['resolved'],0)
        t=c['radar']['at']
        self.b.observe(a['radar']['at'],'e0',a['radar']['at']+14*k.MIN,t,a['price'])
        self.assertEqual(self.b.recall(t),c)
        settle(self.b,c,1)
        self.assertEqual(self.get(3)['monitor']['resolved'],3)

    def test_one_time_boundary(self):
        a=self.get(0)
        settle(self.b,a,1,2*k.DAY-15*k.MIN)
        self.assertEqual(self.get(1)['why'],'awaiting')

    def test_overlap(self):
        a=self.get(0)
        b=self.get(1,at=a['radar']['at']+k.M5)
        self.assertEqual(b['why'],'overlap')
        settle(self.b,a,1)
        settle(self.b,b,0)
        self.assertEqual(self.get(2)['monitor']['resolved'],1)

    def test_absent_data(self):
        t,s=episode(k,0,1,1)
        delay(s,-31,1)
        c=self.b.decide('broken',t,s)
        self.assertEqual((c['monitor'],c['answer']),(None,PASS))
        self.assertEqual(self.get(1)['monitor']['resolved'],0)

    def test_separate_model_files(self):
        with self.assertRaises(ValueError):
            AwareBrain(k,self.path)


if __name__=='__main__':
    unittest.main()
