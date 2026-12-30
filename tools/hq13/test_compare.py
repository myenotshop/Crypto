"""Separate arithmetic and registered refusal tests. No external data."""
import unittest
from copy import deepcopy
from collections import Counter
from compare import run,report
from gate import ROOT,dump,json,digest
from risk import _diagnostic

class Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.summary=run()
        cls.plans=json.loads((ROOT/'plans.json').read_text())

    def test_committed(self):
        self.assertEqual(''.join(dump(r)+'\n' for r in self.rows),(ROOT/'results'/'attempts.jsonl').read_text())
        self.assertEqual(dump(self.summary)+'\n',(ROOT/'results'/'result.json').read_text())

    def test_full_matrix(self):
        keys=Counter((r['case'],r['mode'],r['fee'],r['sign']) for r in self.rows)
        self.assertEqual(len(keys),384)
        for name,frame in self.plans.items():
            for m in 'WBPH':
                for fee in (0,7,14):
                    for sign in (-1,1):self.assertEqual(keys[name,m,fee,sign],1)
        for r in self.rows:
            plan=self.plans[r['case']]['plans'][r['mode']]
            self.assertEqual(digest(plan),r['plan'])
            self.assertEqual(int(plan['take']),r['filled'])
            mult=r['filled']
            price_diff=40 if r['sign']>0 else -32
            self.assertEqual(r['net'],mult*(price_diff-2*r['fee']))
            self.assertEqual(r['dd'],mult*(r['fee'] if r['sign']>0 else 32+2*r['fee']))

    def test_pairing(self):
        for k,v in [('sign',0),('proof','different'),('path',[])]:
            bad=deepcopy(self.rows)
            bad[0][k]=v
            with self.assertRaises(ValueError):report(bad)
        with self.assertRaises(ValueError):report(self.rows[:-1])

    def test_no_missing_as_zero(self):
        bad=deepcopy(self.rows)
        bad[0]['net']=None
        with self.assertRaises(ValueError):report(bad)

    def test_gap_overrun(self):
        # A trigger does not guarantee that the next observation equals that price.
        p=self.plans['0-rise']['plans']['H']
        stress=_diagnostic(p,[9850,9970,9990,10000,10010],7,limit=100)
        self.assertEqual(stress['net'],-164)
        self.assertGreater(stress['dd'],100)
        self.assertEqual(stress['exit_minute'],1)

    def test_last_reached_only(self):
        p=self.plans['0-rise']['plans']['H']
        self.assertEqual(_diagnostic(p,[9968]+[None]*4,7),_diagnostic(p,[9968]+[10500]*4,7))
        self.assertIsNone(_diagnostic(p,[None]+[10500]*4,7)['net'])
if __name__=='__main__':unittest.main()
