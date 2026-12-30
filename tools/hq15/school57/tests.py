from pathlib import Path
import sys,unittest,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from discover import stepper,backward
from lesson import guarded,evaluate

class Cases(unittest.TestCase):
    def setUp(self):
        self.b=[[110,115,100,111],[111,120,110,119],[119,119,108,111],[111,115,93,94],
                [94,96,87,91],[91,93,84,85],[85,122,83,121]]
        self.ep=(2,6,7,'up')
    def test_knowledge(self):
        for proof in (None,3,7):
            self.assertEqual(guarded(self.b,self.ep,1,proof)['state'],'unknown_role')
        self.assertEqual(evaluate(self.b,2,'up',1,2,5)['state'],'wait')
        self.assertEqual(guarded(self.b,self.ep,1,2)['known'],6)
    def test_return(self):
        b=self.b[:5]+[[91,105,90,103]]
        self.assertEqual(evaluate(b,2,'up',1,2,6)['state'],'review')
    def test_wick(self):
        b=self.b[:3]+[[111,115,95,108]]
        self.assertEqual(evaluate(b,2,'up',1,2,4)['state'],'no_opposite_break')
    def test_early_cross(self):
        # An earlier break cannot be recycled after a return just before a triple.
        b=[[9,11,8,10],[10,15,9,14],[14,14,11,12],[12,13,9,10],[10,11,7,8],
           [8,9,4,6],[6,19,5,16],[16,18,10,11],[11,19,10,16],[16,18,15,17],[17,20,16,19]]
        self.assertNotIn((2,6,11,'up'),list(backward(b)))
        self.assertEqual(set(stepper(b)),set(backward(b)))
    def test_injection(self):
        b=[[9,11,8,10],[10,15,9,14],[14,14,11,12],[12,13,9,10],[10,11,7,8],
           [8,9,4,6],[6,12,5,11],[11,19,10,16],[16,18,15,17],[17,20,16,19]]
        for x,side in [(b,'up'),([[30-o,30-l,30-h,30-c] for o,h,l,c in b],'down')]:
            expected=(2,6,10,side)
            self.assertIn(expected,list(stepper(x)))
            self.assertIn(expected,list(backward(x)))
            self.assertNotIn(expected,list(stepper(x[:-1])))
    def test_random(self):
        rng=random.Random(5707)
        for _ in range(240):
            seq=[];c=500
            for i in range(50):
                o=c+rng.choice([-1,0,0,0,1]);c=o+rng.randint(-8,8)
                seq.append([o,max(c,o)+rng.randint(0,5),min(c,o)-rng.randint(0,5),c])
            self.assertEqual(set(stepper(seq)),set(backward(seq)))
if __name__=='__main__':unittest.main()
