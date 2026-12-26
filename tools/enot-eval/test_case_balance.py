"""Replay the registered synthetic permission and price cases in both formats."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree as ET

import case_screen as c


class Balance(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def sample(self, permission, world):
        root = self.root/(permission+"-"+world)
        pin = c.prepare(root,permission)
        before = c.poster(root,pin), c.render(root,pin)
        rc = c.reveal(root,pin,world)
        out = c.export(root,pin,rc)
        c.export(root,pin,rc,out)
        clean = []
        for raw,ext in zip(before,("svg","html")):
            self.assertEqual(raw,(out/("before."+ext)).read_text())
            self.assertNotIn("Выход запрещён",raw)
            self.assertNotIn("Свободно ",raw)
            doc = (out/("after."+ext)).read_text()
            if ext=="svg":
                ET.fromstring(doc)
            clean.append(re.sub(r"\b([0-9a-f]{64}|[0-9a-f]{12})\b","#",doc))
        return clean

    def test_four_distinct_views(self):
        docs = []
        for permission in ("normal","held"):
            for world in ("demo","mid-gap"):
                held = permission=="held"
                result = self.sample(permission,world)
                docs.append(result)
                for raw in result:
                    account = raw[raw.index("Енот · выше OI"):raw.index("Лидер оборота")]
                    self.assertIn("Свободно 40 · комиссии 1" if held else "Свободно 107 · комиссии 2",account)
                    self.assertIn("Итог неизвестен" if held else "+6 чистыми",account)
                    self.assertIn("открыта 1 по 60" if held else "выход 68",account)
                    expected = "от 7 · верх неизвестен" if world=="mid-gap" else (
                        "от 9 · верх неизвестен" if held else "9")
                    self.assertIn("Просадка "+expected,account)
                    alternative = raw[raw.index("Лидер оборота"):raw.index("Полный отказ")]
                    self.assertIn("Свободно 94 · комиссии 2",alternative)
                    self.assertIn("Просадка 9",alternative)
                    self.assertIn("Свободно 101 · комиссии 0",raw)
                    self.assertNotIn("после обеих комиссий",raw)
        for group in zip(*docs):
            self.assertEqual(len(set(group)),4)

    def test_alternative(self):
        for permission in ("normal","held-b"):
            for raw in self.sample(permission,"mid-gap-b"):
                target = raw.split("Лидер оборота")[1].split("Полный отказ")[0]
                self.assertIn("Просадка от 8",target)
                if permission=="held-b":
                    self.assertIn("Свободно 30 · комиссии 1",target)
                    self.assertIn("открыта 1 по 70",target)
                else:
                    self.assertIn("Свободно 94 · комиссии 2",target)
                self.assertIn("Свободно 107 · комиссии 2",raw)

    def test_no_permission_witness(self):
        for raw in self.sample("unconfirmed","demo"):
            self.assertIn("Допуск выхода не подтверждён · нет отметки",raw)
            self.assertIn("Полный отказ · свободно 101",raw)
            for claim in ("Пропуск цены","Выход запрещён","+6 чистыми","-7 чистыми"):
                self.assertNotIn(claim,raw)

    def test_no_deadline_quote(self):
        for raw in self.sample("normal","gap"):
            self.assertIn("Нет цены выхода",raw)
            self.assertIn("Просадка от 9 · верх неизвестен",raw)
            self.assertIn("Просадка 9",raw)
            self.assertNotIn("Просадка неизвестна",raw)
            self.assertNotIn("Выход запрещён",raw)
            self.assertNotIn("открыта 1 по",raw)

    def test_no_replacement_of_permissions(self):
        normal,held = self.root/"normal",self.root/"held"
        pin = c.prepare(normal)
        other = c.prepare(held,"held")
        self.assertNotEqual(other,pin)
        rc = c.reveal(normal,pin,"demo")
        (normal/"listings").write_bytes((held/"listings").read_bytes())
        with self.assertRaises(ValueError):
            c.export(normal,pin,rc)

    def test_held_and_unpriced_are_different_accounts(self):
        for permission,world in (("held","gap-b"),("held-b","gap"),("held","gap-both"),
                                 ("held-b","gap-both")):
            for raw in self.sample(permission,world):
                self.assertEqual(raw.count("Итог неизвестен"),2)
                self.assertEqual(raw.count("Выход запрещён"),1)
                self.assertEqual(raw.count("Нет цены выхода"),1)
                self.assertIn("Свободно 40 · комиссии 1",raw)
                self.assertIn("Свободно 30 · комиссии 1",raw)
                self.assertIn("Без общего рейтинга",raw)
                self.assertIn("открыта 1 по "+("60" if permission=="held" else "70"),raw)
