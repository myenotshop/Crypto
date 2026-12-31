"""python -m unittest verify_gap_test · isolated, synthetic. No real market calls."""
import json, tempfile, unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch
from pathlib import Path
import verify

H = 3600000
T = H * 50000

class ResumeCheck(unittest.TestCase):
    def probe(self, case):
        start = T - 250 * H
        end = T + (1010 if case == 'second-page' else 4) * H
        calls = []
        def get(path, **q):
            t = q['startTime']
            if path == 'klines':
                if case in ('young','false-birth','tiny'):
                    born=T-(98 if case=='tiny' else 149)*H
                    if t==0:
                        b=born-H if case=='false-birth' else born
                        return [[b,100,101,99,100,1,b+H-1]]
                    t=max(t,born)
                if case=='boundary' and t==start-H:
                    raise AssertionError('wrong initial cursor')
                if case == 'front':
                    t = T + 2 * H
                if case == 'hole' and t == start:
                    return [[t, 100, 101, 99, 100, 1, t + H - 1],
                            [t+2*H, 100, 101, 99, 100, 1, t + 3*H - 1]]
                return [[i, 100, 101, 99, 100, 1, i+H-1] for i in range(t, min(t+1000*H, end+H), H)]
            assert path == 'fundingRate'
            calls.append(t)
            if case == 'rates':
                return []
            return [dict(symbol='BTCUSDT',fundingTime=i, fundingRate='0.0001')
                    for i in range(T-8*H,end+H,H) if i>=t][:1000]
        doc = dict(symbol='BTCUSDT',tf='1h',since=T+H,events=[],
                   state=dict(cursor=end, equity=1000, plan=None, pos=None))
        if case in ('boundary','invalid'):
            doc['since']=T+H-10
            doc['initialCursor']=T+H if case=='invalid' else T
        with tempfile.TemporaryDirectory() as d, patch.object(verify,'get',get),redirect_stdout(StringIO()):
            p=Path(d)/'journal.json'
            p.write_text(json.dumps(doc), encoding='utf-8')
            self.assertEqual(verify.main(p),0)
        return calls
    def test_full(self):
        self.probe('full')
    def test_first_missing(self):
        with self.assertRaises(SystemExit):
            self.probe('front')
    def test_hole(self):
        with self.assertRaises(SystemExit):
            self.probe('hole')
    def test_no_rates(self):
        with self.assertRaises(SystemExit):
            self.probe('rates')
    def test_second_page(self):
        calls=self.probe('second-page')
        self.assertEqual(len(calls),2)
        self.assertGreater(calls[1],calls[0])

    def test_young(self):
        self.probe('young')
    def test_false_birth(self):
        with self.assertRaises(SystemExit):
            self.probe('false-birth')
    def test_tiny(self):
        with self.assertRaises(SystemExit):
            self.probe('tiny')
    def test_boundary(self):
        self.probe('boundary')
    def test_invalid_cursor(self):
        with self.assertRaises(SystemExit):
            self.probe('invalid')
