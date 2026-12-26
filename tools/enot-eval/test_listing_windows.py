"""Synthetic listing windows. Per-instrument evidence grants no right to release."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import listing_radar as lr
import m1_filter_audit as audit
import test_listing_radar as f


def last(rows, uid):
    return next(r for r in rows["observations"] if r["snapshot"] == f.LAST.snapshot and r["uid"] == uid)


class ListingWindows(TestCase):
    def build(self, shift=1, mark=True, delayed=False):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        events = f.stream()
        events[-2]["effective_ms"] += shift
        if delayed:
            events[-2]["got_ms"] = f.LAST.at_ms + 1
        if not mark:
            events.pop()
        with patch.object(f, "stream", return_value=events):
            key, src, scans, ids = f.prepare(Path(tmp.name))
        self.args = f.PLAN, key, src, scans
        self.ids = ids
        return scans[f.LAST.snapshot]

    def view(self):
        report = audit.diagnose(*self.args)
        if report["status"] == "unverified_listing":
            for k in ("counts", "checks", "actual_pairs"):
                self.assertIsNone(report[k])
            self.assertIsNone(report["filter_audit"]["minutes"])
        return report["filter_audit"]["listing_windows"]

    def test_boundary_and_separate_listing_identities(self):
        for shift in (-1, 0, 1):
            self.build(shift)
            w = self.view()
            self.assertEqual(w, self.view())
            self.assertEqual((w["memberships"], w["full_windows"]), (11, 11 - (shift > 0)))
            self.assertEqual(w["by_uid"][f.D], dict(memberships=1, full_windows=1))
            self.assertEqual(w["by_uid"][f.NEW], dict(memberships=1, full_windows=int(shift <= 0)))
            self.assertEqual(w["by_uid"][f.A], dict(memberships=3, full_windows=3))
            self.assertEqual(last(w, f.A)["confirmed_route"], "rejected")
            self.assertEqual(last(w, f.B)["confirmed_route"], "candidate")
            self.assertEqual(last(w, f.B)["recorded_answers"]["local"], "idea")
            new = last(w, f.NEW)
            self.assertEqual((new["tape_class"], new["tape_value"]), ("confirmed", 150))
            self.assertEqual(new["recorded_route"], "candidate")
            self.assertEqual(new["confirmed_route"], "candidate" if shift <= 0 else None)
            self.assertIs(new["full_window"], shift <= 0)

    def test_no_mark_retains_only_recorded_facts_for_last_slot(self):
        self.build(mark=False)
        w = self.view()
        for k in ("memberships", "full_windows", "by_uid"):
            self.assertIsNone(w[k])
        for k in ("member", "full_window", "confirmed_route"):
            self.assertIsNone(last(w, f.A)[k])
        self.assertEqual(last(w, f.A)["recorded_route"], "rejected")
        self.assertEqual(w["observations"][0]["confirmed_route"], "candidate")

    def test_late_listing_is_counted_without_inventing_a_route(self):
        self.build(shift=0, delayed=True)
        w = self.view()
        self.assertEqual(w["memberships"], 11)
        new = last(w, f.NEW)
        self.assertFalse(new["known"])
        self.assertTrue(new["member"] and new["full_window"])
        for k in ("recorded_route", "confirmed_route", "tape_value", "recorded_answers"):
            self.assertIsNone(new[k])

    def test_bad_seal_refused_even_for_unknown_membership(self):
        for mark in (True, False):
            scan = self.build(mark=mark)
            scan.path.write_bytes(scan.path.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "Snapshot changed"):
                self.view()

    def test_lost_proof_and_lost_snapshot_do_not_change_listing_duration(self):
        scan = self.build()
        scan.proof.unlink()
        w = self.view()
        self.assertEqual(last(w, f.A)["tape_class"], "invalid_evidence")
        self.assertIsNone(last(w, f.A)["confirmed_route"])
        self.assertIsNone(last(w, f.A)["tape_value"])
        scan.path.unlink()
        w = self.view()
        self.assertEqual(w["full_windows"], 10)
        self.assertEqual(last(w, f.A)["scan_status"], "missing")
        self.assertIsNone(last(w, f.A)["recorded_route"])

    def test_no_release(self):
        self.build()
        self.view()
        with self.assertRaisesRegex(ValueError, "Unverified listing"):
            lr.freeze(*self.args, self.ids)
        load = Mock()
        with self.assertRaises(ValueError):
            lr.release_next(*self.args, ("x",) * 4, [], load)
        load.assert_not_called()
