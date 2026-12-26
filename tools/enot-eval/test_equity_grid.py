"""Synthetic replays, never a real market drawdown."""
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import capital
import equity_grid as eq
import listing_radar as lr
import test_exit_eligibility as fx
import tick_horizon as tape

P = fx.P
GRID = eq.Grid(P, P+160000, 10000, 15000)
PLAN = replace(fx.PLAN, grid=GRID)


def history(symbol, start, prices, delay=12000):
    stream = "synthetic/trade/v1/" + symbol
    rows = []
    for n, price in enumerate(prices):
        h = start + n*10000
        got = h + (delay if n == 6 else 100)
        rows.extend([dict(kind="trade",stream=stream,seq=n,event_ms=h-1,
                          price=price,received_ms=got),
                     dict(kind="mark",stream=stream,last_seq=n,through_ms=h,received_ms=got)])
    return rows


def double(lag=15000, cut=False):
    account = capital._Account(101)
    sessions = []
    for i,(sym,px,prices) in enumerate([("A",45,[45,45,45,45,25,20,50]),
                                        ("B",40,[40,30,22,40,40,40,46])]):
        sid = "s"+str(i)
        t = P+30000*i
        account.apply(t,[((sid,sym),(None,px,None,1))],[],[])
        rows = history(sym,t,prices)
        if i:
            rows[4]["received_ms"] = t+20000+lag
        if cut:
            rows = rows[-2:]
        cfg = tape.contract(t,15000,[dict(symbol=sym)])
        sessions.append((dict(source=[{},dict(id=sid)],tape=cfg),
                         dict(future=dict(prices={sym:prices[-1]},through_ms=t+60000),
                              tape_messages={sym:rows}),None))
    for i,(sym,px) in enumerate([("A",50),("B",46)]):
        t = P+72000+30000*i
        account.apply(t,[],[capital.Exit(("s"+str(i),sym),t,px,1)],[0])
    return eq._curve(GRID,account.result(),*eq._reader(sessions))


class Equity(TestCase):
    def test_double_and_receivables(self):
        curve = double()
        self.assertEqual(curve["drawdown"],dict(exact=45,lower=45,upper=45))
        nodes = curve["nodes"]
        self.assertEqual([n["equity"] for n in nodes[:11]],
                         [100,100,100,99,69,56,103,103,103,108,108])
        self.assertEqual([n["cash"] for n in nodes[5:12]],[14,14,14,63,63,63,108])
        self.assertEqual(nodes[6]["marks"][0]["value"],49)
        self.assertEqual(nodes[9]["marks"][0]["value"],45)

    def test_lag_and_window(self):
        curve = double(lag=15001)
        self.assertEqual(curve["drawdown"],dict(exact=None,lower=32,upper=None))
        self.assertEqual(curve["nodes"][5]["known"],34)
        self.assertIsNone(curve["nodes"][5]["equity"])
        self.assertEqual(double(cut=True)["drawdown"],dict(exact=None,lower=0,upper=None))

    def test_missing_last_bound(self):
        for earlier, floor in product([70,110],[5,90,101,120]):
            nodes = [dict(equity=earlier,floor=earlier),dict(equity=None,floor=floor)]
            dd = eq._bounds(nodes)
            possible = [max(0,101-earlier,max(101,earlier)-end) for end in range(floor,151)]
            self.assertEqual((dd["lower"],dd["upper"]),(min(possible),max(possible)))

    def test_registered(self):
        for bad in [dict(step_ms=True),dict(wait_ms=-1),dict(first_ms=P+1),
                    dict(last_ms=P+140000),dict(step_ms=7),dict(step_ms=1)]:
            with self.assertRaises(ValueError):
                lr.pin(replace(PLAN,grid=replace(GRID,**bad)))
        with TemporaryDirectory() as d, patch.object(fx,"PLAN",PLAN):
            key,src,scans,rc = fx.prepare(Path(d),fx.feed([]))
            loader = Mock()
            for field in [dict(step_ms=5000),dict(wait_ms=14999)]:
                changed = replace(PLAN,grid=replace(GRID,**field))
                with self.assertRaisesRegex(ValueError,"Registration changed"):
                    lr.release_next(changed,key,src,scans,rc,[],loader)
            loader.assert_not_called()

    def test_conditional_held_and_supplied(self):
        with patch.object(fx,"PLAN",PLAN):
            report = fx.play([],proof=False)
        self.assertIsNone(report["shared"])
        for i, choice in enumerate(report["conditional_envelope"]):
            for mode in ("separate","shared"):
                for a in choice[mode][0]["accounts"]:
                    v = a["valuation"]
                    self.assertIsNone(v["drawdown"]["exact"])
                    self.assertEqual(v["nodes"][0]["missing"][0]["reason"],"no_trade_history")
                    last = v["nodes"][-1]
                    if i:
                        self.assertIsNone(last["equity"])
                        self.assertEqual(last["missing"][0]["reason"],"exit_withheld")
                    else:
                        self.assertEqual(last["equity"],97)

    def test_short_grid_and_late_receipt(self):
        for end, expected in [(150000,"posting_after_grid"), (160000,"gaps")]:
            plan = replace(PLAN,grid=replace(GRID,wait_ms=4999,last_ms=P+end))
            with patch.object(fx,"PLAN",plan):
                v = fx.play([])["shared"][0]["accounts"][0]["valuation"]
            self.assertEqual(v["status"],expected)
            if v["nodes"]:
                self.assertEqual(v["nodes"][6]["missing"][0]["reason"],"receipt_after_deadline")
            else:
                self.assertIsNone(v["drawdown"])

    def test_full_listing_reopen_and_tamper(self):
        original = fx.trial.start
        def start(*args,**kw):
            return original(*args,outcome_source=tape.SOURCE,tape_wait_ms=15000,**kw)

        with TemporaryDirectory() as d, patch.object(fx,"PLAN",PLAN):
            root = Path(d)
            with patch.object(fx.trial,"start",start):
                key,src,scans,rc = fx.prepare(root,fx.feed([]))
            done = []
            for m,uid,price in [(fx.FIRST,fx.A,100),(fx.SECOND,fx.B,80)]:
                rows = history(uid,m.decision_ms,[90,90,50,90,90,90,price],5000)
                data = dict(snapshot=m.snapshot,messages={uid:rows})
                done.append(lr.release_next(PLAN,key,src,scans,rc,done,lambda:data))
            report = lr.compare(PLAN,key,src,scans,rc,done)
            for mode in ("shared","separate"):
                for a in report[mode][0]["accounts"]:
                    self.assertEqual((a["net"],a["cash"],a["fees"]),(-4,97,4))
                    self.assertEqual(a["valuation"]["drawdown"]["exact"],41)
            refs = [[s.head,s.ref[1]] for s in scans.values()]
            payload = json.dumps([key,src.head,src.prefixes,refs,rc,done])
            child = """import sys,json
sys.path.insert(0,".")
from test_equity_grid import PLAN,fx,Path
fx.PLAN = PLAN
print(json.dumps(fx.restore(Path(sys.argv[1]),sys.stdin.read()),sort_keys=True))"""
            other = subprocess.check_output([sys.executable,"-I","-B","-c",child,d],
                                            cwd=Path(__file__).parent,input=payload,text=True)
            self.assertEqual(other.strip(), json.dumps(report,sort_keys=True))
            f = root/"ideas0"/"outcome.json"
            raw = f.read_bytes()
            self.assertIn(b'"price":50',raw)
            f.write_bytes(raw.replace(b'"price":50',b'"price":51',1))
            with self.assertRaises(ValueError):
                lr.compare(PLAN,key,src,scans,rc,done)
