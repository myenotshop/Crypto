import unittest
from dataclasses import replace
from guard import Envelope,check
from gate import T,M,A

PARAM=dict(symbol=A,price=10000,at=T,end=T+5*M,fee=7,budget=100,free=15000,reserved=0)
G=Envelope(A,T-10,T+5*M,9914,1,'fixture/guarantee',T)

class Budget(unittest.TestCase):
    def test_budget(self):
        self.assertEqual(check(**PARAM),dict(fits=False,loss=10014,reason='loss_bound'))
        for floor,ok in [(9850,False),(9913,False),(9914,True),(9915,True)]:
            self.assertIs(check(**PARAM,evidence=replace(G,floor=floor))['fits'],ok)
    def test_bad_source(self):
        for kw in [dict(through=T+5*M-1),dict(available=T+1),dict(size=True),dict(size=0),
                   dict(symbol='TEST-A#2'),dict(source='stop'),dict(source='last_price')]:
            self.assertEqual(check(**PARAM,evidence=replace(G,**kw))['reason'],'unusable_evidence')
    def test_reserve(self):
        self.assertTrue(check(**dict(PARAM,reserved=4993),evidence=G)['fits'])
        self.assertFalse(check(**dict(PARAM,reserved=4994),evidence=G)['fits'])
        for k in PARAM:
            self.assertFalse(check(**dict(PARAM,**{k:None}),evidence=G)['fits'])
    def test_forged(self):
        import json
        from admission import registered,inspect
        data=json.loads(registered())
        name='0-quiet'
        p=data[name]['plans']['H']
        for fake in [dict(p,take=True),dict(p,take=True,why='eligible'),dict(p,take=0)]:
            self.assertEqual(inspect(name,'H',fake),dict(allow=False,reason='plan_mismatch'))
        p=data['0-rise']['plans']['H']
        for n in [44,100,10014,None]:
            x=inspect('0-rise','H',p,budget=n)
            self.assertFalse(x['allow'])
            self.assertEqual(x['reason'],('unknown_terms' if n is None else 'loss_bound' if n<10014 else 'negative_control'))
if __name__=='__main__':unittest.main()
