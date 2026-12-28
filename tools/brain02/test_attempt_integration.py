"""Snapshot of the synthetic journal, including explicit corrections and legacy gaps."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.request import urlopen
from urllib.error import HTTPError

import test_attempt_ledger as fixture
from attempt_ledger import collect
from audit_ledger import audit
from integration_app import make
from mono_gate import canonical


class JournalSnapshot(unittest.TestCase):
    def setUp(self):
        self.t = fixture.Attempts()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.path = self.t.path

    def snapshot(self):
        with urlopen(f"http://127.0.0.1:{self.t.s.server_port}/api/bridge/attempts",timeout=3) as r:
            self.assertIn("no-store",r.headers["Cache-Control"])
            return json.load(r)

    def linked(self):
        t = self.t
        refused = t.decide("root",fixture.BAD)
        self.assertEqual(refused[0],409)
        self.assertEqual(t.decide("root",fixture.BAD),refused)
        self.assertEqual(t.decide("another",fixture.BAD,correctionOf="root")[0],409)
        self.assertEqual(t.decide("fixed",fixture.BAD|{"plan":fixture.PLAN},correctionOf="root")[0],200)
        self.assertEqual(t.decide("skip",fixture.PASS)[0],200)

    def test_real_endpoint_separates_refusal_correction_and_pass(self):
        self.linked()
        result = self.snapshot()
        self.assertEqual(result,self.snapshot())
        s = result["summary"]
        self.assertTrue(s["complete"])
        self.assertEqual((s["unique_attempts"],s["linked_corrections"],s["saved_passes"],s["rejected"]),(4,1,1,2))
        rows = {x["id"]:x for x in collect(self.path)["attempts"]}
        self.assertEqual(rows["fixed"]["correction_of_ref"],rows["root"]["ref"])
        self.assertIsNone(rows["another"]["correction_of_ref"])
        for row in result["attempts"]:
            self.assertNotIn("id",row)
            self.assertFalse(row["training_eligible"])
            self.assertIsNone(row["outcome"])
        for value in [fixture.CANARY,self.t.sid,fixture.B["tab"],"client_acks",'"root"','"fixed"']:
            self.assertNotIn(value,canonical(result))

    def test_no_inference_even_with_matching_symbol(self):
        self.t.four()
        self.assertEqual(self.snapshot()["summary"]["linked_corrections"],0)

    def test_unknown_reason_keeps_verified_link_without_certifying_snapshot(self):
        self.linked()
        before = self.snapshot()
        for rid in ("root","another"):
            old = self.t.db.execute("SELECT error FROM rejected_decisions WHERE id=?",(rid,)).fetchone()[0]
            for bad in (b"\xff", b"sk-private-unknown"):
                with self.subTest(rid=rid, bad=bad):
                    self.t.sql("UPDATE rejected_decisions SET error=CAST(? AS TEXT) WHERE id=?",bad,rid)
                    report = self.snapshot()
                    s = report["summary"]
                    self.assertEqual((s["complete"],s["unknown_reasons"],s["with_issue"]),(False,1,1))
                    self.assertEqual((s["unique_attempts"],s["linked_corrections"]),(4,1))
                    self.assertNotIn("sk-private",canonical(report))
                    opts = {} if rid=="root" else {"correctionOf":"root"}
                    status, replay = self.t.decide(rid,fixture.BAD,**opts)
                    self.assertEqual((status,replay["rejected"],replay["error"]),
                                     (409,True,"Причина отказа не подтверждена"))
                    self.assertEqual(report,self.snapshot())
                    self.assertEqual([x["correction_of_ref"] for x in report["attempts"]],
                                     [x["correction_of_ref"] for x in before["attempts"]])
            self.t.sql("UPDATE rejected_decisions SET error=? WHERE id=?",old,rid)
            self.assertEqual(self.snapshot(),before)
        self.t.sql("UPDATE rejected_decisions SET error='?',request='{' WHERE id='another'")
        self.assertEqual(self.snapshot()["summary"]["with_issue"],1)

    def test_history_keeps_valid_records_and_receipt_rejects_corruption(self):
        self.linked()
        def get(path):
            with urlopen(f"http://127.0.0.1:{self.t.s.server_port}/api/bridge/{path}",timeout=3) as r:
                return json.load(r)
        survivor = get("receipt/fixed")
        wrong = canonical(get("receipt/skip") | {"id":"sk-private-wrong"}).encode()
        for cell in (b"\xff", b"{", b"["*20000, wrong):
            with self.subTest(prefix=cell[:8]):
                self.t.sql("UPDATE decisions SET result=CAST(? AS TEXT) WHERE id='skip'",cell)
                self.assertEqual(get("history"),[survivor])
                self.assertEqual(get("history?with_count=1"),dict(rows=[survivor],total=2,skipped=1))
                with self.assertRaises(HTTPError) as error:
                    get("receipt/skip")
                self.assertEqual(error.exception.code,409)
                self.assertNotIn(b"sk-private",error.exception.read())
                status, retry = self.t.decide("skip",fixture.PASS)
                self.assertEqual(status,409)
                self.assertNotIn("rejected",retry)
                self.assertEqual(get("receipt/fixed"),survivor)

    def test_bad_bytes_and_depth_do_not_hide_good_decision(self):
        self.linked()
        for cell in (b"\xff",b"["*200000):
            self.t.sql("UPDATE decisions SET result=CAST(? AS TEXT) WHERE id='skip'",cell)
            a = audit(self.path)
            self.assertEqual([r["decision_id"] for r in a["records"]],["fixed"])
            self.assertEqual(a["summary"]["quarantined"],1)
            self.assertEqual(self.snapshot()["summary"]["with_issue"],1)

    def test_exception_does_not_echo_data(self):
        self.linked()
        self.t.sql("""UPDATE decisions SET request=replace(request,'"client_acks":{}',
                     '"client_acks":{"sk-leak":"x"}') WHERE id='skip'""")
        errors = audit(self.path)["summary"]["errors"]
        self.assertEqual(errors[0]["reason"],"unreadable")
        self.assertNotIn("sk-leak",canonical(errors))

    def test_no_free_text_action_in_snapshot(self):
        self.t.four()
        self.t.sql("""UPDATE decisions SET request=replace(request,'"action":"pass"','"action":"sk-leak"'),
                     result=replace(result,'"action":"pass"','"action":"sk-leak"') WHERE id='p1'""")
        a = self.snapshot()
        self.assertNotIn("sk-leak",canonical(a))
        self.assertEqual((a["summary"]["with_issue"],a["summary"]["saved_passes"]),(1,0))

    def test_missing_rejection_history_not_zero_after_upgrade(self):
        self.assertEqual(audit(self.path)["summary"]["rejected_attempts"],0)
        self.t.sql("DROP TABLE rejected_decisions")
        for i in range(3):
            self.assertIsNone(audit(self.path)["summary"]["rejected_attempts"])
            s = collect(self.path)["summary"]
            self.assertFalse(s["rejection_history_known"])
            self.assertFalse(s["complete"])
            server = make(self.path,self.path.parent)
            server.server_close()
            server.ledger.close()
        p = subprocess.run([sys.executable,"-B",Path(__file__).with_name("audit_ledger.py"),self.path,"--export"],
                           capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertNotIn("records",json.loads(p.stdout))

    def test_orphan_link_prevents_complete_snapshot(self):
        self.linked()
        self.t.sql("DELETE FROM decisions WHERE id='fixed'")
        s = self.snapshot()["summary"]
        self.assertEqual((s["linked_corrections"],s["unverified_links"],s["complete"]),(0,1,False))

    def test_source_conflict_is_not_a_verified_correction(self):
        self.linked()
        self.t.sql("INSERT INTO decisions SELECT 'root',request,result FROM decisions WHERE id='skip'")
        s = self.snapshot()["summary"]
        self.assertEqual((s["id_conflicts"],s["linked_corrections"],s["complete"]),(1,0,False))
        self.assertEqual(audit(self.path)["summary"]["quarantined"],2)

    def test_corrupt_parent_disables_the_link(self):
        self.linked()
        self.t.sql("UPDATE rejected_decisions SET request=CAST(X'FF' AS TEXT) WHERE id='root'")
        s = self.snapshot()["summary"]
        self.assertEqual((s["with_issue"],s["linked_corrections"],s["complete"]),(2,0,False))
        self.assertEqual(audit(self.path)["summary"]["quarantined"],1)


if __name__ == "__main__":
    unittest.main()
