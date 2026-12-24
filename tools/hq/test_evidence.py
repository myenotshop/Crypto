"""Offline contract examples for the lab. No calls to a model or broker."""
from dataclasses import dataclass
from itertools import permutations
import unittest


@dataclass(frozen=True)
class Note:
    topic: str
    at: int  # time of availability, seconds in this fixture
    kind: str
    value: str


def known(notes, topic, at):
    """Keep independent evidence types separate. Conflicting observations stay visible."""
    result = {}
    for note in notes:
        if note.topic != topic or note.at > at:
            continue
        result.setdefault(note.kind, set()).add((note.at, note.value))
    return {key: sorted(values) for key, values in result.items()}


# Explicit test inputs. The original plan is unknown, so PLAN is a sentinel.
PLAN = Note("SPK", 0, "plan", "original")
LIVE = Note("SPK", 11329, "open_usd", "1399.11")
PANEL = Note("SPK", 11419, "shown_pct", "4.43")
COMMENT = Note("SPK", 11474, "spoken_pct", "6")
SET = (PLAN, LIVE, PANEL, COMMENT)


class Evidence(unittest.TestCase):
    def test_order(self):
        for sample in permutations(SET):
            with self.subTest(order=sample):
                state = known(sample, "SPK", 12000)
                self.assertEqual(state["shown_pct"], [(11419, "4.43")])
                self.assertEqual(state["plan"], [(0, "original")])
                self.assertNotIn("net", state)

    def test_missing_panel(self):
        self.assertNotIn("shown_pct", known([PLAN, LIVE, COMMENT], "SPK", 12000))

    def test_comment_optional(self):
        state = known(SET[:-1], "SPK", 12000)
        self.assertEqual(state["shown_pct"], [(11419, "4.43")])
        self.assertNotIn("spoken_pct", state)

    def test_no_future(self):
        self.assertEqual(set(known(SET, "SPK", 11418)), {"plan", "open_usd"})

    def test_duplicate_or_conflict(self):
        rival = Note("SPK", 11419, "shown_pct", "4.34")
        values = known([PANEL, PANEL, rival], "SPK", 12000)["shown_pct"]
        self.assertEqual(len(values), 2)

    def test_other_topic(self):
        self.assertEqual(known(SET, "other", 12000), {})

    def test_priority_history(self):
        # Synthetic sequence: late information cannot overwrite an earlier review.
        timeline = [Note("case", 40, "priority", "defer"),
                    Note("case", 70, "priority", "revisit")]
        self.assertEqual(known(timeline, "case", 60)["priority"], [(40, "defer")])
        self.assertEqual(known(timeline, "case", 70)["priority"],
                         [(40, "defer"), (70, "revisit")])


if __name__ == "__main__":
    unittest.main()
