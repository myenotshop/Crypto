from pathlib import Path
import unittest
from brain06 import PASS
from skill07 import MatchedScore, ScoredBrain, explain_score
from experiment06 import episode, settle
from hyp01 import load_core


class CheckSkill(unittest.TestCase):
    def test_precommitted_loss_and_expiry(self):
        m=MatchedScore()
        for i in range(16):
            p=m.forecast()
            self.assertEqual(p['skill'],'insufficient')
            m.resolve(i,0,dict(p,corrected_p=.9))
        self.assertEqual(m.forecast()['skill'],'worse')
        self.assertAlmostEqual(m.forecast()['gain'],.25-.81)
        for i in range(16,40):
            p=m.forecast()
            m.resolve(i,0,dict(p,corrected_p=.1))
        r=m.forecast()
        self.assertEqual((r['first_scored'],r['last_scored']),(16,39))
        self.assertAlmostEqual(r['gain'],.24)
        self.assertEqual(r['skill'],'supported')

    def test_score_even_in_silence(self):
        k=load_core(Path(__file__).with_name('path6h.py'))
        b=ScoredBrain(k,':memory:')
        self.addCleanup(b.close)
        losses=[]
        for i in range(50):
            at,s=episode(k,i,True,1)
            c=b.decide(str(i),at,s)
            self.assertTrue(explain_score(c))
            r=c['monitor']
            if i < 16:
                self.assertEqual(c['answer'],PASS)
            if i:
                self.assertAlmostEqual(.25-r['gain'],sum(losses[-24:])/min(i,24))
            y=int(i<18 or i%2==0)
            settle(b,c,y)
            losses.append((r['corrected_p']-y)**2)
            self.assertEqual(b.recall(at),c)
        self.assertEqual(b.recall(2*k.DAY)['monitor']['score_count'],0)

    def test_no_support_after_repeated_failures(self):
        m=MatchedScore()
        for i in range(16):
            m.resolve(i,1,dict(m.forecast(),corrected_p=.1))
        r=m.forecast()
        self.assertNotEqual(r['prior_answer'],PASS)
        self.assertEqual((r['skill'],r['answer'],r['reason']),('worse',PASS,'skill_hold'))
        self.assertEqual(r['evaluation_p'],.5)
        self.assertGreater(r['corrected_p'],.5)


if __name__=='__main__':
    unittest.main()
