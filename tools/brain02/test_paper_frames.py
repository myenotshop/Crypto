"""Synthetic step-by-step journal. SQLite must preserve the first scan independently."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import sqlite3
import tempfile
import unittest

import paper_frames as frames
import paper_m1_result as check
import test_paper_m1_result as data


class Frames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data.Case.setUpClass()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"fixture.sqlite"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        frames.install(self.db)
        self.p = data.plan(data.Case.long[0])
        self.r = data.result(data.Case.long[2],self.p)
        self.bars = [data.bar(data.Case.L,n) for n in (2,5)]
        self.steps = []
        previous = 0
        for i, state in enumerate(data.Case.long):
            rows = deepcopy(state["log"])
            if i == 2:
                # No fresh quote for the next plan on this synthetic scan.
                rows[1] = dict(status="skip",T=state["last"],now=state["last"]+2000,
                               checked=1,eligible=0,historical=False)
            self.steps.append(dict(journal="qa", previous=previous, last=state["last"],
                                   recorded_at=state["last"]+3000,
                                   plan_sha256=self.r["plan_sha256"] if i else None,
                                   rows=rows, closes=[] if not i else [deepcopy(self.bars[i-1])]))
            previous=state["last"]

    def test_plan_survives_restart_and_duplicate(self):
        first = frames.append(self.db,self.steps[0])
        self.assertIsNone(first["report"]["items"][0]["pnl"])
        original = self.db.execute("SELECT packet FROM fixture_paper_frames").fetchone()
        self.db.close()
        with sqlite3.connect(self.path) as db:
            self.assertEqual(frames.snapshot(db,"qa"),first)
            frames.append(db,self.steps[1])
            done = frames.append(db,self.steps[2])
            for step in self.steps:
                self.assertEqual(frames.append(db,step),done)
            self.assertEqual(db.execute("SELECT count(*) FROM fixture_paper_frames").fetchone()[0],3)
            self.assertEqual(db.execute("SELECT packet FROM fixture_paper_frames ORDER BY minute LIMIT 1").fetchone(),original)
            self.assertEqual(done["report"]["counts"]["confirmed"],1)
            self.assertEqual(done["report"]["counts"]["no_trade"],1)
            self.assertTrue(all(r["manual_link"] is None for r in done["report"]["items"]))

    def test_cannot_import_final_as_plan_or_guess_link(self):
        with self.assertRaises(check.Bad):
            frames.append(self.db,dict(self.steps[-1],previous=0,plan_sha256=None))
        frames.append(self.db,self.steps[0])
        for patch in ({"previous":0},{"plan_sha256":None},{"plan_sha256":"0"*64},{"journal":"else"}):
            with self.assertRaises(check.Bad):
                frames.append(self.db,self.steps[1]|patch)
        self.assertEqual(len(frames.read_frames(self.db,"qa")),1)

    def test_conflicting_same_minute_and_no_overwrite(self):
        frames.append(self.db,self.steps[0])
        with self.assertRaisesRegex(check.Bad,"conflicting_frame"):
            frames.append(self.db,dict(self.steps[0],recorded_at=self.steps[0]["recorded_at"]+1))
        self.assertEqual(frames.read_frames(self.db,"qa"),[self.steps[0]])

    def test_two_writers_only_one_plan(self):
        def save(delta):
            with sqlite3.connect(self.path) as db:
                try:
                    frames.append(db,dict(self.steps[0],recorded_at=self.steps[0]["recorded_at"]+delta))
                    return "ok"
                except check.Bad as e:
                    return str(e)
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(save,[0,1])),["conflicting_frame","ok"])
        self.assertEqual(len(frames.read_frames(self.db,"qa")),1)

    def test_late_evidence_never_confirms(self):
        late = dict(self.bars[-1],received_at=self.r["recorded_at"]+1)
        got = check.reconcile([self.p],[self.bars[0],late],[self.r])["items"][0]
        self.assertEqual((got["verdict"],got["pnl"]),("unprovable",None))
        self.assertIn("late_close_exit",got["reasons"])
        self.assertEqual(check.reconcile([self.p],[late]+self.bars,[self.r])["counts"]["confirmed"],1)

    def test_duplicate_with_early_cursor_fails_in_both_orders(self):
        wrong = dict(self.r,last=data.T0)
        for batch in ([self.r,wrong],[wrong,self.r]):
            got = check.reconcile([self.p],self.bars,batch)["items"][0]
            self.assertIn("status_too_early",got["reasons"])
            self.assertIsNone(got["pnl"])

    def test_conflicting_skip_cannot_leave_confirmed_profit(self):
        skip = data.result(data.Case.skip[0],None)
        rep = check.reconcile([self.p],self.bars,[self.r,skip])
        self.assertEqual(rep["counts"]["confirmed"],0)
        self.assertTrue(all(x["pnl"] is None for x in rep["items"]))

    def test_bad_cost_or_time_cannot_commit_partial_frame(self):
        for step in self.steps[:2]:
            prev = frames.append(self.db,step)
        for kind in ("net","missing","future","side","clock","pair"):
            packet = deepcopy(self.steps[-1])
            if kind=="net":packet["rows"][0]["net"]+=.01
            if kind=="missing":packet["closes"]=[]
            if kind=="future":packet["closes"][0]["received_at"]=packet["recorded_at"]+1
            if kind=="side":packet["rows"][0]["side"]=-1
            if kind=="clock":packet["recorded_at"]=0
            if kind=="pair":packet["closes"][0]["symbol"]="SOLUSDT"
            with self.subTest(kind=kind), self.assertRaises(check.Bad):
                frames.append(self.db,packet)
            self.assertEqual(frames.snapshot(self.db,"qa"),prev)

    def test_damaged_frame_not_replaced_or_used(self):
        frames.append(self.db,self.steps[0])
        with self.db:
            self.db.execute("UPDATE fixture_paper_frames SET packet='{'")
        with self.assertRaises(ValueError):
            frames.append(self.db,self.steps[1])
        self.assertEqual(self.db.execute("SELECT packet FROM fixture_paper_frames").fetchall(),[("{",)])


if __name__ == "__main__":
    unittest.main()
