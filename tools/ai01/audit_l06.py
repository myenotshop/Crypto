"""Independent checks of AI01 v1.2 evidence on the published seven-slot exercise.

From tools/ai01 run python3 -I -B audit_l06.py. No hidden evaluation inputs.
Slot numbers below are one-based. These fixtures must never score a model.
"""
from collections import Counter
from dataclasses import replace
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_l06 import Bar, check


def bars(h5, h6, h7, delivery):
    highs = (106, 112, 107, 106, h5, h6, h7)
    return tuple(Bar(i, received, high) for i, (received, high) in
                 enumerate(zip(delivery, highs, strict=True), 1))


def expected(rows, t, tol):
    """Oracle restricted to the fixed first four highs and declared variations.

    Replay arrival buckets to timestamp each complete prefix. The close time
    alone is insufficient. Do not use the classifier's snapshot or pivots.
    """
    limit = min(7, t)
    seen, ready, arrived = {}, {}, {}
    for clock in range(1, t + 1):
        for x in rows:
            if x.received == clock and x.end <= limit:
                seen[x.end] = x
                arrived[x.end] = clock
        for stop in range(1, limit + 1):
            if stop not in seen:
                break
            ready.setdefault(stop, clock)
    if limit not in ready:
        return (("wait", "missing or duplicate"), (), None, None, None, None)
    window = tuple(seen[i] for i in range(1, limit + 1))
    highs = {i: seen[i].high for i in seen}
    peaks = []
    for i in range(2, limit):
        triple = range(i - 1, i + 2)
        values = [highs[j] for j in triple]
        if values.count(max(values)) == 1 and values.index(max(values)) == 1:
            peaks.append((i, highs[i], max(arrived[j] for j in triple)))
    peaks = tuple(peaks)
    delta = highs[5] - 112 if limit >= 5 else None
    breach = next(((i, highs[i], ready[i]) for i in range(5, limit + 1)
                   if highs[i] > 112), None)
    known = None
    if tol is None:
        answer = ("wait", "tolerance", peaks)
    elif limit < 6:
        answer = ("wait", "right bar", peaks)
    elif breach:
        answer = ("crossed", peaks)
    elif -delta > tol:
        answer = ("no match", peaks)
    elif highs[5] > highs[6]:
        answer, known = ("pair", peaks), ready[6]
    elif highs[5] == highs[6] and limit == 6:
        answer = ("wait", "shelf edge", peaks)
    elif highs[5] == highs[6] and highs[7] < highs[6]:
        answer, known = ("possible shelf", peaks), ready[7]
    else:
        answer = ("no match", peaks)
    return answer, window, delta, ready[limit], known, breach


def history(rows, tol):
    """Distinguish an earlier published pair from a shape inferred later.

    Recompute only as-of answers, never promote a time of prefix availability
    into a claim that the full-window answer at that time was a pair.
    """
    published = None
    for t in range(5, max(x.received for x in rows) + 1):
        evidence = check(rows, t, tolerance=tol)
        if evidence.answer[0] == "pair" and published is None:
            published = t
        if evidence.first_breach:
            return ("pair_then_breach" if published is not None else "breach_without_prior_pair",
                    published, evidence.first_breach, t)
    return ("pair" if published is not None else "no_published_pair", published, None, None)


class EvidenceAudit(unittest.TestCase):
    def test_arrival_grid(self):
        # Include out-of-order receipts, equal arrival times and a late first pivot.
        timings = [(1, 2, z, 4, u, v, w) for z, u, v, w in
                   product((3, 8), (5, 9), (6, 8), (7, 8, 9))]
        counts = Counter()
        for x, y, z, receipts, t, tol in product(
                range(110, 114), range(110, 114), (104, 112, 113), timings,
                range(5, 10), (None, 0, 1, 2)):
            seq = bars(x, y, z, receipts)
            e = check(reversed(seq), t, tolerance=tol)
            self.assertEqual((e.version, e.skill, e.t, e.tolerance), ("1.2", "HM-L06", t, tol))
            self.assertEqual((e.answer, e.bars, e.delta_ticks, e.complete_at,
                              e.pattern_known_at, e.first_breach), expected(seq, t, tol),
                             (x, y, z, receipts, t, tol))
            self.assertEqual(e, check([q for q in seq if q.received <= t], t, tolerance=tol))
            counts[e.answer[0]] += 1
        self.assertEqual(sum(counts.values()), 23040)
        print(dict(sorted(counts.items())))

    def test_validated_window_vs_earliest_prefix(self):
        seq = bars(111, 110, 104, (1, 2, 3, 4, 5, 8, 9))
        self.assertEqual(check(seq, 8, tolerance=1).answer, ("wait", "missing or duplicate"))
        e = check(seq, 9, tolerance=1)
        self.assertEqual((e.pattern_known_at, e.complete_at), (8, 9))
        self.assertEqual(history(seq, 1), ("pair", 9, None, None))

    def test_breach_does_not_rewrite_the_first_answer(self):
        normal = tuple(range(1, 8))
        a = bars(111, 110, 113, normal)
        b = bars(113, 110, 104, normal)
        c = bars(111, 110, 113, (1, 2, 3, 4, 5, 8, 9))
        self.assertEqual(history(a, 1), ("pair_then_breach", 6, (7, 113, 7), 7))
        self.assertEqual(history(b, 1), ("breach_without_prior_pair", None, (5, 113, 5), 5))
        self.assertEqual(history(c, 1), ("breach_without_prior_pair", None, (7, 113, 9), 9))
        self.assertEqual(check(a, 6, tolerance=1).answer[0], "pair")
        self.assertEqual(history(a[:6] + (Bar(7, 7, 112),), 1), ("pair", 6, None, None))

    def test_bad_or_conflicting_receipt_cannot_leak_partial_fields(self):
        seq = bars(111, 111, 104, range(1, 8))
        for bad in (dict(high=1010), dict(final="true"), dict(stream="other"), dict(high=0)):
            changed = seq + (replace(seq[-1], received=8, **bad),)
            self.assertEqual(check(changed, 7, tolerance=1), check(seq, 7, tolerance=1))
            e = check(changed, 8, tolerance=1)
            self.assertEqual(e.answer[0], "wait")
            self.assertEqual((e.bars, e.delta_ticks, e.pattern_known_at, e.first_breach,
                              e.complete_at), ((), None, None, None, None))


if __name__ == "__main__":
    unittest.main()
