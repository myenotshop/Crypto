"""AI01 · open design checks for HM-L06. Synthetic fixtures only.
Not an Enot implementation, a trading signal or an independent test set.
Run: python3 -B tools/ai01/check_l06.py -v
"""
from dataclasses import dataclass, replace
from typing import Optional, Tuple
import unittest


@dataclass(frozen=True)
class Bar:
    end: int
    received: int
    high: int
    low: int = 97
    opening: int = 100
    close: int = 101
    final: bool = True
    stream: str = "SIM/M1/v1"


def sample(h5=111, h6=110):
    return tuple(Bar(i, i, h) for i, h in
                 enumerate((106, 112, 107, 106, h5, h6, 104), 1))


@dataclass(frozen=True)
class Evidence:
    """Slots are one-based. Times assume the supplied tolerance is fixed before replay."""
    t: object
    tolerance: Optional[int]
    answer: tuple
    bars: Tuple[Bar, ...] = ()
    delta_ticks: Optional[int] = None  # high[slot 5] minus high[slot 2], even before confirmation
    complete_at: Optional[int] = None  # availability of the entire requested prefix
    pattern_known_at: Optional[int] = None  # only for a current pair or shelf
    first_breach: Optional[Tuple[int, int, int]] = None  # slot, high, availability through that slot
    skill: str = "HM-L06"
    version: str = "1.2"


def check(rows, t, *, tolerance=None, mutation=None):
    """Evidence for the open exercise. Only validated as-of data can be exported."""
    tol = tolerance if type(tolerance) is int and tolerance >= 0 else None
    bars, error = _snapshot(rows, t, mutation)
    if error:
        return Evidence(t, tol, error)
    answer = _classify(bars, tol, mutation)
    delta = bars[4].high - bars[1].high if len(bars) >= 5 else None
    complete = max(b.received for b in bars)
    known = None
    if answer[0] == "pair":
        known = max(b.received for b in bars[:6])
    elif answer[0] == "possible shelf":
        known = complete
    breach = None
    if len(bars) >= 3 and bars[0].high < bars[1].high > bars[2].high:
        for b in bars[3:]:
            if b.high > bars[1].high:
                breach = (b.end, b.high, max(x.received for x in bars[:b.end]))
                break
    return Evidence(t, tol, answer, tuple(bars), delta, complete, known, breach)


def view(rows, t, *, tolerance=None, mutation=None):
    return check(rows, t, tolerance=tolerance, mutation=mutation).answer


def _snapshot(rows, t, mutation):
    """Check the arithmetic of the two open windows only, slots 1 to 7.
    Window length, stream and tick unit are specified before replay.
    """
    if type(t) is not int or t < 1:
        return (), ("wait", "decision time")
    if rows is None:
        return (), ("wait", "missing or duplicate")
    cut = t + int(mutation == "future")
    end = min(cut, 7)
    bars = []
    for b in rows:
        # An undated record cannot enter an as-of snapshot. If needed, its
        # slot remains missing. Do not inspect the payload of a future record.
        if not isinstance(b, Bar) or type(b.received) is not int or b.received > cut:
            continue
        if type(b.end) is not int or b.end < 1:
            return (), ("wait", "invalid time")
        if b.end > end or b.final is False:
            continue
        if b.final is not True:
            return (), ("wait", "finality")
        bars.append(b)
    bars.sort(key=lambda b: b.end)
    if [b.end for b in bars] != list(range(1, end + 1)):
        return (), ("wait", "missing or duplicate")
    if any(b.stream != "SIM/M1/v1" or b.received < b.end or
           any(type(x) is not int for x in (b.low, b.high, b.opening, b.close)) or
           not (0 < b.low <= min(b.opening, b.close) <=
                max(b.opening, b.close) <= b.high) for b in bars):
        return (), ("wait", "invalid")
    return bars, None


def _classify(bars, tolerance, mutation):
    end = len(bars)
    h = [b.high if mutation != "body" else max(b.opening, b.close) for b in bars]
    pivots = tuple((i+1, h[i], max(x.received for x in bars[i-1:i+2]))
                   for i in range(1, len(h)-1)
                   if h[i-1] < h[i] and
                   (h[i] >= h[i+1] if mutation == "ties" else h[i] > h[i+1]))
    if type(tolerance) is not int or tolerance < 0:
        return ("wait", "tolerance", pivots)
    if end < 6:
        return ("wait", "right bar", pivots)
    # Only the pair of slots 2 and 5 is scored. These slots are never input labels.
    if max(h[2:]) > h[1]:
        return ("crossed", pivots)
    if (tuple(p[0] for p in pivots) == (2, 5) and h[1]-h[4] <= tolerance):
        return ("pair", pivots)
    if h[3] < h[4] == h[5] and h[1]-h[4] <= tolerance and mutation != "drop":
        if end < 7:
            return ("wait", "shelf edge", pivots)
        if h[6] < h[5]:
            return ("possible shelf", pivots)
    return ("no match", pivots)


def one_tick(rows, t, *, mutation=None):
    # Explicit test parameter for the published open examples only.
    return view(rows, t, tolerance=1, mutation=mutation)


class OpenExamples(unittest.TestCase):
    def test_pair(self):
        self.assertEqual(one_tick(sample(), 6), ("pair", ((2, 112, 3), (5, 111, 6))))
        self.assertEqual(one_tick(sample(), 7), one_tick(sample(), 6))

    def test_flat_top(self):
        flat = sample(h6=111)
        self.assertEqual(one_tick(flat, 6), ("wait", "shelf edge", ((2, 112, 3),)))
        self.assertEqual(one_tick(flat, 7), ("possible shelf", ((2, 112, 3),)))

    def test_mutations(self):
        flat = sample(h6=111)
        self.assertEqual(one_tick(flat, 7, mutation="ties")[0], "pair")
        self.assertEqual(one_tick(flat, 7, mutation="drop")[0], "no match")
        self.assertEqual(one_tick(sample(), 7, mutation="body")[0], "no match")
        self.assertEqual(one_tick(sample(), 5, mutation="future")[0], "pair")
        self.assertNotEqual(one_tick(sample(), 5, mutation="future"),
                            one_tick(flat, 5, mutation="future"))

    def test_prefix(self):
        first = one_tick(sample()[:5], 5)
        self.assertEqual(first, ("wait", "right bar", ((2, 112, 3),)))
        for h6 in (101, 110, 111, 112, 113, 400):
            for h7 in (101, 104, 111, 115):
                bars = sample(h6=h6)
                self.assertEqual(one_tick(bars[:6]+(Bar(7, 7, h7),), 5), first)
        self.assertEqual(one_tick(sample()[:5]+(Bar(6, 6, 0),), 5), first)

    def test_preserve_first_answer(self):
        for h6 in (110, 111):
            case = sample(h6=h6)
            first = one_tick(case[:6], 6)
            for h7 in (104, 111, 113, 160):
                later = case[:6]+(Bar(7, 7, h7),)
                self.assertEqual(one_tick(later, 6), first)
                if h7 > 112:
                    self.assertEqual(one_tick(later, 7)[0], "crossed")
            self.assertEqual(one_tick(case, 6), first)

    def test_receipt(self):
        bars = sample()
        delayed = bars[:5]+(replace(bars[5], received=7),)+bars[6:]
        self.assertEqual(one_tick(delayed, 6), ("wait", "missing or duplicate"))
        self.assertEqual(one_tick(delayed, 7), ("pair", ((2, 112, 3), (5, 111, 7))))
        self.assertEqual(one_tick(tuple(reversed(delayed)), 7), one_tick(delayed, 7))

    def test_quality(self):
        bars = sample()
        for wrong in ((), (bars[2], bars[2]), (replace(bars[2], final=False),),
                      (replace(bars[2], high=99),), (replace(bars[2], stream="X"),)):
            self.assertEqual(one_tick(bars[:2]+wrong+bars[3:], 7)[0], "wait")

    def test_bounds(self):
        for tol in (None, -1, True):
            self.assertEqual(view(sample(), 7, tolerance=tol)[:2], ("wait", "tolerance"))
        self.assertEqual(view(sample(), 7, tolerance=0)[0], "no match")
        self.assertEqual(view(sample(h5=112), 7, tolerance=0)[0], "pair")
        self.assertEqual(one_tick(sample(h5=113), 7)[0], "crossed")


class InputContract(unittest.TestCase):
    def test_omitted_tolerance(self):
        for h6 in (110, 111):
            bars = sample(h6=h6)
            result = view(bars, 7)
            self.assertEqual(result, view(bars, 7, tolerance=None))
            self.assertEqual(result[:2], ("wait", "tolerance"))
            self.assertEqual(result[2], one_tick(bars, 7)[1])

    def test_final_flag_must_be_boolean(self):
        bars = sample()
        for flag in ("false", "true", 1, 0, None, [], False):
            wrong = bars[:5]+(replace(bars[5], final=flag),)+bars[6:]
            self.assertEqual(one_tick(wrong, 6)[0], "wait")
        self.assertEqual(one_tick(bars+(replace(bars[5], final=False),), 6),
                         one_tick(bars, 6))

    def test_receipt_and_end_types(self):
        bars = sample()
        for k in ("received", "end"):
            for value in (None, True, "6", 6.0, -1):
                wrong = bars[:5]+(replace(bars[5], **{k: value}),)+bars[6:]
                self.assertEqual(one_tick(wrong, 6)[0], "wait")
        for t in (None, 0, -1, 6.0, "6", True):
            self.assertEqual(one_tick(bars, t), ("wait", "decision time"))
        self.assertEqual(one_tick(None, 6)[0], "wait")

    def test_unavailable_payload(self):
        bars = sample()
        for update in (dict(final="false"), dict(end=None), dict(high=None),
                       dict(high=1000), dict(stream="wrong")):
            late = replace(bars[5], received=8, **update)
            self.assertEqual(one_tick(bars+(late,), 7), one_tick(bars, 7))
            self.assertEqual(one_tick(bars+(late,), 8)[0], "wait")
        # A message without a valid receipt cannot revise an earlier decision.
        undated = replace(bars[5], received=None, high=120)
        self.assertEqual(one_tick(bars+(undated,), 7), one_tick(bars, 7))

    def test_missing_sixth_then_conflict(self):
        bars = sample()
        late = replace(bars[5], received=8, high=111)
        replay = bars[:5]+bars[6:]+(late,)
        self.assertEqual(one_tick(replay, 7)[0], "wait")
        self.assertEqual(one_tick(replay, 8)[0], "possible shelf")
        self.assertEqual(one_tick(bars+(late,), 8)[0], "wait")
        self.assertEqual(one_tick(bars+(late,), 7)[0], "pair")


class TimingEvidence(unittest.TestCase):
    def test_shelf_receipt(self):
        flat = sample(h6=111)
        for r in (7, 8, 9):
            delayed = flat[:6]+(replace(flat[6], received=r),)
            result = check(delayed, 9, tolerance=1)
            self.assertEqual(result.answer, one_tick(flat, 7))
            self.assertEqual(result.pattern_known_at, r)
            self.assertEqual(result.delta_ticks, -1)
            if r > 7:
                before = check(delayed, r-1, tolerance=1)
                self.assertEqual(before.answer[0], "wait")
                self.assertIsNone(before.pattern_known_at)
                self.assertEqual(before, check(flat[:6], r-1, tolerance=1))

    def test_pair_and_snapshot_times(self):
        bars = sample()
        late = bars[:6]+(replace(bars[6], received=9),)
        result = check(late, 9, tolerance=1)
        self.assertEqual((result.pattern_known_at, result.complete_at), (6, 9))
        for i in range(6):
            changed = list(bars)
            changed[i] = replace(bars[i], received=8)
            self.assertEqual(check(changed, 8, tolerance=1).pattern_known_at, 8)

    def test_keep_conditions(self):
        for high, tol, label in ((111, 1, "pair"), (111, 2, "pair"),
                                 (112, 0, "pair"), (111, 0, "no match"),
                                 (113, 1, "crossed"), (111, None, "wait")):
            result = check(sample(h5=high), 6, tolerance=tol)
            self.assertEqual((result.skill, result.t, result.tolerance,
                              result.delta_ticks, result.answer[0]),
                             ("HM-L06", 6, tol, high-112, label))
            if label != "pair":
                self.assertIsNone(result.pattern_known_at)

    def test_breach_is_not_a_confirmed_pivot(self):
        early = check(sample(h5=113), 5, tolerance=1)
        self.assertEqual(early.first_breach, (5, 113, 5))
        self.assertEqual(early.answer, ("wait", "right bar", ((2, 112, 3),)))
        for high in (113, 160):
            bars = sample()[:6]+(Bar(7, 8, high),)
            self.assertIsNone(check(bars, 6, tolerance=1).first_breach)
            self.assertEqual(check(bars, 8, tolerance=1).first_breach, (7, high, 8))

    def test_full_evidence_prefix(self):
        for t in (5, 6):
            for h6 in (110, 111):
                bars = sample(h6=h6)
                expected = check(bars[:t], t, tolerance=1)
                for value in (104, 111, 113, None):
                    changed = bars[:t]+(replace(bars[t], high=value),)+bars[t+1:]
                    self.assertEqual(check(reversed(changed), t, tolerance=1), expected)
        self.assertNotEqual(check(sample(), 5, tolerance=1),
                            check(sample(), 5, tolerance=1, mutation="future"))


if __name__ == "__main__":
    unittest.main()
