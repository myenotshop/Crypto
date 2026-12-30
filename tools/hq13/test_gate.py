import unittest
from gate import *
from risk import dual,reserve,_diagnostic,dd
from dataclasses import replace
from test_listing_radar import change,MID,D

class G(unittest.TestCase):
    def test_history_and_future(self):
        rows=stream('rise')
        t,a,b=rows[-31]
        for n in (-1,0,1):
            same=snapshot(rows+[(t,T+n,b)])
            self.assertEqual(same['radar']['verdict'],'UNKNOWN' if n<=0 else 'REPEAT')
        self.assertEqual(snapshot(rows[1:])['radar']['verdict'],'UNKNOWN')
        with self.assertRaises(ValueError):snapshot(rows+[(t,t,b)])
    def test_roster_time(self):
        m=MID
        plan=replace(PLAN,moments=(m,))
        for dt in (0,1):
            msg=change(1,'delist',D,m.at_ms,m.at_ms+dt)
            names,seal=lr.before(plan,lr.pin(plan),m.snapshot,[] if dt else [msg])
            self.assertEqual(D in names,dt==1)
            self.assertTrue(seal)
    def test_lag(self):
        rows=delays()
        self.assertEqual([sum(x['verdict']=='UNKNOWN' for x in rows if x['wait']==w)
                          for w in (0,1,500)],[5,4,1])
    def test_incomplete(self):
        p=dict(take=True,why='eligible',t=T,price=10000,expiry=T+1,stop=9970)
        path=[10000]*5
        for args in (dict(limit=None),dict(limit=True),dict(limit=43),dict(when=T+2),dict(quote=9999)):
            self.assertFalse(_diagnostic(p,path,7,**args)['filled'])
        self.assertEqual(_diagnostic(p,path,7,limit=44)['net'],-14)
        for args in [dict(path=[10000,None,10000,10000,10000]),dict(path=path,exit_ok=False)]:
            r=_diagnostic(p,fee=7,**args)
            self.assertEqual((r['net'],r['dd'],r['allow_new']),(None,None,False))
    def test_gap(self):
        p=dict(take=True,why='eligible',t=T,price=10000,expiry=T+1,stop=9970)
        r=_diagnostic(p,[10020,9930,None,None,None],7)
        self.assertEqual((r['net'],r['dd'],r['exit_minute']),(-84,97,2))
        self.assertEqual(dd([100,80,110,70,100]),40)
    def test_credit(self):
        self.assertEqual(len(dual()['tied']),2)
        self.assertEqual(reserve()[-1]['free'],20086)
if __name__=='__main__':unittest.main()
