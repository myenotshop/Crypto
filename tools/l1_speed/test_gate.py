import unittest
from lesson_gate import assess,KEY

class Rehearsal(unittest.TestCase):
    def setUp(self):
        self.r={'source':KEY,'intervals':{str(i):True for i in range(1,138)},'open_issues':[],
             'media_verified':True,'independent_checks':True,'quality_accepted':True,
             'unseen':True,'no_hints':True,'no_future':True,'scores':{'a':[990,1000],'b':[99,100]}}
    def check(self,step):
        x=assess(self.r,{'a','b'})
        self.assertEqual(x['step'],step)
        self.assertFalse(x['training_connected'] or x['trade'] or x['next_lesson'])
    def test_pass_still_no_activation(self):self.check('review_exam_evidence')
    def test_weak_not_masked(self):
        self.r['scores']={'a':[1000,1000],'b':[98,100]}
        self.check('revisit_weak_skills')
    def test_missing(self):
        del self.r['intervals']['41']
        self.check('complete_137_reviews')
    def test_open(self):
        self.r['open_issues']=[2166]
        self.check('resolve_with_original')
    def test_unseen(self):
        self.r['unseen']=False
        self.check('fresh_exam')
    def test_unknown(self):
        del self.r['scores']['b']
        self.check('missing_skill')
    def test_bad_number(self):
        self.r['scores']['b']=[True,1]
        self.check('invalid_score')
