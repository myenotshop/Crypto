"""HQ-LINK-11-ARCHIVE-QA: hostile re-signed exports, conflicts, interruption. Synthetic only."""
import copy,hashlib,json,os,signal,sqlite3,subprocess,sys,tempfile,threading,unittest
from pathlib import Path
from audit_ledger import audit
from fixture_archive import ingest,read
from mono_gate import Ledger,canonical
from test_mono_gate import B,O,event
CARD={"schema":1,"action":"idea","style":"scalp","reason":"r","needs":"","plan":{"side":"long","trigger":"a","cancel":"b","target":"c","minutes":"15"}}
def sign(p):
    p["sha256"]=hashlib.sha256(canonical({k:p[k] for k in ("summary","records")}).encode()).hexdigest();return p
def pack_of(rows):
    c={k:sum(r["coverage"]==k for r in rows) for k in ("empty","partial","observed_only")}
    return sign({"summary":{"version":1,"mode":"fixture_audit","decisions":len(rows),"verified":len(rows),"quarantined":0,"rejected_attempts":0,"coverage":c,"eligible_for_market_training":0,"errors":[]},"records":rows})
def files(d):return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(d).iterdir()}
class Base(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name);self.path=self.dir/"qa.sqlite";self.t=0
        src=tempfile.TemporaryDirectory();self.addCleanup(src.cleanup);self.src=Path(src.name)/"s.sqlite"
        l=self.l=Ledger(self.src,self.tick);self.addCleanup(l.close)
        s=l.select(B,O,0,"l");a={str(i):l.observe(s,event(i,i*10))["token"] for i in (1,2)}
        l.decide("d",s,B,O,80,2,a,local_id="l",transport="acknowledged",fields=CARD)
        l.decide("p",s,B,O,80,3,a,local_id="l",transport="acknowledged",fields={"action":"pass","reason":"x"})
        self.pack=audit(self.src);self.assertEqual(self.pack["summary"]["quarantined"],0)
    def tick(self):self.t+=1;return self.t
    def rows(self):
        with sqlite3.connect(self.path) as db:return dict(db.execute("SELECT id,body FROM fixture_decisions"))
    def refuse(self,change):
        p=copy.deepcopy(self.pack);change(p);sign(p)
        with self.assertRaises(ValueError):ingest(p,self.path)
        self.assertEqual(files(self.dir),{},"refused import left a file")
class Hostile(Base):
    def cases(self,table):
        for name,f in table.items():
            with self.subTest(name):self.refuse(f)
            for x in self.dir.iterdir():x.unlink()
    def ev(self,**kw):return lambda p:p["records"][0]["observations"][0].update(kw)
    def tk(self,**kw):return lambda p:p["records"][0]["observations"][0]["tick"].update(kw)
    def rec(self,**kw):return lambda p:p["records"][0].update(kw)
    def test_identity(self):
        self.cases({"pair":self.ev(symbol="SOLUSDT"),"stream":self.ev(stream=2),"tab":self.ev(tab="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"),"mode":self.ev(mode="shadow"),"source":self.ev(source="x"),"stream_true":self.ev(stream=True)})
    def test_source(self):
        def both(k,v):
            def f(p):
                r=p["records"][0];r["binding"][k]=v
                for e in r["observations"]:e[k]=v
            return f
        self.cases({"source":both("source","binance-spot"),"tab":both("tab","not-a-uuid"),"stream":both("stream",0),"symbol":both("symbol",None)})
    def test_time(self):
        self.cases({"late":self.tk(received=81),"equal":self.tk(received=80),"negative":self.tk(received=-1),"text":self.tk(received="1"),"bool":self.tk(received=True),"order":self.tk(received=30),"origin_mixed":self.tk(origin=O+1),"no_tick":self.ev(tick=None),"decision_mono":self.rec(decision_mono="80")})
    def test_hidden_protocol(self):
        t="a"*64
        self.cases({"event":self.ev(token=t),"tick":self.tk(server_received=1),"binding":lambda p:p["records"][0]["binding"].update(selection="s"),
            "missing":lambda p:p["records"][1]["missing"][0].update(token=t),"missing_reason":lambda p:p["records"][1]["missing"][0].update(reason="token "+t),
            "summary":lambda p:p["summary"].update(token=t),"fields":lambda p:p["records"][0]["fields"].update(client_acks={"1":t}),
            "legacy_fields":lambda p:p["records"][1]["fields"].update(client_acks={"1":t}),"untracked_null":self.rec(untracked=None)})
    def test_outcome_and_learning(self):
        self.cases({"outcome":self.rec(outcome={"pnl":1}),"learning":self.rec(training_eligible=True),"zero":self.rec(training_eligible=0),
            "fields_outcome":lambda p:p["records"][0]["fields"].update(outcome={"pnl":1}),"fields_learning":lambda p:p["records"][1]["fields"].update(training_eligible=True),
            "event_outcome":self.ev(outcome="win"),"tick_outcome":self.tk(pnl=1),"summary_learning":lambda p:p["summary"].update(training_eligible=2),"eligible_false":lambda p:p["summary"].update(eligible_for_market_training=False)})
    def test_malformed_is_value_error(self):
        self.cases({"binding":self.rec(binding=None),"observation":self.rec(observations=[1]),"no_seq":lambda p:p["records"][0]["observations"][0].pop("seq"),"coverage":self.rec(coverage=[]),"missing":lambda p:p["records"][1].update(missing=[{}])})
    def test_duplicate_json_keys(self):
        f=self.dir/"e.json";f.write_text(canonical(self.pack).replace('"outcome":null','"outcome":{"pnl":1},"outcome":null',1))
        with self.assertRaises(ValueError):read(f)
    def test_unknown_selection_flag(self):
        self.refuse(lambda p:p["records"][1].update(flags=["selection_unknown"],observations=[],missing=[{"seq":i,"reason":"late"} for i in (1,2,3)]))
class Accept(Base):
    def test_twice_without_duplicates(self):
        a,b=ingest(self.pack,self.path),ingest(self.pack,self.path)
        self.assertEqual((a["new"],a["duplicate"],b["new"],b["duplicate"],a["market_training_imported"]),(2,0,0,2,0))
        self.assertEqual(self.rows(),{r["decision_id"]:canonical(r) for r in self.pack["records"]})
        self.assertEqual([p.name for p in self.dir.iterdir()],["qa.sqlite"])
    def test_every_ledger_shape_is_accepted(self):
        l=self.l;s=l.select(B,O,0,"m")
        l.decide("unknown",None,B,O,90,2,local_id="z",transport="pending",fields=None)
        l.observe(s,event(1,10));l.observe(s,event(2,95));l.observe(s,event(3,96),lose_receipt=True)
        l.decide("late",s,B,O,90,4,{"1":"a"*64},local_id="m",transport="degraded",failed_sequences=[2],stream_stopped=True)
        l.decide("over",s,B,O,97,700,local_id="m",transport="acknowledged")
        l.decide("cursor",s,B,O,97,1,local_id="m",transport="acknowledged");l.decide("empty",s,B,O,97,0)
        n=Ledger(self.src,self.tick);n.decide("restart",s,B,O,97,3);n.close()
        p=audit(self.src);self.assertEqual(p["summary"]["errors"],[]);self.assertEqual(ingest(p,self.path)["new"],8)
    def test_real_radar_events(self):
        f=os.environ.get("QA_FEEDS")
        if not f:self.skipTest("QA_FEEDS not supplied")
        n=0
        for name,(b,packet) in json.loads(Path(f).read_text()).items():
            ev=[e for e in packet["events"] if e["stream"]==b["stream"] and b["through"]<e["seq"]<=b["through"]+500]
            if not ev or name=="late_bind":continue
            s=self.l.select(b,ev[0]["tick"]["origin"],0,name);a={str(e["seq"]):self.l.observe(s,e)["token"] for e in ev}
            self.l.decide("r_"+name,s,b,ev[0]["tick"]["origin"],10**9,ev[-1]["seq"],a,local_id=name,transport="acknowledged",fields=CARD);n+=1
        self.assertGreater(n,5);p=audit(self.src);self.assertEqual(p["summary"]["errors"],[]);self.assertEqual(ingest(p,self.path)["new"],n+2)
class Conflict(Base):
    def other(self):
        r=copy.deepcopy(self.pack["records"]);new=copy.deepcopy(r[0]);new["decision_id"]="new";r[1]["fields"]["reason"]="changed"
        return pack_of([new,r[1]])
    def test_partly_new_conflict_is_atomic(self):
        ingest(self.pack,self.path);before=files(self.dir)
        with self.assertRaisesRegex(ValueError,"conflict"):ingest(self.other(),self.path)
        self.assertEqual(files(self.dir),before)
    def test_overlap_without_conflict(self):
        ingest(self.pack,self.path);r=copy.deepcopy(self.pack["records"][0]);r["decision_id"]="new"
        x=ingest(pack_of([self.pack["records"][0],r]),self.path);self.assertEqual((x["new"],x["duplicate"],len(self.rows())),(1,1,3))
    def test_parallel_conflict_has_one_winner(self):
        for i in range(10):
            self.path=self.dir/f"{i}.sqlite";out=[];gate=threading.Barrier(2)
            def run(p):
                gate.wait()
                try:ingest(p,self.path);out.append("ok")
                except Exception as e:out.append(type(e).__name__)
            w=[threading.Thread(target=run,args=(p,)) for p in (self.pack,self.other())]
            for x in w:x.start()
            for x in w:x.join()
            self.assertEqual(sorted(out),["ValueError","ok"]);self.assertEqual(len(self.rows()),2)
class Foreign(Base):
    def untouched(self):
        before=files(self.dir)
        with self.assertRaises(ValueError):ingest(self.pack,self.path)
        self.assertEqual(files(self.dir),before)
    def make(self,sql):
        db=sqlite3.connect(self.path);db.executescript(sql);db.close()
    def test_table(self):self.make("CREATE TABLE market_training(id TEXT)");self.untouched()
    def test_view_only(self):self.make("CREATE VIEW v AS SELECT 1");self.untouched()
    def test_wal(self):
        # A live foreign owner killed with a WAL on disk: opening read-write would checkpoint it.
        subprocess.run([sys.executable,"-c","import sqlite3,sys,os;d=sqlite3.connect(sys.argv[1]);d.execute('PRAGMA journal_mode=WAL');d.execute('CREATE TABLE market(id)');d.commit();os._exit(0)",str(self.path)],check=True)
        self.assertTrue(Path(str(self.path)+"-wal").exists());self.untouched()
    def test_not_sqlite(self):self.path.write_text("notes "*500);self.untouched()
    def test_empty_file(self):self.path.write_bytes(b"");self.untouched()
    def test_archive_with_trigger(self):
        ingest(self.pack,self.path);self.make("CREATE TRIGGER t AFTER INSERT ON fixture_exports BEGIN DELETE FROM fixture_decisions; END")
        r=copy.deepcopy(self.pack["records"][0]);r["decision_id"]="n";self.pack=pack_of([r]);self.untouched()
KILL="""
import json,os,signal,sys,fixture_archive as f
p=json.load(open(sys.argv[1]));f.validate(p);n=0;real=f.canonical;v=f.validate
def ready(x):
    r=v(x)
    def c(o):
        global n;n+=1
        if n>int(sys.argv[3]):os.kill(os.getpid(),signal.SIGKILL)
        return real(o)
    f.canonical=c;return r
f.validate=ready;f.ingest(p,sys.argv[2])
"""
@unittest.skipUnless(hasattr(signal,"SIGKILL"),"POSIX kill")
class Interrupted(Base):
    def big(self):
        r=self.pack["records"][1];out=[]
        for i in range(300):
            x=copy.deepcopy(r);x.update(decision_id=f"b{i}",through=500,observations=[],missing=[{"seq":k,"reason":"missing"} for k in range(1,501)]);out.append(x)
        return pack_of(out)
    def kill(self,p,n):
        f=self.src.parent/"big.json";f.write_text(canonical(p))
        r=subprocess.run([sys.executable,"-B","-c",KILL,str(f),str(self.path),str(n)],cwd=Path(__file__).parent,capture_output=True)
        self.assertEqual(r.returncode,-signal.SIGKILL,r.stderr.decode())
    def test_kill_second_import_with_spilled_pages(self):
        ingest(self.pack,self.path);before=self.rows();size=self.path.stat().st_size;p=self.big();self.kill(p,290)
        self.assertGreater(self.path.stat().st_size,size,"pages were not spilled, test is weak")
        x=ingest(self.pack,self.path);self.assertEqual(x["duplicate"],2);self.assertEqual(self.rows(),before)
        self.assertEqual(ingest(p,self.path)["new"],300)
    def test_kill_first_import(self):
        p=self.big();self.kill(p,290);self.assertEqual(ingest(p,self.path)["new"],300);self.assertEqual(len(self.rows()),300)
if __name__=="__main__":unittest.main()
