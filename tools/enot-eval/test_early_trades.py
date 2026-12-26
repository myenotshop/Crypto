"""Review early M1 trades without granting retroactive turnover or admission."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import listing_radar as lr
import selection_attempt as sa
from test_listing_radar import capture, mark
from test_selection_attempt import PAIR, FIRST, A, B, count, trade


END = FIRST.rule.end_ms
LATE = replace(FIRST, snapshot="again:snap", open_ms=END+1500, at_ms=END+3000,
               decision_ms=END+3500, deadline_ms=END+3400)
ONE = trade(2, END-1, 1, 99, END+20, rule=FIRST.rule, symbol=A)
FINAL = count(1, rule=FIRST.rule, symbol=A)


def read(first, second, *, epoch=None):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        data, archive = root/"data", root/"archive"
        data.mkdir()
        archive.mkdir()
        late = LATE if epoch is None else replace(LATE, rule=replace(LATE.rule, epoch=epoch))
        plan = replace(PAIR, moments=(FIRST, late))
        key = lr.pin(plan)
        events = [mark(m, 0) for m in plan.moments]
        src = capture(root, plan, key, events)
        for m, messages in zip(plan.moments, (first, second), strict=True):
            other = [trade(5, END-1, 1, 150, END+20, rule=m.rule, symbol=B),
                     count(1, rule=m.rule, symbol=B)]
            prefix, _ = sa.record(data, archive, plan, key, m.snapshot,
                                  [r for r in events if r["got_ms"] <= m.at_ms], messages+other)
            assert prefix == src.prefixes[m.snapshot]
        def image():
            return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        before = image()
        view = sa.diagnose(data, archive, plan, key, src)
        assert before == image()
        return view


class Cuts(TestCase):
    def check_conflict(self, early, late):
        result = read(early, late)
        self.assertEqual((result["measured"], result["planned"]), (2, 4))
        conflict, = result["conflicts"]
        self.assertEqual(conflict["uid"], A)
        self.assertEqual(conflict["snapshots"], [FIRST.snapshot, LATE.snapshot])
        for slot in result["slots"]:
            a, b = slot["facts"]
            self.assertEqual(a["conflict"], conflict["reason"])
            self.assertIsNone(a["tape_route"])
            self.assertIsNone(b["conflict"])
            self.assertEqual((b["measurement"]["value"], b["tape_route"]), (150, "candidate"))
        return result

    def test_early_trade_changes_and_disappearance(self):
        for change in (dict(price=2), dict(qty=98), dict(price=9, qty=11),
                       dict(event_ms=END-2), dict(seq=3)):
            with self.subTest(change=change):
                result = self.check_conflict([ONE], [dict(ONE, **change), FINAL])
                first, second = (s["facts"][0] for s in result["slots"])
                self.assertEqual(first["measurement"], dict(status="no_data", reason="missing_count"))
                self.assertIsNone(first["recorded_route"])
                route = "candidate" if change == {"price":2} else "rejected"
                self.assertEqual(second["recorded_route"], route)

    def test_repeat_and_honest_addition_never_fill_early(self):
        for more, n, expected in [([],1,99), ([dict(ONE, got_ms=END+2000)],1,99),
                                  ([dict(ONE, seq=3, qty=5, got_ms=END+2200)],2,104)]:
            result = read([ONE], [ONE, *more, dict(FINAL, count=n, got_ms=END+2400)])
            self.assertEqual(result["conflicts"], [])
            self.assertEqual(result["measured"], 3)
            early, late = (s["facts"][0] for s in result["slots"])
            self.assertNotIn("value", early["measurement"])
            self.assertEqual(late["measurement"]["value"], expected)

    def test_conflicting_counts_even_when_first_has_missing_trades(self):
        result = self.check_conflict([ONE, dict(FINAL, count=2)], [ONE, FINAL])
        self.assertEqual(result["conflicts"][0]["reason"], "Inconsistent final count")
        self.check_conflict([ONE], [dict(FINAL, count=0)])

    def test_delivery_is_not_a_changed_trade(self):
        result = read([ONE, FINAL], [ONE, dict(FINAL, got_ms=END+2000)])
        self.assertEqual(result["measured"], 4)
        self.assertFalse(result["conflicts"])
        self.assertEqual(result["delivery_differences"][0]["available_ms"], [END+20, END+2000])
        self.assertEqual([s["facts"][0]["measurement"]["available_ms"] for s in result["slots"]],
                         [END+20, END+2000])

    def test_both_complete_preserve_peer_on_conflict(self):
        for changed in [dict(ONE, price=2), dict(ONE, price=9, qty=11)]:
            self.check_conflict([ONE, FINAL], [changed, FINAL])

    def test_planned_epoch_and_unplanned_restart(self):
        other = [dict(ONE, epoch="other", price=2), dict(FINAL, epoch="other")]
        result = read([ONE], other, epoch="other")
        self.assertEqual((result["conflicts"], result["measured"]), ([], 3))
        invalid = read([ONE], other)
        self.assertEqual(invalid["measured"], 2)
        self.assertEqual(invalid["slots"][1]["facts"][0]["measurement"]["status"], "invalid_evidence")

    def test_invalid_second_cut_does_not_poison_good_first_cut(self):
        result = read([ONE, FINAL], [ONE, dict(ONE, price=2), FINAL])
        self.assertEqual(result["measured"], 3)
        self.assertEqual(result["slots"][1]["facts"][0]["measurement"]["reason"], "Changed trade")

    def test_both_incomplete_detect_changed_identity_and_time_reversal(self):
        self.check_conflict([ONE], [dict(ONE, price=2)])
        self.check_conflict([ONE], [dict(ONE, seq=3, event_ms=END-2)])
