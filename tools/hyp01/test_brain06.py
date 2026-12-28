"""Run in a scratch directory with the pinned SCR-005 core, no network."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from brain06 import Brain, CONTINUE, PASS, STOP, vote
from demo import delay
from experiment06 import episode, settle
from hyp01 import load_core
from reliability06 import SelectiveBrain, describe


def setUpModule():
    global k
    k = load_core(core_path)


class Checks(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = str(Path(tmp.name)/'память.sqlite')
        self.b = Brain(k,self.path)
        self.addCleanup(self.b.close)

    def get(self, i, high=True, sign=1, model=None):
        at, stream = episode(k, i, high, sign)
        return (model or self.b).decide(str(i),at,stream)

    def test_new_process(self):
        for i in range(4):
            settle(self.b,self.get(i),1)
        original = self.get(4,sign=-1)
        self.assertEqual(original['answer'],CONTINUE)
        settle(self.b,original,0)
        self.b.close()
        script = """
import json,sys
from brain06 import Brain
from hyp01 import load_core
b = Brain(load_core(sys.argv[1]),sys.argv[2])
t = int(sys.argv[3])
print(json.dumps([b.recall(t),b.verify_radar(t),list(b.mistakes())]))
b.close()
"""
        recorded = subprocess.check_output([sys.executable,'-B','-c',script,str(core_path),
                                            self.path,str(original['radar']['at'])],
                                           cwd=Path(__file__).parent)
        self.assertEqual(json.loads(recorded),[original,True,[[original,0]]])

    def test_late_reconstruction_never_replaces_original(self):
        t, s = episode(k,0,1,1)
        x = s.copy()
        delay(x,-31,1)
        card = self.b.decide('a',t,x)
        self.assertEqual(card['radar']['reconstructed'][0],'REPEAT')
        self.assertEqual(card['radar']['verdict'],'UNKNOWN')
        self.assertEqual(card['answer'],PASS)
        self.assertEqual(self.b.decide('a',t,s),card)
        self.assertTrue(self.b.verify_radar(t))
        with self.assertRaises(ValueError):
            self.b.observe(t,'a',t+14*k.MIN,t+15*k.MIN,k.UNIT)

    def test_unavailable_current_and_future(self):
        t,s = episode(k,0,1,1)
        full = s.copy()
        delay(s,-1,1)
        card = self.b.decide('a',t,s+[(t,t+k.MIN,None)])
        self.assertEqual(card['radar']['verdict'],'UNKNOWN')
        self.assertEqual(self.b.decide('a',t,full),card)
        evidence, = self.b.db.execute('SELECT evidence FROM episodes').fetchone()
        self.assertEqual(len(json.loads(evidence)),len(full)-1)
        self.assertTrue(self.b.verify_radar(t))

    def test_no_double_count(self):
        a = self.get(0)
        t = a['radar']['at']
        settle(self.b,a,1)
        settle(self.b,a,1)
        with self.assertRaises(ValueError):
            settle(self.b,a,0)
        with self.assertRaises(ValueError):
            self.b.decide('alias',t,[])
        with self.assertRaises(ValueError):
            self.b.decide('0',t+k.DAY,[])
        self.assertEqual(self.get(1)['peers'],[[t,1]])

    def test_outcome_time_and_source(self):
        a = self.get(0)
        t = a['radar']['at']
        for fam, minute, arrival in [('0',14,14),('0',15,16),('1',14,15)]:
            with self.assertRaises(ValueError):
                self.b.observe(t,fam,t+minute*k.MIN,t+arrival*k.MIN,a['price'])
        self.assertEqual(self.b.observe(t,'0',t+14*k.MIN,t+15*k.MIN,a['price']),0)

    def test_strict_timing(self):
        a = self.get(0)
        t = a['radar']['at']
        settle(self.b,a,1,2*k.DAY-15*k.MIN)
        self.assertEqual(self.get(1)['peers'],[])
        self.assertEqual(self.get(2)['peers'],[[t,1]])
        with self.assertRaises(ValueError):
            self.b.decide('late',t+3*k.DAY,[])

    def test_family_overlap(self):
        t,s = episode(k,0,1,1)
        x = self.b.decide('a',t,s)
        _,s = episode(k,1,1,1,at=t+k.M5)
        y = self.b.decide('b',t+k.M5,s)
        settle(self.b,x,0)
        settle(self.b,y,1)
        self.assertEqual(self.get(2)['peers'],[[t+k.M5,1]])

    def test_separate_groups(self):
        for i in range(8):
            settle(self.b,self.get(i,i%2),i%2)
        self.assertEqual(self.get(8,True,-1)['answer'],CONTINUE)
        self.assertEqual(self.get(9,False,-1)['answer'],STOP)

    def test_future_variants(self):
        t,s = episode(k,0,1,1)
        card = self.b.decide('a',t,s)
        for direction in (-1,1):
            _,tail = episode(k,2,False,direction,at=t+30*k.MIN)
            other = Brain(k,':memory:')
            self.assertEqual(other.decide('a',t,s+[r for r in tail if r[0]>=t]),card)
            other.close()

    def test_boundary_and_contradiction(self):
        for n,y,answer in [(3,3,PASS),(4,4,CONTINUE),(5,4,CONTINUE),(6,4,PASS),(5,1,STOP)]:
            self.assertEqual(vote([(i,int(i<y)) for i in range(n)])[0],answer)

    def test_shadow_recovery(self):
        b = SelectiveBrain(k,':memory:')
        self.addCleanup(b.close)
        for i in range(32):
            c = self.get(i,model=b)
            self.assertTrue(describe(c))
            if i==12:
                self.assertEqual(c['answer'],CONTINUE)
            if i==13:
                self.assertEqual((c['answer'],c['check']),(PASS,'last_error'))
            settle(b,c,int(i<12))
        self.assertEqual(c['answer'],STOP)
        self.assertEqual(len(list(b.mistakes())),1)

    def test_mixed_policy(self):
        self.get(0)
        with self.assertRaises(ValueError):
            SelectiveBrain(k,self.path)


core_path = Path(__file__).with_name('path6h.py')
if __name__=='__main__':
    if len(sys.argv)>1 and not sys.argv[1].startswith('-'):
        core_path = Path(sys.argv.pop(1)).resolve()
    unittest.main()
