"""Independent, offline RISK01 review. No market, no external service."""
import json
import random
import tempfile
import unittest
from pathlib import Path
from decimal import Decimal as D
from account import Account, Book, LIMITS
from audit import recount

DAY = 86400000


class Tape:
    def __init__(self, path=None, **limits):
        self.t = 100
        self.path = path
        self.target = Account()
        self.rows = []
        self.send('open', cash='1000', currency='T', account='sim',
                  limits=dict(dict(order_risk='500',total_risk='800',day_loss='500',
                                   drawdown='600', exposure='10000', day_offset_min=0,
                                   mark_age_ms=3*DAY), **limits))
        self.send('instrument', symbol='X', multiplier='1', tick='0.01',qty_step='0.01')

    def view(self):
        return (self.target.account if self.path else self.target).view()

    def send(self, kind, **args):
        self.t += 1
        e = dict(type=kind,received_ms=self.t,event_id=f'R{len(self.rows)}',**args)
        e.setdefault('occurred_ms',self.t)
        if self.path and not self.rows:
            self.target = Book.create(self.path,'hq19',e)
            result = dict(outcome='opened')
        else:
            result = self.target.apply(e)
        snap = self.view()
        if self.path:
            self.target = Book.load(self.path,self.target.head)
            assert self.view() == snap
            assert self.target.apply(e)['repeated'] and self.view()==snap
        self.rows.append(dict(event=e, outcome=result, state=snap))
        lhs = sum(D(snap[k]) for k in ('free','held','due','reserved'))
        if lhs != 1000 + D(snap['realized']) - D(snap['costs']):
            raise ArithmeticError('identity')
        return result

    def order(self, cid='a', **kw):
        return self.send('order', **dict(dict(command_id=cid,symbol='X',qty='1',side=1,
                         price='100',stop='96',stop_slip='0',fee_rate='0',margin='1',
                         other_cost='0', expires_ms=10*DAY), **kw))

    def fill(self, cid='a', key='buy', q='1', p='100', fee='0', **kw):
        return self.send('fill',command_id=cid,execution_id=key,qty=q,price=p,fee=fee,**kw)

    def mark(self,p):
        return self.send('mark',symbol='X',price=p)


class Review(unittest.TestCase):
    def test_reserve(self):
        x=Tape()
        self.assertEqual(x.order(qty='3',price='200',stop='195',fee_rate='0.001')['reserved'],'600.6')
        self.assertEqual(x.view()['free'],'399.4')
        self.assertEqual(x.order('b',qty='2',price='200',stop='195',fee_rate='0.001')['reason'],'cash')
        for op,v in [('cancel','399.4'),('cancelled','1000'),('cancelled','1000')]:
            x.send(op,command_id='a')
            self.assertEqual(x.view()['free'],v)

    def test_fifo_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            x=Tape(Path(d)/'data')
            x.order(price='84',stop='75',fee_rate='0.001')
            x.fill(q='0.25',p='80',fee='0.02')
            x.fill(key='two',q='0.75',p='84',fee='0.063')
            self.assertEqual(x.view()['held'],'83')
            x.send('close',command_id='c',position_id='a',qty='1')
            x.fill('c','out1','0.4','90','0.036')
            self.assertEqual(x.view()['due'],'35.964')
            x.fill('c','out2','0.6','78','0.0468')
            self.assertEqual(x.view()['free'],'916.917')
            for k,v in [('out2','46.7532'),('out1','35.964')]:
                for result in ['credited','duplicate']:
                    self.assertEqual(x.send('credit',execution_id=k,amount=v)['outcome'],result)
            self.assertEqual(x.view()['free'],'999.6342')
            self.assertEqual(recount(x.rows),[])
            self.assertEqual(x.send('credit',execution_id='out2',amount='46')['outcome'],'conflict')
            self.assertTrue(x.view()['halted'])

    def test_short(self):
        x=Tape()
        x.order(side=-1,qty='2',price='50',stop='60',fee_rate='0.001')
        x.fill(q='2',p='50',fee='0.1')
        x.mark('56')
        self.assertEqual(x.view()['equity'],'987.9')
        x.fill('stop:a','s1','0.5','45','0.0225')
        x.fill('stop:a','s2','1.5','56','0.084')
        self.assertEqual(x.view()['equity'],'993.2935')
        self.assertEqual(recount(x.rows),[])

    def test_limits(self):
        for field in ('drawdown','day_loss'):
            for p,hit in [('90.01',False),('90',True),('89.99',True)]:
                x=Tape(**{field:'10'})
                x.order()
                x.fill()
                x.mark(p)
                x.mark('100')
                self.assertEqual(bool(x.view()['halted'] or x.view()['day_halted']),hit)
                self.assertEqual(x.order('b')['outcome'],'refused' if hit else 'accepted')
                self.assertEqual(x.send('close',position_id='a',command_id='c',qty='1')['outcome'],'accepted')
        x=Tape()
        x.order()
        x.fill()
        x.mark('112')
        x.mark('100')
        self.assertEqual((x.view()['day_loss'],x.view()['max_drawdown']),('0','12'))

    def test_midnight(self):
        for offset in (120,-300):
            for missing in (True,False):
                x=Tape(day_loss='10',drawdown='10',day_offset_min=offset)
                x.order(qty='2')
                x.fill()
                x.t=DAY-offset*60000-2
                x.mark('100')
                self.assertEqual(x.view()['day'],0)
                x.mark(None if missing else '90')
                self.assertEqual(x.view()['day'],1)
                if missing:
                    self.assertIsNone(x.view()['equity'])
                    self.assertEqual(x.order('b')['reason'],'unknown_equity')
                x.mark('90')
                self.assertTrue(x.view()['day_halted'])
                self.assertEqual(x.view()['working']['a'][1],'cancelling')
                x.mark('100')
                self.assertTrue(x.view()['day_halted'])
                x.t+=DAY
                x.mark('100')
                self.assertFalse(x.view()['day_halted'])
                self.assertIn('drawdown',x.view()['halted'])

    def test_gross(self):
        for bound,expected in [('40','accepted'),('40.01','refused')]:
            x=Tape(exposure='100')
            x.order(price='60',stop='58')
            x.fill(q='0.25',p='60')
            self.assertEqual(x.order('b',side=-1,price='39',stop=bound)['outcome'],expected)
        x=Tape(exposure='100')
        x.order()
        x.fill()
        x.mark('101')
        self.assertEqual(x.order('b')['reason'],'exposure')
        self.assertFalse(x.view()['halted'])
        self.assertEqual(x.send('close',position_id='a',command_id='c',qty='1')['outcome'],'accepted')

    def test_terms(self):
        for k in LIMITS:
            self.assertEqual(Tape(**{k:None}).order()['reason'],'unknown_limit_'+k)
        for k in ('price','other_cost','fee_rate','stop_slip'):
            self.assertEqual(Tape().order(**{k:None})['reason'],'unknown_'+k)
        for field in ['order_risk','total_risk','day_loss','drawdown']:
            for limit in ('5.394','5.395','5.396'):
                x=Tape(**{field:limit})
                ok=limit>'5.395' or limit=='5.395' and field.endswith('risk')
                r=x.order(fee_rate='0.001',other_cost='0.2',stop_slip='1')
                self.assertEqual(r['outcome'],'accepted' if ok else 'refused')
                if ok:self.assertEqual(r['risk'],'5.395')
        for invalid in (1.0,'-1','NaN','Infinity',True):
            x=Tape()
            before=x.view()
            with self.assertRaises(ValueError):x.order(price=invalid)
            self.assertEqual(x.view(),before)

    def test_facts(self):
        for event in ['overfill','worse_than_limit','fill_after_cancel']:
            x=Tape()
            x.order()
            if event=='fill_after_cancel':x.send('cancelled',command_id='a')
            x.fill(q='2' if event=='overfill' else '1',p='101' if event=='worse_than_limit' else '100')
            self.assertIn(event,x.view()['halted'])
            self.assertIn('buy',x.target.s.fills)
            self.assertEqual(x.order('b')['outcome'],'refused')
            if event!='overfill':
                self.assertEqual(x.send('close',position_id='a',command_id='c',qty='1')['outcome'],'accepted')

    def test_sequences(self):
        r=random.Random(1901)
        for side in (-1,1):
            for n in range(100):
                x=Tape()
                x.order(qty='2',side=side,stop=str(100-10*side),fee_rate='0.001')
                x.fill(q='2',fee='0.2')
                expected=D('999.8')
                remaining=D(2)
                for i in range(4):
                    price=D(r.randrange(8600,11401))/100
                    x.mark(str(price))
                    self.assertEqual(D(x.view()['equity']),expected+remaining*side*(price-100))
                    fee=price/2000
                    key=f'p{i}'
                    x.fill('stop:a',key,'0.5',str(price),str(fee))
                    expected+=side*(price-100)/2-fee
                    remaining-=D('0.5')
                    x.send('credit',execution_id=key,amount=str(50+side*(price-100)/2-fee))
                    self.assertEqual(D(x.view()['free']),expected-100*remaining)
                self.assertEqual(recount(x.rows),[])

    def test_debit_not_spendable(self):
        x=Tape()
        x.order(margin='0.1')
        x.fill()
        x.fill('stop:a','gap','1','60')
        self.assertEqual(x.view()['due'],'-30')
        self.assertEqual(x.view()['equity'],'960')
        self.assertEqual(x.order('b',price='980',stop='979')['outcome'],'refused')
        x.send('credit',execution_id='gap',amount='-30')
        self.assertEqual(x.view()['free'],'960')
        self.assertFalse(x.view()['halted'])

    def test_deferred_charge(self):
        def make(late):
            x=Tape()
            x.order(other_cost='5')
            x.fill()
            x.send('charge',position_id='a',charge_id='f',amount=None if late else '3')
            if late:x.send('cost',ref='f',amount='3')
            return x
        x,y=make(True),make(False)
        for k in ['reserved','risk','free','equity','costs']:
            self.assertEqual(x.view()[k],y.view()[k],k)
        self.assertEqual(recount(x.rows),[])

    def test_charge_owner(self):
        x=Tape()
        for cid in ('a','b'):
            x.order(cid,other_cost='3')
            x.fill(cid,cid)
        x.send('charge',position_id='a',charge_id='f',amount='2')
        self.assertEqual(x.send('charge',position_id='b',charge_id='f',amount='2')['outcome'],'conflict')
        self.assertTrue(x.view()['halted'])

    def test_repeated_tears(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events'
            x=Tape(p)
            initial=p.read_bytes()
            for fragment in (b'{"a"',b'{"b"'):
                p.write_bytes(initial+fragment)
                b=Book.recover(p)
                self.assertEqual(b.account.view(),x.view())
            self.assertEqual({f.read_bytes() for f in Path(d).glob('events.torn-*')},{b'{"a"',b'{"b"'})
            b.apply(dict(type='mark',symbol='X',price='9',event_id='w',occurred_ms=110,received_ms=110))
            self.assertEqual(Book.load(p).seq,3)

class Controls(unittest.TestCase):
    def test_separate_payables(self):
        # A positive payment in transit must not cover a negative one.
        x=Tape()
        for cid in ('a','b'):
            x.order(cid,margin='0.1')
            x.fill(cid,cid)
        x.fill('stop:a','loss','1','60')
        x.fill('stop:b','win','1','140')
        self.assertEqual(x.view()['due'],'20')
        self.assertEqual(x.view()['free'],'980')
        self.assertEqual(x.order('c',price='951',stop='950').get('reason'),'cash')
        self.assertEqual(x.order('d',price='950',stop='949')['outcome'],'accepted')
        x.send('credit',execution_id='loss',amount='-30')
        self.assertEqual(x.view()['free'],'0')
        x.send('credit',execution_id='win',amount='50')
        self.assertEqual(x.view()['free'],'50')
        self.assertFalse(x.view()['halted'])
        self.assertEqual(recount(x.rows),[])

    def test_late_charge_replay(self):
        with tempfile.TemporaryDirectory() as d:
            x=Tape(Path(d)/'data')
            x.order(other_cost='5')
            x.fill()
            x.send('charge',charge_id='f',position_id='a',amount=None)
            self.assertIsNone(x.view()['equity'])
            self.assertEqual(x.order('q')['reason'],'unknown_equity')
            x.send('cost',ref='f',amount='3')
            self.assertEqual(x.view()['reserved'],'2')
            self.assertEqual(x.send('charge',charge_id='f',position_id='a',amount='3')['outcome'],'duplicate')
            self.assertEqual(x.view()['free'],'895')
            self.assertEqual(recount(x.rows),[])
            self.assertEqual(x.send('charge',charge_id='f',position_id='a',amount='4')['outcome'],'conflict')

    def test_credit_after_receivable(self):
        x=Tape()
        x.order(margin='0.1')
        x.fill()
        x.fill('stop:a','gap','1','60')
        x.send('credit',execution_id='gap',amount='-30')
        self.assertEqual(x.order('b',price='960',stop='959')['outcome'],'accepted')
        self.assertEqual(x.view()['free'],'0')
        self.assertEqual(recount(x.rows),[])
