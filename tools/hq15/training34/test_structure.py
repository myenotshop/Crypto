import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
if __package__:
    from .practice import BASE, cases, run
    from .structure import read, fit
else:
    from practice import BASE, cases, run
    from structure import read, fit

CARDS = json.loads((BASE/'cards.json').read_text(encoding='utf-8'))
RULE = fit(CARDS)[0]


class Checks(unittest.TestCase):
    def setUp(self):
        rows, marks, _, _, _ = next(cases())
        self.x = dict(t=len(rows),rows=rows,marks=marks)

    def test_training(self):
        self.assertIsNone(fit(CARDS[:6])[0])
        self.assertIsNone(fit(CARDS+[dict(CARDS[-3],direction='UP')])[0])
        self.assertEqual(RULE,('wick','wick','both',1))

    def test_future(self):
        x = dict(self.x,t=7)
        before = read(x,RULE)
        self.assertGreater(len(before[2]),0)
        for row in x['rows'][7:]:
            row['h'] = -100
        x['marks'][-1][1] = 'l'
        self.assertEqual(before,read(x,RULE))
        self.assertEqual(read(self.x,RULE),['UNKNOWN',None,[]])

    def test_without_approval(self):
        self.assertEqual(read(dict(self.x,marks=[]),RULE),['UNKNOWN',None,[]])
        self.assertEqual(read(dict(self.x,marks=self.x['marks'][:-1]),RULE)[0],'UNKNOWN')

    def test_late_neighbour(self):
        x = self.x
        i = x['marks'][-1][0]
        x['rows'][i]['received'] = 15
        self.assertEqual(read(dict(x,t=14),RULE)[0],'UNKNOWN')
        self.assertEqual(read(x,RULE)[:2],['DOWN',15])

    def test_bad_input(self):
        self.assertEqual(read(dict(self.x,answer='DOWN'),RULE),['UNKNOWN',None,[]])
        self.x['rows'].append(self.x['rows'][0])
        self.assertEqual(read(self.x,RULE),['UNKNOWN',None,[]])

    def test_adjacent_equal(self):
        x = self.x
        i,side,_ = x['marks'][-1]
        x['rows'][i][side] = x['rows'][i-1][side]
        out = read(x,RULE)
        self.assertEqual(out[0],'UNKNOWN')
        self.assertEqual(len(out[2]),3)

    def test_same_bodies_opposite_answers(self):
        variants = list(cases())[:9]
        self.assertEqual(len({tuple((b['o'],b['c']) for b in v[0]) for v in variants}),1)
        self.assertEqual({read(dict(t=len(v[0]),rows=v[0],marks=v[1]),RULE)[0] for v in variants},
                         {'DOWN','UP','UNKNOWN'})

    def test_repeat(self):
        with TemporaryDirectory() as d:
            result = run(Path(d))
            self.assertEqual(result['after']['exact_snapshots'],4356)
            self.assertEqual(result['after']['supported_correct'],48)
            self.assertEqual(result['after']['unsupported_calls'],0)
            for file in ('journal.jsonl','memory.json','run.json'):
                self.assertEqual((BASE/'practice_copy'/file).read_bytes().replace(b'\r\n',b'\n'),
                                 (Path(d)/file).read_bytes())


if __name__=='__main__':
    unittest.main()
