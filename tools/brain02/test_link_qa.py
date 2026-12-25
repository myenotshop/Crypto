import json
import tempfile
import unittest
from pathlib import Path
import fixture as fx
from journal import Journal, load
from link_m1 import inspect, binding_source, SOURCE
from test_link_m1 import event, sample, T, S, ID

TAB = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
B = dict(source=SOURCE, mode="fixture", tab=TAB)


def e(n, status="early", ms=500, stream=1, **tick):
    a = dict(event(status, ms), **B, seq=n, stream=stream)
    a["tick"].update(tick)
    return a


def look(*events, stream=1, through=0, rows=None):
    label = binding_source(dict(B, symbol=S, stream=stream, through=through), S, "fixture")
    packet = dict(B, v=2, through=events[-1]["seq"], events=list(events))
    return inspect(rows or sample(label), packet, ID, T)


def seen(r):
    return [x["status"] for x in r["timeline"]]


class QA(unittest.TestCase):
    def test_1_gap_with_future_exchange(self):
        r = look(e(1), e(2, "unknown", 59000, exchange=T+62000, price=None))
        self.assertEqual((seen(r), r["coverage"]), (["early", "unknown"], "partial"))

    def test_2_gap_with_broken_exchange(self):
        for bad in ("bad", 1.5, -1):
            r = look(e(1), e(2, "unknown", 1000, exchange=bad))
            self.assertEqual((seen(r), r["coverage"]), (["early", "unknown"], "partial"))

    def test_3_cancel_with_clock_ahead(self):
        r = look(e(1), e(2, "cancelled", 60050, exchange=T+60120))
        self.assertEqual((seen(r), r["coverage"]), (["early"], "partial"))

    def test_4_late_binding(self):
        self.assertEqual(look(e(1), through=1)["coverage"], "partial")

    def test_5_damaged_bar(self):
        for bar in (None, "x", T+1):
            with self.assertRaises(ValueError):
                look(e(1), dict(e(2, "cancelled", 900), bar=bar))

    def test_6_dispute_after_decision_is_separate(self):
        r = look(e(1), e(2, "confirmed", 60000), e(3, "unknown", 60200, exchange=T+60199))
        self.assertEqual((seen(r), r["coverage"]), (["early", "confirmed"], "observed_only"))
        self.assertTrue(r.get("minute_disputed_later"))
        r = look(e(1), e(2, "unknown", 60200, exchange=None))
        self.assertFalse(r.get("minute_disputed_later"))

    def test_7_card_recorded_late(self):
        with tempfile.TemporaryDirectory() as d:
            j = Journal(":memory:", lambda: T+600000)
            for row in sample(binding_source(dict(B, symbol=S, stream=1, through=0), S, "fixture")):
                j.add({k: v for k, v in row.items() if k[0] != "_"})
            p = Path(d)/"x.jsonl"
            rows = load(p, j.export(p))
            j.close()
        self.assertTrue(look(e(1), rows=rows).get("recorded_late"))
        self.assertFalse(look(e(1)).get("recorded_late"))

    def test_8_impossible_transitions(self):
        for second in ("early", "closeOnly"):
            self.assertEqual(look(e(1), e(2, second, 60000))["coverage"], "partial")

    def test_9_cursor_contradiction(self):
        with self.assertRaises(ValueError):
            look(e(1), e(2, ms=900, stream=2), stream=2)

    def test_10_hole_after_decision(self):
        self.assertEqual(look(e(1), e(2, "unknown", 60200), e(4, "unknown", 60300))["coverage"], "observed_only")

    def test_13_equal_time_is_marked_unknown(self):
        r=look(e(1),e(2,"cancelled",60100))
        self.assertEqual(seen(r),["early"])
        self.assertTrue(r["order_uncertain"]);self.assertEqual(r["coverage"],"partial")

    def test_12_clock_drift_fails_closed(self):
        a=e(1);b=e(2,"cancelled",800)
        b["tick"]["local"]+=4
        with self.assertRaises(ValueError):look(a,b)

    def test_11_status_type(self):
        with self.assertRaises(ValueError):
            look(dict(e(1), status=[]))


class Holds(unittest.TestCase):
    """Проходит и до поправки."""
    def test_no_snapshot(self):
        rows = [r for r in sample() if r["kind"] != "snapshot"]
        with self.assertRaises(ValueError):
            look(e(1), rows=rows)

    def test_dispute_before_decision(self):
        r = look(e(1), e(2, "confirmed", 60000), e(3, "unknown", 60050))
        self.assertEqual(r["coverage"], "partial")

    def test_window_500(self):
        r = look(*(e(n, "early" if n % 2 else "cancelled", 500+n) for n in range(102, 602)))
        self.assertEqual((r["coverage"], r["sequence_gap"]), ("partial", True))

