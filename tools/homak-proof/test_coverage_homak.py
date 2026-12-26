"""Проверки на искусственных данных без сети и без записи в проект."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from coverage_homak import audit, NOTES, SUBS


class TestCoverage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / NOTES).mkdir(parents=True)
        (self.root / SUBS).mkdir()
        self.source = self.root / SUBS / "1. Тест.srt"
        self.notes = self.root / NOTES / "Хомяк-1-реплики.md"
        self.catalog = {"1": (self.source.name, 3)}
        self.blocks = [
            "1\n00:00:00,000 --> 00:00:01,000\nпервая\nвторая строка",
            "2\n00:00:13,000 --> 00:00:14,000\nвторая",
            "3\n00:00:14,000 --> 00:00:15,000\nтретья",
        ]
        self.source.write_text("\n\n".join(self.blocks), encoding="utf-8")
        self.header = "| SRT | Время | Вывод |\n|---|---|---|\n"
        self.link = "../../../курс-транскрипции/1.%20Тест.srt"
        self.first = f"| [1]({self.link}#L1-L4) | 00:00 | Первая реплика |\n"
        self.rest = f"| [2–3]({self.link}#L6-L12) | 00:13 | Детальное исключение |\n"
        self.write_notes(self.first + self.rest)

    def write_notes(self, rows):
        self.notes.write_text(self.header + rows, encoding="utf-8")

    def result(self):
        return audit(self.root, self.catalog, {"1"})

    def assert_failure(self, kind):
        data = self.result()
        self.assertFalse(data["structure_ok"])
        self.assertIn(kind, [e["kind"] for e in data["lessons"]["1"]["errors"]])

    def test_valid_multiline_and_exactly_12_seconds(self):
        data = self.result()
        self.assertTrue(data["all_cues_linked_once"])
        self.assertEqual(data["totals"]["covered"], 3)
        self.assertEqual(data["totals"]["pauses_ge_12s"], 1)
        self.assertEqual(data["audio"], "не проверено")
        self.assertEqual(data["screen"], "не проверено")

    def test_omitted_commentary(self):
        self.write_notes(self.rest)
        self.assert_failure("baseline_coverage_regression")
        self.assertEqual(self.result()["lessons"]["1"]["uncovered_ranges"], [[1, 1]])

    def test_deleted_single_source_cue(self):
        self.source.write_text("\n\n".join(self.blocks[::2]), encoding="utf-8")
        self.assert_failure("missing_srt_cues")
        self.assertEqual(self.result()["lessons"]["1"]["errors"][0]["ranges"], [[2, 2]])

    def test_shifted_link(self):
        self.write_notes(self.first + self.rest.replace("#L6-", "#L7-"))
        self.assert_failure("wrong_source_lines")
        self.assertEqual(self.result()["totals"]["covered"], 1)

    def test_another_existing_source(self):
        other = self.root / SUBS / "2. Тест.srt"
        other.write_bytes(self.source.read_bytes())
        self.write_notes(self.first + self.rest.replace("1.%20", "2.%20"))
        self.assert_failure("wrong_srt_file")

    def test_duplicate_link(self):
        self.write_notes(self.first + self.rest + self.rest)
        self.assert_failure("duplicate_cues")
        counts = self.result()["totals"]
        self.assertEqual((counts["covered"], counts["duplicate_links"], counts["duplicate_cues"]),
                         (3, 1, 2))

    def test_overlapping_but_different_links(self):
        self.write_notes(self.first + self.rest + f"| [2]({self.link}#L6-L8) | 00:13 | Повтор |\n")
        self.assert_failure("duplicate_cues")
        self.assertEqual(self.result()["totals"]["duplicate_links"], 0)

    def test_no_credit_for_contents_or_fenced_table(self):
        self.notes.write_text("| Оглавление | Время | Тема |\n|---|---|---|\n" +
                              self.first + "\n~~~\n" + self.header + self.rest + "~~~\n",
                              encoding="utf-8")
        self.assert_failure("no_commentary_rows")
        self.assertEqual(self.result()["totals"]["covered"], 0)

    def test_missing_source_cli_json_and_failure(self):
        self.source.unlink()
        self.assert_failure("input")
        exe = Path(__file__).with_name("coverage_homak.py")
        run = subprocess.run([sys.executable, "-B", str(exe), "--root", str(self.root)],
                             capture_output=True, check=False)
        self.assertEqual(run.returncode, 1)
        data = json.loads(run.stdout.decode("utf-8"))
        self.assertEqual(data["totals"]["present"], 0)
        self.assertFalse(data["structure_ok"])

    def test_contents_disguised_as_srt_table(self):
        self.notes.write_text(self.header.replace("Вывод", "Оглавление") + self.first + self.rest,
                              encoding="utf-8")
        self.assert_failure("no_commentary_rows")

    def test_missing_required_notes(self):
        self.notes.unlink()
        self.assert_failure("input")

    def test_future_partial_analysis(self):
        self.write_notes(self.rest)
        data = audit(self.root, self.catalog, set())
        self.assertTrue(data["structure_ok"])
        self.assertFalse(data["all_cues_linked_once"])
        self.assertEqual(data["lessons"]["1"]["uncovered_ranges"], [[1, 1]])


if __name__ == "__main__":
    unittest.main()
