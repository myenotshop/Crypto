"""Controls for one frozen M1 case. Changes before a new freeze are explicit."""
from copy import deepcopy
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import case_screen as c
import case_pairs as pairs
from test_listing_radar import change


class Checks(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_gap_matrix(self):
        seed = self.root/"seed"
        pin = c.prepare(seed)
        for name,expected,deltas in [
                ("demo",[6,-7,0],[13,6,-7]),("gap",[None,-7,0],[-7]),
                ("gap-b",[6,None,0],[6]),("gap-both",[None,None,0],[])]:
            p = self.root/name
            copytree(seed,p)
            rc = c.reveal(p,pin,name)
            _,report = c.view(p,pin,rc)
            s = report["single_case"]
            self.assertEqual([s["values"][r]["net"] for r in c.ROLES],expected)
            self.assertEqual([x["delta"] for x in s["pairs"]],deltas)
            self.assertEqual(s["values"]["local"]["skipped"],[(c.SID,c.B)])
            self.assertEqual(s["values"]["B"]["state"],"pass")
            self.assertEqual(s["leader"],c.B)
            if name!="demo":
                self.assertIsNone(report["shared"])
                self.assertIn("Без общего рейтинга",c.render(p,pin,rc))
                self.assertEqual(c.poster(p,pin,rc).count("Итог неизвестен"),expected.count(None))

    def test_same_position_and_unused_price(self):
        original = c._policy
        def same(role,*args):
            return original("A" if role=="local" else role,*args)
        with patch.object(c,"_policy",same):
            pin = c.prepare(self.root/"seed")
        for name in ("gap","gap-b"):
            p = self.root/name
            copytree(self.root/"seed",p)
            rc = c.reveal(p,pin,name)
            _,report = c.view(p,pin,rc)
            s = report["single_case"]
            lost = name=="gap-b"
            self.assertEqual(s["pairs"][0],dict(left="local",right="A",delta=0,conditional=lost))
            self.assertEqual(len(s["pairs"]),1 if lost else 3)
            for role in ["local","A"]:
                self.assertEqual(s["values"][role]["net"],None if lost else -7)

    def test_wrong_role_tie_or_unverified(self):
        p = self.root/"choices"
        pin = c.prepare(p)
        row = c.view(p,pin)[0]["row"]
        for bad in ("tie","wrong","unverified","refusal"):
            data = deepcopy(row)
            if bad=="tie":
                data["selection"]["selected"][c.A]["value"] = 287
            elif bad=="unverified":
                data["selection"]["classes"][c.A] = "unproven"
            else:
                actor = "A" if bad=="wrong" else "B"
                next(a for a in data["answers"] if a["actor"]==actor and
                     a["symbol"]==c.A).update(status="idea",entry="now")
            with self.assertRaises(ValueError):
                pairs.validate_choices(data)

    def test_permission_is_not_a_pair_from_unrestricted_accounts(self):
        for kind in ("stop","stop_exit"):
            p = self.root/kind
            # Insert a denial at the source, before sealing the feed.
            encode = c.as_bytes
            def feed(data):
                if isinstance(data,list) and data and isinstance(data[0],dict) and data[0].get("kind")=="mark":
                    data = [change(1,kind,c.B,c.D,c.D)]+[dict(m,last=1) for m in data]
                return encode(data)
            with patch.object(c,"as_bytes",feed):
                pin = c.prepare(p)
            rc = c.reveal(p,pin,"gap" if kind=="stop" else "demo")
            _,report = c.view(p,pin,rc)
            s = report["single_case"]
            v = s["values"]["A"]
            if kind=="stop":
                self.assertEqual((v["state"],v["net"],v["fees"]),("denied",0,0))
                self.assertEqual(s["pairs"],[dict(left="A",right="B",delta=0,conditional=False)])
            else:
                self.assertEqual((v["state"],v["net"],v["fees"]),("withheld",None,1))
                self.assertEqual(s["pairs"],[dict(left="local",right="B",delta=6,conditional=False)])

    def test_no_cash_is_not_abstention(self):
        row = dict(key=(c.SID,c.B),action="skip",reason="capital",fee=0,before=101,after=101)
        value = pairs._single(dict(decisions=[dict(status="idea")],counts={"now":1},
            partial=None,diagnostic=dict(runs=[dict(ledger=[row],net=0)])))
        self.assertEqual((value["net"],value["state"]),(0,"capital"))
