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
            html=r.read().decode();self.assertIn("installFocus('fixture',observer)",html);self.assertIn('bridge_form.js',html)
