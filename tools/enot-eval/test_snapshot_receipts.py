"""Listing diagnostics with externally retained per-snapshot receipts (ACK #247)."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import listing_radar as lr
import test_listing_radar as fixture
from test_listing_radar import A, B, C, D, NEW, PLAN, FIRST, MID, LAST

SID = MID.snapshot


class Receipts(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.key, self.src, self.scans, self.ids = fixture.prepare(self.root)
        self.mid = self.scans[SID]

    def inspect(self):
        return lr.diagnose(PLAN, self.key, self.src, self.scans)

    def freeze(self):
        return lr.freeze(PLAN, self.key, self.src, self.scans, self.ids)

    def test_intact(self):
        before = self.inspect()
        self.assertEqual(before["status"], "covered")
        self.assertEqual(before["actual_pairs"], 11)
        self.assertEqual(before["counts"]["m1"]["checks"], 11)
        self.assertEqual(len(list(self.root.glob("*.capture"))), 3)
        checks = [x for x in before["checks"] if x["snapshot"] == SID]
        self.assertEqual([x["uid"] for x in checks], [A,B,C])
        self.assertTrue(all(x["confirmed"] == "rejected" and x["answers"] is None for x in checks))
        self.assertIn(D, before["listings"][0]["actual"])
        self.assertIn(NEW, before["listings"][2]["actual"])
        self.freeze()
        self.assertEqual(before, self.inspect())

    def test_missing_at_each_stage(self):
        receipt = self.freeze()
        done = []
        path = self.mid.path
        raw = path.read_bytes()
        for stage in range(3):
            path.unlink()
            diag = self.inspect()
            self.assertEqual(diag["status"], "partial")
            self.assertEqual(diag["counts"]["m1"]["excluded"], {"missing": 3})
            self.assertEqual(diag["counts"]["m1"]["checks"], 8)
            self.assertEqual(diag["actual_pairs"], 11)
            gap = [x for x in diag["checks"] if x["snapshot"] == SID]
            self.assertEqual([x["uid"] for x in gap], [A,B,C])
            self.assertTrue(all(x["confirmed"] is None and x["answers"] is None
                                and x["recorded"] is None for x in gap))
            loader = Mock()
            args = PLAN, self.key, self.src, self.scans, receipt, done
            with self.assertRaisesRegex(ValueError, "Missing snapshot: l1:snap"):
                lr.release_next(*args, loader)
            loader.assert_not_called()
            with self.assertRaisesRegex(ValueError, "Missing snapshot: l1:snap"):
                lr.compare(*args)
            path.write_bytes(raw)
            if stage < 2:
                m, px = [(FIRST,{A:45}), (LAST,{B:39,NEW:44})][stage]
                q = m.decision_ms+60000
                data = dict(snapshot=m.snapshot, through_ms=q, prices=px, received_ms=dict.fromkeys(px,q))
                done.append(lr.release_next(*args, lambda: data))
        self.assertEqual(lr.compare(*args)["status"], "complete")

    def test_missing_proof_is_not_a_confirmed_rejection(self):
        self.mid.proof.unlink()
        d = self.inspect()
        self.assertEqual(d["counts"]["m1"]["excluded"], {"filter_blocked": 3})
        self.assertEqual(d["counts"]["selection"]["rejected"]["confirmed"], 5)
        for x in d["checks"]:
            if x["snapshot"] == SID:
                self.assertEqual(x["recorded"], "rejected")
                self.assertEqual(x["quality"], "invalid_evidence")
                self.assertIsNone(x["confirmed"])
        with self.assertRaisesRegex(ValueError, "Unreconciled"):
            self.freeze()

    def test_substitution_before_freeze(self):
        original = fixture.trade
        def promote(n, at, p, q, *args, **kw):
            if kw["symbol"] == A and kw["rule"].end_ms == MID.rule.end_ms:
                q = 100
            return original(n, at, p, q, *args, **kw)
        other = self.root/"request"
        other.mkdir()
        with patch.object(fixture, "trade", promote):
            key, src, scans, ids = fixture.prepare(other)
        self.assertIn((SID,A,A), ids)
        self.assertEqual(key, self.key)
        self.assertEqual(src.prefixes[SID]["prefix"], self.src.prefixes[SID]["prefix"])
        scans[SID] = self.mid
        with self.assertRaisesRegex(ValueError, "Snapshot changed"):
            lr.freeze(PLAN,key,src,scans,[i for i in ids if i[0] != SID])
        with self.assertRaisesRegex(ValueError, "Snapshot changed"):
            lr.diagnose(PLAN,key,src,scans)
        with self.assertRaisesRegex(ValueError, "Cannot replace"):
            lr.seal_snapshot(other,key,SID,src.prefixes[SID]["prefix"],self.mid.path,self.mid.head)

    def test_bytes_and_receipt(self):
        raw = self.mid.path.read_bytes()
        self.mid.path.write_bytes(raw.replace(b"\n", b"\r\n"))
        with self.assertRaisesRegex(ValueError, "Snapshot changed"):
            self.freeze()
        self.mid.path.write_bytes(raw)
        saved = json.loads(json.dumps(self.src.prefixes))
        self.src.prefixes[SID] = saved[SID]["prefix"]
        self.assertEqual(lr.resolve(PLAN,self.key,self.src)[1]["actual"], [A,B,C])
        with self.assertRaisesRegex(ValueError, "Missing snapshot receipt"):
            self.freeze()
        self.src = replace(self.src, prefixes=saved)
        self.freeze()

    def test_incomplete_listing_has_no_denominator(self):
        for drop, reason in ((1,"gap"), (2,"no_mark")):
            root = self.root/str(drop)
            root.mkdir()
            messages = fixture.stream()
            messages.pop(drop)
            src = fixture.capture(root,PLAN,self.key,messages)
            d = lr.diagnose(PLAN,self.key,src,self.scans)
            self.assertEqual(d["listings"][1]["status"], reason)
            self.assertIsNone(d["listings"][1]["actual"])
            self.assertIsNone(d["actual_pairs"])
            self.assertIsNone(d["counts"])
            self.assertIsNone(d["checks"])
            with self.assertRaisesRegex(ValueError, "Unverified listing"):
                lr.freeze(PLAN,self.key,src,self.scans,self.ids)
