import json,tempfile,unittest,threading
from pathlib import Path
from mono_gate import Ledger
from link_m1 import SOURCE

B=dict(source=SOURCE,mode='fixture',tab='aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee',stream=1,through=0,symbol='STRKUSDT')
O=1800000000000
def event(seq,mono,wall=None,**kw):
    return dict({k:v for k,v in B.items() if k!='through'},seq=seq,
        tick=dict(origin=O,received=mono,local=O+mono if wall is None else wall),**kw)
class Test(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory();self.addCleanup(self.d.cleanup)
        self.path=Path(self.d.name)/'clock.sqlite';self.now=100
        self.l=Ledger(self.path,lambda:self.now,require_client_ack=False);self.addCleanup(lambda:self.l.close())
        self.sid=self.l.select(B,O,0)
    def observe(self,seq,mono,at,**kw):
        self.now=at
        return self.l.observe(self.sid,event(seq,mono),**kw)
    def decide(self,through,mono,at,key='d'):
        self.now=at
        return self.l.decide(key,self.sid,B,O,mono,through)
    def test_independent_monotonic_clocks(self):
        self.now=200;self.l.observe(self.sid,event(1,20,wall=O+50000))
        self.now=300;self.l.observe(self.sid,event(2,30,wall=O-100000))
        r=self.decide(2,40,400)
        self.assertEqual([x['seq'] for x in r['evidence']],[1,2])
        self.assertEqual(r['coverage'],'observed_only')
    def test_browser_late(self):
        self.observe(1,90,200);r=self.decide(1,80,400)
        self.assertEqual(r['missing'],[dict(seq=1,reason='late')])
    def test_equal_browser(self):
        self.observe(1,80,200);self.assertEqual(self.decide(1,80,400)['missing'][0]['reason'],'equal_time')
    def test_equal_server(self):
        self.observe(1,20,200);self.assertEqual(self.decide(1,80,200)['missing'][0]['reason'],'equal_time')
    def test_uncommitted_at_decision(self):
        # Server ingress earlier than write completion, browser timestamp favorable.
        stamps=iter([200,500,350])
        self.l.clock=lambda:next(stamps)
        self.l.observe(self.sid,event(1,20))
        r=self.l.decide('d',self.sid,B,O,80,1)
        self.assertEqual(r['missing'][0]['reason'],'late')
    def test_actual_lock_queue(self):
        # Observer holds the real lock. Decision ingress is measured before it waits.
        waiting=threading.Event();entered=threading.Event();release=threading.Event()
        stamps={"writer":0}
        def clock():
            name=threading.current_thread().name
            if name=="writer":
                stamps["writer"]+=1
                if stamps["writer"]==1:return 200
                waiting.set()
                if not release.wait(2):raise RuntimeError("timeout")
                return 400
            if name=="decision":
                entered.set();return 300
            return 100
        self.l.clock=clock;out=[];errors=[]
        def run(fn):
            try:out.append(fn())
            except Exception as exc:errors.append(exc)
        w=threading.Thread(name="writer",target=lambda:run(lambda:self.l.observe(self.sid,event(1,20))))
        q=threading.Thread(name="decision",target=lambda:run(lambda:self.l.decide("q",self.sid,B,O,80,1)))
        w.start();self.assertTrue(waiting.wait(2));q.start()
        self.assertTrue(entered.wait(2));release.set();w.join(2);q.join(2)
        self.assertFalse(w.is_alive() or q.is_alive());self.assertFalse(errors)
        r=next(x for x in out if "evidence" in x)
        self.assertEqual(r["missing"],[dict(seq=1,reason="late")])

    def test_real_radar_packet_if_available(self):
        import os
        path=os.environ.get("QA_FEEDS")
        if not path:self.skipTest("QA_FEEDS not supplied")
        binding,packet=json.loads(Path(path).read_text())["normal"]
        a=self.l.select(binding,packet["events"][0]["tick"]["origin"],0)
        self.now=200
        for e in packet["events"]:
            self.l.observe(a,e)
        self.now=400
        r=self.l.decide("real",a,binding,packet["events"][0]["tick"]["origin"],60100,packet["through"])
        self.assertEqual([x["event"]["status"] for x in r["evidence"]],["early","cancelled"])

    def test_crash_between_payload_and_proof(self):
        self.observe(1,20,200,lose_receipt=True)
        self.assertIsNone(self.observe(1,20,300)['committed'])
        self.assertEqual(self.decide(1,80,400)['missing'][0]['reason'],'durability_unknown')
    def test_exact_retry_and_conflict(self):
        self.observe(1,20,200)
        retry=self.observe(1,20,300);self.assertTrue(retry['duplicate']);self.assertEqual(retry['committed'],200)
        with self.assertRaises(ValueError):self.observe(1,21,310)
    def test_gap_never_as_complete(self):
        self.observe(2,20,200)
        r=self.decide(2,80,400)
        self.assertEqual(r['coverage'],'partial');self.assertEqual(r['missing'][0]['seq'],1)
    def test_late_observation_never_rewrites_decision(self):
        before=self.decide(1,80,400)
        self.observe(1,20,500)
        self.assertEqual(self.decide(1,80,600),before)
        with self.assertRaises(ValueError):self.decide(2,80,600)
    def test_restart_new_decision_unknown_old_decision_fixed(self):
        self.observe(1,20,200);before=self.decide(1,80,300)
        self.l.close();self.l=Ledger(self.path,lambda:self.now,require_client_ack=False)
        self.assertEqual(self.decide(1,80,10),before)
        self.assertEqual(self.decide(1,90,20,'d2')['missing'][0]['reason'],'server_restart')
    def test_tab_stream_and_origin(self):
        self.now=200
        for field,value in [('symbol','SOLUSDT'),('stream',2),('tab','bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb')]:
            e=event(1,20);e[field]=value
            with self.assertRaises(ValueError):self.l.observe(self.sid,e)
        with self.assertRaises(ValueError):self.l.decide('d',self.sid,B,O+1,80,1)
    def test_transport_reordering_and_inconsistent_cursor(self):
        self.observe(2,30,200)
        self.observe(1,20,300)
        with self.assertRaises(ValueError):self.observe(3,10,310)
        r=self.decide(1,80,400)
        self.assertEqual(r["coverage"],"partial")
        self.assertEqual(r["missing"],[dict(seq=2,reason="cursor_conflict")])
    def test_empty_and_window_bound(self):
        self.assertEqual(self.decide(0,80,400)['coverage'],'empty')
        r=self.decide(501,80,400,'d2')
        self.assertEqual((r['coverage'],r['flags'],r['untracked'],len(r['missing'])),('partial',['window_overflow'],{'from':501,'to':501},500))
        with self.assertRaises(ValueError):self.decide(-1,80,400,'d3')
    def test_clock_regression_not_repaired_by_retry(self):
        stamps=iter([300,200]);self.l.clock=lambda:next(stamps)
        with self.assertRaises(ValueError):self.l.observe(self.sid,event(1,20))
        self.l.clock=lambda:400
        self.assertIsNone(self.l.observe(self.sid,event(1,20))['committed'])
if __name__=='__main__':unittest.main()
