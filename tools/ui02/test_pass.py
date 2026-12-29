"""Acceptance of a single training profile, not market accuracy."""
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import unittest

from build import app, case, capital, decide, encode, linked, run, finish
from test_m1_turnover import count,trade
import volume_scan


class Passage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root=Path(cls.tmp.name)
        cls.path=cls.root/'baseline'
        cls.pin=case.prepare(cls.path)
        cls.prefix,_=case.view(cls.path,cls.pin)
        cls.p=decide('same',cls.pin,cls.prefix)
        cls.disclosure=case.reveal(cls.path,cls.pin,'demo')
        cls.after,cls.report=case.view(cls.path,cls.pin,cls.disclosure)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            a=run(d)
            b=run(d)
            self.assertEqual(encode(a),encode(b))
            name=a['plan']['episode']
            self.assertEqual(app.Episodes(Path(d)/'journal').names(),[name])
            self.assertTrue(all(e['episode']==name for e in a['events']))
            self.assertEqual(a['result']['episode'],name)
            self.assertEqual([e['seq'] for e in a['events']],list(range(1,8)))
            self.assertIsNone(a['result']['control_net'])
            self.assertEqual(a['result']['error'],'missing_exit')

    def test_missing_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            e=app.Episodes(Path(d)/'journal')
            name=e.new()
            _,anchors=e.paths(name)
            proof=anchors/'plan'
            raw=proof.read_bytes()
            proof.unlink()
            with self.assertRaises((app.IncompleteSave,ValueError,OSError)):
                e.read(name)
            self.assertEqual(e.names(),[name])
            self.assertFalse((anchors/'outcome').exists())
            proof.write_bytes(raw)
            self.assertEqual(e.read(name)[1],None)

    def test_no_future(self):
        self.assertEqual(self.p,decide('same',self.pin,self.after))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'copy'
            h=case.prepare(root)
            before,_=case.view(root,h)
            p=decide('same',h,before)
            t=case.reveal(root,h,'reverse')
            again,r=case.view(root,h,t)
            self.assertEqual(encode(before),encode(again))
            self.assertEqual(before['row']['answers'],self.prefix['row']['answers'])
            self.assertNotEqual(finish(p,again,r)['net'],6)

    def test_balance(self):
        actual=finish(self.p,self.after,self.report)
        self.assertEqual((actual['cash'],actual['fees'],actual['net'],actual['dd']),(107,2,6,9))
        self.assertEqual((actual['alternative'],actual['other']),(-10,-7))
        cash=101
        for x in actual['entries']:
            self.assertEqual(x['before'],cash)
            cash+=dict(enter=-61,skip=0,exit=67)[x['action']]
            self.assertEqual(cash,x['after'])
        self.assertEqual([m['price']+40 for m in actual['marks']],[100,94,92,96,103,104])

    def test_late_price(self):
        for field in ('price','oi'):
            b=deepcopy(self.prefix)
            b['snapshot']['candidates'][0]['inputs'][field]['verified_ms']=b['row']['decision_ms']+1
            with self.assertRaises(ValueError):
                decide('late',self.pin,b)

    def test_risk_limit(self):
        for cap in (None,True,21,-1):
            with self.assertRaises(ValueError):
                decide('limited',self.pin,self.prefix,cap)

    def test_two_instruments(self):
        # Native fixture has three in the roster and two candidates.
        # Independently feed only two names to the same M1 selector and account.
        import itertools
        r=case.M.rule
        for names in itertools.permutations((case.A,case.B)):
            tape=[]
            for s in names:
                for offset,n,price,qty in self.prefix['minutes'][s]:
                    event=r.end_ms-60000+offset
                    tape.append(trade(n,event,price,qty,event+30,rule=r,symbol=s))
                tape.append(count(4,rule=r,symbol=s))
            chosen=volume_scan.select(r,case.SID,case.M.at_ms,names,sorted(tape,key=lambda x:x['got_ms']))
            self.assertEqual(set(chosen['candidates']),set(names))
            b=deepcopy(self.prefix)
            b['row']['symbols']=list(names)
            b['row']['selection']['selected']=chosen['measured']
            b['snapshot']['candidates'].sort(key=lambda x:names.index(x['symbol']))
            self.assertEqual(decide('pair',self.pin,b)['symbol'],case.A)

    def test_two_reserves(self):
        snap=self.prefix['snapshot']
        batch=capital.Batch(snap,case.D,5000,5000,linked.FEE)
        self.assertEqual(capital.replay(132,[batch],[],release_first=False)['cash'],0)
        limited=capital.replay(131,[batch],[],release_first=False)
        self.assertEqual(limited['ledger'][-1]['action'],'skip')
        self.assertEqual(limited['cash'],70)
        self.assertIsNone(limited['net'])

    def test_changed_proof(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            run(root)
            p=root/'decision.json'
            raw=json.loads(p.read_bytes())
            raw['entry']=61
            p.write_text(encode(raw))
            with self.assertRaisesRegex(ValueError,'changed original'):
                run(root)

    def test_split_exit_reconciles_minor_units(self):
        # A parallel control only: native capital.replay uses whole contracts.
        import sys
        from decimal import Decimal as D
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plan30'))
        from hand import Book
        r=finish(self.p,self.after,self.report)
        book=Book()
        position=book.pos['p2']
        position.instrument='SYNTH/'+self.p['symbol']
        self.assertEqual(book.close('pc','p2',1,'request'),'closing')
        balance=D(self.p['initial']-self.p['entry']-self.p['fee'])
        paid=set()
        for key,part,expected in [('e1','0.4','66.80'),('e1','0.4','66.80'),('e2','0.6','107.00')]:
            book.fill('p2',key,part,order='request')
            if key not in paid:
                balance+=(D(r['exit'])-self.p['fee'])*D(part)
                paid.add(key)
            self.assertEqual(balance,D(expected))
            self.assertEqual(balance+position.qty*(r['exit']-self.p['fee']),r['cash'])
        self.assertEqual(position.state,'zero_check')
        self.assertTrue(book.reconcile('p2',account='B',version=3,qty=0,
                                      trades=True,orders=True,protection=False))
        self.assertEqual(position.state,'closed')

    def test_partial_roster(self):
        for field in ('symbols','selection'):
            b=deepcopy(self.prefix)
            if field=='symbols':
                b['row']['symbols']=b['row']['symbols'][:-1]
            else:
                del b['row']['selection']['selected'][case.B]
            with self.assertRaisesRegex(ValueError,'incomplete market|snapshot'):
                decide('incomplete',self.pin,b)

    def test_clock_independent_recovery(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            first=run(d)
            with patch.object(app,'datetime') as clock:
                second=run(d)
                clock.now.assert_not_called()
            self.assertEqual(first,second)
