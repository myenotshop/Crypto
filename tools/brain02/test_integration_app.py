import os,tempfile,threading,unittest,json,urllib.request,urllib.error
from pathlib import Path
from integration_app import make
from test_mono_gate import B,O,event
class Integration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.s=make(Path(self.tmp.name)/'test.sqlite',Path(os.environ.get('RADAR_FIXTURE',str(Path(__file__).resolve().parents[2]/'screener/radar'))))
        self.thread=threading.Thread(target=self.s.serve_forever,daemon=True);self.thread.start()
        self.addCleanup(self.finish);self.url=f'http://127.0.0.1:{self.s.server_port}'
        self.p=dict(localId='l',binding=B,origin=O,mono=0)
    def finish(self):self.s.shutdown();self.s.server_close();self.thread.join();self.s.ledger.close()
    def post(self,kind,p,headers=None):
        req=urllib.request.Request(self.url+'/api/bridge/'+kind,data=json.dumps(p).encode(),headers={'Content-Type':'application/json',**(headers or {})})
        try:
            with urllib.request.urlopen(req,timeout=3) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def choose(self):return self.post('select',self.p)[1]['selection']
    def decide(self,selection=None,**kw):
        return self.post('decide',dict(self.p,selection=selection,requestId='d',through=0,mono=80,client_acks={},transport='pending' if selection is None else 'acknowledged',failedSequences=[],fields={'action':'pass','reason':'before ack'},**{})|kw)
    def test_pending_choice_saved_and_not_rewritten(self):
        status,d=self.decide();self.assertEqual(status,200);self.assertEqual(d['flags'],['selection_unknown'])
        s=self.choose();self.assertEqual(self.decide()[1],d)
        self.assertEqual(self.decide(s)[0],409)
        self.assertEqual(self.decide(fields={'action':'idea'})[0],409)
        with urllib.request.urlopen(self.url+'/api/bridge/history') as r:self.assertEqual(json.load(r),[d])
    def test_select_retry_idempotent_and_conflict(self):
        x=self.choose();self.assertEqual(self.choose(),x)
        self.assertEqual(self.post('select',self.p|{'mono':5})[0],409)
    def test_saved_fields_and_receipt(self):
        s=self.choose()
        status,a=self.post('observe',{'localId':'l','selection':s,'event':event(1,20)})
        self.assertEqual(status,200)
        code,d=self.decide(s,through=1,client_acks={'1':a['token']})
        self.assertEqual(code,200);self.assertEqual(d['coverage'],'observed_only');self.assertEqual(d['fields']['action'],'pass')
        self.assertEqual(self.decide(s,through=1,client_acks={'1':a['token']},fields={'action':'idea'})[0],409)
    def test_foreign_local_id_and_live_rejected(self):
        s=self.choose()
        self.assertEqual(self.post('observe',{'localId':'different','selection':s,'event':event(1,20)})[0],409)
        self.assertEqual(self.post('select',self.p|{'binding':B|{'mode':'shadow'}})[0],409)
        self.assertEqual(self.post('select',self.p,{'Origin':'https://bad.test'})[0],403)
    def test_restart_empty_is_partial(self):
        s=self.choose();self.s.ledger.epoch='new'
        status,d=self.decide(s);self.assertEqual(status,200);self.assertEqual(d['coverage'],'partial');self.assertIn('server_restart',d['flags'])
    def test_degraded_transport_saved(self):
        s=self.choose();status,d=self.decide(s,transport='degraded')
        self.assertEqual(status,200);self.assertIn('transport_incomplete',d['flags'])
    def test_actual_radar_served_fixture_csp(self):
        with urllib.request.urlopen(self.url) as r:
            self.assertIn("connect-src 'self'",r.headers['Content-Security-Policy'])
            self.assertIn("form-action 'none'",r.headers['Content-Security-Policy'])
            html=r.read().decode();self.assertIn("installFocus('fixture',observer,fixtureFeed)",html);self.assertIn('bridge_form.js',html)
            self.assertIn('<main id="fixtureRoot" hidden inert>',html)
            self.assertIn('Учебный стенд · синтетика',html.split('<script')[0])
    def test_stopped_stream_and_unknown_selection_count(self):
        status,d=self.decide(through=2,streamStopped=True)
        self.assertEqual(status,200);self.assertEqual(d["flags"],["selection_unknown","stream_stopped"])
        self.assertEqual(d["missing"],[{"seq":1,"reason":"selection_unknown"},{"seq":2,"reason":"selection_unknown"}])
        self.assertEqual(self.decide(through=2,streamStopped=True)[1],d)
    def test_stopped_stream_with_eligible_evidence(self):
        s=self.choose()
        status,a=self.post('observe',{'localId':'l','selection':s,'event':event(1,20)})
        status,d=self.decide(s,through=1,client_acks={'1':a["token"]},streamStopped=True)
        self.assertEqual(status,200);self.assertEqual(d["coverage"],"partial")
        self.assertEqual(len(d["evidence"]),1);self.assertIn("stream_stopped",d["flags"])
    def test_terminal_rejection_persists_and_cannot_be_reused(self):
        s=self.choose();bad={"schema":1,"action":"idea","style":"scalp","reason":"x","needs":"","plan":None}
        status,r=self.decide(s,fields=bad)
        self.assertEqual(status,409);self.assertTrue(r["rejected"]);self.assertEqual(r["requestId"],"d")
        self.assertEqual(self.decide(s,fields=bad),(status,r))
        good=bad|{"plan":{"side":"long","trigger":"test","cancel":"test","target":"test","minutes":"15"}}
        self.assertEqual(self.decide(s,fields=good)[0],409)
        status,result=self.decide(s,fields=good,requestId="new");self.assertEqual(status,200);self.assertEqual(result["fields"],good)
        with self.s.ledger.lock:
            self.assertEqual(self.s.ledger.db.execute("SELECT count(*) FROM rejected_decisions").fetchone()[0],1)
            self.assertEqual(self.s.ledger.db.execute("SELECT count(*) FROM decisions").fetchone()[0],1)
    def test_conflict_existing_success_is_not_terminal(self):
        s=self.choose();self.assertEqual(self.decide(s)[0],200)
        status,e=self.decide(s,fields={"action":"unknown"})
        self.assertEqual(status,409);self.assertFalse(e.get("rejected",False))
    def test_count_and_external_link_removal(self):
        s=self.choose()
        for i in range(101):self.assertEqual(self.decide(s,requestId="d-"+str(i))[0],200)
        with urllib.request.urlopen(self.url+'/api/bridge/history?with_count=1') as r:
            d=json.load(r);self.assertEqual(d["total"],101);self.assertEqual(len(d["rows"]),100)
        with urllib.request.urlopen(self.url) as r:
            html=r.read().decode()
            for marker in ('digash.live','data-fixture-ticker=', 'enot-radar-', 'enot-paper-', 'Запустить радар'):
                self.assertNotIn(marker,html)
