import unittest
from card import screen, EXAMPLE, mapping, valid
from hand import Book, Position
from decimal import Decimal as D


class Boundaries(unittest.TestCase):
    def test_net_without_hint(self):
        b=Book()
        b.pos['p1'].account='B'
        self.assertEqual(b.close('pc','p2',1,'x'),'denied')
        self.assertFalse(b.add('p2','m',expected_version=1))
        b.pos['p3']=Position('C','p3','enot')
        self.assertTrue(b.add('p3','n',expected_version=1))
        self.assertNotIn('x',b.commands)

    def test_bad_remaining(self):
        for v in ('Infinity','-1','NaN','?',None):
            r=screen([('AAA',2,60100),('BBB',1,60100)],EXAMPLE,mode='auto_paper',
                     refs=mapping(),remaining=v)
            self.assertEqual(r['state'],'unknown')
            self.assertFalse(r['mock_only'])

    def test_numbers(self):
        for v in ('Infinity','NaN','-Infinity'):
            self.assertFalse(valid(dict(EXAMPLE,limit=v),mapping(),60200))
        b=Book()
        b.close('pc','p2',1,'x')
        self.assertEqual(b.fill('p2','m','bad',order='x'),'conflict')
        self.assertEqual(b.pos['p2'].qty,D(1))

    def test_partial_market(self):
        rows=[('AAA',1,60100)]+[(str(i),0,60100) for i in range(259)]
        r=screen(rows,EXAMPLE,refs=mapping(),expected=['AAA']+[str(i) for i in range(299)])
        self.assertEqual((r['state'],r['checked'],r['total']),('unknown',260,300))

    def test_walkthrough(self):
        from demo import demo
        import json
        from entry import ROOT
        self.assertEqual(json.loads((ROOT/'walkthrough.json').read_text()),demo())
        log=demo()['hand']['events']
        self.assertEqual([e['seq'] for e in log],list(range(1,len(log)+1)))
        self.assertEqual([e['event'] for e in log],
                         ['close','close_fill','reconciled','stop_fill','reconciled'])
        self.assertEqual((log[0]['owner'],log[0]['actor']),('enot','stas'))
        self.assertEqual(log[-1]['state'],'closed')

    def test_order_role(self):
        b=Book()
        b.add('p2','old',expected_version=1)
        b.close('pc','p2',1,'close')
        self.assertEqual(b.fill('p2','fill','0.4',order='old'),'conflict')
        self.assertEqual(b.pos['p2'].qty,1)

    def test_1188_orders_of_reports(self):
        import itertools
        count=0
        for device,other in itertools.permutations(('pc','phone')):
            for i in range(1,100):
                for seq in sorted(set(itertools.permutations('sscc'))):
                    b=Book()
                    b.close(device,'p2',1,'x')
                    b.close(other,'p2',1,'y')
                    for a in seq:
                        if a=='s':
                            b.fill('p2','s',str(D(i)/100),'stop')
                        else:
                            b.fill('p2','c',str(D(100-i)/100),order='x')
                    self.assertEqual((b.pos['p2'].qty,len(b.commands),b.pos['p2'].state),
                                     (0,1,'zero_check'))
                    count+=1
        self.assertEqual(count,1188)
