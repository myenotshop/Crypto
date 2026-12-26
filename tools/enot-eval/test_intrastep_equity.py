"""Synthetic price evidence, adapted from ACK #307. No execution decisions."""
from unittest import TestCase
import random

import capital
import equity_grid as eq
import tick_horizon as tape

P = 1800000000000
STEP, WAIT = 3000, 1000
GRID = eq.Grid(P, P+63000, STEP, WAIT)
H0, H1 = P+STEP, P+2*STEP
CASH, BUY, SELL = 14, dict(A=45, B=40), dict(A=45, B=42)
KEY = {s: ("s"+s, s) for s in "AB"}

def trades(s, inner):
    """Inner rows are (offset, price[, latency]) in milliseconds."""
    raw = [(P+j*STEP-1, SELL[s] if j == 20 else BUY[s], 1) for j in range(21)]
    raw += [(H0+x[0], x[1], x[2] if len(x) > 2 else 5) for x in inner]
    raw.sort(key=lambda r: r[0])
    return [dict(kind="trade", stream="synthetic/trade/v1/"+s, seq=n, event_ms=e, price=p, received_ms=e+d)
            for n, (e, p, d) in enumerate(raw)]

def mark(s, full, edge, delay=0):
    return dict(kind="mark", stream="synthetic/trade/v1/"+s, through_ms=edge, received_ms=edge+delay,
                last_seq=max(r["seq"] for r in full if r["event_ms"] < edge))

def observed(s, full, lost=(), marks=()):
    edges = [(P+j*STEP, 0) for j in range(21)]+[(H0+m, d) for m, d in marks]
    return [r for r in full if r["seq"] not in lost]+[mark(s, full, e, d) for e, d in edges]

def grid_curve(rows):
    acc, sess, exits = capital._Account(101), [], []
    for s in "AB":
        cfg = tape.contract(P, WAIT, [dict(symbol=s)])
        tape.verify_group([(cfg["streams"][s], cfg["from_ms"], cfg["cut_ms"], rows[s])])
        sess.append((dict(source=[{}, dict(id="s"+s)], tape=cfg),
                     dict(future=dict(prices={s: SELL[s]}, through_ms=P+60000), tape_messages={s: rows[s]}), None))
        acc.apply(P, [(KEY[s], (None, BUY[s], None, 1))], [], [])
        exits.append(capital.Exit(KEY[s], P+60500, SELL[s], 1))
    acc.apply(P+60500, [], exits, [0, 0])
    a = acc.result()
    return a, eq._curve(GRID, a, *eq._reader(sess))

QUIET = ((900, 0), (1800, 0), (2700, 0), (2999, 0))

def world(a, b, la=(), lb=(), ma=QUIET, mb=QUIET):
    full = dict(A=trades("A", a), B=trades("B", b))
    return full, dict(A=observed("A", full["A"], la, ma), B=observed("B", full["B"], lb, mb))


DA = [(1000,25),(1010,45)]
SYNC = [(1005,20),(1015,40)]
ASYNC = [(1020,20),(1030,40)]


class TapeInside(TestCase):
    def replay(self, a=DA, b=SYNC, **kw):
        _, rows = world(a,b,**kw)
        account, c = grid_curve(rows)
        self.assertEqual(account["cash"],99)
        self.assertEqual(c["drawdown_scope"], "grid_nodes")
        self.assertEqual(c["drawdown"],dict(lower=2,upper=2,exact=2))
        return c

    def test_same_nodes_different_peaks(self):
        one, two = self.replay(), self.replay(b=ASYNC)
        self.assertEqual(one["nodes"],two["nodes"])
        self.assertEqual([x["intrastep"]["lower"] for x in (one,two)],[42,22])
        info = one["intrastep"]
        self.assertEqual((info["proven_ms"],info["eligible_ms"]),(2*2999,21*2999))
        # Includes the last interval with two proceeds credited together.
        self.assertEqual(info["exit_intervals"],1)
        trough = info["witness"]["trough"]
        self.assertEqual((trough["at_ms"],trough["proof_ms"]),(H0+1006,H0+1020))
        self.assertEqual([(m["seq"],m["price"]) for m in trough["marks"]],[(2,25),(2,20)])

    def test_clock_edges(self):
        for right, expected in [(1010,22),(1011,42)]:
            c = self.replay([(1010,25),(1020,45)],[(1000,20),(right,40)])
            self.assertEqual(c["intrastep"]["lower"],expected)
        for lag, expected in [(1999,42),(2000,22)]:
            c = self.replay([(500,25),(2900,45)],[(500+lag,20),(2900,40)])
            self.assertEqual(c["intrastep"]["lower"],expected)
        for delay, expected in [(1000,42),(1001,22)]:
            c = self.replay([(1000,25),(1010,45,delay)])
            self.assertEqual(c["intrastep"]["lower"],expected)
        self.assertEqual(self.replay([(1000,25),(1000,45)])["intrastep"]["lower"],22)

    def test_partial_boundary_and_recovery(self):
        for name, seq, expected in [("la",2,22),("la",3,2),("lb",2,2),("lb",3,22)]:
            c = self.replay(**{name:(seq,)})
            self.assertEqual(c["intrastep"]["lower"],expected)
        for edge, expected in [(1005,22),(1006,42)]:
            c = self.replay(la=(3,),ma=((edge,0),)+QUIET)
            self.assertEqual(c["intrastep"]["lower"],expected)
        self.assertEqual(self.replay(b=ASYNC,ma=(),mb=())["intrastep"]["proven_ms"],1986+2999)

    def test_internal_peak_is_chronological(self):
        c = self.replay([(1000,60),(1010,45)],[(1005,40)])
        self.assertEqual(c["intrastep"]["lower"],15)
        w = c["intrastep"]["witness"]
        self.assertLess(w["peak"]["at_ms"],w["trough"]["at_ms"])
        c = self.replay(DA+[(1100,60),(1110,45)])
        self.assertEqual(c["intrastep"]["lower"],42)

    def test_duplicates_and_cut(self):
        _, rows = world(DA,SYNC)
        _, curve = grid_curve(rows)
        self.assertEqual(curve,grid_curve({k:r[::-1]+r for k,r in rows.items()})[1])
        with self.assertRaises(ValueError):
            eq._price_spans(rows["A"][0]["stream"],H1,WAIT,
                            rows["A"]+[dict(rows["A"][0],price=77)])

    def test_against_local_reader(self):
        rng = random.Random(307)
        for _ in range(80):
            events = sorted(rng.randrange(1,45) for _ in range(8))
            full = trades("A",[(t,10+i,rng.randrange(20)) for i,t in enumerate(events)])
            marks = [(rng.randrange(1,45),rng.randrange(20)) for _ in range(5)]
            rows = observed("A",full,(rng.randrange(2,10),),marks)
            wait, cut = rng.randrange(20), H0+rng.randrange(12,65)
            stream = rows[0]["stream"]
            spans = eq._price_spans(stream,cut,wait,rows)
            for h in range(H0,H0+55):
                p, proof, _ = tape.read(h,min(h+wait,cut),stream,rows)
                actual = [(x,t) for a,b,n,x,t in spans if a <= h <= b]
                self.assertEqual(actual,[] if p is None else [(p,proof)])

    def test_exclude_new_entry_but_include_exit_inside(self):
        _, rows = world(DA,SYNC)
        account, _ = grid_curve(rows)
        sessions = [(dict(source=[{},dict(id="s"+s)],tape=tape.contract(P,WAIT,[dict(symbol=s)])),
                     dict(future=dict(prices={s:SELL[s]},through_ms=P+60000),
                          tape_messages={s:rows[s]}),None) for s in "AB"]
        read, due = eq._reader(sessions)
        # Posting inside the test interval makes the constant-cash rule inapplicable.
        account["ledger"][1]["at_ms"] = H0+1
        c = eq._curve(GRID,account,read,due)
        self.assertEqual(c["intrastep"]["lower"],2)
        self.assertEqual(c["intrastep"]["intervals"],20)
        account["ledger"][1]["at_ms"] = P
        due[KEY["B"]] = H0+1
        c = eq._curve(GRID,account,read,due)
        self.assertEqual(c["intrastep"]["intervals"],21)
        self.assertEqual(c["intrastep"]["exit_intervals"],20)
        self.assertEqual(c["intrastep"]["lower"],2)
