import tempfile,unittest
from pathlib import Path
from mono_gate import Ledger
from test_mono_gate import B,O,event

class ReceiptTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.now=100
        self.l=Ledger(Path(d.name)/'db.sqlite',lambda:self.now);self.addCleanup(self.l.close)
        self.sid=self.l.select(B,O,0)
    def write(self,n=1,t=20,**kw):
        self.now+=100
        return self.l.observe(self.sid,event(n,t),**kw)
    def decision(self,acks=None,key='d',through=1):
        self.now+=100
        return self.l.decide(key,self.sid,B,O,80,through,acks)
    def test_commit_before_server_ingress_but_no_browser_ack(self):
        ack=self.write()
        result=self.decision()
        self.assertEqual(result['missing'],[dict(seq=1,reason='client_ack_unknown')])
        self.assertEqual(self.decision(),result)
        with self.assertRaises(ValueError):self.decision({'1':ack['token']})
    def test_receipt_in_frozen_click(self):
        ack=self.write()
        result=self.decision({'1':ack['token']})
        self.assertEqual(result['coverage'],'observed_only')
        self.assertEqual([x['seq'] for x in result['evidence']],[1])
    def test_other_event_token(self):
        a=self.write();self.write(2,30)
        result=self.decision({'2':a['token']},through=2)
        self.assertEqual(result['missing'],[dict(seq=1,reason='client_ack_unknown'),dict(seq=2,reason='client_ack_invalid')])
    def test_old_retry_same_token(self):
        first=self.write();retry=self.write()
        self.assertEqual(retry['token'],first['token'])
    def test_lost_receipt_and_retry(self):
        first=self.write(lose_receipt=True);retry=self.write()
        self.assertIsNone(first['token']);self.assertIsNone(retry['token'])
        self.assertEqual(self.decision()['missing'][0]['reason'],'durability_unknown')
    def test_ack_validation(self):
        for v in [{'1':'bad'},{'01':'a'*64},{'2':'b'*64},[],{'９':'a'*64}]:
            with self.assertRaises(ValueError):self.decision(v)
    def test_missing_late_never_rewrites(self):
        d=self.decision();a=self.write()
        self.assertEqual(self.decision(),d)
        self.assertEqual(self.decision({'1':a['token']},key='next')['coverage'],'observed_only')
    def test_other_selection_token(self):
        a=self.write()
        other=self.l.select(B,O,0)
        self.now+=100;self.l.observe(other,event(1,20))
        self.now+=100;r=self.l.decide('other',other,B,O,80,1,{'1':a['token']})
        self.assertEqual(r['missing'][0]['reason'],'client_ack_invalid')
