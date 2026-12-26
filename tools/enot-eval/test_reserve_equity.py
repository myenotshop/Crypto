"""Synthetic reserves and reconstructed trades must not share a valuation."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import case_screen as screen
import equity_grid as eq
import linked
import listing_radar as lr
import test_entry_eligibility as fx
import tick_horizon as tape
from test_listing_radar import A,B,change

P = fx.P
Q = P+60000


def history(uid,values):
    stream = "synthetic/trade/v1/"+uid
    rows = []
    for i,value in enumerate(values):
        if value is None:
            continue
        h = P+10000*i
        rows.extend([dict(kind="trade",stream=stream,seq=i,event_ms=h-1,price=value,
                          received_ms=h+10),
                     dict(kind="mark",stream=stream,through_ms=h,last_seq=i,received_ms=h+10)])
    return rows


def sample(deny=True,lag=100,cash=101,wait=5000,flat=False,gap=False):
    plan = replace(fx.PLAN,exit_wait_ms=5000,grid=eq.Grid(P,Q+10000,10000,wait))
    feed = [change(1,"stop",A,P,P+lag)] if deny else []
    feed += [dict(fx.seal(int(deny)),got_ms=P+lag),
             dict(fx.seal(int(deny)),through_ms=Q,got_ms=Q+100)]
    a = [90,95,80,99,97,96,100]
    b = [91]*6+[92] if flat else [90,90,50,90,90,90,92]
    if gap:
        a[2] = b[2] = None
    data = dict(snapshot=fx.M.snapshot,messages={A:history(A,a),B:history(B,b)})
    start = fx.trial.start
    with (TemporaryDirectory() as tmp, patch.object(fx,"PLAN",plan),
          patch.object(fx,"F",Q+5000),patch.object(linked,"INITIAL",cash),
          patch.object(fx.trial,"start",lambda *args,**kwargs:
                       start(*args,**kwargs,outcome_source=tape.SOURCE,tape_wait_ms=5000))):
        key,src,scans,rc = fx.prepare(Path(tmp),feed)
        outcome = lr.release_next(plan,key,src,scans,rc,[],lambda:data)
        r = lr.compare(plan,key,src,scans,rc,[outcome])
        return r["shared"][0]["accounts"][0], [
            v["accounts"]["local"] for v in r["entry_round"]["variants"]]


class ReserveEquity(TestCase):
    def test_equal_end(self):
        old,(new,) = sample()
        self.assertEqual((old["cash"],new["settled"]["cash"]),(101,101))
        self.assertEqual((old["fees"],new["settled"]["fees"]),(2,0))
        self.assertEqual(old["valuation"]["drawdown"]["exact"],41)
        v = new["valuation"]
        self.assertEqual(v["drawdown"]["exact"],0)
        self.assertEqual([n["equity"] for n in v["nodes"]],[101]*8)
        self.assertEqual([(n["free"],n["reserved"]) for n in v["nodes"]],
                         [(10,91)]+[(101,0)]*7)

    def test_equal_curves_and_different_cash(self):
        old,(new,) = sample(flat=True)
        self.assertEqual([n["equity"] for n in old["valuation"]["nodes"]],[101]*8)
        self.assertEqual(old["valuation"]["nodes"][1]["cash"],10)
        self.assertEqual(new["valuation"]["nodes"][1]["free"],101)
        old,(new,) = sample(cash=182)
        self.assertEqual(old["valuation"]["nodes"][0]["cash"],91)
        self.assertEqual(new["valuation"]["nodes"][0]["free"],0)
        self.assertEqual(new["valuation"]["drawdown"]["exact"],41)

    def test_proof_deadline(self):
        for wait in (50,99,100):
            for deny in (False,True):
                old,(new,) = sample(deny=deny,wait=wait)
                v = new["valuation"]
                n = v["nodes"][0]
                self.assertEqual((n["free"],n["reserved"],n["entry_proof_ms"]),(10,91,P+100))
                self.assertEqual(n["equity_by_deadline"],None if wait<100 else (101 if deny else 100))
                self.assertEqual(v["drawdown_by_deadline"] is None,wait<100)

    def test_tied_order(self):
        old,variants = sample(lag=0)
        self.assertEqual([a["valuation"]["drawdown"]["exact"] for a in variants],[0,41])

    def test_gap(self):
        old,(new,) = sample(gap=True)
        self.assertEqual(old["valuation"]["drawdown"],dict(lower=1,upper=None,exact=None))
        self.assertEqual(new["valuation"]["drawdown"]["exact"],0)
        old,(new,) = sample(deny=False,gap=True)
        self.assertEqual(new["valuation"]["drawdown"],dict(lower=3,upper=None,exact=None))

    def test_unsettled_or_held(self):
        for mode in ("held","unconfirmed"):
            with TemporaryDirectory() as tmp:
                root = Path(tmp)/"case"
                pin = screen.prepare(root,mode)
                rc = screen.reveal(root,pin,"demo")
                _,report = screen.view(root,pin,rc)
                v = report["entry_round"]["variants"][0]["accounts"]["local"]["valuation"]
                if mode=="held":
                    self.assertIsNone(v["drawdown"]["exact"])
                    self.assertEqual(v["nodes"][-1]["missing"][0]["reason"],"exit_withheld")
                else:
                    self.assertIsNone(v)

    def test_late_entry_screen(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"case"
            pin = screen.prepare(root,"late-entry")
            rc = screen.reveal(root,pin,"even")
            out = screen.export(root,pin,rc)
            screen.export(root,pin,rc,check=out)
            for ext in ("svg","html"):
                self.assertNotIn("Запрет A получен",(out/("before."+ext)).read_text())
                data = (out/("after."+ext)).read_text()
                for line in ("Просадка 41","Остаток 101 · комиссии 0 · Просадка 0",
                             "На A отложено 61, свободно 40. B пропущена."):
                    self.assertIn(line,data)
