import unittest
from dataclasses import replace
from statistics import mean
from pathlib import Path
import sys
import common07 as c

OWN,ACK=sys.argv[1:3]
sys.argv[1:]=[]
F,D=c.load(OWN,ACK)

class Verify(unittest.TestCase):
    def test_truth_and_contexts(self):
        base=c.series('flip','time',23000)
        for d in ('late','random','hidden'):
            self.assertEqual([(x.id,x.y) for x in base],[(x.id,x.y) for x in c.series('flip',d,23000)])
        flip=c.run(base,F,D)
        changed=c.run(c.series('stable','time',23000),F,D)
        for m in c.MODELS:
            self.assertEqual({k:v for k,v in flip[m].items() if k[0]!='A'},
                             {k:v for k,v in changed[m].items() if k[0]!='A'})
    def test_future_cut(self):
        rows=c.series('loss','late',23001)
        cut=rows[321].at
        altered=[replace(r,y=1-r.y) if r.got is None or r.got>=cut else r for r in rows]
        a,b=c.run(rows,F,D),c.run(altered,F,D)
        for m in a:
            self.assertEqual([a[m][r.id] for r in rows if r.at<=cut],
                             [b[m][r.id] for r in rows if r.at<=cut])
    def test_prefix_same_as_direct(self):
        for name,factory in F.items():
            p=c.Prefix(factory); state=factory()
            for j,y in enumerate([1]*18+[0]*16+[1]*18):
                e=c.Episode(f'A{j}','A',j,j*c.DAY,j*c.DAY+c.HORIZON,j*c.DAY+c.HORIZON,y)
                p.judge(e)
                issued=state.forecast()
                self.assertEqual(p.cards[-1][1],issued)
                state.resolve(e.at,y,issued)
                p.arrive(e,e.got,y)
    def test_loss_and_equal_time(self):
        for factory in F.values():
            p=c.Prefix(factory)
            for j in range(10):
                e=c.Episode(f'A{j}','A',j,10*j,10*j+1,10*j+1,1)
                p.judge(e)
                if j!=3: p.arrive(e,e.got,e.y)
            self.assertEqual(p.pos,3)
            self.assertEqual(p.cards[-1][1]['reason'],'awaiting')
            p.arrive(p.cards[3][0],100,1)
            x=c.Episode('A10','A',10,100,101,101,1)
            self.assertEqual(p.judge(x)['reason'],'awaiting')
            e=c.Episode('A11','A',11,110,111,111,1)
            p.judge(e)
            self.assertEqual(p.pos,10)
    def test_full_denominator(self):
        data=c.compare('loss','hidden',F,D,range(23000,23002))
        for k,r in data['metrics'].items():
            self.assertEqual(r['n'],r['right']+r['wrong']+r['held'])
            if r['calibration']:
                self.assertEqual(r['calibration']['n'],r['right']+r['wrong'])
                if r['delivered_calibration']:
                    self.assertLessEqual(r['delivered_calibration']['n'],r['calibration']['n'])
        self.assertEqual(data['metrics']['A/DRIFT07/post']['n'],160)
        self.assertEqual(data['metrics']['A/DRIFT07/first30']['n'],60)

if __name__=='__main__': unittest.main()
