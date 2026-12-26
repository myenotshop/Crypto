"""Source freshness is independent of the radar event and of symbol equality."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import radar_rehearsal as radar
import trial
from test_radar_rehearsal import PLAN, IDEAS, prepare
from test_trial import A,B,C,D,fx


class Roster(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = replace(PLAN,slots=(PLAN.slots[1],))

    def export(self, age, source="synthetic-list", lag=0):
        at = D+29999
        roster,snap = fx.market("empty",at)
        roster.update(at_ms=at-age,source=source)
        snap["rejected"].update(dict.fromkeys((A,B,C),"filtered"))
        snap["candidates"] = []
        path = self.root/f"sample-{age}-{len(list(self.root.iterdir()))}.jsonl"
        db = trial.j.Journal(":memory:",clock=lambda:at+lag)
        try:
            db.add(roster)
            db.add(snap)
            return radar.Scan(path,db.export(path))
        finally:
            db.close()

    def policy(self, cut):
        return replace(self.plan,slots=(replace(self.plan.slots[0],roster_open_ms=cut),))

    def test_fixed_or_refreshed_must_be_bound_before_collection(self):
        plan = self.policy(D)
        pin = radar.pin(plan)
        old = {"empty:snap":self.export(86400000)}
        fixed = radar.pin(self.plan)
        self.assertNotEqual(pin,fixed)
        with self.assertRaisesRegex(ValueError,"Schedule changed"):
            radar.inspect(self.plan,pin,old)
        row, = radar.inspect(self.plan,fixed,old)
        self.assertEqual((row["status"],row["roster_mode"]),("empty","fixed"))
        self.assertEqual(row["at_ms"]-row["roster_at_ms"],86400000)
        for age,status in [(86400000,"unverified_roster"), (29999,"unverified_roster"),(29998,"empty")]:
            scans = {"empty:snap": self.export(age)}
            row, = radar.inspect(plan,pin,scans)
            self.assertEqual(row["status"],status)
            counts = radar.coverage_counts(plan,pin,scans)["pairs"]
            if status=="empty":
                self.assertEqual(counts["rejected"],4)
            else:
                self.assertEqual(row["reason"],"stale_roster")
                self.assertEqual((counts["unverified_roster"],counts["rejected"]),(4,0))
                with self.assertRaisesRegex(ValueError,"unverified_roster"):
                    radar.freeze(plan,pin,scans,[])

    def test_wrong_source_before_and_after_binding(self):
        pin, scans = prepare(self.root)
        bad = dict(scans,**{"empty:snap":self.export(2,"other")})
        self.assertEqual(radar.inspect(PLAN,pin,bad)[1]["reason"],"source_mismatch")
        with self.assertRaisesRegex(ValueError,"unverified_roster"):
            radar.freeze(PLAN,pin,bad,IDEAS)
        self.assertFalse(list(self.root.rglob("cohort.json")))
        receipt = radar.freeze(PLAN,pin,scans,IDEAS)
        loader = Mock()
        with self.assertRaisesRegex(ValueError,"unverified_roster"):
            radar.release_next(PLAN,pin,bad,receipt,[],loader)
        loader.assert_not_called()

    def test_refresh_recorded_after_observation(self):
        plan = self.policy(D)
        scans = {"empty:snap":self.export(100,lag=1)}
        row, = radar.inspect(plan,radar.pin(plan),scans)
        self.assertEqual((row["status"],row["reason"]),
                         ("unverified_roster","roster_after_snapshot"))
        self.assertEqual(row["roster_recorded_ms"],row["at_ms"]+1)

    def test_invalid_age_and_source(self):
        for cut in (-1,True,D+30000):
            with self.assertRaisesRegex(ValueError,"Invalid roster policy"):
                radar.pin(self.policy(cut))
        with self.assertRaisesRegex(ValueError,"Invalid roster policy"):
            radar.pin(replace(self.plan,slots=(replace(self.plan.slots[0],roster_source=" "),)))
