import unittest
from test_check import plan,sample,send
from balance import audit
from datetime import datetime,timedelta,timezone
class Composition(unittest.TestCase):
    def bank(self,labels):
        cases=[]
        for i,label in enumerate(labels):
            c=sample(i)
            start=datetime(2025,1,1,tzinfo=timezone.utc)+timedelta(hours=10*i)
            c.update(visible=start.isoformat(),start=(start+timedelta(hours=3)).isoformat(),
                     end=(start+timedelta(hours=5)).isoformat())
            for r in c['reviews']:
                if label in ('NONE','WAIT'):
                    r['expected']=dict(tf=c['tf'],label=label)
                else:
                    c['direction']=label
                    r['expected'].update(point=(start+timedelta(hours=2)).isoformat(),
                                         confirm=(start+timedelta(hours=4)).isoformat())
            cases.append(c)
        return plan(*cases)
    def test_empty(self):
        p=self.bank(['NONE']*99+['up'])
        self.assertEqual(audit(p,[])['total']['omission'],100)
        out=audit(p,[send(c,label='NONE') if i!=99 else dict(id='99',marks=[dict(label='NONE',tf='15m')]) for i,c in enumerate(p['cases'])])
        self.assertTrue(out['total']['at_least_99'])
        self.assertTrue(out['composition']['7']['review_needed'])
    def test_balance(self):
        p=self.bank(['NONE']*40+['WAIT']*20+['up']*20+['down']*20)
        out=audit(p,[send(c) for c in p['cases']])
        self.assertFalse(out['composition']['7']['review_needed'])
        self.assertFalse(out['time_conflicts'])
        self.assertEqual(out['total']['correct'],100)
    def test_false_event(self):
        p=self.bank(['NONE']*100)
        rows=[send(c) for c in p['cases'][:-1]]
        bad=dict(id='99',marks=[sample()['reviews'][0]['expected']])
        for n in [1,2,3]:
            out=audit(p,rows+[bad]*n)['total']
            self.assertEqual((out['correct'],out['replacement'],out['extra'],out['denominator']),(99,1,n-1,99+n))
    def test_duplicate_assets_in_time(self):
        self.assertTrue(audit(plan(sample(1),sample(2)),[])['time_conflicts'])
    def test_contradiction(self):
        p=self.bank(['NONE'])
        no=send(p['cases'][0])
        yes=dict(id='0',marks=[sample()['reviews'][0]['expected']])
        wait=send(p['cases'][0],label='WAIT')
        for a in ([no,yes],[yes,no],[no,wait],[yes,wait],[no,yes,yes]):
            r=audit(p,a)['total']
            self.assertEqual((r['correct'],r['replacement'],r['extra']),(0,1,len(a)-2))
