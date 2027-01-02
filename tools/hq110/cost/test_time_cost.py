"""Только вымышленные данные, включая имитацию формата наблюдаемой записи в памяти процесса."""
import io
import unittest
from unittest.mock import patch
from time_cost import compare, measure, load


def record(side="A", scale=1, index=0):
    def ms(t):
        return index * 10_000 + scale * t
    def span(actor, kind, a, b, **extra):
        return dict(actor=actor, kind=kind, start=ms(a), end=ms(b), **extra)
    return dict(run=side + str(index), pair=str(index), version=side, cache="cold", origin="synthetic",
                unit="example", volume=4, accepted=4, input="mock-" + str(index), protocol="mock-rules",
                source="test-only", issued=ms(0), ready=ms(40), review=ms(60), verified=ms(100), next=ms(120),
                required_readers=2, checks={"time": True, "meaning": True}, missed=0, errors=0, losses=0,
                interventions=2, meter="model-units", spent=10,
                spans=[span("A", "read", 0, 30), span("B", "read", 10, 40),
                       span("C", "wait", 25, 50, reason="queue"), span("C", "check", 60, 70),
                       span("B", "rework", 70, 90, return_id="1"), span("A", "rework", 75, 85, return_id="1"),
                       span("C", "check", 90, 100)])


def mock_input(side="A", scale=1, index=0):
    # Проверка чтения штатного формата на макете. Файлов и фактических замеров нет.
    return dict(record(side, scale, index), origin="observed")


class CostTest(unittest.TestCase):
    def test_parallelism_and_unknown_gap(self):
        row = record()
        r = measure(row)
        self.assertEqual((r["cycle_ms"], r["worker_ms"], r["work_ms"]), (100, 110, 80))
        self.assertEqual(r["workers"], {"A": 40, "B": 50, "C": 20})
        self.assertEqual((r["wait_only_ms"], r["wait_with_work_ms"], r["unknown_ms"]), (10, 15, 10))
        self.assertEqual(r["waits"][0]["reason"], "queue")
        self.assertEqual(r["gaps"], [[50, 60]])
        self.assertEqual((r["returns"], r["rework_ms"]), (1, 20))
        self.assertEqual((r["to_ready_ms"], r["ready_to_review_ms"], r["review_to_result_ms"]), (40, 20, 40))
        self.assertEqual((r["ready_to_next_ms"], r["after_result_ms"]), (80, 20))
        self.assertEqual(r["cost_per_accepted"], 2.5)
        self.assertEqual(measure(dict(row, spans=list(reversed(row["spans"])))), r)

    def test_union_against_discrete_count(self):
        for start in range(0, 100, 5):
            row = record()
            row["spans"].append(dict(actor="D", kind="work", start=start, end=100))
            r = measure(row)
            totals = [0, 0, 0]
            for t in range(100):
                kinds = {s["kind"] for s in row["spans"] if s["start"] <= t < s["end"]}
                totals[0 if kinds - {"wait"} else 1 if kinds else 2] += 1
            self.assertEqual([r["work_ms"], r["wait_only_ms"], r["unknown_ms"]], totals)

    def test_unknown_cost_and_unrecorded_next(self):
        r = measure(dict(record(), spent=None, meter=None, next=None))
        self.assertIsNone(r["cost_per_accepted"])
        self.assertIsNone(r["ready_to_next_ms"])
        self.assertIsNone(r["after_result_ms"])
        self.assertIsNone(measure(dict(record(), accepted=0))["cost_per_accepted"])

    def test_reject_bad_boundaries_and_values(self):
        for changes in [dict(issued=-1), dict(ready=61), dict(review=100), dict(verified=99),
                        dict(next=99), dict(required_readers=True), dict(volume=3), dict(spent=-1),
                        dict(meter=None), dict(errors=0.5), dict(checks={}), dict(checks={"x": 1}),
                        dict(cache="unknown"), dict(source=""), dict(spans=[{}])]:
            with self.subTest(changes=changes):
                self.assertRaises(ValueError, measure, dict(record(), **changes))
        for i, change in [(0, {"end": 0}), (0, {"start": -1}), (1, {"actor": "A"}),
                          (2, {"reason": ""}), (4, {"return_id": ""}), (6, {"end": 101})]:
            row = record()
            row["spans"][i].update(change)
            self.assertRaises(ValueError, measure, row)

    def test_quality_regressions_suppress_ratio(self):
        a, b = mock_input("A", 2), mock_input("B")
        for change in [dict(accepted=3), dict(accepted=3, missed=1), dict(errors=1), dict(losses=1),
                       dict(checks={"time": True, "meaning": False}), dict(checks={"time": True}),
                       dict(spans=b["spans"][1:]), dict(spans=b["spans"][:-1]), dict(spans=[])]:
            result = compare([a], [dict(b, **change)])
            self.assertTrue(result["blocked"])
            self.assertIsNone(result["speed_ratio"])
        result = compare([dict(a, required_readers=1)], [dict(b, required_readers=1, spans=b["spans"][1:])])
        self.assertIn("fewer_readers", result["blocked"])

    def test_missing_pairs_and_incompatible_conditions(self):
        a, b = mock_input("A", 2), mock_input("B")
        for change in [dict(input="other"), dict(volume=5, accepted=5), dict(protocol="new"), dict(cache="warm"),
                       dict(cache="recovery"), dict(pair="other"), dict(unit="clip"), dict(required_readers=1)]:
            result = compare([a], [dict(b, **change)])
            self.assertIsNone(result["speed_ratio"])
        self.assertRaises(ValueError, compare, [a, a], [b])
        self.assertRaises(ValueError, compare, [a], [a])
        self.assertRaises(ValueError, compare, [], [b])
        more = dict(b, run="B1", pair="1", input="mock-1")
        self.assertIn("overlapping_cycles", compare([a, mock_input("A", 2, 1)], [b, more])["blocked"])

    def test_measured_format_and_mock_protection(self):
        r = compare([mock_input("A", 2)], [mock_input("B")])
        self.assertEqual(r["speed_ratio"], 2)
        self.assertIsNone(r["before"]["p95_ms"])
        self.assertEqual(r["after"]["median_ms"], 100)
        result = compare([record("A", 2)], [record("B")])
        self.assertIsNone(result["speed_ratio"])
        self.assertEqual(result["blocked"], ["synthetic"])

    def test_nearest_rank_and_ratio_of_totals(self):
        a = [mock_input("A", i + 1, i) for i in range(20)]
        b = [mock_input("B", 10, i) for i in range(20)]
        result = compare(a, b[::-1])
        self.assertEqual(result["before"]["p95_ms"], 1900)
        self.assertEqual(result["before"]["median_ms"], 1050)
        self.assertEqual(result["speed_ratio"], 1.05)
        self.assertEqual(result["before"]["cost_per_accepted"], 2.5)
        self.assertEqual(result["after"]["interventions"], 40)
        self.assertEqual(result["after"]["returns"], 20)
        self.assertIsNone(compare(a[:2], [b[0], dict(b[1], meter="other")])["after"]["cost_per_accepted"])
        self.assertIsNone(compare(a[:19], b[:19])["before"]["p95_ms"])

    def test_duplicate_json_key(self):
        with patch("builtins.open", return_value=io.StringIO('{"checks":{"ok":false,"ok":true}}\n')):
            self.assertRaises(ValueError, load, "in-memory")


if __name__ == "__main__":
    unittest.main()
