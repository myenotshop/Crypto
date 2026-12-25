import unittest,tempfile,copy
from pathlib import Path
from types import SimpleNamespace
import app
from journal import Journal,with_confirmation,load,check
from review import review
import fixture as f

T=f.T
def q(price,offset,symbol='TEST-A',delay=20,verified=25):
    return dict(f.obs(price,T+offset,delay=delay,verified=verified),symbol=symbol)
def card():
    return f.card('test','TEST-A',T+1000)
class Test(unittest.TestCase):
    def test_restart_and_export(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'j.db'
            j=Journal(db,lambda:T+1001)
            for row in f.market('test',T):j.add(row)
            a=with_confirmation(card(),[q(101,650),q(102,995),q(110,1100)])
            self.assertTrue(j.add(a))
            self.assertFalse(j.add(copy.deepcopy(a)))
            j.close()
            j=Journal(db)
            dst=Path(d)/'x.jsonl'
            head=j.export(dst)
            r=review(j.rows())
            self.assertEqual(r,review(load(dst,head)))
            x=r['cards'][0]
            self.assertEqual(x['original']['inputs']['price']['value'],100)
            self.assertEqual(x['confirmation']['value'],101)
            self.assertEqual(x['confirmation']['age_ms'],350)
            with self.assertRaises(ValueError):
                j.add(with_confirmation(card(),[q(105,700)]))
            j.close()
    def test_future(self):
        x=with_confirmation(card(),[q(103,990),q(103,2100),q(100,450,'TEST-B')])
        self.assertIsNone(x['confirmation'])
        self.assertNotIn('confirmation',card())
    def test_bad(self):
        x=with_confirmation(card(),[q(float('nan'),10),q(0,8),q(-1,2),None])
        self.assertIsNone(x['confirmation'])
    def test_verification_after(self):
        x=with_confirmation(card(),[q(101,980,delay=20,verified=21)])
        self.assertIsNone(x['confirmation']['verified_ms'])
        from review import confirmed_price
        self.assertEqual(confirmed_price(x)['state'],'unverified')
    def test_old_format(self):
        from review import confirmed_price
        self.assertEqual(confirmed_price(card())['state'],'legacy')
        self.assertEqual(confirmed_price(with_confirmation(card(),[]))['state'],'missing')
    def test_late_out_of_order(self):
        x=with_confirmation(card(),[q(101,700),q(99,400,delay=590)])
        self.assertEqual(x['confirmation']['value'],101)
    def test_too_old(self):
        from review import confirmed_price
        self.assertEqual(confirmed_price(with_confirmation(card(),[q(100,-1200)]))['state'],'stale')
    def test_untrusted_later_price(self):
        with self.assertRaises(ValueError):check(dict(card(),confirmation=q(123,2000)))
    def test_form_cannot_set_price(self):
        for fail in (True,False):
            j=Journal(':memory:',lambda:T+1000)
            self.addCleanup(j.close)
            for row in f.market('test',T):j.add(row)
            def feed(*args):
                if fail:raise TimeoutError
                yield q(101,460)
            h=SimpleNamespace(server=SimpleNamespace(journal=j,observations=feed))
            x=app.Handler.card(h,dict(snapshot='test:snap',symbol='TEST-A',action='pass',style='scalp',
                                    minutes='',reason='нет сигнала',needs=[],confirmation=q(777,120)))
            self.assertEqual(x['card']['confirmation'].get('value'),None if fail else 101)
            self.assertEqual(x['card']['original']['action'],'pass')
