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


def view(rows, t, *, tolerance=1, mutation=None):
    """Check the arithmetic of the two open windows only, slots 1 to 7.
    Window length, stream and tick unit are specified before replay.
    """
    cut = t + int(mutation == "future")
    end = min(cut, 7)
    bars = sorted((b for b in rows if b.received <= cut and b.end <= end and b.final),
                  key=lambda b: b.end)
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


class OpenExamples(unittest.TestCase):
    def test_pair(self):
        self.assertEqual(view(sample(), 6), ("pair", ((2, 112, 3), (5, 111, 6))))
        self.assertEqual(view(sample(), 7), view(sample(), 6))

    def test_flat_top(self):
        flat = sample(h6=111)
        self.assertEqual(view(flat, 6), ("wait", "shelf edge", ((2, 112, 3),)))
        self.assertEqual(view(flat, 7), ("possible shelf", ((2, 112, 3),)))

    def test_mutations(self):
        flat = sample(h6=111)
        self.assertEqual(view(flat, 7, mutation="ties")[0], "pair")
        self.assertEqual(view(flat, 7, mutation="drop")[0], "no match")
        self.assertEqual(view(sample(), 7, mutation="body")[0], "no match")
        self.assertEqual(view(sample(), 5, mutation="future")[0], "pair")
        self.assertNotEqual(view(sample(), 5, mutation="future"),
                            view(flat, 5, mutation="future"))

    def test_prefix(self):
        first = view(sample()[:5], 5)
        self.assertEqual(first, ("wait", "right bar", ((2, 112, 3),)))
        for h6 in (101, 110, 111, 112, 113, 400):
            for h7 in (101, 104, 111, 115):
                bars = sample(h6=h6)
                self.assertEqual(view(bars[:6]+(Bar(7, 7, h7),), 5), first)
        self.assertEqual(view(sample()[:5]+(Bar(6, 6, 0),), 5), first)

    def test_preserve_first_answer(self):
        for h6 in (110, 111):
            case = sample(h6=h6)
            first = view(case[:6], 6)
            for h7 in (104, 111, 113, 160):
                later = case[:6]+(Bar(7, 7, h7),)
                self.assertEqual(view(later, 6), first)
                if h7 > 112:
                    self.assertEqual(view(later, 7)[0], "crossed")
            self.assertEqual(view(case, 6), first)

    def test_receipt(self):
        bars = sample()
        delayed = bars[:5]+(replace(bars[5], received=7),)+bars[6:]
        self.assertEqual(view(delayed, 6), ("wait", "missing or duplicate"))
        self.assertEqual(view(delayed, 7), ("pair", ((2, 112, 3), (5, 111, 7))))
        self.assertEqual(view(tuple(reversed(delayed)), 7), view(delayed, 7))

    def test_quality(self):
        bars = sample()
        for wrong in ((), (bars[2], bars[2]), (replace(bars[2], final=False),),
                      (replace(bars[2], high=99),), (replace(bars[2], stream="X"),)):
            self.assertEqual(view(bars[:2]+wrong+bars[3:], 7)[0], "wait")

    def test_bounds(self):
        for tol in (None, -1, True):
            self.assertEqual(view(sample(), 7, tolerance=tol)[:2], ("wait", "tolerance"))
        self.assertEqual(view(sample(), 7, tolerance=0)[0], "no match")
        self.assertEqual(view(sample(h5=112), 7, tolerance=0)[0], "pair")
        self.assertEqual(view(sample(h5=113), 7)[0], "crossed")


if __name__ == "__main__":
    unittest.main()
