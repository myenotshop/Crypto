import unittest
from slow07 import Watch,passport
T=tuple((10*i,10*i+10) for i in range(80))
class Test(unittest.TestCase):
    def test_alias(self):
        c=passport("immutable",1,800,T)
        w=Watch(c,20,1)
        for i in range(7):
            if i>=2:w.observe(i-2,10*i-1,1)
            before=w.decide()
        c['p0']=900
        w.observe(5,69,1)
        after=w.decide()
        self.assertEqual((before['p'],after['p']),(800,800))
        self.assertEqual(before['claim'],after['claim'])

    def test_hash_conflict(self):
        c=passport("t",1,800,T)
        c['guess']=0
        with self.assertRaises(ValueError):Watch(c,20,1)

    def test_readonly(self):
        w=Watch(passport("t",1,800,T),20,1)
        for obj,key,value in ((w.claim,'p0',900),(w.args,'H',5),(w.known,0,(10,0))):
            with self.assertRaises(TypeError):obj[key]=value
        for key,val in [('claim',{}),('args',{}),('dues',()),('clock',0),('cards',[]),('known',{})]:
            with self.assertRaises(AttributeError):setattr(w,key,val)

    def test_nested_card_copy(self):
        w=Watch(passport("t",1,800,T),20,1)
        a=w.decide()
        a['i']=99
        w.cards[0]['p']=900
        self.assertEqual(w.cards[0]['i'],0)
        self.assertIsNone(w.cards[0]['p'])

    def test_bad_passport(self):
        for series,guess in [(None,1),('',1),('t',True),('t',1.0)]:
            with self.assertRaises(ValueError):passport(series,guess,800,T)
if __name__=='__main__':unittest.main()
