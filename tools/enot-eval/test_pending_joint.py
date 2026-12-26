"""Synthetic paired reservation bounds from ACK #330 and registered M1 replays."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

import equity_grid as eq
import test_entry_slice as fx


def pair(b, c, *, wait=5, answer=None, cost=51, missing=()):
    def book(symbol, prices):
        return [(h, h, h, price, h+wait) for h, price in enumerate(prices)
                if (symbol,h) not in missing]

    initial = eq._Reservation("B", 0, 0, 41, True, book("B", b))
    request = eq._Reservation("C", 1, len(c)+wait if answer is None else answer,
                              cost, False, book("C", c))
    return (eq.Grid(0,len(b)-1,1,wait), [initial,request],
            [dict(key="B"),dict(key="C")], {"B":0,"C":1}, {"B":100,"C":100}, [])


class JointPending(TestCase):
    def test_separate_troughs(self):
        result = eq._pending_joint(*pair([40,20,40], [50,70,30]))
        self.assertEqual((result["lower"], result["frame_lower"]), (21,2))
        self.assertEqual(result["refused"]["witness"]["trough_ms"],1)
        self.assertEqual(result["filled"]["witness"]["trough_ms"],2)
        self.assertEqual((result["covered_ms"],result["total_ms"]),(3,3))

    def test_missing_and_fee(self):
        for hole, expected in [(("C",1),21), (("C",2),2), (("B",1),1), (("B",2),2)]:
            r = eq._pending_joint(*pair([40,20,40], [50,70,30], missing=[hole]))
            self.assertEqual(r["lower"],expected)
            self.assertEqual(r["covered_ms"],2)
        for cost, expected in ((50,20),(51,19)):
            r = eq._pending_joint(*pair([40,60,40], [50]*3, cost=cost))
            self.assertEqual((r["lower"],r["frame_lower"]),(20,expected))

    def test_peaks(self):
        for b,c,expected in [([60,20,40],[50,70,30],40),
                             ([40,60,20,60],[50,50,70,10],40)]:
            r = eq._pending_joint(*pair(b,c))
            self.assertEqual(r["lower"],expected)

    def test_last_unknown_slice(self):
        for p,expected in ((9,1),(10,21),(11,21)):
            r = eq._pending_joint(*pair([40]*4+[20,40], [50]*6, answer=p))
            self.assertEqual((r["last_ms"],r["lower"]), (p-6,expected))

    def test_limits(self):
        for kwargs in (dict(cost=None),dict(cost=61),dict(answer=6),dict(answer=12)):
            self.assertIsNone(eq._pending_joint(*pair([40]*3,[50]*3,**kwargs)))
        for reason in ("next attempt","sale","due","late initial","simultaneous"):
            args = pair([40]*3,[50]*3)
            if reason == "next attempt":
                args[2].append(dict(key="A"))
                args[3]["A"]=2
            elif reason == "sale":
                args[5].append(dict(action="exit",at_ms=2))
            elif reason == "due":
                args[4]["B"]=2
            elif reason == "late initial":
                args[1][0]=replace(args[1][0],proof=7)
            else:
                args[1][1]=replace(args[1][1],start=0)
            self.assertIsNone(eq._pending_joint(*args))

    def test_registered_reply_cannot_change_bounds(self):
        decision = fx.decision
        def pick(kind, t, px):
            return decision("pass" if t == fx.T+fx.D1 else kind, t, px)
        samples = []
        for deny in (False, True):
            prices = {fx.B:fx.shock(fx.D,20,40), fx.C:[(fx.D-1,70,0),(fx.D,30,0)]}
            rows = {s:fx.rows_of(s,fx.full(s,prices.get(s,()))) for s in fx.U}
            with patch.object(fx,"decision",pick):
                report,_ = fx.pipeline(rows,1002,deny,1000,restart=True)
            variants = report["entry_round"]["variants"]
            self.assertEqual(len(variants),1)
            for account in variants[0]["accounts"].values():
                result, = account["valuation"]["pending_joint"]
                self.assertEqual(result["last_ms"],fx.T+fx.D+1)
                self.assertEqual((result["lower"],result["frame_lower"]),(21,2))
                samples.append(result)
        self.assertEqual(len(samples),6)
        self.assertTrue(all(r == samples[0] for r in samples))
