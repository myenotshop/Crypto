"""Observation intervals are supplied by the fixture, never inferred from scans."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import audit_schedule as audit
import radar_rehearsal as radar
from test_radar_rehearsal import PLAN, IDEAS, prepare, make_scan
from test_trial import D


class Windows(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_interval_is_required_nonoverlapping_and_bound(self):
        first,second = PLAN.slots[:2]
        for invalid in (audit.Slot(second.snapshot,second.decision_ms,second.symbols),
                        replace(second,open_ms=D-1),replace(second,open_ms=True),
                        replace(second,open_ms=second.decision_ms),replace(second,decision_ms=D)):
            with self.assertRaisesRegex(ValueError,"non-overlapping"):
                radar.pin(replace(PLAN,slots=(first,invalid)))
        changed = replace(PLAN,slots=(replace(first,open_ms=first.open_ms+1),*PLAN.slots[1:]))
        with self.assertRaisesRegex(ValueError,"Schedule changed"):
            radar.inspect(changed,radar.pin(PLAN),{})

    def test_event_time_and_record_time_boundaries(self):
        window = PLAN.slots[1]
        plan = replace(PLAN,slots=(window,))
        pin = radar.pin(plan)
        for at in (D-1,D,D+1,D+29999,D+30000,D+30001):
            for rec in (at,D+30000,D+30001):
                if rec < at:
                    continue
                root = self.root/str(at)/str(rec)
                root.mkdir(parents=True,exist_ok=True)
                scan = make_scan(root,"empty",at,empty=True,delay=rec-at)
                scans = {window.snapshot:scan}
                tag = "late" if rec>D+30000 else "stale" if at<=D else "empty"
                row, = radar.inspect(plan,pin,scans)
                self.assertEqual((row["status"],row["open_ms"],row["at_ms"],row["received_ms"]),
                                 (tag,D,at,rec))
                pairs = radar.coverage_counts(plan,pin,scans)["pairs"]
                self.assertEqual(pairs["rejected" if tag=="empty" else tag],4)
                if tag != "empty":
                    self.assertNotIn("rejected",row)
                    with self.assertRaisesRegex(ValueError,tag):
                        radar.freeze(plan,pin,scans,[])

    def test_stale_neighbour_cannot_authorize_a_release(self):
        pin,scans = prepare(self.root)
        old = make_scan(self.root,"empty",D,empty=True,delay=30000)
        bad = dict(scans,**{"empty:snap":old})
        with self.assertRaisesRegex(ValueError,"stale"):
            radar.freeze(PLAN,pin,bad,IDEAS)
        self.assertFalse(list(self.root.rglob("cohort.json")))
        receipt = radar.freeze(PLAN,pin,scans,IDEAS)
        loader = Mock()
        with self.assertRaisesRegex(ValueError,"stale"):
            radar.release_next(PLAN,pin,bad,receipt,[],loader)
        loader.assert_not_called()

    def test_stale_nonempty_fails_before_using_answers(self):
        pin,scans = prepare(self.root)
        old = make_scan(self.root,"empty",D,delay=0)
        scans["empty:snap"] = old
        row = radar.inspect(PLAN,pin,scans)[1]
        self.assertEqual(row["status"],"stale")
        self.assertNotIn("answers",row)
        self.assertNotIn("candidates",row)
        with self.assertRaisesRegex(ValueError,"stale"):
            radar.freeze(PLAN,pin,scans,IDEAS)
