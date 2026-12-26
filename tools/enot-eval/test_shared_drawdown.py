"""Synthetic one-unit accounts. Missing prices are never posted to the ledger."""
from itertools import product
from unittest import TestCase

import capital
import equity_grid as eq
import tick_horizon as tape

P = 1800000000000
GRID = eq.Grid(P, P+61500, 1500, 1000)
LEFT, RIGHT = P+1500, P+3000
FRESH = RIGHT-tape.AGE
CUT = RIGHT+GRID.wait_ms


def sample(first=42, second=20, *, fresh=FRESH, got=CUT, end=CUT,
           shift=0, anchor=LEFT, next_trade=False, duplicate=False, second_gap=False):
    account = capital._Account(101)
    sessions = []
    exits = []
    for symbol, buy, sell in (("A",45,45), ("B",40,42)):
        key = ("s",symbol)
        account.apply(P, [(key,(None,buy,None,1))], [], [])
        exits.append(capital.Exit(key,P+60500,sell,1))
    account.apply(P+60500, [], exits, [0,0])
    config = tape.contract(P,1000,[dict(symbol=s) for s in "AB"])
    tapes = {}
    for s, stream in config["streams"].items():
        rows = tapes[s] = []
        def mark(n, h, t):
            rows.append(dict(kind="mark",stream=stream,last_seq=n,through_ms=h,received_ms=t))

        def trade(n, event, price, receipt):
            rows.append(dict(kind="trade",stream=stream,seq=n,event_ms=event,
                             price=price,received_ms=receipt))

        hole = s == "A" or second_gap
        for j in range(40):
            h = P+1500*j
            if hole and j == 1:
                mark(0,fresh,got)
                mark(1,LEFT,anchor)
            elif hole and j == 2:
                if not next_trade:
                    mark(1+shift,RIGHT,end)
            else:
                n = j-1+shift if hole and j > 2 else j
                price = 45 if s == "A" else {1:first,2:second}.get(j,42)
                if hole and next_trade and j == 3:
                    trade(n,RIGHT,price,end)
                else:
                    trade(n,h-1,price,h)
                mark(n,h,h)
        if duplicate:
            rows[:] = rows[::-1]*2
        tape.verify_group([(stream,config["from_ms"],config["cut_ms"],rows)])
    sessions.append((dict(source=[{},dict(id="s")],tape=config),
                     dict(future=dict(prices={"A":45,"B":42},through_ms=P+60000),
                          tape_messages=tapes),None))
    return eq._curve(GRID,account.result(),*eq._reader(sessions))


class SharedPrice(TestCase):
    def test_two_directions_with_fees(self):
        for a,b,lower in [(42,20,22),(20,42,12),(20,41,12),(42,42,2)]:
            curve = sample(a,b)
            self.assertEqual(curve["independent_lower"],2)
            self.assertEqual(curve["drawdown"],dict(exact=None,lower=lower,upper=None))
            self.assertEqual(curve["nodes"][-1]["cash"],99)
            self.assertEqual(curve["status"],"gaps")
            self.assertEqual([v["cash"] for v in curve["nodes"][1:3]],[14,14])
            self.assertEqual([v["equity"] for v in curve["nodes"][1:3]],[None,None])
            proof, = curve["shared_marks"]
            self.assertEqual((proof["key"],proof["seq"],proof["proof_ms"]),(("s","A"),1,CUT))

    def test_late_freshness_number_or_anchor(self):
        for change in [dict(got=CUT+1),dict(end=CUT+1),dict(fresh=FRESH-1),
                       dict(shift=1),dict(anchor=LEFT+1001),dict(second_gap=True),
                       dict(next_trade=True,end=CUT+1)]:
            with self.subTest(change=change):
                view = sample(**change)
                self.assertNotIn("shared_marks",view)
                self.assertEqual(view["drawdown"]["lower"],2)

    def test_successor_and_duplicate_receipts(self):
        self.assertEqual(sample(),sample(duplicate=True))
        self.assertEqual(sample(next_trade=True)["drawdown"]["lower"],22)

    def test_enumerate_path_minima(self):
        # Above 120 the pair exceeds the preceding peak and further
        # increases cannot reduce drawdown on these paths.
        for a,b in product([1,20,42,85,120],repeat=2):
            def drawdown(x):
                path = [101,14+a+x,14+b+x,101,99]
                return max(max(path[:i+1])-v for i,v in enumerate(path))
            minimum = min(map(drawdown,range(1,121)))
            self.assertEqual(sample(a,b)["drawdown"]["lower"],minimum)

    def test_local_cut_caps_receipts(self):
        rows = [dict(kind="mark",last_seq=n,through_ms=t,received_ms=g)
                for n,t,g in [(0,FRESH,CUT),(1,LEFT,LEFT),(1,RIGHT,CUT)]]
        self.assertIsNone(eq._same_trade(rows,LEFT,RIGHT,LEFT+1000,CUT-1))
        self.assertIsNotNone(eq._same_trade(rows,LEFT,RIGHT,LEFT+1000,CUT))
        self.assertIsNone(eq._same_trade(rows,LEFT,LEFT+tape.AGE,LEFT+1000,CUT))


def series(values, *, delay=0):
    step=500
    grid=eq.Grid(P,P+(len(values)+1)*step,step,0)
    sessions=[]
    for sid,sym,price in (("a","A",45),("b","B",42)):
        stream="synthetic/trade/v1/"+sym
        rows=[]
        for j,v in enumerate([42,*values,42]):
            h=P+step*j
            if sym=="A":
                n=0 if j==0 else 2 if j==len(values)+1 else 1
                if j==0 or j==len(values)+1:
                    rows.append(dict(kind="trade",seq=n,event_ms=h-1,price=45,received_ms=h,stream=stream))
            else:
                n=j
                rows.append(dict(kind="trade",seq=n,event_ms=h-1,price=v,received_ms=h,stream=stream))
            rows.append(dict(kind="mark",last_seq=n,through_ms=h,received_ms=h+(delay if j==len(values) and sym=="A" else 0),stream=stream))
        tape.verify_group([(stream,P-1,P+60000,rows)])
        sessions.append((dict(source=[{},dict(id=sid)],tape=tape.contract(P,0,[dict(symbol=sym)])),
                         dict(future=dict(through_ms=P+60000,prices={sym:price}),tape_messages={sym:rows}),None))
    ledger=[dict(action="enter",at_ms=P,before=101,after=55,key=("a","A")),
            dict(action="enter",at_ms=P,before=55,after=14,key=("b","B"))]
    return eq._curve(grid,dict(cash=14,ledger=ledger),*eq._reader(sessions))

def exhaustive(values):
    def dd(x):
        path=[101]+[14+v+x for v in values]+[101]
        return max(max(path[:i+1])-v for i,v in enumerate(path))
    return min(map(dd,range(1,120)))

class SharedRun(TestCase):
    def test_run_and_break(self):
        for values in [(60,40,20),(20,40,60),(20,80,50,42),(20,60,40,80)]:
            c = series(values)
            self.assertEqual(c["drawdown"]["lower"],exhaustive(values))
            self.assertEqual(c["shared_marks"][-1]["left_ms"],P+500)
            self.assertEqual(c["shared_marks"][-1]["right_ms"],P+500*len(values))
            self.assertIsNone(c["drawdown"]["exact"])
        late = series([60,40,20],delay=1)
        self.assertEqual(late["drawdown"]["lower"],20)
        self.assertEqual(len(late["shared_marks"]),1)

    def test_all_short_runs(self):
        for size in (3,4):
            for values in product((1,20,40,60,85,115),repeat=size):
                self.assertEqual(series(values)["drawdown"]["lower"],exhaustive(values),values)
