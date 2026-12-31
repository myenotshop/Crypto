import json
from pathlib import Path
from collections import defaultdict
from tempfile import TemporaryDirectory
import unittest
if __package__:
    from .practice import BASE, P, datasets, run
    from .local_points import read, fit
else:
    from practice import BASE, P, datasets, run
    from local_points import read, fit

CARDS=json.loads((BASE/'cards.json').read_text(encoding='utf-8'))
RULE=fit(CARDS)[0]
PRICES=json.loads((P/'training34/practice_copy/memory.json').read_text())['rule']


def make(highs):
    return [dict(stream='SIM/M1',end=t,received=t,final=True,o=100,c=101,h=h,l=90)
            for t,h in enumerate(highs,1)]


def detect(rows,t=None):
    return read(dict(t=t or len(rows),rows=rows),PRICES,RULE)


class Checks(unittest.TestCase):
    def test_fit(self):
        self.assertEqual(RULE,(1,-1,'strict','strict'))
        self.assertIsNone(fit(CARDS[:-1])[0])
        self.assertIsNone(fit(CARDS+[dict(CARDS[0],pick=False)])[0])

    def test_late_confirmation(self):
        rows=make([110,120,108,107])
        rows[2]['received']=4
        self.assertEqual(detect(rows,2),[])
        self.assertIsNone(detect(rows,3))
        self.assertEqual(detect(rows,4),[[2,'h',120,4]])

    def test_future(self):
        rows=make([110,120,108,107])
        before=detect(rows,3)
        rows[3]['h']=-1
        self.assertEqual(detect(rows,3),before)
        self.assertIsNone(detect(rows,4))
        self.assertEqual(detect(rows,2),[])

    def test_plateaus(self):
        for n in (2,3,5,10):
            rows=make([107]+[114]*n+[106])
            for t in range(1,len(rows)+1):
                self.assertEqual(detect(rows,t),[])

    def test_no_cues(self):
        x=dict(rows=make([105,118,108]),t=3)
        for key in ('marks','length','id','direction','upper','lower','expected'):
            self.assertIsNone(read(dict(x,**{key:1}),PRICES,RULE))

    def test_double_extreme_and_no_order(self):
        rows=make([105,118,108])
        rows[1]['l']=77
        self.assertEqual(detect(rows),[[2,'h',118,3],[2,'l',77,3]])

    def test_same_ohlc_different_status(self):
        groups=defaultdict(list)
        for name,rows,marked in datasets():
            if name=='second':
                groups[tuple(tuple(r[s] for s in 'ohlc') for r in rows)].append(marked)
        conflicts=[g for g in groups.values() if len(g)==2 and g[0]!=g[1]]
        self.assertEqual(len(conflicts),24)
        self.assertTrue(all(len(a^b)==1 for a,b in conflicts))

    def test_repeat(self):
        with TemporaryDirectory() as temp:
            report=run(Path(temp))
            for s in ('first','second'):
                r=report[s]
                self.assertEqual(r['trained'],r['ai02'])
                self.assertEqual(r['trained']['exact_prefixes'],r['prefixes'])
                self.assertEqual(r['trained']['exact_points'],r['points'])
                self.assertEqual(r['trained']['false'],0)
            for path in ('journal.jsonl','memory.json','run.json'):
                self.assertEqual((BASE/'practice_copy'/path).read_bytes().replace(b'\r\n',b'\n'),
                                 (Path(temp)/path).read_bytes())


if __name__=='__main__':
    unittest.main()
