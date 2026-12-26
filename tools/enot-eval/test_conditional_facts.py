"""Only facts common to all exit permissions can be stated unconditionally."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree as ET

import case_screen as c


class Conditional(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def sample(self,world,change=None):
        root = self.root/world
        encode = c.as_bytes
        def feed(data):
            if change and type(data) is list and data and type(data[0]) is dict and data[0].get("kind")=="mark":
                first = data[0]
                if change=="entry":
                    data = [dict(first,through_ms=c.D-1)]
                else:
                    data = [first,dict(kind=change,source=c.SOURCE,uid=c.A,seq=1,
                                       effective_ms=c.D+30000,got_ms=c.D+30100)]
                    if change=="unclear":
                        data.append(dict(first,through_ms=c.Q,got_ms=c.Q+100,last=1))
            return encode(data)
        with patch.object(c,"as_bytes",feed):
            pin = c.prepare(root,"unconfirmed")
        rc = c.reveal(root,pin,world)
        report = c.view(root,pin,rc)[1]
        out = c.export(root,pin,rc)
        self.assertEqual(out,c.export(root,pin,rc,out))
        docs = []
        for ext in ("html","svg"):
            self.assertNotIn("После входа свободно",(out/("before."+ext)).read_text())
            raw = (out/("after."+ext)).read_text()
            if ext=="svg":
                ET.fromstring(raw)
            self.assertIn("Без общего рейтинга",raw)
            docs.append(raw)
        return report,docs

    def test_every_branch_including_unpriced(self):
        for world,paths in (("demo",4),("reverse",4),("gap",2),("gap-b",2),("gap-both",1)):
            report,docs = self.sample(world)
            self.assertEqual(sum(bool(s["shared"]) for s in report["conditional_envelope"]),paths)
            facts = report["exit_facts"]
            self.assertEqual(len(facts["branches"]),4)
            self.assertEqual([r["action"] for r in facts["entries"]["local"]["rows"]],["enter","skip"])
            self.assertFalse(facts["entries"]["B"]["rows"])
            for blocked,accounts in facts["branches"].items():
                for role,symbol,free,final,missing in (
                    ("local",c.A,40,92 if world=="reverse" else 107,world in ("gap","gap-both")),
                    ("A",c.B,30,111 if world=="reverse" else 94,world in ("gap-b","gap-both"))):
                    v = accounts[role]
                    if (c.SID,symbol) in blocked:
                        self.assertEqual((v["state"],v["cash"],v["fees"]),("withheld",free,1))
                    elif missing:
                        self.assertEqual((v["state"],v["cash"],v["fees"],v["minimum"]),
                                         ("missing_exit",None,None,free))
                    else:
                        self.assertEqual((v["state"],v["cash"],v["fees"]),("closed",final,2))
            for text in docs:
                self.assertIn("После входа свободно 40",text)
                self.assertIn("После входа свободно 30",text)
                self.assertIn("TEST-B#1 · мало средств",text)
                self.assertNotIn("Открыта · выход запрещён",text)
                self.assertEqual(text.count("Состояние позиции и итог неизвестны"),{4:0,2:1,1:2}[paths])
                if world=="gap":
                    self.assertIn("Свободно от 40",text)
                    self.assertIn("закрыта, свободно 94, комиссии 2",text)

    def test_unproven_entry_suppresses_trade_facts(self):
        report,docs = self.sample("demo","entry")
        self.assertEqual(len(report["conditional_envelope"]),9)
        self.assertIsNone(report["exit_facts"])
        for text in docs:
            self.assertIn("Допуск входа и выхода не подтверждён",text)
            self.assertNotIn("После входа свободно",text)
            self.assertIn("Полный отказ · свободно 101",text)

    def test_terminal_exclusion_and_reversible_stop(self):
        for world,change,n in (("demo","delist",2),("mid-gap","stop_exit",4),("reverse","unclear",2)):
            report,docs = self.sample(world,change)
            self.assertEqual(len(report["exit_facts"]["branches"]),n)
            for text in docs:
                self.assertEqual("Открыта · выход запрещён" in text,change=="delist")
                if change=="unclear":
                    self.assertIn("Закрыта · свободно 111",text)

    def test_shared_instrument(self):
        policy = c._policy
        with patch.object(c,"_policy",lambda role,*a:policy("A" if role=="local" else role,*a)):
            report,docs = self.sample("demo")
        worlds = report["exit_facts"]["branches"]
        self.assertEqual(len(worlds),2)
        self.assertEqual({(r["local"]["cash"],r["A"]["cash"]) for r in worlds.values()},
                         {(30,30),(94,94)})
        for text in docs:
            self.assertIn("Для одного инструмента допуск общий",text)
