"""HQ-LINK-13. Temporary fixture, local HTTP and SQLite. No live quotes."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import threading
import unittest
from urllib.request import urlopen
from urllib.error import HTTPError

from audit_ledger import audit
from fixture_archive import ingest_verified
from mono_gate import Ledger
import test_integration_app as fixture


class CorrectionLink(unittest.TestCase):
    def setUp(self):
        self.app = fixture.Integration()
        self.app.setUp()
        self.addCleanup(self.app.doCleanups)
        self.path = Path(self.app.tmp.name) / "test.sqlite"
        self.db = self.app.s.ledger.db
        self.sid = self.app.choose()
        self.bad = dict(schema=1, action="pass", style="scalp", reason=" ", needs="", plan=None)
        code, body = self.app.decide(self.sid, fields=self.bad)
        self.assertEqual((code, body["rejected"]), (409, True))

    def send(self, rid="fix", root="d", **kw):
        return self.app.decide(self.sid, requestId=rid, correctionOf=root, **kw)

    def test_competing_clients_and_exact_retry(self):
        gate = threading.Barrier(2)
        def submit(rid):
            gate.wait(timeout=3)
            return self.send(rid)
        with ThreadPoolExecutor(2) as pool:
            results = sorted(pool.map(submit, ["a", "b"]))
        self.assertEqual([r[0] for r in results], [200, 409])
        accepted = results[0][1]
        self.assertEqual(accepted["correction_of"], "d")
        self.assertEqual(self.send(accepted["id"]), results[0])
        self.assertEqual(self.app.decide(self.sid, requestId=accepted["id"])[0], 409)
        self.assertEqual(self.db.execute("SELECT * FROM decision_corrections").fetchall(),
                         [("d", accepted["id"])])
        self.assertEqual(self.db.execute("SELECT count(*) FROM decisions").fetchone()[0], 1)
        self.assertEqual(audit(self.path)["summary"]["rejected_attempts"], 2)

    def test_restart_and_receipt(self):
        code, first = self.send()
        self.assertEqual(code, 200)
        with urlopen(self.app.url + "/api/bridge/receipt/fix", timeout=3) as r:
            self.assertEqual(json.load(r), first)
        with self.assertRaises(HTTPError) as exc:
            urlopen(self.app.url + "/api/bridge/receipt/d", timeout=3)
        self.assertEqual(exc.exception.code, 404)
        self.app.s.ledger.close()
        self.app.s.ledger = Ledger(self.path)
        self.assertEqual(self.send(), (200, first))
        self.assertEqual(self.send("later")[0], 409)
        self.assertEqual(audit(self.path)["summary"]["verified"], 1)

    def test_wrong_pair_unknown_root_and_chained_rejection(self):
        self.assertEqual(self.send("missing", "other")[0], 409)
        self.assertEqual(self.send("second", fields=self.bad)[0], 409)
        self.assertEqual(self.send("third", "second")[0], 409)
        original = self.app.p
        self.app.p = dict(original, localId="sol", binding=dict(original["binding"],symbol="SOLUSDT"))
        other = self.app.choose()
        self.assertEqual(self.app.decide(other, requestId="wrong", correctionOf="d")[0], 409)
        self.app.p = original
        self.assertEqual(self.send()[0], 200)
        self.assertEqual(audit(self.path)["summary"]["verified"], 1)

    def test_pending_selection_and_archive_do_not_export_protocol(self):
        self.assertEqual(self.app.decide(None, requestId="new", correctionOf="d")[0], 200)
        self.assertEqual(self.send()[0], 409)
        p = audit(self.path)
        self.assertEqual(p["summary"]["verified"], 1)
        self.assertNotIn("correction_of", p["records"][0])
        self.assertEqual(ingest_verified(p, self.path, self.path.with_name("qa.sqlite"))["new"], 1)

    def test_missing_or_wrong_link_is_quarantined(self):
        self.assertEqual(self.send()[0], 200)
        with self.db:
            self.db.execute("UPDATE decision_corrections SET root='elsewhere'")
        self.assertEqual(audit(self.path)["summary"]["quarantined"], 1)
        with self.db:
            self.db.execute("DELETE FROM decision_corrections")
        self.assertEqual(audit(self.path)["summary"]["quarantined"], 1)

    def test_missing_original_is_quarantined(self):
        self.assertEqual(self.send()[0], 200)
        with self.db:
            self.db.execute("DELETE FROM rejected_decisions")
        self.assertEqual(audit(self.path)["summary"]["quarantined"], 1)

    def test_rollback_releases_claim(self):
        # Fail the second write in a disposable database and check the transaction.
        ledger = self.app.s.ledger
        with self.db:
            self.db.execute("CREATE TRIGGER fail_write BEFORE INSERT ON decisions "
                            "BEGIN SELECT RAISE(ABORT,'test failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            ledger.decide("attempt",None,self.app.p["binding"],self.app.p["origin"],80,0,
                          local_id="l",transport="pending",correction_of="d")
        self.assertEqual(self.db.execute("SELECT * FROM decision_corrections").fetchall(), [])
        with self.db:
            self.db.execute("DROP TRIGGER fail_write")
        self.assertEqual(self.send()[0], 200)

    def test_pre_link_database_still_audits(self):
        self.assertEqual(self.app.decide(self.sid, requestId="legacy")[0], 200)
        with self.db:
            self.db.execute("DROP TABLE decision_corrections")
        self.assertEqual(audit(self.path)["summary"]["verified"], 1)


if __name__ == "__main__":
    unittest.main()
