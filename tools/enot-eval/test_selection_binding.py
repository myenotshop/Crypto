"""Three scheduled synthetic snapshots, including an empty middle slot."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import listing_radar as lr
import selection_attempt as sa
import selection_binding as bind
import test_listing_radar as f
import volume_scan


class Binding(TestCase):
    def build(self, change=None):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.root = root
        self.data, self.archive = root/"data", root/"archive"
        self.data.mkdir()
        self.archive.mkdir()
        key = lr.pin(f.PLAN)
        original = volume_scan.select

        def capture(rule, sid, at, names, tape):
            earlier = change(list(tape)) if change and sid == f.MID.snapshot else tape
            with patch.object(volume_scan, "select", original):
                prefix, result = sa.record(self.data, self.archive, f.PLAN, key, sid,
                                           [x for x in f.stream() if x["got_ms"] <= at], earlier)
            return original(rule, sid, at, names, tape) if earlier is not tape else result

        with patch.object(volume_scan, "select", capture):
            saved, src, scans, self.ids = f.prepare(root)
        self.assertEqual(saved, key)
        self.args = self.data, self.archive, f.PLAN, key, src, scans
        self.path, self.receipt = sa._paths(self.data, self.archive, key, f.MID.snapshot)
        self.scan = scans[f.MID.snapshot]

    def middle(self):
        return bind.diagnose(*self.args)["slots"][1]

    def files(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_intact_and_replay(self):
        self.build()
        before = self.files()
        report = bind.diagnose(*self.args)
        self.assertTrue(report["ready"])
        self.assertEqual([s["relation"] for s in report["slots"]], ["same_input"] * 3)
        self.assertEqual(self.files(), before)
        rc = json.loads(json.dumps(bind.freeze(*self.args, self.ids)))
        done = []
        for m, prices in [(f.FIRST, {f.A:45}), (f.LAST, {f.B:39, f.NEW:44})]:
            q = m.decision_ms + 60000
            data = dict(snapshot=m.snapshot, through_ms=q, prices=prices, received_ms=dict.fromkeys(prices,q))
            done.append(bind.release_next(*self.args, rc, done, lambda: data))
        result = bind.compare(*self.args, rc, done)
        self.assertEqual(result["actual_pairs"], 11)
        self.assertEqual(result, lr.compare(*self.args[2:], rc["frozen"], done))

    def test_different_inputs_no_side_effects(self):
        for change in (lambda x: x + x[:1], lambda x: x[::-1],
                       lambda x: [dict(x[0], price=2, qty=40)] + x[1:],
                       lambda x: [dict(x[0], qty=120)] + x[1:], lambda x: x[:-1]):
            with self.subTest(change=change):
                self.build(change)
                before = self.files()
                self.assertEqual(self.middle()["relation"], "different_input")
                with self.assertRaisesRegex(ValueError, "different_input"):
                    bind.freeze(*self.args, self.ids)
                self.assertEqual(self.files(), before)

    def test_unresolved_without_snapshot_and_without_fake_seal(self):
        self.build(lambda x: x[:-1])
        sid = f.MID.snapshot
        self.args[-1].pop(sid)
        pre = self.args[-2].prefixes
        pre[sid] = pre[sid]["prefix"]
        row = self.middle()
        self.assertEqual((row["relation"], row["attempt"]), ("missing_snapshot", "unresolved_selection"))
        self.assertFalse(row["ready"])
        self.receipt.unlink()
        self.assertEqual(self.middle()["relation"], "missing_both")

    def test_receipt_loss_after_freeze(self):
        self.build()
        rc = bind.freeze(*self.args, self.ids)
        self.receipt.unlink()
        self.assertEqual(self.middle()["relation"], "missing_attempt")
        self.assertEqual(self.middle()["attempt"], "unanchored")
        fetch = Mock()
        with self.assertRaisesRegex(ValueError, "missing_attempt"):
            bind.release_next(*self.args, rc, [], fetch)
        fetch.assert_not_called()
        with self.assertRaisesRegex(ValueError, "missing_attempt"):
            bind.compare(*self.args, rc, [])

    def test_bad_tape_is_not_a_match_on_stored_head(self):
        self.build()
        self.scan.proof.write_bytes(b"{}")
        row = self.middle()
        self.assertEqual((row["relation"], row["scan"]), ("unverified_snapshot", "filter_blocked"))
        with self.assertRaisesRegex(ValueError, "unverified_snapshot"):
            bind.freeze(*self.args, self.ids)

    def test_changed_seals_fail_before_freeze(self):
        self.build()
        self.scan.path.write_bytes(self.scan.path.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError, "Snapshot changed"):
            bind.freeze(*self.args, self.ids)
        self.build()
        self.path.write_bytes(self.path.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError, "Attempt changed"):
            bind.freeze(*self.args, self.ids)

    def test_wrong_or_legacy_receipt(self):
        self.build()
        rc = bind.freeze(*self.args, self.ids)
        for other in (rc["frozen"], dict(rc, binding="wrong"), dict(rc, frozen=["x","y"])):
            fetch = Mock()
            with self.assertRaisesRegex(ValueError, "Wrong selection binding"):
                bind.release_next(*self.args, other, [], fetch)
            fetch.assert_not_called()

    def test_missing_attempt_files_with_intact_receipts(self):
        self.build()
        other = self.root/"other"
        other.mkdir()
        self.assertFalse(bind.diagnose(other, self.archive, *self.args[2:])["ready"])
        self.assertEqual(bind.diagnose(other, self.archive, *self.args[2:])["slots"][0]["attempt"],
                         "lost_evidence")
