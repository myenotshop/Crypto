"""Comparisons are local to one joint replay, with no invented prices."""
from itertools import product
from unittest import TestCase

import capital
import equity_grid as eq
import tick_horizon as tape

P = 1800000000000
H = P+3000
GRID = eq.Grid(P,P+63000,3000,1000)
CUT = H+1000


def replay(at=40, after=20, *, anchor=H-2000, got=CUT, advance=True,
           different=False, extra=False, conditional=False, status="complete", x=None):
    buy = dict(A=45,B=40,D=45)
    sell = dict(A=45,B=42,D=45)
    sessions = []
    for symbol in buy:
        cfg = tape.contract(P,1000,[dict(symbol=symbol)])
        stream = cfg["streams"][symbol]
        rows = []
        for j in range(20):
            h = P+j*3000
            value = (at if j == 1 else after if j == 2 else 42) if symbol == "B" else 45
            missing = (symbol != "B" and j == 1) or (extra and symbol == "A" and j == 3)
            if missing:
                rows.append(dict(kind="mark",stream=stream,last_seq=j-1,
                                 through_ms=anchor if j == 1 else h-2000,
                                 received_ms=got if j == 1 else h))
            if not missing or x is not None:
                rows.append(dict(kind="trade",stream=stream,seq=j,event_ms=h-1,
                                 price=x if missing else value,received_ms=h))
            if advance or not missing:
                rows.append(dict(kind="mark",stream=stream,last_seq=j,through_ms=h,received_ms=h))
        tape.verify_group([(stream,P-1,P+60000,rows)])
        sessions.append((dict(source=[{},dict(id="s"+symbol)],tape=cfg),
                         dict(future=dict(prices={symbol:sell[symbol]},through_ms=P+60000),
                              tape_messages={symbol:rows}),None))

    def account(symbols):
        a = capital._Account(101)
        exits = []
        for s in symbols:
            key = ("s"+s,s)
            a.apply(P,[(key,(None,buy[s],None,1))],[],[])
            exits.append(capital.Exit(key,P+60500,sell[s],1))
        a.apply(P+60500,[],exits,[0]*len(exits))
        return a.result()

    def witness():
        return dict(indices=(0,0,0),accounts=[account("AB"),account("D" if different else "A"),account("")])
    report = dict(status=status,shared=[witness()],separate=[witness()])
    cases = [report]
    if conditional:
        cases.append(dict(status="complete",shared=[witness()],separate=[]))
    eq.annotate(GRID,sessions,cases)
    return report


class DrawdownPair(TestCase):
    def test_order_and_price_holes(self):
        for a,b,limits,relation in [(40,20,(1,20),"left_greater"),(20,42,(-21,21),"both_signs")]:
            report = replay(a,b)
            for mode in ("shared","separate"):
                w, = report[mode]
                pair, = w["drawdown_pairs"]
                self.assertEqual((pair["left"],pair["right"]),(0,1))
                self.assertEqual((pair["lower"],pair["upper"]),limits)
                self.assertEqual(pair["relation"],relation)
                self.assertFalse(pair["tie_possible"])
                self.assertEqual(pair["cut_ms"],CUT)
                self.assertEqual(pair["evidence"],"advanced_marks")
                self.assertEqual([acc["cash"] for acc in w["accounts"]],[99,99,101])
                for acc in w["accounts"][:2]:
                    self.assertIsNone(acc["valuation"]["drawdown"]["exact"])
                    self.assertIsNone(acc["valuation"]["nodes"][1]["equity"])
            diffs = set()
            for x in range(1,131):
                w, = replay(a,b,x=x)["shared"]
                self.assertNotIn("drawdown_pairs",w)
                l,r,_ = [acc["valuation"]["drawdown"]["exact"] for acc in w["accounts"]]
                diffs.add(l-r)
            self.assertEqual((min(diffs),max(diffs)),limits)
            self.assertNotIn(0,diffs)

    def test_ineligible(self):
        for change in [dict(anchor=H-2001),dict(got=CUT+1),dict(different=True),
                       dict(extra=True),dict(advance=False),dict(conditional=True),
                       dict(status="open_position")]:
            with self.subTest(change=change):
                self.assertNotIn("drawdown_pairs",replay(**change)["shared"][0])

    def test_freshness_from_local_prefix(self):
        start = dict(kind="mark",last_seq=3,through_ms=H-2000,received_ms=H)
        end = dict(start,last_seq=4,through_ms=H-1,received_ms=CUT)
        self.assertEqual(eq._fresh_gap([end,start],H,CUT),"advanced_marks")
        self.assertIsNone(eq._fresh_gap([end,start],H,CUT-1))
        self.assertIsNone(eq._fresh_gap([start,dict(end,last_seq=3)],H,CUT))
        t = dict(kind="trade",event_ms=H-2000,received_ms=H)
        self.assertEqual(eq._fresh_gap([t],H,CUT),"recent_trade")
        for event in [H-2001,H]:
            self.assertIsNone(eq._fresh_gap([dict(t,event_ms=event)],H,CUT))

    def test_integer_bounds(self):
        def profile(p,u,m):
            return max(0,p-m),p-u,u-m
        cases = list(product([101,125],[9,13,57,100,156],[70,106,130]))
        for left,right in product(cases,repeat=2):
            def dd(params,x):
                p,u,m = params
                return max(0,p-m,p-(u+x),u+x-m)
            vals = [dd(left,x)-dd(right,x) for x in range(1,250)]
            row = eq._difference(profile(*left),profile(*right))
            self.assertEqual((row["lower"],row["upper"],row["tie_possible"]),
                             (min(vals),max(vals),0 in vals))

    def test_price_ceiling_is_real(self):
        top = 2**63-1
        left = (0,top+4,-top-4)
        right = (0,top+1,-top-1)
        self.assertEqual(eq._difference(left,right),
                         dict(lower=3,upper=3,tie_possible=False,relation="left_greater"))

    def test_registered_replay(self):
        import sys, subprocess, json
        from test_equity_grid import eq,fx,tape,lr,P,replace,Path,patch,TemporaryDirectory
        plan=replace(fx.PLAN,grid=eq.Grid(P,P+165000,1500,5000))
        original=fx.trial.start
        def start(*a,**kw):
            return original(*a,outcome_source=tape.SOURCE,tape_wait_ms=5000,**kw)
        with TemporaryDirectory() as d, patch.object(fx,"PLAN",plan):
            root=Path(d)
            with patch.object(fx.trial,"start",start):
                key,src,scans,rc=fx.prepare(root,fx.feed([]))
            done=[]
            for m,uid,price in [(fx.FIRST,fx.A,100),(fx.SECOND,fx.B,80)]:
                rows=[]
                st="synthetic/trade/v1/"+uid
                for j in range(41):
                    h=m.decision_ms+j*1500
                    n=j
                    if j==1 and uid==fx.A:
                        rows.append(dict(kind="mark",stream=st,last_seq=0,through_ms=h-500,received_ms=h))
                    if j!=1 or uid!=fx.A:
                        rows.append(dict(kind="trade",stream=st,seq=n,event_ms=h-1,price=price if j==40 else 90,received_ms=h))
                    rows.append(dict(kind="mark",stream=st,last_seq=n,through_ms=h,received_ms=h+(5000 if j==40 else 0)))
                data=dict(snapshot=m.snapshot,messages={uid:rows})
                done.append(lr.release_next(plan,key,src,scans,rc,done,lambda:data))
            report=lr.compare(plan,key,src,scans,rc,done)
            for mode in ["shared","separate"]:
                for a in report[mode][0]["accounts"]:
                    assert (a["net"],a["cash"],a["fees"])==(-4,97,4)
                    pairs=report[mode][0]["drawdown_pairs"]
                    assert len(pairs)==3
                    assert all(p["lower"]==p["upper"]==0 and p["tie_possible"] for p in pairs)
                    assert a["valuation"]["drawdown"]["exact"] is None
            refs=[[s.head,s.ref[1]] for s in scans.values()]
            payload=json.dumps([key,src.head,src.prefixes,refs,rc,done])
            child="""import sys,json
sys.path.insert(0,".")
from test_equity_grid import eq,fx,P,replace,Path
fx.PLAN=replace(fx.PLAN,grid=eq.Grid(P,P+165000,1500,5000))
print(json.dumps(fx.restore(Path(sys.argv[1]),sys.stdin.read()),sort_keys=True))"""
            replica=subprocess.check_output([sys.executable,"-I","-B","-c",child,d],input=payload,text=True)
            assert replica.strip()==json.dumps(report,sort_keys=True)
            f=root/"ideas0"/"outcome.json"
            raw=f.read_bytes()
            assert b'"last_seq":1,' in raw
            f.write_bytes(raw.replace(b'"last_seq":1,',b'"last_seq":2,',1))
            try: lr.compare(plan,key,src,scans,rc,done)
            except ValueError: pass
            else: raise AssertionError
