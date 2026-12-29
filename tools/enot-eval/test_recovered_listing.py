"""Open three-window fixture. No outcome or new decision is requested."""
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import listing_radar as lr
import recovered_listing as recovery
import test_listing_radar as fixture
from test_roster_recovery import contents


class PartialRecovery(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.key, self.evidence, self.scans, ids = fixture.prepare(self.root)
        self.args = fixture.PLAN, self.key, self.evidence, self.scans
        self.receipt = lr.freeze(*self.args, ids)
        self.baseline = contents(self.root)
        self.addCleanup(self.assert_unchanged)

    def assert_unchanged(self):
        self.assertEqual(contents(self.root), self.baseline)

    def test_omit_each_window_and_restore(self):
        with patch.object(lr.trial, "run", side_effect=AssertionError), \
             patch.object(lr, "release_next", side_effect=AssertionError):
            complete = recovery.read(*self.args, self.receipt)
            self.assertEqual(len(complete["decisions"]), 11)
            self.assertEqual({x["status"] for x in complete["decisions"]}, {"decided", "empty"})
            for m in fixture.PLAN.moments:
                with self.subTest(snapshot=m.snapshot):
                    scans = dict(self.scans)
                    del scans[m.snapshot]
                    self.assertEqual(recovery.read(*self.args[:3], scans, self.receipt),
                                     dict(status="partial", actual_pairs=11,
                                          gaps={m.snapshot: "missing"}, decisions=None))
                    self.assertEqual(recovery.read(*self.args, self.receipt), complete)

    def test_partial_cannot_certify_replacement_even_when_plan_matches(self):
        with TemporaryDirectory() as tmp:
            policy = fixture.decision
            with patch.object(fixture, "decision", lambda _, *a: policy("pass", *a)):
                _, _, other, _ = fixture.prepare(Path(tmp))
            sid = fixture.FIRST.snapshot
            source, dest = other[sid].ref[0], self.scans[sid].ref[0]
            self.assertEqual((source/"plan.json").read_bytes(), (dest/"plan.json").read_bytes())
            copied = [dest/"local.json", dest/"local.receipt"]
            try:
                for file in copied:
                    copyfile(source/file.name, file)
                snapshot = contents(self.root)
                remaining = dict(self.scans)
                del remaining[fixture.MID.snapshot]
                result = recovery.read(*self.args[:3], remaining, self.receipt)
                self.assertEqual(result, dict(status="partial", actual_pairs=11,
                                 gaps={fixture.MID.snapshot:"missing"}, decisions=None))
                with self.assertRaisesRegex(ValueError, "Decision set changed"):
                    recovery.read(*self.args, self.receipt)
                self.assertEqual(snapshot, contents(self.root))
            finally:
                for file in copied:
                    file.write_bytes(self.baseline[file.relative_to(self.root)])

    def test_require_matching_external_capture(self):
        wrong = list(self.receipt)
        wrong[1] = ["other", self.receipt[1][1]]
        for bad in (None, [], wrong, [self.receipt[0], None, *self.receipt[2:]]):
            with self.assertRaises(ValueError):
                recovery.read(*self.args, bad)

    def test_all_group_markers_missing_cannot_revert_to_standalone(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, src, scans, ids = fixture.prepare(root)
            args = fixture.PLAN, key, src, scans
            receipt = lr.freeze(*args, ids)
            for scan in scans.values():
                if scan.ref:
                    (scan.ref[0]/"cohort.json").unlink()
            before = contents(root)
            with self.assertRaisesRegex(ValueError, "Missing or changed group"):
                recovery.read(*args, receipt)
            self.assertEqual(contents(root), before)
