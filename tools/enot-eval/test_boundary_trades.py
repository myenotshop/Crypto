"""A trade can disprove another window without filling it. Synthetic only."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import listing_radar as lr
import selection_attempt as sa
import selection_binding as bind
import trial
import volume_scan
from test_listing_radar import mark, capture
from test_selection_attempt import PAIR, FIRST, MID, A, B, trade, count
from test_trial import fx

R = FIRST.rule.end_ms
X = trade(1, R-1, 1, 50, R+10, rule=FIRST.rule, symbol=A)
EDGE = trade(2, R, 1, 150, R+20, rule=FIRST.rule, symbol=A)
ONE = count(1, rule=FIRST.rule, symbol=A)
ZERO = count(0, rule=MID.rule, symbol=A)
NEXT = dict(ZERO, count=1)


class Boundary(TestCase):
    def run_pair(self, first, second, *, epoch=None, source=None, snapshots=False):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        data, archive = root/"data", root/"archive"
        data.mkdir()
        archive.mkdir()
        later = replace(MID, rule=replace(MID.rule, epoch=epoch or MID.rule.epoch,
                                         source=source or MID.rule.source))
        plan = replace(PAIR, moments=(FIRST, later))
        key = lr.pin(plan)
        msgs = [mark(m, 0) for m in plan.moments]
        src = capture(root, plan, key, msgs)
        scans = {}
        for i, (m, rows) in enumerate(zip(plan.moments, (first, second), strict=True)):
            tape = [dict(row, source=m.rule.source, epoch=m.rule.epoch) for row in rows]
            tape.append(count(0, rule=m.rule, symbol=B))
            seen = [e for e in msgs if e["got_ms"] <= m.at_ms]
            prefix, result = sa.record(data, archive, plan, key, m.snapshot, seen, tape)
            if snapshots:
                self.assertFalse(result["candidates"])
                roster, snap = fx.market(f"l{i}", m.at_ms)
                roster.update(symbols=[A,B], source=plan.source, at_ms=m.at_ms)
                snap.update(candidates=[], rejected=result["rejected"])
                proof, path = root/f"proof{i}", root/f"scan{i}"
                snap = volume_scan.attach(proof, snap, result)
                db = trial.j.Journal(":memory:", clock=lambda:m.at_ms)
                try:
                    db.add(roster)
                    db.add(snap)
                    head = db.export(path)
                finally:
                    db.close()
                src.prefixes[m.snapshot] = lr.seal_snapshot(archive, key, m.snapshot, prefix, path, head)
                scans[m.snapshot] = lr.radar.Scan(path, head, None, proof)
        self.args = data, archive, plan, key, src, scans
        view = sa.diagnose(*self.args[:-1])
        self.assertEqual(view["planned"], 4)
        for slot in view["slots"]:
            self.assertEqual(slot["facts"][1]["tape_route"], "rejected")
        return view

    def test_zero_after_complete_and_incomplete_prefix(self):
        for extra, total in [([],2), ([ONE],3)]:
            result = self.run_pair([X, EDGE]+extra, [ZERO])
            self.assertEqual(result["measured"], total)
            conflict, = result["conflicts"]
            self.assertEqual((conflict["snapshots"], conflict["witnesses"]),
                             ([MID.snapshot], [FIRST.snapshot]))
            fact = result["slots"][1]["facts"][0]
            self.assertEqual((fact["recorded_route"], fact["measurement"]["value"]), ("rejected", 0))
            self.assertIsNone(fact["tape_route"])

    def test_missing_trades_still_witnesses_next_minute(self):
        result = self.run_pair([X, dict(EDGE, seq=3), dict(ONE, count=2)], [ZERO])
        self.assertEqual(result["slots"][0]["facts"][0]["measurement"]["reason"], "missing_trades")
        self.assertEqual(result["measured"], 2)

    def test_honest_redelivery_and_no_backfill(self):
        result = self.run_pair([X, EDGE, EDGE, ONE], [dict(EDGE, got_ms=R+60010), NEXT])
        self.assertEqual(result["measured"], 4)
        self.assertEqual([s["facts"][0]["measurement"]["value"] for s in result["slots"]], [50,150])
        result = self.run_pair([X, EDGE], [NEXT])
        self.assertEqual(result["measured"], 2)
        self.assertNotIn("value", result["slots"][1]["facts"][0]["measurement"])

    def test_left_of_boundary_and_mirror(self):
        self.assertEqual(self.run_pair([X,ONE], [ZERO])["measured"], 4)
        result = self.run_pair([dict(ONE,count=0)], [dict(X,got_ms=R+60020)])
        self.assertEqual(result["measured"], 2)
        self.assertEqual(result["boundary_findings"][0]["snapshots"], [FIRST.snapshot])

    def test_substitution_or_changed_boundary_trade(self):
        for edit in (dict(price=2), dict(seq=3), dict(qty=99), dict(event_ms=R+1)):
            result = self.run_pair([X,EDGE], [dict(EDGE, **edit), NEXT])
            self.assertEqual(result["measured"], 2)
            self.assertEqual(result["conflicts"][0]["reason"], "refuted_by_witness")

    def test_invalid_local_messages_are_not_evidence(self):
        result = self.run_pair([X,EDGE,dict(X,qty=55)], [ZERO])
        self.assertEqual(result["slots"][0]["facts"][0]["measurement"]["status"], "invalid_evidence")
        self.assertEqual(result["boundary_findings"], [])

    def test_independent_source_and_planned_epoch(self):
        self.assertEqual(self.run_pair([X,EDGE,ONE], [ZERO], source="other")["measured"], 4)
        result = self.run_pair([X,EDGE], [ZERO], epoch="other")
        self.assertEqual(result["measured"], 2)
        self.assertFalse(result["conflicts"])
        self.assertEqual(result["slots"][1]["facts"][0]["uncertainty"], "zero_unproven_other_epoch")
        result = self.run_pair([X,EDGE], [dict(EDGE, seq=1), NEXT], epoch="other")
        self.assertEqual(result["measured"], 3)

    def test_unproven_zero_stops_bound_path_before_loader(self):
        self.run_pair([X,EDGE,ONE], [ZERO], epoch="other", snapshots=True)
        self.assertFalse(bind.diagnose(*self.args)["ready"])
        loader = Mock()
        with self.assertRaisesRegex(ValueError, "zero_unproven_other_epoch"):
            bind.freeze(*self.args, [])
        with self.assertRaisesRegex(ValueError, "zero_unproven_other_epoch"):
            bind.release_next(*self.args, {}, [], loader)
        loader.assert_not_called()
        with self.assertRaisesRegex(ValueError, "zero_unproven_other_epoch"):
            bind.compare(*self.args, {}, [])
        self.run_pair([X,ONE], [ZERO], epoch="other", snapshots=True)
        self.assertTrue(bind.diagnose(*self.args)["ready"])
        bind.freeze(*self.args, [])
