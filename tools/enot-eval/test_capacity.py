"""Synthetic gate before any outcome, independent timing oracle."""
from itertools import product
from random import Random
from unittest import TestCase
from unittest.mock import Mock, patch

import linked
import test_paired_order as fixture
from test_trial import A

H = 60000


class Capacity(TestCase):
    def decisions(self, n, width=1, first="now", step=H, actor="local"):
        symbols = [A] + [f"TEST-{i}" for i in range(1, width)]
        groups = [[(s, 30, 35) for s in symbols] for _ in range(n)]
        choices = {(i, s): first if i == 0 else "now" for i in range(n) for s in symbols}
        return fixture.Paired.decisions(self, groups, {actor: choices}, offsets=[i*step for i in range(n)])[0]

    def test_small_oracle(self):
        rng = Random(199)
        for _ in range(150):
            wait = rng.randrange(3)
            times = [rng.randrange(4)*H + rng.randrange(3) for i in range(6)]
            decisions = set(times)
            counts = [len(decisions.intersection(d+H+k for d,k in zip(times, offsets)))
                      for offsets in product(range(wait+1), repeat=len(times))]
            self.assertEqual(linked._bounds(times, wait)[:2], (min(counts), max(counts)))

    def test_windows_and_path_cap(self):
        times = [i*H for i in range(10)]
        self.assertEqual(linked._bounds(times, 0), (9,9,512))
        self.assertEqual(linked._bounds(times, 1), (0,9,512))
        self.assertEqual(linked._bounds([i*(H+1) for i in range(10)], 0), (0,0,1))
        self.assertEqual(linked._bounds([0]*12+[H], None), (0,1,4096))
        self.assertEqual(linked._bounds([0]*13+[H], None), (0,1,4097))

    def test_nine_delayed_ties_stop_before_writes_and_on_restore(self):
        refs = self.decisions(10, step=H+1000, actor="B")
        report = linked.capacity(reversed(refs))
        self.assertEqual(report["B"]["ties"], "possible")
        self.assertEqual(report["local"]["max_ties"], 0)
        with patch.object(linked.trial,"persist") as persist:
            with self.assertRaisesRegex(ValueError, "capacity for B"):
                linked.freeze(refs)
            persist.assert_not_called()
        with patch.object(linked, "_require_capacity"):
            frozen = linked.freeze(refs)
        loader = Mock()
        with self.assertRaisesRegex(ValueError, "capacity for B"):
            linked.release_next(refs, frozen, [], loader)
        loader.assert_not_called()
        self.assertFalse(any((p/"outcome.started").exists() for p,_ in refs))

    def test_pass_wait_and_optional(self):
        for first in ("wait","pass"):
            refs = self.decisions(10, first=first)
            self.assertEqual(linked.capacity(refs)["local"]["max_ties"], 8)
            self.assertTrue(linked.freeze(refs))
        for first in ("legacy", "unknown"):
            refs = self.decisions(10, first=first)
            risk = linked.capacity(refs)["local"]
            self.assertEqual((risk["max_ties"],risk["path_bound_capped"]), (9,1024))
            with self.assertRaisesRegex(ValueError, "capacity"):
                linked.freeze(refs)

    def test_paths_overflow_with_one_tie(self):
        refs = self.decisions(2, width=5)
        risk = linked.capacity(refs)["local"]
        self.assertEqual((risk["max_ties"],risk["paths"]), (1,"possible"))
        with self.assertRaisesRegex(ValueError,"capacity"):
            linked.freeze(refs)
        self.assertFalse(any((p/"cohort.json").exists() for p,_ in refs))
