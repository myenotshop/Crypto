"""HQ-BRAIN-02. Independent synthetic timing checks. Python 3.9+, no network.
Only for comparable, paired events on a common time axis in milliseconds.
Both event clocks have a known error bound. Arrival uses one local clock.
An observed ordering is not a trade signal or evidence of causality.
"""
from dataclasses import dataclass, replace
from itertools import product
from typing import Optional
import unittest


@dataclass(frozen=True)
class Observation:
    event: int
    arrival: int
    error: Optional[int]
    verified_at: Optional[int]
    complete: Optional[bool]


def assess(spot, perp, cutoff, max_age=250):
    """Report only what was knowable at cutoff. max_age is a fixture setting."""
    rows = (spot, perp)
    if any(r is None or r.arrival > cutoff for r in rows):
        return 'missing', None
    for r in rows:
        if r.error is None or r.error < 0 or r.event - r.error > r.arrival:
            return 'clock_unknown', None
        if r.verified_at is not None and r.verified_at < r.arrival:
            return 'clock_unknown', None
    if any(r.verified_at is not None and r.verified_at <= cutoff and r.complete is False for r in rows):
        return 'gap', None
    if any(cutoff - (r.event - r.error) > max_age for r in rows):
        return 'stale', None
    if any(r.verified_at is None or r.verified_at > cutoff or r.complete is not True for r in rows):
        return 'not_verified', None
    delta = perp.event - spot.event
    margin = spot.error + perp.error
    if abs(delta) <= margin:
        return 'overlap', None
    return 'ordered', ('spot' if delta > 0 else 'perp')


def example(t, delay, error=2):
    return Observation(t, t+delay, error, t+delay+1, True)


def sweep():
    # Artificial grid. Not a distribution of market latencies.
    stats = dict(pairs=0, arrival_reversed=0, arrival_ties=0, wrong_order=0, uncertain=0)
    for difference, delay_s, delay_p in product((-40,-10,-2,2,10,40), (5,20,60,120), (5,20,60,120)):
        s, p = example(1000,delay_s), example(1000+difference,delay_p)
        stats['pairs'] += 1
        stats['arrival_reversed'] += (p.arrival-s.arrival)*difference < 0
        stats['arrival_ties'] += p.arrival == s.arrival
        reason, lead = assess(s,p,max(s.arrival,p.arrival)+1)
        stats['uncertain'] += reason != 'ordered'
        stats['wrong_order'] += lead is not None and lead != ('spot' if difference>0 else 'perp')
    return stats


class Check(unittest.TestCase):
    def setUp(self):
        self.s = example(1000,90)
        self.p = example(1020,5)

    def test_reversal(self):
        self.assertLess(self.p.arrival, self.s.arrival)
        self.assertEqual(assess(self.s,self.p,1091),('ordered','spot'))

    def test_reverse_symbols(self):
        self.assertEqual(assess(self.p,self.s,1091),('ordered','perp'))

    def test_missing_and_future_identical(self):
        self.assertEqual(assess(None,self.p,1089),assess(self.s,self.p,1089))
        self.assertEqual(assess(self.s,self.p,1089),('missing',None))

    def test_no_peeking(self):
        bad = replace(self.s,complete=False)
        self.assertEqual(assess(bad,self.p,1090),assess(self.s,self.p,1090))
        self.assertEqual(assess(bad,self.p,1090),('not_verified',None))
        self.assertEqual(assess(bad,self.p,1091),('gap',None))

    def test_missing_content_proof(self):
        self.assertEqual(assess(replace(self.s,complete=None),self.p,1091),('not_verified',None))

    def test_overlapping_intervals(self):
        self.assertEqual(assess(replace(self.s,error=19),self.p,1091),('overlap',None))

    def test_touch(self):
        self.assertEqual(assess(replace(self.s,error=18),self.p,1091),('overlap',None))

    def test_unknown_error(self):
        self.assertEqual(assess(replace(self.s,error=None),self.p,1091),('clock_unknown',None))

    def test_stale_even_if_other_fresh(self):
        self.assertEqual(assess(self.s,self.p,1250),('stale',None))

    def test_inverted_clock(self):
        self.assertEqual(assess(replace(self.s,event=1095),self.p,1091),('clock_unknown',None))

    def test_grid(self):
        stats = sweep()
        self.assertEqual((stats['pairs'],stats['uncertain'],stats['wrong_order']),(96,32,0))
        self.assertGreater(stats['arrival_reversed'],0)


if __name__ == "__main__":
    print(sweep())
    unittest.main()
