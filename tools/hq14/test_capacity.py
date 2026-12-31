import unittest, json
from capacity import HERE, simulate, run
from checkpoint import check

class Independent(unittest.TestCase):
    def test_coverage(self):
        root=HERE.parents[1]
        obj=check(root)
        self.assertEqual(json.loads(json.dumps(obj)),json.loads((HERE/'review.json').read_bytes()))
        self.assertEqual(obj['boundary_without_either_link'],12)
        self.assertEqual(len(obj['media']),28)
        self.assertFalse(obj['accepted'] or obj['training'] or obj['elapsed_speedup_proven'])
    def test_work(self):
        obj=run(HERE.parents[1])
        self.assertEqual(obj,json.loads((HERE/'capacity.json').read_bytes()))
        self.assertEqual(obj['min_calls'],1595)
        self.assertFalse(obj['full_run_proven'])
    def test_shapes(self):
        for width in [1,2,4,8]:
            for x in [False,True]:
                self.assertEqual(simulate([2],[1],width,x),dict(units=3,calls_including_probe=3))
                self.assertEqual(simulate([1,2,1],[2,1],width,x)['calls_including_probe'],7)
                with self.assertRaises(ValueError):simulate([1,2,1],[2],width,x)
    def test_ceiling(self):
        a=[2]*378
        seq=[10]*37+[8]
        for w in [1,2,4,8]:
            for x in [False,True]:
                s=simulate(a,seq,w,x)
                self.assertEqual(s['calls_including_probe'],800)
                self.assertGreaterEqual(s['units']*w,s['calls_including_probe'])

    def test_quotes(self):
        import re
        from checkpoint import read, CAPTIONS
        captions=['']+[' '.join(b.splitlines()[2:]) for b in read(HERE.parents[1],CAPTIONS).strip().split('\n\n')]
        norm=lambda x:' '.join(x.lower().split())
        q=re.findall(r'№([0-9–]+)[^\n«]*«([^»]*)»',(HERE/'errata.txt').read_text(encoding='utf8'))
        self.assertEqual(len(q),36)
        for n,s in q:
            a,*b=map(int,n.split('–'))
            self.assertIn(norm(s),norm(' '.join(captions[a:(b or [a])[0]+1])))
    def test_timestamp_tie(self):
        # Two formulas in engine.choose need not address the same PNG.
        times=[0.4915,0.5115]
        nearest=lambda t:min(times,key=lambda x:(abs(t-x),-x))
        a,b=500,503
        selected={nearest((a/1000+b/1000)/2)}
        target=nearest((a+b)/2000)
        self.assertNotIn(target,selected)
        selected.add(target)
        self.assertTrue(set(times)<=selected)
