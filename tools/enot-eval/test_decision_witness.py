"""Fault matrix for the read-only, pre-disclosure witness on open examples."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import decision_witness as w
import listing_radar as lr
import test_listing_radar as sample
from test_roster_recovery import contents

FIRST, MID, LAST = (m.snapshot for m in sample.PLAN.moments)


@contextmanager
def lost(*files):
    old = {p:p.read_bytes() for p in files}
    try:
        for p in files:
            p.unlink()
        yield
    finally:
        for p, data in old.items():
            p.write_bytes(data)


class Witness(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        key, source, self.scans, ideas = sample.prepare(self.root)
        self.args = sample.PLAN, key, source, self.scans
        self.receipt = lr.freeze(*self.args, ideas)
        self.baseline = contents(self.root)
        self.addCleanup(self.assert_unchanged)
        self.token = w.issue(*self.args, self.receipt)
        self.full = self.read()

    def assert_unchanged(self):
        self.assertEqual(contents(self.root), self.baseline)

    def read(self):
        old = contents(self.root)
        with patch.object(w.trial, "run", side_effect=AssertionError), \
             patch.object(lr, "release_next", side_effect=AssertionError):
            result = w.read(*self.args, self.receipt, *self.token)
        self.assertEqual(contents(self.root), old)
        self.assertEqual(result["scope"], "historical_decisions_only")
        self.assertEqual(result["actual_pairs"], 11)
        return result["slots"]

    def test_list_delist_and_missing_cuts(self):
        self.assertEqual([v["status"] for v in self.full.values()], ["decided","empty","decided"])
        self.assertEqual(self.full[MID]["removed"], ["TEST-D#1"])
        self.assertEqual(self.full[LAST]["added"], ["TEST-D#2"])
        for sid, scan in self.scans.items():
            for file, status in ((scan.path, "missing_snapshot"),(scan.proof, "missing_minute")):
                with self.subTest(sid=sid, status=status), lost(file):
                    rows = self.read()
                    self.assertEqual(rows[sid]["status"], status)
                    self.assertIsNone(rows[sid]["routing"])
                    self.assertEqual(rows[sid]["answers"], {})
                    for s in set(rows) - {sid}:
                        self.assertEqual(rows[s], self.full[s])
                    with self.assertRaises(ValueError):
                        w.issue(*self.args, self.receipt)
        self.assertEqual(self.read(), self.full)

    def test_loss_of_any_subset_of_peers_or_local(self):
        for sid in (FIRST, LAST):
            folder = self.scans[sid].ref[0]
            for mask in range(1,8):
                absent = {role for i,role in enumerate(w.ROLES) if mask & (1<<i)}
                for suffix in (".json", ".receipt"):
                    files = [folder/(role+suffix) for role in absent]
                    with self.subTest(sid=sid, mask=mask, suffix=suffix), \
                         lost(self.scans[MID].path, *files):
                        rows = self.read()
                        self.assertEqual(rows[sid]["status"], "missing_decisions")
                        self.assertEqual(rows[sid]["answers"],
                                         {r:a for r,a in self.full[sid]["answers"].items()
                                          if r not in absent})
                        self.assertEqual(rows[MID]["status"], "missing_snapshot")
        self.assertEqual(self.read(), self.full)

    def test_same_packet_and_different_answers(self):
        with TemporaryDirectory() as tmp:
            original = sample.decision
            with patch.object(sample, "decision", lambda _, *a: original("pass", *a)):
                key, feed, alt, ids = sample.prepare(Path(tmp))
            args = sample.PLAN, key, feed, alt
            receipt = lr.freeze(*args, ids)
            token = w.issue(*args, receipt)
            self.assertEqual(w.read(*args, receipt, *token)["slots"][FIRST]["status"], "no_signal")
            with self.assertRaisesRegex(ValueError, "Wrong external receipt"):
                w.read(*args, receipt, *self.token)
            swaps = dict(self.scans)
            del swaps[MID]
            swaps[FIRST] = alt[FIRST]
            self.assertEqual(alt[FIRST].ref[1], self.scans[FIRST].ref[1])
            with self.assertRaisesRegex(ValueError, "Changed historical evidence"):
                w.read(*self.args[:3], swaps, self.receipt, *self.token)

    def test_external_pin_and_disclosure_order(self):
        raw, digest = self.token
        with self.assertRaisesRegex(ValueError, "Wrong witness"):
            w.read(*self.args, self.receipt, raw.replace(b"candidate",b"discarded"), digest)
        self.assertEqual(self.read(), self.full)
        original = self.scans[FIRST].ref[0]
        for name in ("outcome.started","outcome.json","brain.jsonl","seal.json"):
            p = original/name
            p.write_bytes(b"interrupted")
            try:
                with self.assertRaisesRegex(ValueError, "Disclosure already started"):
                    w.issue(*self.args, self.receipt)
                self.assertEqual(self.read(), self.full)
            finally:
                p.unlink()
