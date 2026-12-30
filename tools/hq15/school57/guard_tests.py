from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from memory57 import verdict
class Review(unittest.TestCase):
    def check(self,word,proof=2):
        bars=[[109,115,100,111],[111,120,107,113]]
        for letter in word:
            o=bars[-1][3]
            c={'X':97,'B':94,'R':109,'W':111,'.':114}[letter]
            if c==o:c+=1
            bars.append([o,max(o,c)+1,98 if letter=='W' else min(o,c)-1,c])
        return verdict(bars,2,'up',1,proof,len(bars))
    def test_local(self):
        for word in ['.....WWWWXR','...XBR','..XBB','..WW..','...XBRWXBR']:
            self.assertEqual(self.check(word,None)['state'],'unknown_role')
            self.assertEqual(self.check(word,3)['state'],'unknown_role')
    def test_structural(self):
        self.assertEqual(self.check('.....WWWWXR')['state'],'no_three_yet')
        self.assertEqual(self.check('...XBR')['state'],'review')
        self.assertEqual(self.check('..XR..X')['state'],'review')
        self.assertEqual(self.check('..XBB')['known'],7)
        self.assertEqual(self.check('..XBB')['state'],'opposite_break')
        self.assertEqual(self.check('..WW..')['state'],'no_opposite_break')
        self.assertEqual(self.check('...XBRWXBR')['state'],'review')
if __name__=='__main__':unittest.main()
