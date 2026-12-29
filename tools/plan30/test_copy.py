import itertools
import json
import unittest
from copy import deepcopy
from decimal import Decimal as D

from card import EXAMPLE, mapping, screen, valid
from hand import Book, Position
from entry import answer, canonical, mirror, stream, ROOT

ROWS=[('AAA',4,60100),('BBB',4,60100)]


class Card(unittest.TestCase):
    def test_cold(self):
        for rows in itertools.permutations(ROWS):
            self.assertEqual(screen(rows)['leader'],'AAA')
        self.assertEqual(screen([],loading=True)['state'],'loading')
        for rows,expected,state in [(None,(), 'unknown'),([],(), 'none'),([],('AAA',),'unknown'),
                ([('AAA',None,60100)],('AAA',),'none'),(ROWS,('AAA','BBB'),'wait')]:
            self.assertEqual(screen(rows,expected=expected)['state'],state)

    def test_fields(self):
        self.assertTrue(valid(EXAMPLE,mapping(),60200))
        for k in EXAMPLE:
            for replacement in (None,'',[]):
                p=dict(EXAMPLE)
                p[k]=replacement
                self.assertFalse(valid(p,mapping(),60200),k)
            del p[k]
            self.assertFalse(valid(p,mapping(),60200),k)

    def test_arithmetic_time(self):
        for changes in (dict(worst='99'),dict(stop='100'),dict(costs='-1'),
                        dict(risk='3'),dict(targets=[['104','0.9']]),dict(qty='1.001'),
                        dict(reserved='0.71'),dict(received_ms=60300),dict(entry='NaN')):
            self.assertFalse(valid(dict(EXAMPLE,**changes),mapping(),60200))
        self.assertFalse(valid(EXAMPLE,mapping(),120000))
        self.assertFalse(valid(EXAMPLE,mapping(60201),60200))

    def test_mode_and_lifecycle(self):
        show=lambda **kw: screen(ROWS,EXAMPLE,refs=mapping(),**kw)
        a,b=show(),show(mode='auto_paper')
        self.assertFalse(a.pop('mock_only'))
        self.assertTrue(b.pop('mock_only'))
        self.assertEqual(a,b)
        self.assertEqual(a['state'],'entry')
        history=[dict(EXAMPLE),dict(EXAMPLE,idea_revision=3,cancelled=True)]
        self.assertEqual(show(cancelled=True)['state'],'cancelled')
        self.assertNotIn('cancelled',history[0])
        self.assertEqual(show(cancelled=True,remaining='0.4')['state'],'manage')
        self.assertEqual(show(remaining=None)['state'],'unknown')
        self.assertEqual(screen(ROWS+[('BBB',99,60500)],EXAMPLE,refs=mapping()),show())

    def test_mapping(self):
        for role in mapping():
            for k in mapping()[role]:
                refs=mapping()
                refs[role][k]=0 if k!='received' else 60201
                self.assertFalse(valid(EXAMPLE,refs,60200),(role,k))


class Hand(unittest.TestCase):
    def setUp(self):
        self.b=Book()
        self.p=self.b.pos['p2']

    def close(self):
        self.assertEqual(self.b.close('pc','p2',1,'x'),'closing')

    def sync(self,**kw):
        p=self.b.pos['p2']
        data=dict(account='B',version=p.version,qty=p.qty,trades=True,orders=True,
                  protection=bool(p.qty))
        return self.b.reconcile('p2',**{**data,**kw})

    def test_owner(self):
        saved=deepcopy(self.b.pos)
        for mode in ('manual','auto_paper','manual'):
            self.b.mode=mode
            self.assertFalse(self.b.add('p1','z',expected_version=1))
            self.assertEqual(self.b.close('pc','p1',1,'y'),'denied')
            self.assertEqual(self.b.pos,saved)
        self.assertFalse(self.b.add('p2','z',expected_version=1))
        clone=deepcopy(self.b)
        clone.close('pc','p2',1,'x')
        clone.fill('p2','f','0.4',order='x')
        self.assertEqual(saved,self.b.pos)

    def test_devices(self):
        self.b.paused=True
        for device in ('pc','phone'):
            self.assertEqual(self.b.view(device,'p2',2000),('p2',self.p.instrument,1,D(1),'open',1,True,True))
        self.close()
        self.assertTrue(self.p.protected)
        self.assertFalse(self.b.view('pc','p2',2000)[-1])

    def test_hotkey(self):
        self.assertEqual(self.b.hotkey('pc','p2','x'),'disabled')
        for pid,kw in [(None,{}),('p2',dict(typing=True)),('p2',dict(repeat=True)),('p2',dict(checked=False))]:
            self.assertEqual(self.b.hotkey('pc',pid,'x',**{'enabled':True,'checked':True,**kw}),'disabled')
        self.assertEqual(self.b.hotkey('pc','p2','x',enabled=True,checked=True),'closing')

    def test_batch_and_late_fill(self):
        self.assertTrue(self.b.add('p2','prior',expected_version=1))
        self.assertEqual(self.b.batch('p2','x'),('closing',False))
        self.b.fill('p2','a','0.4',order='x')
        self.b.fill('p2','b','0.2','add','prior')
        self.assertEqual((self.p.qty,self.p.state),(D('0.8'),'reconcile'))
        self.assertTrue(self.p.protected)
        self.assertFalse(self.b.add('p2','new',expected_version=1))

    def test_retry(self):
        for device,other in itertools.permutations(('pc','phone')):
            for key in ('x','y'):
                b=Book()
                before=deepcopy(b.pos['p1'])
                self.assertEqual(b.close(device,'p2',1,'x'),'closing')
                self.assertEqual(b.close(other,'p2',1,key),'closing')
                self.assertEqual(len(b.commands),1)
                self.assertEqual(before,b.pos['p1'])

    def test_partial(self):
        self.close()
        for _ in range(2):
            self.assertEqual(self.b.fill('p2','f','0.4',order='x'),'partial')
            self.assertEqual(self.p.qty,D('0.6'))
        self.assertEqual(self.b.fill('p2','f','0.5',order='x'),'conflict')
        self.assertEqual(self.p.qty,D('0.6'))

    def test_unknown(self):
        self.close()
        self.b=self.b.restart('p2')
        self.assertEqual(self.b.close('phone','p2',1,'other'),'unknown')
        for k,v in dict(trades=False,orders=False,protection=False,account='A',version=2,qty=0).items():
            self.assertFalse(self.sync(**{k:v}))
        self.assertEqual(len(self.b.commands),1)
        self.assertTrue(self.sync())
        self.assertEqual(self.b.pos['p2'].state,'closing')

    def test_race(self):
        for order in itertools.permutations([('stop','0.6'),('close','0.4')]):
            b=Book()
            b.close('pc','p2',1,'x')
            for k,q in order:
                b.fill('p2',k,q,k,'x' if k=='close' else None)
            self.assertEqual((b.pos['p2'].qty,b.pos['p2'].state),(0,'zero_check'))
            self.assertEqual(b.fill('p2','over','0.1','stop'),'conflict')
            self.assertEqual(b.pos['p2'].qty,0)

    def test_zero_and_old_command(self):
        self.close()
        self.b.fill('p2','f','1',order='x')
        self.assertFalse(self.sync(orders=False))
        self.assertEqual(self.p.state,'zero_check')
        self.assertTrue(self.sync())
        for d in ('phone','pc'):
            self.assertEqual(self.b.view(d,'p2',2200)[4],'closed')
        self.assertFalse(self.b.can_enter(self.p,permission=True,risk=True))
        self.assertFalse(self.b.can_enter(self.p,new_fact=True,decided_ms=60200,permission=True,risk=True))
        self.assertTrue(self.b.can_enter(self.p,new_fact=60100,decided_ms=60200,permission=True,risk=True))
        self.b.pos['p3']=Position('B','p3','enot')
        self.assertEqual(self.b.close('pc','p3',1,'x'),'conflict')
        self.assertEqual(self.b.close('pc','p2',1,'x'),'closed')
        self.assertEqual(self.b.pos['p3'].state,'open')

    def test_net(self):
        self.b.pos['p1'].account='B'
        for p in self.b.pos.values():
            p.isolated=False
            self.assertFalse(self.b.add(p.pid,'z',expected_version=1))
            self.assertEqual(self.b.close('pc',p.pid,1,'x'),'denied')

    def test_sessions(self):
        self.assertEqual(self.b.close('pc','p2',1,'x',actor='enot'),'denied')
        self.assertEqual(self.b.close('pc','p2',1,'x',now=5000),'denied')
        del self.b.sessions['pc']
        self.assertEqual(self.b.close('pc','p2',1,'x'),'denied')
        self.assertEqual(self.b.close('phone','p2',2,'x'),'stale')
        self.assertFalse(self.b.commands)


class Entry(unittest.TestCase):
    def setUp(self):
        self.assertFalse(json.loads((ROOT/'SEEN.json').read_text())['eligible_for_exam'])
        self.prefix=json.loads((ROOT/'prefix.json').read_text())
        self.first=canonical(answer(stream(self.prefix),180000))
        self.rows={p.stem:stream(self.prefix+json.loads(p.read_text()))
                   for p in (ROOT/'tails').glob('*.json')}

    def test_equivalence(self):
        self.assertEqual(set(self.rows),set('abcd')|{'b2','c2'})
        for seq in (list(self.rows.values()),list(reversed(list(self.rows.values())))):
            for i,rows in enumerate(seq):
                for name in [str(i),'irrelevant']:
                    renamed={name:rows}
                    self.assertEqual(canonical(answer(renamed[name],180000)),self.first)
                self.assertEqual(canonical(answer(rows[:3]+[(240000,240000,None)],180000)),self.first)
        a,b=self.rows['b2'],self.rows['c2']
        self.assertEqual(canonical(answer(a,240000)),canonical(answer(b,240000)))
        self.assertNotEqual(answer(a,300000)['reason'],answer(b,300000)['reason'])

    def test_outcomes(self):
        for k,v in dict(a='upper_without_sweep',b='recovered',c='no_recovery',
                        d='ambiguous',b2='recovered',c2='no_recovery').items():
            rows=self.rows[k]
            result=answer(rows,len(rows)*60000)
            self.assertEqual(result['reason'],v)
            self.assertEqual(result['action'],'wait_or_skip')
        self.assertEqual(answer(self.rows['d'],240000)['order'],'unknown')

    def test_clocks(self):
        rows=self.rows['b']
        with self.assertRaises(ValueError):
            answer(rows[:3]+[(240000,240001,rows[3][2])],240000)
        with self.assertRaises(ValueError):
            answer(rows[:2]+[(180000,180000,[100,99,88,98])],180000)

    def test_context(self):
        for enabled in (True,False):
            a,b=[answer(self.rows['a'],180000,trend=t,compare_background=enabled)
                 for t in ('up','down')]
            self.assertEqual(a['focus']==b['focus'],not enabled)
        self.assertEqual(answer(self.rows['a'],180000)['flow'],'unknown')
        self.assertEqual(answer(self.rows['a'],180000,flow=True)['flow'],'synthetic_only')
        self.assertEqual(mirror(mirror(self.prefix)),self.prefix)
        self.assertEqual(mirror(self.prefix)[2][2],97.4)
