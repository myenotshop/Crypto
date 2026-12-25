import tempfile,unittest,sqlite3,copy,hashlib
from pathlib import Path
from fixture_archive import ingest
from mono_gate import canonical,Ledger
from audit_ledger import audit
from test_mono_gate import B,O,event
class Archive(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name);self.path=self.root/"qa.sqlite";self.t=100
        l=Ledger(self.root/"source.sqlite",lambda:self.t);self.addCleanup(l.close)
        s=l.select(B,O,0,"l");self.t=200;a=l.observe(s,event(1,20));self.t=400
        l.decide("d",s,B,O,80,1,{"1":a["token"]},local_id="l",transport="acknowledged",fields={"action":"pass"})
        self.pack=audit(self.root/"source.sqlite")
    def resign(self,p):
        p["sha256"]=hashlib.sha256(canonical({k:p[k] for k in ("summary","records")}).encode()).hexdigest();return p
    def test_end_to_end_audit_and_idempotent_archive(self):
        a=ingest(self.pack,self.path);b=ingest(self.pack,self.path);self.assertEqual((a["new"],b["duplicate"]),(1,1))
        self.assertEqual(a["market_training_imported"],0)
        with sqlite3.connect(self.path) as db:self.assertEqual(db.execute("SELECT kind FROM archive_meta").fetchall(),[("fixture_only",)])
    def test_tamper_digest_and_recomputed_digest_cannot_enable_learning(self):
        p=copy.deepcopy(self.pack);p["records"][0]["training_eligible"]=True
        with self.assertRaises(ValueError):ingest(p,self.path)
        with self.assertRaises(ValueError):ingest(self.resign(p),self.path)
        self.assertFalse(self.path.exists())
    def test_no_fake_outcome(self):
        p=copy.deepcopy(self.pack);p["records"][0]["outcome"]={"profit":10}
        with self.assertRaises(ValueError):ingest(self.resign(p),self.path)
    def test_wrong_destination_never_changed(self):
        with sqlite3.connect(self.path) as db:db.execute("CREATE TABLE market_training(id TEXT)")
        with self.assertRaises(ValueError):ingest(self.pack,self.path)
        with sqlite3.connect(self.path) as db:self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(),[("market_training",)])
    def test_conflicting_decision_is_atomic(self):
        ingest(self.pack,self.path);p=copy.deepcopy(self.pack);p["records"][0]["fields"]={"action":"unknown"}
        with self.assertRaises(ValueError):ingest(self.resign(p),self.path)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM fixture_exports").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT body FROM fixture_decisions").fetchone()[0],canonical(self.pack["records"][0]))
    def test_quarantine_never_imports(self):
        p=copy.deepcopy(self.pack);p["summary"]["quarantined"]=1
        with self.assertRaises(ValueError):ingest(self.resign(p),self.path)
