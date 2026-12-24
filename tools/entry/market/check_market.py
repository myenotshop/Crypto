"""Regression tests for the pinned STRK sample, entirely independent of the JS simulator."""
from decimal import Decimal as D
from pathlib import Path
import gzip,hashlib,json,unittest

s=gzip.open('strk.json.gz').read()
data=json.loads(s)
events=data['events']
reports=json.loads(Path('results.json').read_text())['groups']
base=[r for g in reports if g['lag']==100 and g['offset']==0 for r in g['results']]
follow=json.loads(Path('follow.json').read_text())
exits=json.loads(Path('exits.json').read_text())['records']


class Verified(unittest.TestCase):
    def test_digest(self):
        self.assertEqual(hashlib.sha256(s).hexdigest(),'59284f19c315d4a39895ac0ee531bd665736fd48e968f20e5bce62d3984cb6c5')
        self.assertTrue(all(x[1]<=y[1] for x,y in zip(events,events[1:])))
        self.assertEqual(len(base),12)

    def test_m5(self):
        bars=[e for e in events if e[0]=='bar']
        self.assertEqual(len(bars),2)
        for _,r,t,h,l,c in bars:
            prices=[x[3] for x in events if x[0]=='trade' and t<=x[2]<t+300000]
            self.assertGreaterEqual(r,t+300000)
            self.assertEqual(c,prices[-1])
            if t>=data['info']['segment']['start']:
                self.assertEqual((h,l),(max(prices),min(prices)))

    def test_reference_and_decision(self):
        for g in reports:
            for x in g['results']:
                rule=x['rule']
                t=x['time']['start']
                adj=g['offset']
                trades=[e for e in events if e[0]=='trade']
                self.assertEqual(rule['level'],next(e[3] for e in reversed(trades) if e[1]+adj<t))
                if x['touch']:
                    e=next(e for e in trades if e[2]>=t and rule['side']*(e[3]-rule['level'])<=0)
                    self.assertEqual(x['touch']['r'],e[1]+adj)
                    self.assertEqual(x['variants']['A']['decision']['at'],e[1]+adj)
                if x['confirmed']:
                    self.assertEqual(x['confirm']['r'],x['m5']['received']+adj)
                    for arm in 'BC':
                        self.assertEqual(x['variants'][arm]['decision']['at'],x['confirm']['r'])

    def test_cashflows(self):
        for x in [z for g in reports for z in g['results']]+follow:
            for v in x['variants'].values():
                self.assertIsNone(v['model_cancel'])
                if v['status'] in ('open','unknown'):
                    self.assertIsNone(v['net'])
                    continue
                cost=sum(p*q for p,q,t in v['entries'])
                revenue=sum(p*q for order in v['exits'] for p,q in order['fills'])
                net=(x['rule']['side']*(revenue-cost)-D('0.0004')*(revenue+cost))/1000000
                self.assertEqual(net,D(v['net']))

    def test_extension(self):
        self.assertEqual(len(follow),1)
        for r in follow:
            original=next(x for x in base if x['id']+'-post'==r['id'])
            for a in 'ABC':
                self.assertEqual(original['variants'][a]['status'],'open')
                self.assertEqual(original['variants'][a]['entries'],r['variants'][a]['entries'])
                self.assertGreater(r['variants'][a]['exits'][0]['trigger'],original['time']['end'])

    def test_whole(self):
        self.assertEqual(len(exits),126)
        for r in exits:
            self.assertEqual(r['plans']['whole'],r['plans']['burst'])
            book=next(e for e in reversed(events) if e[0]=='book' and e[2]<=r['t']+100)
            qty=left=r['qty_units']
            total=0
            for p,q in book[3]:
                total+=p*min(left,q)
                left-=min(left,q)
            self.assertEqual(left,0)
            cost=(r['bid']*qty-total+D('0.0004')*total)/1000000
            self.assertAlmostEqual(float(cost),r['plans']['whole']['cost'],places=8)


if __name__=='__main__':
    unittest.main()
