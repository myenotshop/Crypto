"""One-decision ledgers. Verify the witnesses, not just card strings."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree as ET

import case_screen as c


class Isolated(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def sample(self,permission,world):
        root = self.root/(permission+"-"+world)
        pin = c.prepare(root,permission)
        rc = c.reveal(root,pin,world)
        report = c.view(root,pin,rc)[1]
        out = c.export(root,pin,rc)
        self.assertEqual(out,c.export(root,pin,rc,out))
        docs = [(out/("after."+ext)).read_text() for ext in ("html","svg")]
        ET.fromstring(docs[1])
        return report,docs

    def test_symmetric_loss(self):
        for permission,world,states in (
            ("held","gap-b",("withheld","missing_exit")),
            ("held-b","gap",("missing_exit","withheld")),
            ("normal","gap-b",("closed","missing_exit")),
            ("normal","gap",("missing_exit","closed")),
            ("normal","gap-both",("missing_exit","missing_exit"))):
            with self.subTest(permission=permission,world=world):
                report,docs = self.sample(permission,world)
                self.assertIsNone(report["shared"])
                self.assertIsNone(report["separate"])
                values = report["single_case"]["values"]
                prefix = ([100,94,92,96,103,104],[100,101,102,95,97,93])
                for i,role in enumerate(("local","A")):
                    v = values[role]
                    self.assertEqual(v["state"],states[i])
                    closed = states[i]=="closed"
                    valuation = v["valuation"]
                    self.assertEqual(valuation["drawdown"],
                        dict(lower=9,upper=9 if closed else None,exact=9 if closed else None))
                    tail = [107,94][i] if closed else None
                    self.assertEqual([n["equity"] for n in valuation["nodes"]],prefix[i]+[tail,tail])
                    for node in valuation["nodes"][-2:]:
                        if not closed:
                            reason = "missing_exit" if states[i]=="missing_exit" else "exit_withheld"
                            self.assertEqual(node["missing"],[dict(key=v["key"],reason=reason)])
                self.assertEqual(values["B"]["valuation"]["drawdown"]["exact"],0)
                for raw in docs:
                    self.assertEqual(raw.count("Просадка от 9 · верх неизвестен"),2-states.count("closed"))
                    self.assertEqual(raw.count("Просадка 9"),states.count("closed"))
                    self.assertIn("Без общего рейтинга",raw)

    def test_same_instrument_is_not_an_independent_witness(self):
        policy = c._policy
        with patch.object(c,"_policy",lambda role,*a: policy("A" if role=="local" else role,*a)):
            report,docs = self.sample("normal","gap-b")
        values = report["single_case"]["values"]
        for role in ("local","A"):
            self.assertEqual(values[role]["key"],(c.SID,c.B))
            self.assertIsNone(values[role]["valuation"]["drawdown"]["exact"])
        for raw in docs:
            self.assertIn("План Енота · пропуск",raw)
            self.assertEqual(raw.count("Просадка от 9"),2)
            self.assertNotIn("Просадка 9",raw)

    def test_unverified_permission_is_not_a_curve(self):
        report,docs = self.sample("unconfirmed","gap-b")
        self.assertIsNone(report["single_case"])
        for raw in docs:
            self.assertIn("Допуск выхода не подтверждён",raw)
            self.assertNotIn("Просадка от",raw)

    def test_midpoint_and_exit_loss(self):
        original = c._world
        def feed(name):
            data = original(name)
            data["messages"][c.A] = [m for m in data["messages"][c.A]
                                      if m.get("seq")!=2]
            return data
        with patch.object(c,"_world",feed):
            report,docs = self.sample("normal","gap")
        self.assertEqual(report["single_case"]["values"]["local"]["valuation"]["drawdown"],
                         dict(lower=7,upper=None,exact=None))
        for raw in docs:
            self.assertIn("Просадка от 7",raw)
            self.assertIn("Просадка 9",raw)
