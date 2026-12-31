import ast,hashlib,json,os,sqlite3,subprocess,sys,tempfile,threading,unittest,urllib.error,urllib.request
from pathlib import Path
from unittest import mock
import attempt_ledger as al
from audit_ledger import audit
from integration_app import make
from mono_gate import canonical
from test_mono_gate import B,O,event
HERE=Path(__file__).parent
CANARY="СЕКРЕТ-канарейка sk-leak"
BAD={"schema":1,"action":"idea","style":"scalp","reason":CANARY,"needs":CANARY,"plan":None}
PLAN={"side":"long","trigger":CANARY,"cancel":"c","target":"t","minutes":"15"}
PASS={"schema":1,"action":"pass","style":"scalp","reason":CANARY,"needs":"","plan":None}

class Attempts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/"a.sqlite"
        self.s=make(self.path,HERE);self.db=self.s.ledger.db
        t=threading.Thread(target=self.s.serve_forever,daemon=True);t.start()
        self.addCleanup(lambda:(self.s.shutdown(),self.s.server_close(),t.join(),self.s.ledger.close()))
        self.base=dict(localId="l",binding=B,origin=O,mono=0);self.sid=self.post("select",self.base)[1]["selection"]
    def post(self,kind,p):
        r=urllib.request.Request(f"http://127.0.0.1:{self.s.server_port}/api/bridge/{kind}",json.dumps(p).encode(),{"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(r,timeout=5) as x:return x.status,json.load(x)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def decide(self,rid,fields,**kw):
        return self.post("decide",self.base|dict(selection=self.sid,requestId=rid,through=0,mono=80,client_acks={},transport="acknowledged",failedSequences=[],fields=fields)|kw)
    def sql(self,q,*a):
        with self.s.ledger.lock,self.db:self.db.execute(q,a)
    def four(self):
        """Two refusals, exact repeat of the first, corrected decision, pass."""
        first=self.decide("r1",BAD);self.assertEqual(first[0],409)
        self.assertEqual(self.decide("r2",PASS|{"reason":"  "})[0],409)
        self.assertEqual(self.decide("r1",BAD),first)
        _,a=self.post("observe",dict(localId="l",selection=self.sid,event=event(1,20)));self.token=a["token"]
        self.assertEqual(self.decide("c1",BAD|{"plan":PLAN},through=1,client_acks={"1":self.token})[0],200)
        self.assertEqual(self.decide("p1",PASS)[0],200)
    def rows(self):
        r=al.collect(self.path);return r["summary"],{x["id"]:x for x in r["attempts"]}
    def test_four_unique_attempts(self):
        self.four();s,r=self.rows()
        self.assertEqual((s["unique_attempts"],s["saved"],s["rejected"],s["saved_passes"],s["complete"]),(4,2,2,1,True))
        self.assertEqual({k:(x["status"],x["symbol"],x["action"],x["requested_action"],x["rejection_category"]) for k,x in r.items()},
            {"r1":("rejected",B["symbol"],None,"idea","card"),"r2":("rejected",B["symbol"],None,"pass","card"),
             "c1":("saved",B["symbol"],"idea",None,None),"p1":("saved",B["symbol"],"pass",None,None)})
        self.assertTrue(all(x["outcome"] is None and x["training_eligible"] is False for x in r.values()))
        self.assertEqual(s["linked_corrections"],0)  # no explicit root on this legacy request
        self.assertTrue(all(x["correction_of_ref"] is None for x in r.values()))
    def test_counts_match_source_and_audit(self):
        self.four();s,_=self.rows();a=audit(self.path)["summary"]
        for t in al.MAIN:self.assertEqual(s["tables"][t]["rows"],self.db.execute(f"SELECT count(*) FROM {t}").fetchone()[0])
        self.assertEqual((s["saved"],s["rejected"]),(a["decisions"],a["rejected_attempts"]))
    def test_repeat_read_writes_nothing(self):
        self.four();look=lambda:(sorted(os.listdir(self.tmp.name)),hashlib.sha256(self.path.read_bytes()).digest(),self.path.stat().st_mtime_ns)
        old=look();first=al.collect(self.path);self.assertEqual(first,al.collect(self.path));self.assertEqual(old,look())
        with self.assertRaises(FileNotFoundError):al.collect(self.path.with_name("none.sqlite"))
        self.assertEqual(old,look())
    def test_no_leak(self):
        self.four();self.sql("INSERT INTO rejected_decisions VALUES(?,?,?)",CANARY,CANARY,CANARY)
        self.sql("INSERT INTO rejected_decisions VALUES(?,?,?)",self.token,"{}",self.token)
        self.sql("UPDATE rejected_decisions SET error=? WHERE id='r1'",CANARY)
        out=canonical(al.collect(self.path));_,r=self.rows()
        for x in (CANARY,"канарейка","sk-leak",self.token,self.sid,B["tab"],"client_acks","origin","Причина"):self.assertNotIn(x,out)
        self.assertEqual(r["r1"]["rejection_category"],"unrecognized");self.assertEqual(len(al.collect(self.path)["attempts"]),6)
    def test_python_error_text_not_copied(self):
        self.four();raw=self.db.execute("SELECT request FROM decisions WHERE id='p1'").fetchone()[0]
        self.sql("UPDATE decisions SET request=? WHERE id='p1'",raw.replace('"client_acks":{}','"client_acks":{"sk-leak":"x"}'))
        self.assertNotIn("sk-leak",canonical(al.collect(self.path)));self.assertEqual(self.rows()[1]["p1"]["issue"],"unreadable")
    def test_id_in_both_tables(self):
        self.four();self.sql("INSERT INTO rejected_decisions SELECT 'p1',request,error FROM rejected_decisions WHERE id='r2'")
        s,r=self.rows();x=r["p1"]
        self.assertEqual((s["unique_attempts"],s["id_conflicts"],s["saved"],s["rejected"],s["saved_passes"],s["complete"]),(4,1,1,2,0,False))
        self.assertEqual((x["status"],x["issue"],x["symbol"],x["action"],x["rejection_category"]),("id_conflict","id_in_both_tables",None,None,None))
    def test_damaged_rows_stay_listed(self):
        self.four();cases=[("rejected_decisions","r1","request",v) for v in ("{",b"\xff","[]",'{"a": 1}',"["*200000,"{}")]
        cases+=[("decisions","p1",c,v) for c in ("request","result") for v in ("{",b"\xff","[]","{}","["*200000)]
        for table,rid,column,value in cases:
            with self.subTest(table=table,column=column,value=value[:9]):
                old=self.db.execute(f"SELECT {column} FROM {table} WHERE id=?",(rid,)).fetchone()[0]
                self.sql(f"UPDATE {table} SET {column}=? WHERE id=?",value,rid);s,r=self.rows()
                self.assertEqual((s["unique_attempts"],s["with_issue"],s["complete"]),(4,1,False))
                self.assertEqual([r[rid][k] for k in ("symbol","action","requested_action")],[None]*3);self.assertIsNotNone(r[rid]["issue"])
                self.sql(f"UPDATE {table} SET {column}=? WHERE id=?",old,rid)
        self.assertTrue(self.rows()[0]["complete"])
    def test_edited_result_and_moved_request(self):
        self.four();raw=self.db.execute("SELECT result FROM decisions WHERE id='p1'").fetchone()[0]
        self.sql("UPDATE decisions SET result=? WHERE id='p1'",raw.replace('"action":"pass"','"action":"idea"'))
        self.sql("UPDATE rejected_decisions SET id='moved' WHERE id='r1'");s,r=self.rows()
        self.assertEqual((r["p1"]["issue"],r["moved"]["issue"],s["saved_passes"]),("frozen_request_mismatch","id_mismatch",0))
    def test_null_and_blob_ids_are_separate_rows(self):
        self.four()
        for x in (None,None,b"r1"):self.sql("INSERT INTO rejected_decisions VALUES(?,'{}','x')",x)
        a=al.collect(self.path)["attempts"];self.assertEqual((len(a),len({x["ref"] for x in a})),(7,7))
        self.assertEqual(sum(x["issue"]=="id_format" for x in a),3)
    def test_old_base_without_table(self):
        self.four();self.sql("DROP TABLE rejected_decisions");s,_=self.rows()
        self.assertEqual((s["tables"]["rejected_decisions"],s["complete"],s["unique_attempts"]),({"state":"missing","rows":None},False,2))
        self.sql("CREATE TABLE rejected_decisions(id TEXT PRIMARY KEY,why TEXT)");s,_=self.rows()
        self.assertEqual(s["tables"]["rejected_decisions"]["state"],"unknown_schema")
        self.sql("DROP TABLE receipts");s,r=self.rows()
        self.assertEqual((s["support_missing"],r["p1"]["issue"]),(["receipts"],"support_table_missing"))
        self.sql("DROP TABLE decisions");s,_=self.rows();self.assertEqual((s["tables"]["decisions"]["state"],s["unique_attempts"]),("missing",0))
    def test_pair_of_refusal_needs_saved_choice(self):
        other=B|{"symbol":"OTHERUSDT"}
        self.assertEqual(self.decide("foreign",PASS,binding=other)[0],409)
        self.assertEqual(self.decide("early",BAD,selection=None,localId="never",transport="pending")[0],409)
        self.assertEqual(self.decide("pending",PASS,selection=None,localId="never",transport="pending")[0],200)
        _,r=self.rows();self.assertEqual({k:(x["symbol"],x["symbol_state"]) for k,x in r.items()},
            {"foreign":(None,"contradicted"),"early":(None,"unconfirmed"),"pending":(B["symbol"],"recorded")})
        self.assertEqual(r["foreign"]["rejection_category"],"selection")
    def test_writer_cannot_split_the_snapshot(self):
        self.four();real=al.audit_record;tried=[]
        def during(*a,**kw):
            w=sqlite3.connect(self.path,timeout=0)
            try:
                with w:w.execute("INSERT INTO rejected_decisions VALUES('late','{}','x')")
            except sqlite3.OperationalError as e:tried.append(str(e))
            finally:w.close()
            return real(*a,**kw)
        with mock.patch.object(al,"audit_record",during):s=al.collect(self.path)["summary"]
        self.assertEqual((s["unique_attempts"],tried),(4,["database is locked"]*2))
    def test_wal_and_foreign_files_refused(self):
        p=Path(self.tmp.name)/"w.sqlite";d=sqlite3.connect(p);d.execute("PRAGMA journal_mode=WAL");d.execute("CREATE TABLE x(a)");d.close()
        old=sorted(os.listdir(self.tmp.name))
        with self.assertRaisesRegex(ValueError,"wal_not_supported"):al.collect(p)
        self.assertEqual(old,sorted(os.listdir(self.tmp.name)));p.write_text("no")
        with self.assertRaisesRegex(ValueError,"not_sqlite"):al.collect(p)
    def test_cli_exit_codes(self):
        self.four();run=lambda p:subprocess.run([sys.executable,"-B",HERE/"attempt_ledger.py",p],capture_output=True)
        x=run(self.path);self.assertEqual((x.returncode,json.loads(x.stdout)),(0,al.collect(self.path)))
        self.sql("UPDATE rejected_decisions SET request='{' WHERE id='r1'");self.assertEqual(run(self.path).returncode,2)
        x=run(self.path.with_name("none"));self.assertEqual((x.returncode,x.stderr),(1,b""))
    def test_every_refusal_text_of_the_base_has_a_category(self):
        """New need() text in the refusal path must be classified on purpose."""
        texts=set()
        for file,names in {"integration_app.py":{"validate_card"},"mono_gate.py":{"decide","_store_decision","_selection","identity"},"link_m1.py":{"binding_source"}}.items():
            for f in ast.walk(ast.parse((HERE/file).read_text(encoding="utf-8"))):
                if isinstance(f,ast.FunctionDef) and f.name in names:
                    texts|={c.args[1].value for c in ast.walk(f) if isinstance(c,ast.Call) and getattr(c.func,"id","")=="need"}
        self.assertGreater(len(texts),20);self.assertEqual(texts-set(al.CATEGORY),{"Ключ занят другим решением"})  # never stored as refusal

if __name__=="__main__":unittest.main()
