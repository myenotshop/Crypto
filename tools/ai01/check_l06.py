"""AI01 · open design checks for HM-L06. Synthetic fixtures only.
Not an Enot implementation, a trading signal or an independent test set.
Run: python3 -B tools/ai01/check_l06.py -v
"""
from dataclasses import dataclass, replace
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


def view(rows, t, *, tolerance=None, mutation=None):
    """Check the arithmetic of the two open windows only, slots 1 to 7.
    Window length, stream and tick unit are specified before replay.
    """
    if type(t) is not int or t < 1:
        return ("wait", "decision time")
    if rows is None:
        return ("wait", "missing or duplicate")
    cut = t + int(mutation == "future")
    end = min(cut, 7)
    bars = []
    for b in rows:
        # An undated record cannot enter an as-of snapshot. If needed, its
        # slot remains missing. Do not inspect the payload of a future record.
        if not isinstance(b, Bar) or type(b.received) is not int or b.received > cut:
            continue
        if type(b.end) is not int or b.end < 1:
            return ("wait", "invalid time")
        if b.end > end or b.final is False:
            continue
        if b.final is not True:
            return ("wait", "finality")
        bars.append(b)
    bars.sort(key=lambda b: b.end)
    if [b.end for b in bars] != list(range(1, end + 1)):
        return ("wait", "missing or duplicate")
    if any(b.stream != "SIM/M1/v1" or b.received < b.end or
           any(type(x) is not int for x in (b.low, b.high, b.opening, b.close)) or
           not (0 < b.low <= min(b.opening, b.close) <=
                max(b.opening, b.close) <= b.high) for b in bars):
        return ("wait", "invalid")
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


if __name__ == "__main__":
    unittest.main()
