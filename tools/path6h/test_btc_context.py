import unittest
from unittest.mock import patch
import btc_context as ctx
from path6h import Bars, MIN
import json
import subprocess
from pathlib import Path

def series(amplitude=1,final=0,extra=0):
    rows={}
    for i in range(-421,361):
        price=10000+amplitude*(i%2)*10 if i<-60 else 10000
        if i==-1:
            price+=100*amplitude+extra
        if i==360:
            price+=final*100
        rows[i*MIN]=(10000,max(price,10000),min(price,10000),price,10)
    return Bars(rows)


class Context(unittest.TestCase):
    def test_beta_and_strength(self):
        x=ctx.before(series(2),series(1),0)
        self.assertAlmostEqual(x['corr_60m'],1)
        self.assertAlmostEqual(x['beta_prior_360m'],2,places=2)
        self.assertLess(abs(x['excess_pp']),.01)
        y=ctx.before(series(2,extra=200),series(1),0)
        self.assertAlmostEqual(y['beta_prior_360m'],x['beta_prior_360m'])
        self.assertAlmostEqual(y['excess_pp']-x['excess_pp'],200*100/10020)

    def test_no_future_or_missing_substitution(self):
        a,b=series(2),series(1)
        val=ctx.before(a,b,0)
        a.rows[0]=(1000,800000,1,750000,1)
        self.assertEqual(ctx.before(a,b,0),val)
        del b.rows[-100*MIN]
        x=ctx.before(a,b,0)
        self.assertIsNone(x['beta_prior_360m'])
        self.assertIsNone(x['excess_pp'])
        self.assertIsNotNone(x['corr_60m'])
        del b.rows[-MIN]
        self.assertIsNone(ctx.before(a,b,0)['corr_60m'])
        self.assertIsNone(ctx.before(series(2),series(0),0)['beta_prior_360m'])

    def test_direction_and_gaps(self):
        self.assertLess(ctx.before(series(-1),series(),0)['corr_60m'],-.99)
        a,b=series(2,4),series(1,1)
        self.assertAlmostEqual(ctx.after(a,b,0,2)['excess_pp'],2)
        del b.rows[360*MIN]
        self.assertIsNone(ctx.after(a,Bars(b.rows),0,2))

    def test_eth_included_btc_excluded(self):
        d={'ETHUSDT':series(2,4),ctx.BTC:series(1,1),'ALT':series(2,2)}
        e=[dict(T=0,status='active',symbol=s,controls=['ALT',ctx.BTC]) for s in ('ETHUSDT',ctx.BTC)]
        x=ctx.summarize(e,d.get)
        self.assertEqual(x['events'][0]['comparison_n'],1)
        self.assertEqual(x['summary']['active']['events'],1)
        self.assertAlmostEqual(x['summary']['active']['equal_time_diff_pp'],2)

    def test_time_weight(self):
        d={s:series() for s in (ctx.BTC,'ETH','X','Y','C')}
        e=[dict(T=t,status='active',symbol=s,controls=['C']) for s,t in [('ETH',0),('X',0),('Y',360*MIN)]]
        def val(a,b,t,beta):
            return dict(excess_pp=0 if a is d['C'] else (4 if t else 1))
        with patch.object(ctx,'after',side_effect=val):
            out=ctx.summarize(e,d.get)['summary']['active']
        self.assertEqual((out['timestamps'],out['equal_time_diff_pp']),(2,2.5))

    def test_core(self):
        core=Path(__file__).resolve().parents[2]/'screener'/'scr-core.js'
        if not core.exists():self.skipTest('SCR-001 core not installed')
        a=[100+((i*7)%13) for i in range(61)]
        b=[100+((i*5)%17) for i in range(61)]
        js='const api=require(process.argv[1]);console.log(api.btcCorr(...JSON.parse(process.argv[2])))'
        expected=float(subprocess.check_output(['node','-e',js,str(core),json.dumps([a,b])]))
        self.assertAlmostEqual(ctx.relationship(a,b)[0],expected,places=13)
