"""Run from the root of a Crypto snapshot: python3 path/to/test_memory_check.py"""
import unittest
from pathlib import Path
from memory_check import inspect, read

class MemoryChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read(Path("."))
        cls.base["tasks"] = "Лаборатория при сверке — R23\n"+cls.base["tasks"]
        cls.base["plan"] = cls.base["plan"].replace("Далее лекции 8, 9, 10.1, 10.2","Архив")

    def changed(self, key, old, new):
        s = self.base[key].replace(old, new, 1)
        self.assertNotEqual(s, self.base[key])
        return inspect({**self.base, key:s})

    def test_snapshot(self):
        r = inspect(self.base)
        self.assertEqual(r["check"], [])
        self.assertEqual([r[k] for k in ("lessons","messages","attachments","unique_digests","srt_txt_pairs")],[68,219,139,127,13])
        self.assertEqual((len(r["repeats"]),len(r["review"])),(9,2))

    def test_new_stage(self):
        self.assertTrue(inspect({**self.base, "rev": self.base["rev"]+"\n### R24 · тест\n"})["check"])

    def test_registry_drift(self):
        self.assertTrue(self.changed("reg","**R23","**R22")["check"])

    def test_wrong_chat(self):
        self.assertTrue(self.changed("tasks","[SCR-005]","[SCR-004]")["check"])

    def test_new_task_marker(self):
        self.assertTrue(self.changed("tasks","при сверке — R23","при сверке — R21")["check"])

    def test_missing_snapshot(self):
        with self.assertRaises(ValueError):
            inspect({**self.base,"rev":""})

    def test_changes_even_with_same_count(self):
        self.assertTrue(self.changed("meta",'"title":','"title_old":')["check"])

    def test_repeat_group(self):
        self.assertTrue(self.changed("bas","[02.5#3]","[02.5#2]")["check"])

    def test_stale_plan(self):
        self.assertTrue(self.changed("plan","## 7.","## 7. Далее лекции 8, 9, 10.1, 10.2")["check"])

    def test_unknown_rule_revision(self):
        self.assertTrue(self.changed("rules","Версия 0.15","Версия 0.16")["check"])

if __name__ == "__main__":
    unittest.main()
