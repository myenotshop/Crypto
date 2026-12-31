"""HQ-LINK-10-GATE-QA: overflow, choice identity, transport numbers, quarantine. Synthetic only."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from mono_gate import Ledger,canonical
from audit_ledger import audit
from fixture_archive import ingest
from test_mono_gate import B,O,event
SOL=B|{"symbol":"SOLUSDT"}
class Window(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name);self.path=self.dir/"x.sqlite"
        self.t=0;self.l=Ledger(self.path,self.tick);self.addCleanup(self.l.close)
        self.l.db.execute("PRAGMA synchronous=OFF") # speed only: no crash is simulated here
    def tick(self):self.t+=1;return self.t
    def choose(self,b=B):return self.l.select(b,O,0,"l")
    def fill(self,s,n):return {str(i):self.l.observe(s,event(i,i))["token"] for i in range(1,n+1)}
    def decide(self,s,through,acks=None,key="d",b=B,transport="acknowledged",failed=(),mono=10**6,origin=O):
        return self.l.decide(key,s,b,origin,mono,through,acks,fields={"action":"pass"},local_id="l",transport=transport,failed_sequences=list(failed))
    def reasons(self):return [e["reason"] for e in audit(self.path)["summary"]["errors"]]
    def edit(self,**kw):
        r=json.loads(self.l.db.execute("SELECT result FROM decisions").fetchone()[0])|kw
        with self.l.db:self.l.db.execute("UPDATE decisions SET result=?",(canonical({k:v for k,v in r.items() if v is not ...}),))
    def test_500_is_complete_501_is_partial(self):
        s=self.choose();a=self.fill(s,500)
        full=self.decide(s,500,a,"full");self.assertEqual((full["coverage"],len(full["evidence"])),("observed_only",500));self.assertNotIn("untracked",full)
        r=self.decide(s,501,a,"over")
        self.assertEqual((r["coverage"],len(r["evidence"]),r["missing"],r["flags"],r["untracked"]),("partial",500,[],["window_overflow"],{"from":501,"to":501}))
        self.assertEqual(self.decide(s,501,a,"over"),r);self.assertEqual(self.reasons(),[])
    def test_huge_cursor_is_bounded(self):
        s=self.choose()
        for key,sel,tr in (("a",s,"acknowledged"),("b",None,"failed")):
            r=self.decide(sel,2**53-1,key=key,transport=tr);self.assertEqual(len(r["missing"]),500);self.assertLess(len(canonical(r)),40000)
            self.assertEqual((r["coverage"],r["untracked"]["to"]),("partial",2**53-1))
        self.assertEqual(self.reasons(),[])
    def test_observations_beyond_window_not_stored(self):
        s=self.choose()
        with self.assertRaises(ValueError):self.l.observe(s,event(501,5))
        self.assertEqual(self.l.db.execute("SELECT count(*) FROM observations").fetchone()[0],0)
    def test_nonzero_start(self):
        b=B|{"through":700};s=self.choose(b)
        r=self.decide(s,1201,b=b);self.assertEqual((r["missing"][0]["seq"],r["missing"][-1]["seq"],r["untracked"]),(701,1200,{"from":1201,"to":1201}))
    def test_known_local_id_binds_even_without_selection(self):
        self.choose()
        for kw in ({"b":SOL},{"b":B|{"stream":2}},{"origin":O+1}):
            with self.assertRaises(ValueError):self.decide(None,0,transport="pending",**kw)
        self.assertEqual(self.l.db.execute("SELECT count(*) FROM decisions").fetchone()[0],0)
        self.assertEqual(self.decide(None,0,transport="pending")["flags"],["selection_unknown"]);self.assertEqual(self.reasons(),[])
    def test_decision_before_choice_click(self):
        self.l.select(B,O,50,"l")
        with self.assertRaises(ValueError):self.decide(None,0,transport="pending",mono=49)
    def test_choice_saved_after_forged_decision_is_quarantined(self):
        d=self.decide(None,0,transport="pending",b=SOL);self.choose()
        self.assertEqual(self.reasons(),["local_choice_mismatch"]);self.assertEqual(self.decide(None,0,transport="pending",b=SOL),d)
    def test_wrong_transport_numbers(self):
        s=self.choose();a=self.fill(s,2)
        for failed in ([3],[0],[2,2],[1]):
            with self.assertRaises(ValueError,msg=failed):self.decide(s,2,{"1":a["1"]},failed=failed)
        r=self.decide(s,2,{"1":a["1"]},failed=[2]);self.assertEqual((r["failed_sequences"],r["flags"]),([2],["transport_incomplete"]));self.assertEqual(self.reasons(),[])
    def test_acks_in_tail_rejected(self):
        s=self.choose()
        with self.assertRaises(ValueError):self.decide(s,502,{"501":"a"*64})
        with self.assertRaises(ValueError):self.decide(s,502,failed=[502])
    def test_audit_quarantines_false_completeness(self):
        s=self.choose();a=self.fill(s,500);self.decide(s,600,a)
        self.assertEqual(self.reasons(),[])
        for change in ({"flags":[],"coverage":"observed_only"},{"untracked":...},{"untracked":{"from":501,"to":599}},{"flags":[],"coverage":"observed_only","untracked":...}):
            before=self.l.db.execute("SELECT result FROM decisions").fetchone()[0];self.edit(**change)
            self.assertEqual(self.reasons(),["window_overflow_mismatch"],change)
            with self.assertRaises(ValueError):ingest(audit(self.path),self.dir/"no.sqlite")
            with self.l.db:self.l.db.execute("UPDATE decisions SET result=?",(before,))
        self.assertFalse((self.dir/"no.sqlite").exists())
    def test_archive_overflow_is_never_experience(self):
        s=self.choose();a=self.fill(s,500);self.decide(s,600,a);pack=audit(self.path)
        rec=pack["records"][0];self.assertEqual((rec["coverage"],rec["training_eligible"],rec["outcome"],rec["untracked"]),("partial",False,None,{"from":501,"to":600}))
        self.assertEqual(ingest(pack,self.dir/"qa.sqlite")["market_training_imported"],0)
        def hide(r):r.update(flags=[],coverage="observed_only");r.pop("untracked")
        def gap(r):r["observations"].pop(5)
        for f in (hide,gap):
            p=copy.deepcopy(pack);r=p["records"][0];f(r);p["summary"]["coverage"]={"empty":0,"partial":int(r["coverage"]=="partial"),"observed_only":int(r["coverage"]!="partial")}
            p["sha256"]=hashlib.sha256(canonical({k:p[k] for k in ("summary","records")}).encode()).hexdigest()
            with self.assertRaisesRegex(ValueError,"window"):ingest(p,self.dir/"no.sqlite")
if __name__=="__main__":unittest.main()

class PartitionChecks(unittest.TestCase):
    def test_impossible_receipt_shapes(self):
        from mono_gate import check_window
        for flags, missing in [
            (["server_restart"], []), (["selection_unknown"], []),
            (["stream_stopped", "stream_stopped"], []), (["unknown"], []),
            ([], [{"seq":501, "reason":"cursor_conflict"}]),
            ([], [{"seq":2, "reason":"server_restart"}])
        ]:
            with self.subTest(flags=flags, missing=missing), self.assertRaises(ValueError):
                check_window(0, 2 if missing and missing[0]["seq"]==2 else 1,
                             [1], missing, flags, None)

    def test_restart_without_observations_is_valid(self):
        from mono_gate import check_window
        check_window(7,9,[],[{"seq":8,"reason":"missing"},{"seq":9,"reason":"server_restart"}],
                     ["server_restart"],None)
        check_window(7,8,[8],[{"seq":9,"reason":"cursor_conflict"}],[],None)
