import unittest
from fractions import Fraction as F
from unittest.mock import patch
import tempfile
import json
from pathlib import Path
import hashlib
from types import SimpleNamespace
import stop_compare as sc
import path6h as p
import test_path6h as f
import check2
import run

FEE=F('0.04')
T=f.T0

def sample(name, edit):
    raw=f.flat()
    for i,h,l,op in edit:
        if h is None:
            del raw[T+i*p.MIN]
        else:
            raw[T+i*p.MIN]=(str(op),str(h),str(l),str(op),'30000')
    bars=f.bars(raw)
    event=dict(symbol=name,T=T,status='narrow_range',path=p.outcome(bars,T,F(1),FEE))
    return raw,bars,event


class Paired(unittest.TestCase):
    def setUp(self):
        self.data=[sample('A',[(2,100,98.8,100),(8,103,100,100)]),
                   sample('B',[(3,100,97,100)]),
                   sample('C',[(2,103,98.9,100)]),
                   sample('D',[(360,None,None,None)]),
                   sample('E',[(2,97,96,97)]),
                   sample('F',[(2,101.2,100,100),(3,100,97,100)])]
        self.ev=[x[2] for x in self.data]
        self.src={x[2]['symbol']:x[1] for x in self.data}
    def test_equal_sample(self):
        rows=sc.paired(self.ev,self.src.get,FEE)
        self.assertEqual(len(rows),6)
        for x in rows:
            self.assertEqual((x['known'],x['unknown'],x['common_clear']),(5,1,4 if x['side']=='long' else 5))
        self.assertEqual(rows[0]['outcomes']['unclear'],1)
        self.assertEqual(rows[1]['outcomes']['unclear'],0)
        self.assertEqual(rows[1]['after_1pct_stop']['target'],1)
        self.assertEqual(rows[1]['after_1pct_stop']['stop'],3)
        self.assertEqual(rows[4]['after_1pct_stop']['target'],1)
        self.assertEqual(rows[2]['loss_over_1r_count'],1)
    def test_cost(self):
        self.assertEqual(sc.costs(F(1),FEE,True),(F('1.0796'),F('2.9188')))
        self.assertEqual(sc.costs(F(2),FEE,False),(F('2.0808'),F('2.9212')))
    def test_two_calculations(self):
        for raw,bars,_ in self.data:
            for s in sc.DEFAULT:
                a=p.outcome(bars,T,s,FEE)
                b=check2.path_of({k:check2.parse(v) for k,v in raw.items()},T,s,FEE)
                if b is None:
                    self.assertIsNone(a)
                    continue
                for k in ('long','short'):
                    self.assertEqual(tuple(a[k][j] for j in ('first','minute','net','worst')),b[k])
    def test_missing_not_zero(self):
        rows=sc.paired([self.ev[3]],self.src.get,FEE)
        self.assertTrue(all(r['mean_conservative_r'] is None for r in rows))
    def test_mismatch_and_duplicate(self):
        with self.assertRaises(ValueError):sc.paired(self.ev*2,self.src.get,FEE)
        self.ev[0]['path']['long']['minute']=111
        with self.assertRaises(ValueError):sc.paired(self.ev,self.src.get,FEE)
    def test_offline_requires_approval(self):
        import loader
        with patch.object(loader,'approved',side_effect=loader.Refused()):
            with self.assertRaises(loader.Refused):sc.offline('.')
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            settings=dict(stop_pct='1',fee_pct_per_side='0.04')
            ld=SimpleNamespace(params=settings,folder=base,files=[],bars=self.src.get,universe=lambda:list(self.src))
            data=dict(params=settings,events=self.ev,mismatches=0)
            for key in ('symbols','selection','manifest'):
                (base/(key+'.json')).write_bytes(b'{}')
                data[key+'_sha256']=hashlib.sha256(b'{}').hexdigest()
            (base/'result.json').write_text(json.dumps(data,default=run.plain))
            with patch.object(sc.loader,'Loader',return_value=ld):
                self.assertEqual(len(sc.offline(base)),6)
                (base/'manifest.json').write_bytes(b'changed')
                with self.assertRaises(ValueError):sc.offline(base)
