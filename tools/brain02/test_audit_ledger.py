import tempfile,unittest,json
from pathlib import Path
from mono_gate import Ledger,canonical
from test_mono_gate import B,O,event
from audit_ledger import audit
class Audit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"audit.sqlite";self.t=100;self.l=Ledger(self.path,lambda:self.t)
        self.addCleanup(self.l.close);self.sid=self.l.select(B,O,0,"l")
    def write(self):
        self.t=200;a=self.l.observe(self.sid,event(1,20));self.t=400
        return self.l.decide("d",self.sid,B,O,80,1,{"1":a["token"]},local_id="l",transport="acknowledged",fields={"action":"pass"}),a["token"]
    def test_verified_fixture_never_training_and_token_not_exported(self):
        d,t=self.write();a=audit(self.path);self.assertEqual(a["summary"]["verified"],1)
        self.assertEqual(a["summary"]["eligible_for_market_training"],0);self.assertNotIn(t,canonical(a))
        self.assertFalse(a["records"][0]["training_eligible"]);self.assertIsNone(a["records"][0]["outcome"])
        self.assertEqual(a,audit(self.path))
    def test_tampered_decision(self):
        d,_=self.write();d["fields"]={"action":"idea"}
        with self.l.db:self.l.db.execute("UPDATE decisions SET result=? WHERE id='d'",(canonical(d),))
        a=audit(self.path);self.assertEqual(a["summary"]["quarantined"],1);self.assertEqual(a["summary"]["errors"][0]["reason"],"frozen_request_mismatch")
    def test_deleted_receipt(self):
        self.write()
        with self.l.db:self.l.db.execute("DELETE FROM ack_tokens")
        self.assertEqual(audit(self.path)["summary"]["quarantined"],1)
    def test_late_arrival_never_added(self):
        self.t=400;self.l.decide("missing",self.sid,B,O,80,1,local_id="l")
        self.t=500;self.l.observe(self.sid,event(1,20))
        a=audit(self.path);self.assertEqual(a["summary"]["verified"],1);self.assertEqual(a["records"][0]["observations"],[])
    def test_stopped_unknown_complete_partition(self):
        self.t=400;self.l.decide("unknown",None,B,O,80,2,local_id="l",transport="pending",stream_stopped=True)
        a=audit(self.path);self.assertEqual(a["summary"]["quarantined"],0);self.assertEqual(len(a["records"][0]["missing"]),2)
    def test_initial_cursor_forgery_rejected(self):
        self.t=400
        with self.assertRaises(ValueError):self.l.decide("d",self.sid,B|{"through":1},O,80,1)
    def test_nonexistent_db_not_created(self):
        path=Path(self.tmp.name)/"none.sqlite"
        with self.assertRaises(Exception):audit(path)
        self.assertFalse(path.exists())
