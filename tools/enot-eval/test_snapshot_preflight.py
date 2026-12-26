"""Simultaneous synthetic decisions must be admissible before any disclosure."""
import json
from pathlib import Path
import subprocess
import sys
from unittest import TestCase
from unittest.mock import Mock, patch

import linked
import test_paired_order as fixture
from test_trial import A, B, C, D

PAIR = [[(A, 60, 90)], [(B, 60, 50)]]
BOTH = {(0, A): "now", (1, B): "now"}
ERROR = "Need explicit snapshot sequence"


def image(refs):
    return {f: f.read_bytes() for folder, _ in refs for f in folder.iterdir()}


class Preflight(TestCase):
    def prepare(self, roles, groups=PAIR, offsets=(0, 0)):
        driver = fixture.Paired()
        self.addCleanup(driver.doCleanups)
        return driver.decisions(groups, roles, offsets=offsets)

    def test_before_first_write_in_either_order_and_after_restart(self):
        refs, _ = self.prepare({"local": BOTH}, PAIR + [[(C, 80, 90)]], [0, 0, -1])
        before = image(refs)
        expected = f"{ERROR} for local at {D}: ['0:snap', '1:snap']"
        with patch.object(linked.trial, "persist") as write:
            for order in (refs, refs[::-1]):
                with self.assertRaises(ValueError) as raised:
                    linked.freeze(iter(order))
                self.assertEqual(str(raised.exception), expected)
            write.assert_not_called()
        program = """import sys, json
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import linked
try:
    linked.freeze([(Path(f), pin) for f, pin in json.loads(sys.argv[2])])
except ValueError as e:
    print(e)
"""
        out = subprocess.check_output([sys.executable, "-I", "-B", "-c", program,
            str(Path(linked.__file__).parent), json.dumps(refs, default=str)], text=True)
        self.assertEqual(out.strip(), expected)
        self.assertEqual(image(refs), before)

    def test_uncertainty_is_not_a_pass(self):
        for choice in ("legacy", "unknown", "bad-intent"):
            with self.subTest(choice=choice):
                refs, _ = self.prepare({"B": {(0, A): "now", (1, B): choice}})
                before = image(refs)
                with self.assertRaisesRegex(ValueError, ERROR + " for B"):
                    linked.freeze(refs)
                self.assertEqual(image(refs), before)

    def test_disjoint_actors_wait_and_multiple_cards_in_one_snapshot(self):
        groups = [[(A, 60, 90), (C, 60, 80)], PAIR[1]]
        refs, out = self.prepare({"local": {(0, A): "now", (0, C): "now", (1, B): "wait"},
                                  "A": {(1, B): "now"}}, groups)
        self.check_nets(refs, out, {"local": 28, "A": -12})

    def check_nets(self, refs, outcomes, expected):
        frozen = linked.freeze(refs)
        self.assertEqual(linked.freeze(refs), frozen)
        receipts = []
        for obj in outcomes:
            loader = Mock(return_value=obj)
            receipts.append(linked.release_next(refs, frozen, receipts, loader))
            loader.assert_called_once_with()
        result = linked.evaluate(refs, frozen, receipts)
        for role, net in expected.items():
            self.assertEqual({r["net"] for r in result[role]["diagnostic"]["runs"]}, {net})
        self.assertEqual(result["B"]["status"], "no_entry")

    def test_millisecond_controls(self):
        for shift, net in ((1, 28), (-1, -12)):
            refs, out = self.prepare({"local": BOTH}, offsets=(0, shift))
            self.check_nets(refs, out, {"local": net})

    def test_restore_rechecks_even_with_matching_digest(self):
        refs, _ = self.prepare({"local": BOTH})
        with patch.object(linked, "_check_snapshot_order"):
            frozen = linked.freeze(refs)
        loader = Mock()
        before = image(refs)
        with self.assertRaisesRegex(ValueError, ERROR):
            linked.release_next(refs, frozen, [], loader)
        loader.assert_not_called()
        self.assertEqual(image(refs), before)

    def test_already_bound_suffix_does_not_strand_prefix(self):
        refs, _ = self.prepare({})
        frozen = linked.freeze(refs[1:])
        before = image(refs)
        with self.assertRaisesRegex(ValueError, "Cannot replace a sealed file"):
            linked.freeze(refs)
        self.assertEqual(image(refs), before)
        self.assertEqual(linked.freeze(refs[1:]), frozen)
