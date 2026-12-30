"""Published teaching contrasts, not independent pupil answers."""
from context import compare,Slice
from dataclasses import replace
import unittest
P=Slice('X',1440,0,1440,1440,'22','20','U',True)
L=Slice('X',60,240,480,500,'22','20','V')
class Tests(unittest.TestCase):
    def test_four(self):
        for extra in (0,43200):
            for trend in ('V','?'):
                local=replace(L,trend=trend,start=L.start+extra,end=L.end+extra,available=L.available+extra)
                r=compare(P,local,50000)
                self.assertEqual(r['link'],'outside' if extra else 'inside')
                self.assertEqual(r['local_structure_inside'],not extra and trend=='V')
                self.assertEqual(r['local'],dict(period=60,net=-1,trend=trend,correction=None))
                self.assertTrue(r['parent']['correction'])
    def test_future(self):
        self.assertEqual(compare(P,L,1439),compare(None,L,1439))
        self.assertEqual(compare(P,L,1439),compare(replace(P,trend='V',last='28'),L,1439))
        self.assertIsNone(compare(P,L,499)['local'])
        self.assertTrue(compare(P,L,1440)['local_structure_inside'])
    def test_relationship(self):
        for obj,msg in [(replace(L,symbol='Y'),'different_instrument'),
                        (replace(L,minutes=1440),'wrong_scale'),
                        (replace(L,end=1500,available=1501),'outside')]:
            self.assertEqual(compare(P,obj,1600)['link'],msg)
        self.assertEqual(compare(replace(P,correction=None),L,1440)['link'],'parent_correction_not_established')
    def test_invalid(self):
        for args in ({'available':1439},{'correction':1},{'start':1440},{'symbol':''}):
            with self.assertRaises(ValueError):replace(P,**args)
if __name__=='__main__':unittest.main()
