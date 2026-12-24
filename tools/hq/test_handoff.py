"""Run with python3 tools/hq/test_handoff.py. No network access required."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import handoff as h

ROUTE = "[SCR-005](https://claude.ai/code/current)"
DECISION = "Единственный рабочий чат Светочки — " + ROUTE
QUEUE = "Рабочий чат Светочки — " + ROUTE + "\n| Свод правил по курсу (v0.15) |"
RULES = "Версия 0.15, 2026"
SCRIPT = Path(h.__file__).resolve()


class Handoff(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "QA")
        self.git("config", "user.email", "qa@example.invalid")
        self.note = h.LAB + "находки/тест.md"
        self.write(self.note, "## Срочно для штаба")
        # Исходный срез уже содержит документы, иначе все они считаются новыми.
        self.write("решения.md", DECISION)
        self.write(h.RULES, RULES)
        self.write(h.QUEUE, QUEUE)
        self.base = self.save()
        self.queue(QUEUE)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root).decode().strip()

    def save(self):
        self.git("add", ".")
        self.git("-c", "commit.gpgsign=false", "commit", "-qm", "test")
        return self.git("rev-parse", "HEAD")

    def write(self, path, value):
        dest = self.root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(value, encoding="utf-8")

    def queue(self, text, base=None):
        self.write(h.QUEUE, text + "\n**Контрольная точка лаборатории** · " +
                   chr(96) + (base or self.base) + chr(96))

    def check(self, code, *args):
        self.save()
        r = subprocess.run([sys.executable, str(SCRIPT), "HEAD", *args], cwd=self.root,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(r.returncode, code, r.stderr)
        if code == 2:
            self.assertFalse(r.stdout)
            return
        return json.loads(r.stdout)

    def test_archive(self):
        self.queue(QUEUE + "\nАрхивный чат этапа [SCR-004](https://claude.ai/code/old)")
        self.assertEqual(self.check(0)["route"], "SCR-005")

    def test_stale_link(self):
        self.queue(QUEUE.replace("/current", "/old"))
        self.assertIsNone(self.check(1)["route"])

    def test_other_route(self):
        self.queue(QUEUE + "\nКоординация остаётся в SCR-004.")
        self.assertIsNone(self.check(1)["route"])

    def test_superseded_decision(self):
        self.write("решения.md", DECISION + "\n" + DECISION.replace("005", "004"))
        self.assertEqual(self.check(0)["route"], "SCR-005")

    def test_rule_version(self):
        self.queue(QUEUE.replace("0.15", "0.13"))
        self.assertEqual(len(self.check(1)["flags"]), 1)

    def test_pending(self):
        self.queue(QUEUE + "\n| Передача | Стас | **на решение** |")
        self.assertEqual(self.check(1)["pending"], ["Передача"])

    def test_repeated_task(self):
        self.queue(QUEUE + "\n| A | Люда | ждёт |\n| a  | Света | в работе |")
        self.assertIn("Повтор", self.check(1)["flags"][0])

    def history(self):
        self.log = "| 2026-12-24 | " + DECISION + " | Стас |\n| 2026-12-23 | Пауза | Стас |"
        self.write("решения.md", self.log)
        self.queue(QUEUE + "\n| Передача | Стас | **на решение** |")
        return self.save()

    def test_cut_log(self):
        old = self.history()
        self.write("решения.md", self.log.splitlines()[0])
        data = self.check(1, "--previous", old)
        self.assertEqual(data["compared_to"], old)
        self.assertIn("строки решений (1)", data["flags"][0])

    def test_identical_decision_disappears(self):
        self.history()
        self.write("решения.md", self.log + "\n" + self.log.splitlines()[1])
        old = self.save()
        self.write("решения.md", self.log)
        data = self.check(1, "--previous", old)
        self.assertEqual(data["decisions_removed"], [self.log.splitlines()[1]])

    def test_review_paths(self):
        self.write("решения.md", "| 2026-12-24 | " + DECISION + " | Стас |")
        old = self.save()
        self.queue(QUEUE + "\nТочка продолжения")
        self.write("отчёты/проверка.md", "Срочно для штаба")
        data = self.check(0, "--previous", old)
        self.assertEqual({r["path"] for r in data["review"]}, {h.QUEUE, "отчёты/проверка.md"})
        self.assertEqual(data["changes"], [])

    def test_message_and_policy(self):
        old = self.history()
        for path in ["AGENTS.md", "обсуждения/тест.md", "обсуждения/уточнение.md"]:
            self.write(path, "Текст")
        data = self.check(1, "--previous", old)
        self.assertEqual([x["path"] for x in data["documents"]],
                         ["AGENTS.md", "обсуждения/тест.md", "обсуждения/уточнение.md"])

    def test_old_message_removed(self):
        self.write("обсуждения/письмо.md", "Важное")
        old = self.history()
        (self.root / "обсуждения/письмо.md").unlink()
        self.assertEqual(self.check(1, "--previous", old)["documents"],
                         [{"status": "D", "path": "обсуждения/письмо.md"}])

    def test_new_decision_not_lost(self):
        old = self.history()
        self.write("решения.md", "| 2026-12-25 | Новое | Стас |\n" + self.log)
        self.assertEqual(self.check(1, "--previous", old)["flags"], [])

    def test_lost_question(self):
        old = self.history()
        self.queue(QUEUE)
        self.assertIn("вопрос владельцу", self.check(1, "--previous", old)["flags"][0])

    def test_missing_previous(self):
        self.check(2, "--previous", "0"*40)

    def test_undated_previous(self):
        old = self.save()
        self.queue(QUEUE + "\nИзменение")
        self.check(2, "--previous", old)

    def test_unrelated_previous(self):
        old = self.history()
        self.git("reset", "--soft", self.base)
        self.queue(QUEUE)
        self.check(2, "--previous", old)

    def test_missing_base(self):
        self.queue(QUEUE, "0"*40)
        self.check(2)

    def test_ambiguous_base(self):
        self.queue((self.root / h.QUEUE).read_text(encoding="utf-8"))
        self.check(2)

    def test_removed_marker(self):
        self.write(self.note, "Заменено")
        self.assertEqual(self.check(1)["changes"][0]["marker"], ["до"])

    def test_deleted(self):
        (self.root / self.note).unlink()
        self.assertEqual(self.check(1)["changes"][0]["status"], "D")

    def test_move(self):
        (self.root / self.note).rename(self.root / h.LAB / "новое.md")
        rows = self.check(1)["changes"]
        self.assertEqual(sorted(r["status"] for r in rows), ["A", "D"])

    def test_new_urgent_first(self):
        self.write(h.LAB + "a.md", "Проверить")
        self.write(h.LAB + "z.md", "**СРОЧНО ДЛЯ ШТАБА**")
        self.assertEqual(self.check(1)["changes"][0]["marker"], ["после"])


if __name__ == "__main__":
    unittest.main()
