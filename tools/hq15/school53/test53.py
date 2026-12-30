import unittest,sys,json,subprocess,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sequence import *
from school import correction,lesson,structure,price
from train import train
def packets(bars):
    return [dict(stream='SIM/M1',end=i,received=i,final=True,**dict(zip('ohlc',b))) for i,b in enumerate(bars,1)]
def inverse(bars):
    return [[300-o,300-l,300-h,300-c] for o,h,l,c in bars]
H,L=[100,120],[80,95]
A=[[113,116,105,114],[114,124,112,123],[123,128,121,127],[127,133,125,131],
   [131,132,117,118],[118,119,101,103],[103,104,98,100],[100,102,96,97]]
x=json.loads((BASE.parent/'skill49/key.json').read_bytes())
B=x['common']+[x['yes']]
class Practice(unittest.TestCase):
    def test_01(self):
        self.assertEqual([history(a,b) for a,b in [(H,L),(H[::-1],L[::-1]),(H,L[::-1]),([100,100],L)]],
                         ['UP','DOWN','UNKNOWN','UNKNOWN'])
    def test_02(self):
        self.assertEqual(structure.price([91,100,88,96],'h',price),100)
        self.assertEqual(structure.price([91,100,91,96],'l',price),91)
        self.assertNotIn('role',unmarked(packets(B),10))
        self.assertIn([10,'l',106,11],raw(packets(B),11)['points'])
        tied=[[4,6,2,5],[5,8,3,7],[7,8,5,6],[6,7,4,5]]
        self.assertEqual(raw(packets(tied),4)['points'],[])
    def test_03(self):
        c=[[119,125,111,112],[112,118,103,105],[105,110,104,109],[109,111,97,99]]
        self.assertIsNone(correction('UP',c[:-1]))
        self.assertEqual(correction('UP',c),dict(at=1,price=125,known=4,counter=[1,2,4],kind='HH_candidate'))
        self.assertEqual(correction('DOWN',inverse(c))['kind'],'LL_candidate')
        self.assertIsNone(correction('UP',c[:2]+[[105,127,102,103]]))
    def test_04(self):
        v=unmarked(packets(B),14)
        self.assertEqual([v['point'],v['bos_line'],v['known'],v['role']],[10,106,14,'HL'])
        self.assertNotIn('role',unmarked(packets(B),13))
        self.assertEqual(unmarked(packets(inverse(B)),14)['role'],'LH')
        deep=B[:11]+[[114,122,112,115],[115,117,104,107],[107,113,105,112],
                        [112,120,111,119],[119,123,118,122],[122,126,120,125]]
        r=unmarked(packets(deep),17)
        self.assertEqual((r['point'],r['bos_line'],r['known']),(13,104,17))
    def test_05(self):
        r=lesson(H,L,[[104,120,101,119]])
        self.assertEqual([r['CONF'],r['BOS'],r['event'],r['reason']],[120,95,None,'touch'])
        self.assertEqual(follow(H,L,A[:5])['events'],[['CONF',4]])
    def test_06(self):
        self.assertIsNone(lesson(H,L,A[:3])['event'])
        self.assertEqual(lesson(H,L,A[:4])['at'],4)
        r=lesson(H,L,A[:3]+[[127,128,110,111]])
        self.assertEqual((r['state'],r['event'],r['candidate']),('abstain',None,'CONF'))
        s=lesson(H,L,A[:2]+[[123,125,114,115],[115,118,109,110],[110,124,108,122]])
        self.assertEqual((s['count'],s['reason'],s['event']),(3,'pause_duration',None))
    def test_07(self):
        self.assertEqual(lesson(H,L,[[109,110,87,99]])['reason'],'wick')
        c=[[113,115,86,88],[88,93,85,91],[91,94,83,84]]
        self.assertIsNone(lesson(H,L,c[:2])['event'])
        self.assertEqual(lesson(H,L,c)['event'],'BOS')
        self.assertEqual(lesson(H,L,c[:2]+[[91,108,87,104]])['state'],'abstain')
        self.assertEqual(follow(H,L,c)['bos_line'],120)
    def test_08(self):
        for i in range(1,9):
            z=follow(H,L,A[:i])
            self.assertEqual(z['events'],[[a,b] for a,b in [('CONF',4),('BOS',8)] if b<=i])
            self.assertEqual(z['bos_line'],105 if i>=4 else None)
        q=B+[[124,126,101,104],[104,105,96,99],[99,104,97,103]]
        self.assertEqual(unmarked(packets(q),17)['events'],[['CONF',14],['BOS',17]])
    def test_09(self):
        self.assertEqual(trace(H,L,A)['depth'],dict(anchors=[95,120],mid='215/2',fraction='3/5'))
        self.assertEqual(depth(139,164,149)['fraction'],'3/5')
        self.assertIsNone(depth(25,25,24))
    def test_10(self):
        r=lesson(H,L,A[:4])
        self.assertIsNone(r['return_after'])
        self.assertEqual(lesson(H,L,A)['return_after'],5)
        self.assertIsNone(lesson(H,L,A[:4]+[[131,138,129,137]])['return_after'])
        self.assertEqual(lesson(H,L,A)['at'],4)
        self.assertEqual(unmarked(packets(B),13),unmarked(packets(x['common']+[x['no']]),13))
    def test_11(self):
        for r in [unmarked(packets(B),14),follow(H,L,A),lesson(H,L,A)]:self.assertFalse(r['trade'])
        self.assertEqual(unmarked(packets(B)[1:],14)['reason'],'incomplete')
        self.assertEqual(unmarked(packets(B)+packets(B)[:1],14)['reason'],'incomplete')
        self.assertEqual(lesson(H,L,[[101,130,89,121]])['reason'],'overlap')
        self.assertEqual(lesson(H,L,[[101,106,96,99],[101,103,100,102]])['reason'],'gap')
        self.assertEqual(lesson(H,L,[[101,124,99,120]])['reason'],'tie')
    def test_12(self):
        self.assertEqual(aggregate(packets(A),3,4),[])
        self.assertEqual(aggregate(packets(A),4,4),[dict(end=4,known=4,bar=[113,133,105,131])])
        self.assertEqual(lesson(H,L,A[:3]+[[127,130,123,124]])['event'],'CONF')
        r=packets(A);r[3]['final']=False
        self.assertIsNone(aggregate(r,4,4))
    def test_freeze(self):
        self.assertEqual(json.loads(json.dumps(train())),mem)
        self.assertEqual(hashlib.sha256((BASE/'school.py').read_bytes()).hexdigest(),'9c488c1963009344822e260ea4292de415ed5034e10f347846f9504ca09dacc3')
        self.assertEqual(subprocess.check_output([sys.executable,'-I','-B',str(BASE/'first.py')]),(BASE/'first.json').read_bytes())
if __name__=='__main__':unittest.main()
