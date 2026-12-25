import tempfile, unittest, json, threading, urllib.request, urllib.error
from pathlib import Path
import app
from journal import load
import focus_session as focus

T=1800000000000

class Integrated(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory(); self.addCleanup(self.d.cleanup)
        self.path=Path(self.d.name)/'focus.sqlite'
        self.now=T+100
        self.start()
        self.addCleanup(self.stop)
    def start(self):
        self.s=app.make(self.path,0)
        self.s.journal.clock=lambda:self.now
        self.thread=threading.Thread(target=self.s.serve_forever,daemon=True);self.thread.start()
    def stop(self):
        if self.s:
            self.s.shutdown();self.s.server_close();self.s.journal.close();self.s=None
    def call(self, path, payload, status=200):
        root=f'http://127.0.0.1:{self.s.server_port}'
        req=urllib.request.Request(root+path,json.dumps(payload).encode(),{'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req) as r:
                code,data=r.status,json.loads(r.read())
        except urllib.error.HTTPError as e:
            code,data=e.code,json.loads(e.read())
        self.assertEqual(code,status,data);return data
    def select(self,s='TEST-A'):
        return self.call('/api/focus/select',{'symbol':s})
    def update(self,s):
        return self.call('/api/focus/advance',{'snapshot':s['id']})
    def state(self,s):
        return self.call('/api/focus/state',{'snapshot':s['id']})
    def card(self,s,key='one',**extra):
        body=dict(snapshot=s['id'],symbol=s['symbol'],action='pass',style='scalp',side='',trigger=['',''],
                  cancel=['',''],target=['',''],minutes='',reason='наблюдаю',needs=[],key=key)
        expected=extra.pop('status',200);body.update(extra)
        return self.call('/api/card',body,expected)
    def test_selection_decision_and_later_update(self):
        s=self.select()
        self.now=T+500
        first=self.update(s)
        self.assertEqual(first['quote']['value'],112)
        self.assertEqual([e['status'] for e in first['packet']['events']],['early'])
        self.now=T+800
        self.card(s)
        before=self.state(s)['cards'][0]
        self.assertEqual(before['confirmation']['value'],112)
        self.assertIsNotNone(before['prior_feed'])
        self.assertEqual([e['status'] for e in before['report']['timeline']],['early'])
        self.now=T+1000
        following=self.update(s)
        self.assertEqual([e['status'] for e in following['packet']['events']],['early','cancelled'])
        self.assertEqual(following['cards'][0],before)
        self.stop();self.start()
        self.assertEqual(self.state(s),following)
        self.card(s) # exact retry still yields original
        self.assertEqual(self.state(s),following)
        p=Path(self.d.name)/'export.jsonl'
        j=self.s.journal;rows=load(p,j.export(p))
        snap=next(r for r in rows if r['id']==s['id'])
        self.assertEqual(focus.cards(rows,snap),following['cards'])
        self.assertFalse(any(r['kind'] in ('fact','attempt','model','protection') for r in rows))
    def test_no_predecision_packet(self):
        s=self.select();self.now=T+300;self.card(s)
        self.now=T+500;self.update(s)
        c=self.state(s)['cards'][0]
        self.assertIsNone(c['confirmation']);self.assertIsNone(c['prior_feed'])
        self.assertEqual(c['report']['timeline'],[])
    def test_same_ms_not_available(self):
        s=self.select()
        self.now=T+500;self.update(s);self.card(s)
        c=self.state(s)['cards'][0]
        self.assertIsNone(c['confirmation']);self.assertIsNone(c['prior_feed'])
        self.assertTrue(c['report']['order_uncertain']);self.assertEqual(c['report']['coverage'],'partial')
    def test_pair_switch_same_pair_reselect(self):
        a=self.select();self.now+=10;b=self.select('TEST-B');self.now+=10;a2=self.select()
        self.assertEqual(len({s['binding']['tab'] for s in (a,b,a2)}),3)
        self.card(a,symbol='TEST-B',status=400)
        self.now=T+500;self.update(b);self.now+=10;self.card(a)
        self.assertIsNone(self.state(a)['cards'][0]['confirmation'])
        self.assertEqual(self.state(b)['quote']['value'],88)
        self.assertEqual(self.state(a2)['packet']['through'],0)
    def test_reject_posted_quote_or_packet(self):
        s=self.select();self.now=T+200
        self.card(s,confirmation={'value':999},packet={'events':[1]})
        self.assertIsNone(self.state(s)['cards'][0]['confirmation'])
        self.call('/api/reveal',{'snapshot':s['id']},400)
    def test_future_and_no_fresh_minute(self):
        s=self.select();self.call('/api/focus/advance',{'snapshot':s['id']},400)
        self.now=T+60000
        self.call('/api/focus/advance',{'snapshot':s['id']},400)
    def test_wrong_pair_and_external_origin(self):
        self.call('/api/focus/select',{'symbol':'BTCUSDT'},400)
        s=self.select()
        self.call('/api/focus/advance',{'snapshot':'bogus'},400)
        self.assertEqual(len(self.call('/api/focus/sessions',{})),1)
    def test_forged_feed_rejected(self):
        import copy
        s=self.select();self.now=T+500;self.update(s)
        j=self.s.journal
        row=next(r for r in j.rows() if r["kind"]=="focus_feed")
        row={k:v for k,v in row.items() if not k.startswith("_")}
        forged=copy.deepcopy(row);forged["id"]+=":forged"
        forged["packet"]["events"][0]["symbol"]="TEST-B"
        with self.assertRaises(ValueError):j.add(forged)
        forged=copy.deepcopy(row);forged["id"]+=":late"
        forged["ticks"][0]["local"]+=1
        with self.assertRaises(ValueError):j.add(forged)
    def test_late_durable_write(self):
        s=self.select();self.now=T+500;self.update(s)
        # Simulated delayed disk commit is not evidence available at decision.
        rows=self.s.journal.rows()
        snap=next(r for r in rows if r['id']==s['id'])
        feed=next(r for r in rows if r['kind']=='focus_feed')
        feed['_recorded_ms']=T+850
        card={'at_ms':T+800,'_seq':feed['_seq']+1}
        self.assertEqual(focus.prefix(rows,snap,card),[])
if __name__=='__main__':unittest.main()
