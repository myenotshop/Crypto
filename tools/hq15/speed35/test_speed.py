from pathlib import Path
import unittest
import json
import random
if __package__:
    from .measure import Stream, PRICES, RULE, old, traces, evaluate, compare
else:
    from measure import Stream, PRICES, RULE, old, traces, evaluate, compare


def row(i,**overrides):
    return dict(dict(stream='SIM/M1',received=i,end=i,final=True,
                     o=100,c=103,h=(112 if i%2==0 else 105),l=98),**overrides)


class Speed(unittest.TestCase):
    def verify(self,batches):
        state=Stream(PRICES,RULE)
        rows=[]
        results=[]
        for t,arrivals in enumerate(batches,1):
            rows.extend(arrivals)
            result=state.advance(t,arrivals)
            self.assertEqual(json.dumps(result),json.dumps(old.read(dict(rows=rows,t=t),PRICES,RULE)))
            results.append(result)
        return results,state

    def test_streams(self):
        for delayed in (False,True):
            cases=traces(delayed)
            before=evaluate(cases,False)
            self.assertEqual(len(before),8420)
            compare(before,evaluate(cases,True))

    def test_archived_journal(self):
        path=Path(__file__).resolve().parents[1]/'training35/practice_copy/journal.jsonl'
        additions={}
        for line in path.read_text(encoding='utf-8').splitlines():
            index,t,new=json.loads(line)
            additions[index,t]=new
        stream=traces(False)
        expected=[]
        for i,groups in enumerate(stream):
            previous=[]
            for t in range(1,len(groups)+1):
                previous.extend(additions.pop((i,t),[]))
                expected.append(json.dumps(previous).encode())
        self.assertFalse(additions)
        compare(expected,evaluate(stream,True))

    def test_delayed_and_reordered(self):
        got,s=self.verify([[row(1)],[],[row(3)],[row(4),row(2,received=4)]])
        self.assertFalse(s.replay)
        self.assertEqual(got,[[],None,None,[[2,'h',112,4]]])

    def test_random_order(self):
        rng=random.Random(32035)
        for _ in range(25):
            pieces=[[] for _ in range(18)]
            for i in range(1,19):
                t=min(18,i+rng.randrange(5))
                pieces[t-1].append(row(i,received=t))
            for batch in pieces:
                rng.shuffle(batch)
            _,s=self.verify(pieces)
            self.assertFalse(s.replay)

    def test_invalid_and_duplicate(self):
        for bad in (row(3,l=999),row(3,c=True),row(3,stream='X'),row(3,answer='UP'),
                    row(2,received=3),row(3,end=5),row(3,final=1)):
            out,s=self.verify([[row(1)],[row(2)],[bad],[row(4)]])
            self.assertTrue(s.replay)
            self.assertIsNone(out[2])

    def test_not_final_then_final(self):
        got,s=self.verify([[row(1)],[row(2,final=False)],[row(3),row(2,received=3)]])
        self.assertEqual(got,[[],None,[[2,'h',112,3]]])
        self.assertFalse(s.replay)

    def test_no_future(self):
        out,s=self.verify([[row(1),row(3)],[row(2)],[]])
        self.assertEqual(out,[[],[],[[2,'h',112,3]]])
        self.assertTrue(s.replay)

    def test_immutable_results(self):
        got,s=self.verify([[row(1)],[row(2)],[row(3)]])
        got[2][0][2]=10000
        self.assertEqual(s.advance(4,[row(4)]),[[2,'h',112,3]])

    def test_bad_clock(self):
        with self.assertRaises(ValueError):
            Stream(PRICES,RULE).advance(2,[])


if __name__=='__main__':
    unittest.main()
