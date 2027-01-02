"""python3 -B -m unittest -v test_enot_identity. Все карты, источники и окна вымышлены."""
from dataclasses import replace
from itertools import combinations, permutations
from types import SimpleNamespace
import unittest

from enot_identity import Entry, Resolver, Window, annotate


A, B, C, D, E = (f"2001-01-0{i}" for i in range(1, 6))
OLD = Window("TOKEN-X", A, B, "V1", "M1", "Contract-1")
NEW = replace(OLD, symbol="TOKEN-Y", start=B, end=C)
R1 = Entry(OLD, "issue-1", "group-1", "example-1", A, accepted=True)
R2 = Entry(NEW, "issue-1", "group-1", "example-2", B, accepted=True)


class TestIdentity(unittest.TestCase):
    def test_rename_and_boundaries(self):
        book = Resolver("r1", [R1, R2])
        result = book.compare(OLD, NEW, asof=C)
        self.assertEqual(result.relation, "same_instrument")
        self.assertEqual(result.left.sources, ("example-1",))
        self.assertEqual(result.right.sources, ("example-2",))
        self.assertFalse(result.clean)
        self.assertTrue(result.review)
        self.assertEqual(book.resolve(replace(NEW, symbol=OLD.symbol), asof=C).reason, "no_evidence")
        self.assertEqual(book.resolve(replace(OLD, end=C), asof=C).reason, "gap")

    def test_all_context_fields_required(self):
        book = Resolver("r1", [R1])
        for key in ("contract", "market", "venue", "symbol"):
            for value in (None, "", "?", "*", "  "):
                q = replace(OLD, **{key: value})
                self.assertEqual(book.resolve(q, asof=E).reason, "missing_context")
                self.assertEqual(book.compare(OLD, q, asof=E).relation, "open")
        for q in (replace(OLD, contract="contract-1"), replace(OLD, venue="V2"), replace(OLD, market="M2")):
            self.assertEqual(book.resolve(q, asof=E).reason, "no_evidence")

    def test_no_automatic_rewrite(self):
        book = Resolver("r1", [R1])
        for symbol in ("TOKEN-X.P", "1000TOKEN-X", "TOKEN-XUSDT", "token-x", "TOKENX"):
            self.assertEqual(book.resolve(replace(OLD, symbol=symbol), asof=C).status, "open")

    def test_separate_scopes_same_family(self):
        for changed in ({"venue": "V2"}, {"market": "M2"}, {"contract": "Contract-2"}):
            right = replace(OLD, **changed)
            entry = replace(R1, window=right)
            shared = Resolver("r1", [R1, entry]).compare(OLD, right, asof=C)
            self.assertEqual(shared.relation, "same_family")
            self.assertTrue(shared.review)
            different = Resolver("r2", [R1, replace(entry, family="group-2")]).compare(OLD, right, asof=C)
            self.assertEqual(different.relation, "different")
            self.assertFalse(different.clean)

    def test_ambiguous_overlapping_or_changed_issue(self):
        q = replace(OLD, end=C)
        renamed = replace(R2, window=replace(NEW, symbol=OLD.symbol))
        for entry in (replace(renamed, instrument="issue-2"), replace(renamed, family="group-2")):
            book = Resolver("r1", [R1, entry])
            self.assertEqual(book.resolve(q, asof=D).reason, "conflict_or_change")
            self.assertEqual(book.resolve(OLD, asof=D).status, "resolved")
        for entry in (replace(R1, instrument="issue-2"),
                      replace(R1, window=replace(OLD, symbol="ALT"), family="group-2")):
            self.assertEqual(Resolver("r1", [R1, entry]).resolve(OLD, asof=D).status, "open")
        book = Resolver("r1", [R1, replace(R2, family="group-2")])
        self.assertEqual(book.compare(OLD, NEW, asof=D).relation, "open")

    def test_visible_evidence_only(self):
        late = replace(R1, source="new-evidence", available=D, instrument="issue-2")
        book = Resolver("r1", [R1, late])
        before = book.resolve(OLD, asof=C)
        self.assertEqual(before, Resolver("r0", [R1]).resolve(OLD, asof=C))
        self.assertEqual(book.resolve(OLD, asof=D).status, "open")
        self.assertEqual(Resolver("r2", [late]).resolve(OLD, asof=C).reason, "no_evidence")
        self.assertEqual(book.resolve(OLD, asof=A).reason, "future_window")
        pending = Resolver("r3", [R1, replace(R1, accepted=False)])
        self.assertEqual(pending.resolve(OLD, asof=C).reason, "unconfirmed")

    def test_order_duplicates_and_gaps(self):
        q = replace(OLD, end=C)
        next_entry = replace(R2, window=replace(NEW, symbol=OLD.symbol))
        for entries in permutations([R1, next_entry, replace(R1, source="duplicate")]):
            answer = Resolver("r1", entries).resolve(q, asof=D)
            self.assertEqual(answer.status, "resolved")
            self.assertEqual(answer.sources, ("duplicate", "example-1", "example-2"))
        gap = replace(next_entry, window=replace(next_entry.window, start=B+"T00:00:00.000001Z"))
        self.assertEqual(Resolver("r1", [R1, gap]).resolve(q, asof=D).reason, "gap")

    def test_all_subsets_of_small_intervals_against_discrete_oracle(self):
        days = [A, B, C, D, E]
        slices = list(combinations(range(len(days)), 2))
        q = replace(OLD, end=E)
        for mask in range(1 << len(slices)):
            chosen = [(i, j) for bit, (i, j) in enumerate(slices) if mask & (1 << bit)]
            entries = [replace(R1, window=replace(OLD, start=days[i], end=days[j])) for i, j in chosen]
            expected = all(any(i <= day < j for i, j in chosen) for day in range(4))
            self.assertEqual(Resolver("r1", entries).resolve(q, asof=E).status == "resolved", expected)

    def test_bad_times_and_bad_registry(self):
        book = Resolver("r1", [R1])
        for t in (None, "bad", "2001-02-30", "2001-01-01T05:00+02:00", B, D):
            self.assertEqual(book.resolve(replace(OLD, start=t), asof=E).reason, "invalid_time")
        self.assertEqual(book.resolve(OLD, asof=B+"T00:00:00+00:00").status, "resolved")
        self.assertEqual(book.resolve(OLD, asof=None).status, "open")
        self.assertRaises(ValueError, Resolver, "", [])
        for changed in ({"source": ""}, {"family": "?"}, {"instrument": "*"}, {"available": None},
                        {"accepted": "yes"}, {"window": replace(OLD, end=A)}):
            self.assertRaises(ValueError, Resolver, "r1", [replace(R1, **changed)])

    def test_preserve_legacy_alert_and_result(self):
        right = replace(OLD, contract="Contract-2")
        book = Resolver("r1", [R1, replace(R1, window=right, family="group-2")])
        legacy = SimpleNamespace(coin=lambda x: x)
        def reject(_):
            raise ValueError("unsupported")
        answer = book.compare(OLD, right, asof=C, versions=[("x", legacy), ("y", SimpleNamespace(coin=reject))])
        self.assertEqual(answer.legacy, (("x", True), ("y", None)))
        self.assertEqual(answer.relation, "different")
        self.assertTrue(answer.review)
        old = {"verdict": "видели", "clean": False, "seen": [("mock", None)]}
        result = annotate(old, answer)
        self.assertFalse(result["clean"])
        self.assertTrue(result["identity_review"])
        self.assertEqual({k: result[k] for k in old}, old)
        self.assertNotIn("identity", old)
        self.assertRaises(ValueError, annotate, {"clean": True}, answer)


if __name__ == "__main__":
    unittest.main()
