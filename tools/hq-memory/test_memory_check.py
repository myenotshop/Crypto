"""Run from the root of a Crypto snapshot: python3 path/to/test_memory_check.py"""
import unittest
import re
from pathlib import Path
from memory_check import inspect, read

class MemoryChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read(Path("."))
        # Keep the historical mutations reproducible on newer course snapshots.
        cls.base["rev"] = "### R22 · a\n### R23 · b\n"
        cls.base["reg"] = re.sub(r"^\*\*R\d+\b", "**R23", cls.base["reg"], count=1, flags=re.M)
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

    def test_newer_h2_and_h3(self):
        for h in ("##", "###"):
            d = dict(self.base, rev="### R25 · 1\n## R26 · 2\n"+h+" R38 · 3\n#### R42 · sub\n",
                     reg=self.base["reg"].replace("**R23","**R38",1),
                     tasks=self.base["tasks"].replace("при сверке — R23","при сверке — R38",1))
            r = inspect(d)
            self.assertEqual((r["stage"], r["check"]), (38, []))
            self.assertTrue(inspect(dict(d, rev=d["rev"]+"## R37 · back\n"))["check"])
            self.assertTrue(inspect(dict(d, rev=d["rev"]+"## R39 · more\n"))["check"])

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
