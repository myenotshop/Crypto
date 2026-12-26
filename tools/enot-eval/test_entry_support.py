"""One covered sequence gap. Entry witnesses are hypotheses, not receipts."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

import entry_eligibility as entry
import linked
import listing_radar as lr
import test_entry_eligibility as fx
from test_entry_eligibility import A, B, F, M, P, PLAN, change, mark, play, seal


class EntrySupport(TestCase):
    def check(self, feed, possible, restart=False):
        r = play(feed, restart=restart)
        self.assertEqual(r["entry_evidence"]["status"], "checked")
        self.assertIsNone(r["shared"])
        found = set()
        for case in r["conditional_envelope"]:
            detail = case["entry_support"]
            proposal = detail["hypothetical_change"]
            denied = frozenset(uid for _, uid in case["denied"])
            if proposal is None:
                self.assertEqual(detail["status"], "impossible")
                continue
            self.assertEqual(detail["status"], "witnessed")
            self.assertEqual(proposal["seq"], r["entry_evidence"]["missing_seq"])
            self.assertGreater(proposal["effective_ms"], M.at_ms)
            ev, marks, _ = lr._read(PLAN, [mark(M, 0), *feed, proposal], F)
            real = [entry.verdict(PLAN.initial, ev, marks, u, P)[0] for u in (A, B)]
            self.assertNotIn("unproven", real)
            self.assertEqual(denied, {u for u, s in zip((A, B), real) if s == "denied"})
            found.add(denied)
        self.assertEqual(found, {frozenset(x) for x in possible})
        return r

    def test_replay_does_not_settle_pending_entries(self):
        with patch.object(linked, "INITIAL", 182):
            r = self.check([seal(1)], [(), (A,), (B,)])
        self.assertEqual(len(r["conditional_envelope"]), 4)
        self.assertEqual(r["entry_evidence"]["retrospective_cash"],
                         [(170,)*3, (178,)*3, (190,)*3])
        for acc in r["entry_round"]["variants"][0]["accounts"].values():
            self.assertIsNone(acc["settled"])
            self.assertEqual([x["amount"] for x in acc["decisions"]], [91, 91])

    def test_capital_skip_suppresses_retrospective_total(self):
        r = self.check([seal(1)], [(), (A,), (B,)], True)
        self.assertIsNone(r["entry_evidence"]["retrospective_cash"])

    def test_visible_stop_or_terminal_changes_impossible_branch(self):
        self.check([change(1, "stop", A, P-2, P+50), seal(2)], [(), (A,), (A,B)])
        self.check([change(1, "delist", A, P-2, P+50), seal(2)], [(A,), (A,B)])

    def test_forced_transition_and_new_generation(self):
        self.check([change(2, "go", A, P-2, P+50), seal(2)], [()])
        self.check([change(2, "list", "TEST-A#2", P, P+50), seal(2)], [(A,)])

    def test_same_millisecond_and_tighter_earlier_mark(self):
        limit = dict(seal(0), through_ms=P-1, got_ms=P)
        # Only an earlier sequence at P can justify the observed resumption.
        r = self.check([limit, change(2, "go", A, P, P+1), seal(2)], [()])
        witness = r["conditional_envelope"][0]["entry_support"]["hypothetical_change"]
        self.assertEqual((witness["seq"], witness["kind"], witness["effective_ms"]),
                         (1, "stop", P))
        bad = play([limit, change(1, "go", A, P, P+1), seal(2)])
        self.assertEqual(bad["entry_evidence"]["status"], "inconsistent")
        self.assertIsNone(bad["entry_evidence"]["retrospective_cash"])

    def test_unbounded_and_large_gaps_are_not_enumerated(self):
        for feed, reason in (([], "no_mark"), ([seal(2)], "not_one_gap"),
                             ([seal(2**63-1)], "not_one_gap"), ([seal(1)]*65, "search_limit")):
            r = play(feed)
            self.assertEqual(r["entry_evidence"]["reason"], reason)
            self.assertEqual(len(r["conditional_envelope"]), 4)
            self.assertTrue(all(x["entry_support"]["status"] == "unchecked"
                                for x in r["conditional_envelope"]))

    def test_entry_witness_does_not_prove_a_sale(self):
        with patch.object(linked, "INITIAL", 182), patch.object(fx, "PLAN", replace(PLAN, exit_wait_ms=0)):
            early = play([seal(1)])
            unclear = play([change(1, "unclear", A, P, P+50), seal(2)])
        self.assertIsNone(early["entry_evidence"]["retrospective_cash"])
        self.assertEqual(unclear["entry_evidence"]["reason"], "unknown_scope")
        self.assertEqual(len(early["conditional_envelope"]), 9)

    def test_actual_late_fill_excluded_from_search(self):
        rows = [dict(uid=A), dict(uid=B)]
        plan = replace(PLAN, exit_wait_ms=0)
        base = [mark(M, 0), seal(1)]
        result = lr._entry_support(plan, base, rows)
        for uid in (A, B):
            after = base + [change(1, "stop", uid, P, F+1)]
            self.assertEqual(lr._entry_support(plan, after, rows), result)

    def test_hidden_unclear_is_not_a_witness(self):
        # The missing first message could be unclear for A. It cannot
        # explicitly resume A after the visible second message at P.
        with patch.object(fx, "PLAN", replace(PLAN, exit_wait_ms=0)):
            r = play([change(2, "stop", A, P, P+50), seal(2)])
        self.assertEqual(r["entry_evidence"]["status"], "partial")
        cases = {tuple(uid for _, uid in c["denied"]): c["entry_support"]["status"]
                 for c in r["conditional_envelope"]}
        self.assertEqual(cases, {(): "unchecked", (A,): "witnessed",
                                 (B,): "impossible", (A,B): "witnessed"})
