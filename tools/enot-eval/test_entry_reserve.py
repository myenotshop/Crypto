"""One synthetic decision with two intents and a common response stream."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import case_screen as screen
import linked
import listing_radar as lr
from test_entry_eligibility import A,B,P,F,PLAN,ROLES,play,prepare,seal,change


def pair(lag,kind="stop",note=None,offset=0):
    got = P+lag
    event = change(1,kind,A,P+offset,got if note is None else P+note)
    return (play([dict(seal(0),got_ms=got)]),
            play([event,dict(seal(1),got_ms=got)]))


class AtomicRound(TestCase):
    def test_late_denial(self):
        for lag in (1,100,F-P):
            for kind in ("stop","delist"):
                allow,deny = pair(lag,kind)
                for report in (allow,deny):
                    self.assertEqual(report["ledger_basis"],"retrospective")
                    self.assertEqual(report["attempts"][0]["proof_ms"],P+lag)
                for role in ROLES:
                    accepted,rejected = [r["entry_round"]["variants"][0]["accounts"][role]
                                         for r in (allow,deny)]
                    self.assertEqual(accepted["decisions"],rejected["decisions"])
                    self.assertEqual([(x["action"],x["amount"],x["free"]) for x in
                                      rejected["decisions"]],[("reserve",91,10),("skip",0,10)])
                    self.assertEqual(rejected["released"],[dict(key=(PLAN.moments[0].snapshot,A),
                                                               at_ms=P+lag,fee=0)])
                    self.assertEqual((accepted["settled"]["cash"],accepted["settled"]["fees"]),
                                     (109,2))
                    self.assertEqual((rejected["settled"]["cash"],rejected["settled"]["fees"]),
                                     (101,0))
                self.assertEqual(deny["shared"][0]["accounts"][0]["cash"],89)

    def test_same_millisecond(self):
        _,r = pair(0)
        self.assertEqual([x["accounts"]["local"]["settled"]["cash"]
                          for x in r["entry_round"]["variants"]],[101,89])

    def test_early_terminal_and_unfilled_sequence(self):
        _,r = pair(100,"delist",-1,-1)
        self.assertEqual(r["attempts"][0]["proof_ms"],P-1)
        variant, = r["entry_round"]["variants"]
        self.assertEqual(variant["accounts"]["local"]["settled"]["cash"],89)
        r = play([seal(1)],restart=True)
        self.assertIsNone(r["attempts"][0]["proof_ms"])
        self.assertIsNone(r["entry_round"]["variants"][0]["accounts"]["local"]["settled"])

    def test_capital_control(self):
        with patch.object(linked,"INITIAL",182):
            a,b = pair(100)
        for report in (a,b):
            account = report["entry_round"]["variants"][0]["accounts"]["local"]
            self.assertEqual([x["action"] for x in account["decisions"]],["reserve"]*2)
            self.assertIn(B,[x["key"][1] for x in account["settled"]["ledger"]])

    def test_proof_pinned_before_loader(self):
        with TemporaryDirectory() as tmp:
            key,src,scans,rc = prepare(Path(tmp),[seal(0)])
            rc[2][0]["proof_ms"] = P
            with self.assertRaisesRegex(ValueError,"Attempt journal"):
                lr.release_next(PLAN,key,src,scans,rc,[],lambda:self.fail("outcome opened"))

    def test_disclosure(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"episode"
            pin = screen.prepare(root)
            result = screen.reveal(root,pin,"demo")
            for draw in (screen.render,screen.poster):
                self.assertNotIn("Проводки восстановлены позже",draw(root,pin))
                self.assertIn("Допуск входов подтверждён через 100 мс",draw(root,pin,result))
