"""Observed listing-minutes and scheduled attempts have different units."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import radar_rehearsal as radar
import test_listing_radar as listings
from test_m1_turnover import PLAN, T, U, count, trade
from test_verified_radar import prepare


def pair(root, *, advance=False, rejected_price=80, delay=0, **policy):
    a, b = PLAN.slots[:2]
    rule = replace(a.rule, end_ms=T + 60000 * advance, **policy)
    b = replace(b, rule=rule, open_ms=a.decision_ms, roster_open_ms=a.decision_ms,
                decision_ms=rule.end_ms + 3000)
    plan = replace(PLAN, slots=(a, b))

    def tape(i, rule):
        rows = []
        for uid, price in zip(U, (100, rejected_price if i else 80, 0, 0), strict=True):
            rows.append(count(int(price > 0), rule=rule, symbol=uid))
            if price:
                rows.append(trade(1 + i * advance, rule.end_ms-1, price, 1,
                                  rule.end_ms+20+i*delay, rule=rule, symbol=uid))
        return rows

    key, scans, ids = prepare(root, plan, tape)
    return plan, key, scans, [(s, uid, s + uid) for s, uid, _ in ids]


class Observations(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def run_pair(self, **options):
        plan, key, scans, ids = pair(self.root, **options)
        before = radar.coverage_counts(plan, key, scans)
        receipt = radar.freeze(plan, key, scans, ids)
        done = []
        for slot in plan.slots:
            if not scans[slot.snapshot].ref:
                continue
            end = slot.decision_ms + 60000
            data = dict(snapshot=slot.snapshot, through_ms=end, prices={U[0]: 45},
                        received_ms={U[0]: end})
            done.append(radar.release_next(plan, key, scans, receipt, done, lambda: data))
        after = radar.compare(plan, key, scans, receipt, done)["counts"]
        self.assertEqual(before, after)
        return after

    def test_repeat_preserves_attempts_and_zero_turnover(self):
        counts = self.run_pair()
        m = counts["m1"]
        self.assertEqual(counts["roles"]["local"]["requested"], 2)
        self.assertEqual((m["checks"], m["stream_minutes"], m["repeat_checks"]), (8, 4, 4))
        self.assertEqual((m["listing_minutes"], m["distinct_ends"], m["unresolved_minutes"]), (4, 1, 0))
        for item in m["index"]:
            self.assertEqual([r["snapshot"] for r in item["refs"]], ["v0:snap", "v1:snap"])
            if item["uid"] in U[2:]:
                self.assertTrue(all(r["rejected"] and r["count"] == 0 for r in item["refs"]))

    def test_new_minute_equal_totals(self):
        m = self.run_pair(advance=True)["m1"]
        self.assertEqual((m["listing_minutes"], m["distinct_ends"], m["repeat_checks"]), (8, 2, 0))

    def test_changed_filter_is_not_a_new_measurement(self):
        counts = self.run_pair(reject_below=101)
        self.assertEqual(counts["pairs"]["rejected"], 7)
        refs = next(x["refs"] for x in counts["m1"]["index"] if x["uid"] == U[0])
        self.assertEqual([(r["reject_below"], r["rejected"]) for r in refs], [(100, False), (101, True)])

    def test_new_epoch_equal_totals_do_not_prove_identity(self):
        m = self.run_pair(epoch="e2")["m1"]
        self.assertEqual((m["listing_minutes"], m["stream_minutes"], m["repeat_checks"]), (4, 8, 0))
        self.assertEqual(m["unresolved_minutes"], 4)
        self.assertFalse(any(item["conflicting_totals"] for item in m["index"]))

    def test_new_source_conflict_on_rejected_uid(self):
        m = self.run_pair(source="another", rejected_price=81)["m1"]
        self.assertEqual(m["unresolved_minutes"], 4)
        self.assertEqual([x["uid"] for x in m["index"] if x["conflicting_totals"]], [U[1]])

    def test_same_source_conflict_still_stops(self):
        for change in (dict(rejected_price=81), dict(delay=1)):
            with TemporaryDirectory() as folder:
                args = pair(Path(folder), **change)
                with self.assertRaisesRegex(ValueError, "Inconsistent minute replay"):
                    radar.coverage_counts(*args[:3])

    def test_unavailable_is_not_zero_volume(self):
        plan, key, scans, _ = pair(self.root)
        scans.pop("v0:snap")
        scans["v1:snap"] = replace(scans["v1:snap"], proof=None)
        m = radar.coverage_counts(plan, key, scans)["m1"]
        self.assertEqual((m["planned"], m["checks"], m["index"]), (8, 0, []))
        self.assertEqual(m["excluded"], dict(missing=4, filter_blocked=4))

    def test_relisting_survives_restore(self):
        m = listings.play(self.root)["counts"]["m1"]
        self.assertEqual(m["checks"], 11)
        self.assertTrue({listings.D, listings.NEW} <= {x["uid"] for x in m["index"]})

    def test_scalar_filter_has_no_m1_coverage(self):
        from test_verified_radar import PLAN as scalar
        key, scans, _ = prepare(self.root)
        self.assertIsNone(radar.coverage_counts(scalar, key, scans)["m1"])
