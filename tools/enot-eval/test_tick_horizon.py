"""Synthetic proof clocks, barriers and linked recovery for ACK 183."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import linked
import test_intent as fixture
import tick_horizon as tape
from test_trial import A, B, T, D

H = D + 60000
S = "synthetic/trade/v1/" + A


def trade(n=8, event=H-1, got=H+40, price=100):
    return dict(kind="trade", seq=n, event_ms=event, received_ms=got, price=price, stream=S)


def mark(last=8, edge=H, got=H+300):
    return dict(kind="mark", last_seq=last, through_ms=edge, received_ms=got, stream=S)


def batch(ref, rows):
    return dict(snapshot=ref[0].name+":snap", messages={A:rows})


class Proof(TestCase):
    def read(self, *rows, cut=H+35000):
        return tape.read(H,cut,S,list(rows))

    def test_age_and_strict_end(self):
        z = trade(9,H,H,30)
        self.assertEqual(self.read(z,trade(event=H-2000)),(100,H+40,None))
        self.assertEqual(self.read(z,trade(event=H-2001)),(None,None,"stale"))
        self.assertEqual(self.read(z,trade(),trade(7,H-1,H+100,40)),(100,H+40,None))
        self.assertEqual(self.read(dict(z,price=999),trade()),(100,H+40,None))

    def test_first_proof_and_duplicates(self):
        x = trade()
        z = trade(9,H,H+500)
        self.assertEqual(self.read(mark(),x,z,mark(got=H+600)),(100,H+300,None))
        self.assertEqual(self.read(z,mark(got=H+800),x,trade(got=H+700)),(100,H+500,None))
        self.assertEqual(self.read(mark(),trade(got=H+750)),(100,H+750,None))
        self.assertEqual(self.read(mark(edge=H+1),x),(100,H+300,None))

    def test_unknown_and_invalid(self):
        for reason, rows in [
            ("gap",[trade(),trade(10,H)]),
            ("gap",[mark()]),
            ("no_boundary",[trade(),mark(7,H-1)]),
            ("no_boundary",[]),
            ("conflict",[trade(),mark(7)]),
            ("conflict",[trade(),mark(),mark(9)]),
            ("conflict",[trade(),mark(),trade(9,H-1)]),
            ("conflict",[trade(),mark(),trade(price=101)]),
            ("disorder",[trade(),trade(9,H-2)]),
            ("bad_stream",[dict(trade(),stream=S+"2")]),
            ("clock",[mark(got=H-1)]),
            ("bad_fields",[dict(trade(),seq=True)]),
            ("bad_fields",[dict(trade(),kind=[])]),
            ("bad_fields",[trade(),mark(),{}])]:
            with self.subTest(reason=reason,rows=rows):
                self.assertEqual(self.read(*rows),(None,None,reason))

    def test_cut_precedes_content_validation(self):
        rows = [trade(),mark(),trade(got=H+301,price=None)]
        self.assertEqual(self.read(*rows,cut=H+299),(None,None,"no_boundary"))
        self.assertEqual(self.read(*rows,cut=H+300),(100,H+300,None))
        self.assertEqual(self.read(*rows,cut=H+301),(None,None,"bad_fields"))


class LinkedTape(TestCase):
    def start(self, at=T, price=90, wait=35000, choices=("now",)):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        driver = fixture.Intent()
        driver.root = Path(tmp.name)
        return driver.prepare(choices, at, price, outcome_source=tape.SOURCE, tape_wait_ms=wait)

    def test_precommit_wait(self):
        for bad in (None,True,1.2,-1,2**63-1):
            with self.assertRaisesRegex(ValueError,"tape wait"):
                self.start(wait=bad)
        refs = [self.start(wait=0), self.start(T+90000)]
        with self.assertRaisesRegex(ValueError,"Different tape waits"):
            linked.freeze(refs)
        self.assertFalse(any((p/"cohort.json").exists() for p,_ in refs))

    def test_late_proof_does_not_fund_next_buy(self):
        for delay,expected in ((29999,{16}), (30000,{8,16}), (35000,{8}), (35001,None)):
            refs = [self.start(),self.start(T+90000,50)]
            frozen = linked.freeze(refs)
            receipts = []
            for ref, rows in zip(refs, [[trade(),trade(9,H,H+delay)],
                                       [trade(11,H+89999,H+90040,60),mark(11,H+90000,H+90100)]],
                                 strict=True):
                receipts.append(linked.release_next(refs,frozen,receipts,lambda: batch(ref,rows)))
            for acc in linked.evaluate(refs,frozen,receipts).values():
                first = acc["decisions"][0]
                self.assertEqual(first["cut_ms"],H+35000)
                if expected is None:
                    self.assertIsNone(first["proof_ms"])
                    self.assertEqual(first["exit_reason"],"no_boundary")
                    self.assertEqual(acc["partial"]["reason"],"missing_exit")
                else:
                    self.assertEqual(first["proof_ms"],H+delay)
                    self.assertEqual({r["net"] for r in acc["diagnostic"]["runs"]},expected)

    def test_missing_is_local(self):
        refs = [self.start(choices=("now","now"),price=40)]
        frozen = linked.freeze(refs)
        receipt = linked.release_next(refs,frozen,[],lambda:batch(refs[0],[trade(),mark()]))
        acc = linked.evaluate(refs,frozen,[receipt])["local"]
        self.assertEqual({r["key"][1]:r["exit_reason"] for r in acc["decisions"]},
                         {A:None,B:"no_boundary"})
        self.assertEqual(acc["status"],"incomplete")

    def test_recovery_and_tamper(self):
        refs = [self.start()]
        frozen = linked.freeze(refs)
        receipt = linked.release_next(refs,frozen,[],lambda:batch(refs[0],[trade(),mark()]))
        folder,pin = refs[0]
        script = (
            "import json,sys;sys.path.insert(0,sys.argv[1]);import linked;"
            "from pathlib import Path;"
            "refs=[(Path(sys.argv[2]),sys.argv[3])];"
            "print(json.dumps(linked.evaluate(refs,sys.argv[4],json.loads(sys.argv[5]))))"
        )
        resumed = subprocess.check_output([
            sys.executable, "-I", "-B", "-c", script, str(Path(__file__).resolve().parent),
            str(folder), pin, frozen, json.dumps([receipt])])
        self.assertEqual(json.loads(resumed),json.loads(json.dumps(linked.evaluate(refs,frozen,[receipt]))))
        path = folder/"outcome.json"
        data = json.loads(path.read_bytes())
        data["future"]["messages"][A][1]["received_ms"] += 1
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,"External outcome receipt mismatch"):
            linked.evaluate(refs,frozen,[receipt])

    def test_no_switch(self):
        refs = [self.start()]
        frozen = linked.freeze(refs)
        with self.assertRaisesRegex(ValueError,"Expected tape batch"):
            linked.release_next(refs,frozen,[],lambda:dict(snapshot=refs[0][0].name+":snap",bars=[]))
        reader = Mock()
        with self.assertRaises(ValueError):
            linked.release_next(refs,frozen,[],reader)
        reader.assert_not_called()
