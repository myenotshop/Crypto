"""Integration probes for the display-only consumer boundary, synthetic labels only.

This is a test harness, not a new history verification implementation or a live UI.
The independent request (gate, tick, revision) never comes from the received card.
"""
import json
import sqlite3
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from card1157 import Revision, Refused, issue_card, read_history
from durable1150 import DurableJournal
from recover07 import TICKS


class Consumer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.sqlite"
        self.j = DurableJournal.create(self.path)
        # Negative signal tick, arbitrary spacing and guess=0 (not the ACK fixture).
        self.times = tuple((-200 + 7*i, -198 + 7*i) for i in range(TICKS))
        self.gate = self.j.register(dict(why="weakened", at=-201, claim="z"*64),
                                    790, 0, self.times)

    def step(self, i, label=None):
        if label is not None:
            self.j.observe(self.gate, *self.times[i-1], label)
        return self.j.advance(self.gate, i)["receipt"]["card"]

    def revision(self):
        # Fixture obtains the expected revision from the committed writer, separately.
        # Not a production authority or proof of rollback by itself.
        snap = self.j.snapshot(self.gate)
        return Revision(snap["events"], snap["tip"])

    def display(self, card, pin, tick, *, older=False):
        # Test stand for the presentation boundary; no action consumer.
        try:
            h = read_history(self.path, card, gate=self.gate, revision=pin,
                             as_of=tick, superseded_ok=older)
        except Refused as exc:
            return ("unavailable", exc.code)
        c = h.claim
        self.assertEqual(c["current_skill"], "unknown")
        self.assertIsNone(c["current_probability"])
        self.assertIsNone(c["answer"])
        self.assertIs(c["admission"], False)
        self.assertEqual(c["as_of"], tick)
        self.assertEqual(h.revision, pin)
        self.assertNotIn("p0", c)
        # Whitelist only historical state, no authority/decision/probability.
        return ("historical", c["gate_state_at_last_receipt"], c["last_receipt_at"],
                h.newer_events, c["historical_evidence"])

    def test_nondefault_guess_second_window_and_history_only(self):
        self.step(0)
        # First window all wrong; second all correct. The independent expected
        # state is not inferred from the serialized card.
        for i in range(1, 51):
            self.assertEqual(self.step(i, 1)["state"], "waiting")
        expected = None
        for i in range(51, TICKS):
            w = self.step(i, 0)
            if w["state"] != "waiting":
                expected = i
                break
        self.assertIsNotNone(expected)
        self.assertGreaterEqual(expected, 51)
        self.assertEqual(w["state"], "opened")
        self.assertEqual(w["window"], 1)
        tick = self.times[expected][0]
        pin = self.revision()
        before = sha256(self.path.read_bytes()).hexdigest()
        for requested in (tick-1, tick, tick+122):
            card, issued = issue_card(self.path, self.gate, requested)
            self.assertEqual(issued, pin)
            shown = self.display(card, pin, requested)
            if requested < tick:
                self.assertEqual(shown[1], "waiting")
                self.assertIsNone(shown[4])
            else:
                self.assertEqual(shown[1], "opened")
                self.assertEqual(shown[4]["window_index"], 1)
                self.assertEqual(shown[4]["age_from_opening_ticks"], requested-tick)
                self.assertEqual(shown[4]["observed_correct_at_opening"], expected-50)
                self.assertEqual(shown[4]["observed_wrong_at_opening"], 0)
        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(), before)

    def test_observation_without_receipt_then_same_slice_is_filled(self):
        tick = self.times[1][0]
        self.step(0)
        old, oldpin = issue_card(self.path, self.gate, tick)
        self.j.observe(self.gate, *self.times[0], 0)
        self.assertEqual(self.display(old, oldpin, tick), ("unavailable", "journal_moved_on"))
        shown = self.display(old, oldpin, tick, older=True)
        self.assertEqual(shown[:4], ("historical", "waiting", self.times[0][0], 1))
        self.step(1)
        self.assertEqual(self.display(old, oldpin, tick, older=True),
                         ("unavailable", "slice_superseded"))
        new, _ = issue_card(self.path, self.gate, tick)
        self.assertEqual(self.display(new, self.revision(), tick)[:4],
                         ("historical", "waiting", tick, 0))

    def test_snapshot_is_not_a_live_permission_after_release(self):
        self.step(0)
        tick = self.times[0][0]
        payload, pin = issue_card(self.path, self.gate, tick)
        import card1157
        build = card1157._build
        def advance_after_transaction(*args):
            self.step(1, 0)
            return build(*args)
        # Deterministic writer interleaving after the read transaction. Correct
        # snapshot may return, but must not be advertised as current live state.
        with patch("card1157._build", advance_after_transaction):
            shown = self.display(payload, pin, tick)
        self.assertEqual(shown[:4], ("historical", "waiting", tick, 0))
        self.assertGreater(self.revision().events, pin.events)
        self.assertEqual(self.display(payload, pin, tick),
                         ("unavailable", "journal_moved_on"))
        self.assertEqual(self.display(payload, pin, tick, older=True)[3], 2)

    def test_refusal_removes_prior_display_no_fallback(self):
        self.step(0)
        tick = self.times[0][0]
        payload, pin = issue_card(self.path, self.gate, tick)
        self.assertEqual(self.display(payload, pin, tick)[0], "historical")
        # New render must return only refusal, never the last successful object.
        for bad, wanted, at in ((payload, None, tick), (payload, pin, tick+1),
                                (payload+b" ", pin, tick)):
            shown = self.display(bad, wanted, at)
            self.assertEqual(shown[0], "unavailable")
            self.assertEqual(len(shown), 2)
        self.path.unlink()
        self.assertEqual(self.display(payload, pin, tick),
                         ("unavailable", "journal_unavailable"))
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
