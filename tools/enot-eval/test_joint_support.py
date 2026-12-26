"""Evidence for two synthetic listings, one shared feed and two deadlines."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import entry_eligibility as entry
import linked
import listing_radar as lr
from memory import as_bytes
import test_entry_eligibility as fx
from test_entry_eligibility import A, B, F, M, P, change, mark, seal


Q, E = P+60000, P+65000
PLAN = replace(fx.PLAN, exit_wait_ms=5000)


def cover(n):
    return dict(seal(n), through_ms=Q, got_ms=Q+100)


def play(messages):
    # Expand only the fixture writer's capture. M.deadline_ms still equals F.
    with patch.object(fx, "PLAN", PLAN), patch.object(fx, "F", E):
        return fx.play(messages)


def outcomes(report, status):
    def label(case):
        return "".join("D" if (M.snapshot, u) in case["denied"] else
                       "H" if (M.snapshot, u) in case["blocked_exits"] else "S"
                       for u in (A, B))
    return {label(c) for c in report["conditional_envelope"]
            if c["joint_support"]["status"] == status}


class JointSupport(TestCase):
    def test_one_unknown_cannot_block_both_sales(self):
        feed = [seal(1), cover(1)]
        with patch.object(linked, "INITIAL", 182):
            report = play(feed)
        self.assertEqual(len(report["conditional_envelope"]), 9)
        self.assertEqual(outcomes(report, "witnessed"), {"SS","DS","SD","HS","SH"})
        self.assertEqual(outcomes(report, "impossible"), {"DD","DH","HD","HH"})
        self.assertIsNone(report["entry_round"]["variants"][0]["accounts"]["local"]["settled"])
        for branch in report["conditional_envelope"]:
            proposal = branch["joint_support"]["hypothetical_change"]
            if proposal is None:
                continue
            self.assertEqual((proposal["seq"], proposal["got_ms"]), (1, E))
            ev, marks, _ = lr._read(PLAN, [mark(M, 0), *feed, proposal], E)
            for u in (A, B):
                denied = (M.snapshot, u) in branch["denied"]
                self.assertEqual(entry.verdict(PLAN.initial, ev, marks, u, P)[0],
                                 "denied" if denied else "allowed")
                if not denied:
                    blocked = (M.snapshot, u) in branch["blocked_exits"]
                    self.assertEqual(entry.verdict(PLAN.initial, ev, marks, u, Q, closing=True)[0],
                                     "denied" if blocked else "allowed")
            acc = branch["shared"][0]["accounts"][0]
            if branch["blocked_exits"]:
                self.assertEqual((acc["fees"], acc["net"]), (3, None))
                self.assertEqual(acc["open_keys"], branch["blocked_exits"])
                self.assertIn(acc["cash"], (79, 99))

    def test_late_delisting_distinguishes_entry_from_exit(self):
        previous = None
        for at, expected in ((P, "DS"), (P+1, "HS")):
            for got in (F+1, E):
                r = play([seal(1), change(1, "delist", A, at, got), cover(1)])
                self.assertEqual(outcomes(r, "observed"), {expected})
                self.assertEqual(r["joint_evidence"]["through_ms"], E)
                self.assertEqual(r["joint_evidence"]["entry_deadline_ms"], F)
                self.assertIsNone(r["joint_evidence"]["missing_seq"])
                self.assertEqual([x["status"] for x in r["attempts"]], ["unproven"]*2)
                early = (r["attempts"], r["entry_round"], r["entry_evidence"],
                         [(x["denied"],x["entry_support"]) for x in r["conditional_envelope"]])
                if previous:
                    self.assertEqual(early, previous)
                previous = early

    def test_exact_deadline(self):
        r = play([seal(1), change(1, "stop", A, P, F), cover(1)])
        self.assertEqual(r["attempts"][0]["status"], "denied")
        self.assertNotIn("conditional_envelope", r)

    def test_exit_only_gap_and_no_coverage(self):
        r = play([seal(0), cover(1)])
        self.assertEqual(outcomes(r, "witnessed"), {"SS", "HS", "SH"})
        self.assertEqual(outcomes(r, "impossible"), {"HH"})
        self.assertNotIn("entry_evidence", r)
        for feed, reason in (([seal(1)], "no_mark"), ([seal(1),cover(2)], "not_one_gap"),
                             ([seal(2),cover(2)], "not_one_gap")):
            r = play(feed)
            self.assertEqual(r["joint_evidence"]["reason"], reason)
            self.assertEqual(len(outcomes(r, "unchecked")), 9)

    def test_visible_change_can_force_or_allow_a_pair(self):
        feed = [seal(1), cover(2)]
        banned = play(feed+[change(2, "stop_exit", A, P+2, P+300)])
        self.assertIn("HH", outcomes(banned, "witnessed"))
        resumed = play(feed+[change(2, "go_exit", A, P+2, P+300)])
        self.assertEqual(outcomes(resumed, "witnessed"), {"SS"})
        self.assertEqual(len(outcomes(resumed, "impossible")), 8)

    def test_unclear_is_not_a_proof(self):
        for n, count in ((1, 3), (2, 9)):
            r = play([change(1, "unclear", A, P, P+50), seal(n), cover(n)])
            self.assertEqual(r["joint_evidence"]["reason"], "unknown_scope")
            self.assertEqual(len(outcomes(r, "unchecked")), count)

    def test_conflicting_prefix_is_not_a_proof(self):
        r = play([change(2, "go_exit", A, P, P+30), change(3, "go_exit", B, P, P+30),
                  seal(3), cover(3)])
        self.assertEqual(r["joint_evidence"]["status"], "inconsistent")
        self.assertEqual(len(outcomes(r, "unchecked")), 9)

    def test_verified_replay_and_changed_witness(self):
        with TemporaryDirectory() as tmp, patch.object(fx, "PLAN", PLAN), patch.object(fx, "F", E):
            args = PLAN, *fx.prepare(Path(tmp), [seal(1), cover(1)])
            quote = dict(snapshot=M.snapshot, through_ms=Q, prices={A:100,B:80},
                         received_ms={A:Q,B:Q})
            done = [lr.release_next(*args, [], lambda: quote)]
            report = lr.compare(*args, done)
            lr.verify_report(*args, done, as_bytes(report))
            branch = next(c for c in report["conditional_envelope"]
                          if c["joint_support"]["status"] == "witnessed")
            branch["joint_support"]["hypothetical_change"]["seq"] += 1
            with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                lr.verify_report(*args, done, as_bytes(report))

    def test_hidden_unclear_alone_does_not_certify_a_pair(self):
        r = play([change(2, "stop", A, P, P+50), seal(2), cover(2)])
        self.assertEqual(r["joint_evidence"]["status"], "partial")
        self.assertEqual(outcomes(r, "witnessed"), {"DS", "DD", "DH"})
        self.assertEqual(outcomes(r, "unchecked"), {"SS", "HS"})

    def test_entry_prefix_does_not_predict_later_coverage(self):
        one = play([seal(1), cover(1)])
        two = play([seal(1), change(1, "stop_exit", A, P+1, F+1),
                    change(2, "stop_exit", B, P+1, F+1), cover(2)])
        self.assertEqual(one["attempts"], two["attempts"])
        self.assertEqual(one["entry_evidence"], two["entry_evidence"])
        self.assertIn("HH", outcomes(one, "impossible"))
        self.assertEqual(outcomes(two, "observed"), {"HH"})
