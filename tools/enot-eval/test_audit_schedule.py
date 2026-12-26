"""Reproductions for HQ-AUDIT-METHOD-26, generated inputs only."""
from dataclasses import replace
from fractions import Fraction as F
from itertools import permutations
from math import comb
from unittest import TestCase
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import test_linked

import audit_schedule as audit
import linked
import test_paired_order as fixture
from test_trial import A, B, C, D, T


def setup_plan(rosters, offsets):
    return audit.Schedule("audit-26", tuple(
        audit.Slot(f"{i}:snap", D+t, tuple(sorted(symbols)))
        for i, (symbols, t) in enumerate(zip(rosters, offsets, strict=True))))


def assignments(plan):
    return [(s.snapshot, x, s.snapshot + x) for s in plan.slots for x in s.symbols]


def release(refs, frozen, data):
    receipts = []
    for item in data:
        receipts.append(linked.release_next(refs, frozen, receipts, lambda: item))
    return receipts


class ScheduleTest(TestCase):
    def inputs(self, rosters, offsets, groups, roles):
        plan = setup_plan(rosters, offsets)
        pin = audit.pin(plan)
        refs, data = fixture.Paired.decisions(self, groups, roles, offsets=offsets)
        return plan, pin, refs, data

    def sample(self):
        return self.inputs([(A,), (B,)], [0, 120000], [[(A,10,16)], [(B,20,12)]],
                           {"local": {(0,A): "now", (1,B): "now"}})

    def play(self, plan, pin, refs, data, ideas=None):
        receipt = audit.freeze(plan, pin, refs, assignments(plan) if ideas is None else ideas)
        outcomes = []
        for item in data:
            outcomes.append(audit.release_next(plan, pin, refs, receipt, outcomes, lambda: item))
        return audit.compare(plan, pin, refs, receipt, outcomes)

    def test_supplied_subset_alone_can_reverse_sign(self):
        for n, expected in ((1,4), (2,-6)):
            _, _, refs, data = self.sample()
            group = refs[:n]
            frozen = linked.freeze(group)
            r = linked.compare_three(group, frozen, release(group, frozen, data[:n]))
            self.assertEqual(r["status"], "complete")
            self.assertEqual(r["shared"]["net_triples"], [(expected,0,0)])

    def test_reject_before_writes_and_allow_complete_retry(self):
        plan, pin, refs, data = self.sample()
        for subset in ([], refs[:1], refs[1:], refs[::-1], refs+[refs[0]]):
            with self.assertRaises(ValueError):
                audit.freeze(plan, pin, subset, assignments(plan))
            for folder, _ in refs:
                for file in ("cohort.json", "efficiency.json", "outcome.started", "outcome.json"):
                    self.assertFalse((folder/file).exists())
        r = self.play(plan, pin, refs, data)
        self.assertEqual(r["shared"][0]["accounts"][0]["net"], -6)

    def test_reject_changed_schedule_roster_clock_or_code(self):
        plan, pin, refs, _ = self.sample()
        with self.assertRaises(ValueError):
            audit.check(replace(plan, slots=plan.slots[:1]), pin, refs[:1])
        for attr in (dict(symbols=(A,C)), dict(decision_ms=D+1), dict(snapshot="alt")):
            alt = replace(plan, slots=(replace(plan.slots[0], **attr), plan.slots[1]))
            with self.assertRaises(ValueError):
                audit.check(alt, audit.pin(alt), refs)
        for key in ("memory.py", "costs.py"):
            altered = audit._modules()
            next(row for row in altered if row[0] == key)[1] = "different"
            with patch.object(audit, "_modules", return_value=altered), self.assertRaises(ValueError):
                audit.check(plan, pin, refs)

    def test_rejected_symbol_keeps_reason(self):
        plan = audit.Schedule("audit-26", (audit.Slot("one:snap", D, (A,B,C,"TEST-D")),))
        pin = audit.pin(plan)
        with TemporaryDirectory() as tmp:
            refs = [test_linked.prepare(Path(tmp), "one", T)]
            item, = audit.check(plan, pin, refs)
            self.assertEqual(item["candidates"], (A,B,C))
            self.assertEqual(item["rejected"], {"TEST-D": "объём ниже порога"})

    def test_invalid_receipt_stops_loader(self):
        plan, pin, refs, _ = self.sample()
        receipt = audit.freeze(plan, pin, refs, assignments(plan))
        loader = Mock()
        with self.assertRaises(ValueError):
            audit.release_next(plan, pin, refs, (*receipt[:2],"bad"), [], loader)
        with patch.object(audit, "_modules", return_value=[]), self.assertRaises(ValueError):
            audit.release_next(plan, pin, refs, receipt, [], loader)
        loader.assert_not_called()

    def test_invalid_plan(self):
        plan, _, _, _ = self.sample()
        a, b = plan.slots
        for slots in ((), (a,a), (b,a), (replace(a,symbols=(A,A)),),
                      (replace(a,symbols=()),), (replace(a,decision_ms=True),)):
            with self.assertRaises(ValueError):
                audit.pin(replace(plan, slots=slots))

    def test_recheck_after_release(self):
        plan, pin, refs, data = self.sample()
        receipt = audit.freeze(plan, pin, iter(refs), assignments(plan))
        outcomes = release(refs, receipt[1], data)
        for args in [(refs[:1],receipt,outcomes[:1]), (refs,receipt,outcomes[:1]),
                     (refs,("other",*receipt[1:]),outcomes), (refs,(*receipt[:2],"bad"),outcomes)]:
            with self.assertRaises(ValueError):
                audit.compare(plan, pin, *args)
        self.assertEqual(audit.compare(plan, pin, refs, receipt, outcomes),
                         audit.compare(plan, pin, iter(refs), receipt, iter(outcomes)))

    def test_joint_order_before_selection(self):
        inputs = self.inputs([(A,), (B,C), (A,B)], [0,60000,120001],
            [[(A,90,93)], [(B,100,114),(C,100,114)], [(A,10,13),(B,10,12)]],
            {"local": {(0,A):"now",(1,B):"now",(2,A):"now"},
             "A": {(0,A):"now",(1,C):"now",(2,B):"now"}})
        r = self.play(*inputs)
        self.assertEqual(r["roles"], ("local","A","B"))
        for mode in ("shared","separate"):
            pairs = set()
            for row in r[mode]:
                x,y,z = row["accounts"]
                self.assertIsNone(z["net_per_idea"])
                self.assertIsNone(z["net_per_trade"])
                self.assertEqual(z["net"], 0)
                pairs.add((x["net"], y["net"]))
                for key in ("net_per_idea","net_per_trade"):
                    if x["net"] == 2 and y["net"] == 13:
                        self.assertEqual(F(x[key])-F(y[key]), F(-10,3))
            expected = {(2,1), (2,13), (14,13)}
            if mode == "separate":
                expected.add((14,1))
            self.assertEqual(pairs, expected)

    def test_totals_do_not_determine_efficiency(self):
        inputs = self.inputs([(A,C), (B,)], [0,60000],
            [[(A,90,100),(C,90,98)], [(B,100,102)]],
            {"local": {(0,A):"now",(1,B):"now"}, "A": {(0,C):"now"}})
        r = self.play(*inputs)
        for mode in ("shared","separate"):
            self.assertEqual(len(r[mode]), 2)
            self.assertEqual({tuple(x["net"] for x in row["accounts"]) for row in r[mode]},
                             {(8,6,0)})
            for key in ("net_per_trade","net_per_idea"):
                self.assertEqual({F(row["accounts"][0][key])-F(row["accounts"][1][key])
                                  for row in r[mode]}, {F(-2), F(2)})

    def test_reentry_stays_one_idea(self):
        inputs = self.inputs([(A,), (A,)], [0,120000], [[(A,10,16)], [(A,20,12)]],
                             {"local": {(0,A):"now",(1,A):"now"}})
        r = self.play(*inputs, ideas=[("0:snap",A,"x"), ("1:snap",A,"x")])
        m = r["shared"][0]["accounts"][0]
        self.assertEqual((m["trades"], m["ideas"], m["net_per_trade"], m["net_per_idea"]),
                         (2,1,"-3","-6"))

    def test_unknown_never_becomes_flat(self):
        plan, pin, refs, data = self.inputs([(A,)], [0], [[(A,30,40)]], {"B": {(0,A):"unknown"}})
        with self.assertRaisesRegex(ValueError, "incomplete_decisions"):
            audit.freeze(plan, pin, refs, assignments(plan))
        # The lower-level diagnostic still records partial answers.
        frozen = linked.freeze(refs)
        r = linked.compare_three(refs, frozen, release(refs, frozen, data))
        self.assertEqual((r["status"], r["shared"], r["separate"]), ("incomplete",None,None))


class StatisticalChecks(TestCase):
    def test_clustered_null(self):
        def tail(n, k):
            return F(sum(comb(n,j) for j in range(k,n+1)), 2**n)
        threshold = next(k for k in range(100,201) if tail(200,k) <= F(1,20))
        self.assertEqual(threshold,113)
        self.assertLess(tail(200,130), F(14,1000000))
        self.assertGreater(tail(20,13), F(13,100))
        self.assertEqual(round(float(tail(20,(threshold+9)//10)),6),0.251722)

    def test_unseen_tail(self):
        self.assertEqual(F(99,100)*1 + F(1,100)*(-100), F(-1,100))
        self.assertGreater(F(99,100)**100, F(36,100))

    def test_mean_vs_capital(self):
        for first, second in permutations([F(10,100), F(-95,1000)]):
            self.assertEqual((first+second)/2, F(25,10000))
            self.assertEqual((1+first)*(1+second)-1, F(-45,10000))
