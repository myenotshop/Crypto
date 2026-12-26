"""ACK 177. Compare the projection with independent complete trial folders."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import subprocess
import sys

import linked
import test_intent as fixtures
from test_trial import T, A, B, C


def exercise(steps):
    fixture = fixtures.Intent()
    with TemporaryDirectory() as directory:
        fixture.root = Path(directory)
        refs = [fixture.prepare(actions, T+ms, price, *args)
                for ms, price, _, actions, *args in steps]
        return fixture.finish(refs, [row[2] for row in steps])[0]


class Coverage(TestCase):
    def partial(self, steps):
        a = exercise(steps)
        self.assertEqual(a["status"], "incomplete")
        self.assertIsNone(a["diagnostic"])
        self.assertEqual(len(a["decisions"]), sum(len(r[3]) for r in steps))
        return a["partial"]

    def test_independent_controls(self):
        for buy, sell, delay, cost, exit_price, nets, fees in (
            (90,100,30000,50,45,[-7,8],[2]),
            (90,80,90000,90,100,[-12,8],[2]),
            (90,120,90000,110,120,[0,36],[0,4]),
            (30,35,30000,50,60,[8,11],[2,4]),
            (150,160,30000,50,60,[8],[2]),
        ):
            def legs(first):
                return [(0,buy,sell,[first]), (delay,cost,exit_price,["now"])]
            with self.subTest(cost=cost, buy=buy):
                truth = [exercise(legs(first))["diagnostic"]["entry_first"] for first in ("now","pass")]
                for mode in ("unknown","legacy"):
                    result = self.partial(legs(mode))
                    self.assertEqual((result["nets"],result["fees"]), (nets,fees))
                    self.assertEqual(result["net"], nets[0] if len(nets)==1 else None)
                    self.assertEqual({(o["net"],o["fees"]) for o in result["outcomes"]},
                                     {(run["net"],run["fees"]) for run in truth})
                    self.assertTrue(all(r in run["ledger"] for r in result["sure"] for run in truth))
                    if buy == 30:
                        self.assertEqual(result["certain_entries"], [(str(T+delay)+":snap",A)])
                        self.assertEqual(result["sure"], [])

    def test_combined_gaps(self):
        def legs(x,y):
            return [(0,40,45,[x]),(20000,40,45,[y]),(40000,50,60,["now"])]
        result = self.partial(legs("unknown","unknown"))
        self.assertEqual(result["nets"], [6,8,11])
        self.assertEqual(result["paths"], 4)
        self.assertEqual(len(result["dependent_entries"]), 3)
        actual = [exercise(legs(x,y))["diagnostic"]["scenarios"][0]
                  for x,y in product(("now","pass"),repeat=2)]
        self.assertCountEqual(result["outcomes"], actual)

    def test_same_snapshot_keys_and_ties(self):
        # A sells at the time B and C compete for cash. An earlier unknown
        # can buy A or do nothing. No single winner across the four paths.
        def legs(first):
            return [(0,90,100,[first]), (60000,60,65,["pass","now","now"])]
        result = self.partial(legs("unknown"))
        self.assertEqual(result["paths"], 4)
        self.assertEqual(result["dependent_entries"],
                         [(str(T)+":snap",A), (str(T+60000)+":snap",B), (str(T+60000)+":snap",C)])
        truth = [s for a in ("now","pass") for s in exercise(legs(a))["diagnostic"]["scenarios"]]
        self.assertCountEqual(result["outcomes"], truth)

    def test_unpriced_or_excluded(self):
        early = (0,90,100,["now"])
        for later in ((90000,50,60,["now"],52), (90000,50,60,["unknown"],52)):
            result = self.partial([early,later])
            self.assertFalse(result["bounded"])
            self.assertIsNone(result["outcomes"])
            self.assertEqual([r["action"] for r in result["sure"]], ["enter","exit"])
        result = self.partial([(0,90,None,["now"]),(90000,50,60,["now"])])
        self.assertEqual(result["reason"], "missing_exit")
        self.assertEqual([r["action"] for r in result["sure"]], ["enter"])
        self.assertIsNone(result["fees"])

    def test_limits_and_strict_prefix(self):
        result = self.partial([(0,35,39,["now","now"]),
                               (60000,45,49,["unknown"]*3),
                               (80000,40,43,["unknown"]*3),
                               (90000,50,60,["unknown"])])
        self.assertEqual(result["reason"], "too_many_gaps")
        self.assertIsNone(result["nets"])
        self.assertEqual([r["action"] for r in result["sure"]], ["enter","enter"])
        with patch.object(linked.capital, "MAX_PATHS", 1):
            with self.assertRaisesRegex(ValueError, "comparison capacity"):
                exercise([(0,90,100,["unknown"])])
        # Exercise the later fallback independently on already verified data.
        fixture = fixtures.Intent()
        with TemporaryDirectory() as directory:
            fixture.root = Path(directory)
            refs = [fixture.prepare(["unknown"])]
            _, frozen, receipts = fixture.finish(refs, [100])
            sessions = linked._verified(refs, frozen, receipts)
            with patch.object(linked.capital, "MAX_PATHS", 1):
                account = linked._account("local", sessions)
            self.assertEqual(account["status"], "incomplete")
            self.assertIsNone(account["diagnostic"])
            self.assertEqual(len(account["decisions"]), 1)
            result = account["partial"]
        self.assertEqual(result["reason"], "too_many_paths")
        self.assertIsNone(result["dependent_entries"])

    def test_restart_and_late_unknown(self):
        fixture = fixtures.Intent()
        with TemporaryDirectory() as directory:
            fixture.root = Path(directory)
            refs = [fixture.prepare(["now"]),fixture.prepare(["unknown"],T+90000,50)]
            actor, frozen, receipts = fixture.finish(refs, [100,60])
            partial = actor["partial"]
            self.assertEqual(partial["nets"], [8,16])
            self.assertEqual([r["action"] for r in partial["sure"]], ["enter","exit"])
            args = json.dumps(([(str(f),p) for f,p in refs],frozen,receipts))
            code = """
import json,sys
from pathlib import Path
sys.path.insert(0, ".")
import linked
refs, frozen, receipts = json.loads(sys.argv[1])
out = linked.evaluate([(Path(f),p) for f,p in refs],frozen,receipts)
print(json.dumps(out["local"], sort_keys=True))
"""
            result = subprocess.check_output([sys.executable,"-I","-B","-c",code,args],
                                             cwd=Path(__file__).parent,text=True,timeout=15)
            self.assertEqual(result.strip(),json.dumps(actor,sort_keys=True))
