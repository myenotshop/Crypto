"""Timing checks using the actual synthetic Paper.step state machine."""
import itertools
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import unittest

import paper_frames as frames
import test_paper_m1_result as fixtures
from paper_m1_result import Bad, M, digest

PRICES = {1: {2:"100.37",3:"101.14",5:"101.93"}, -1:{2:"0.08516",3:"0.08597",5:"0.08575"}}


def cases():
    variants = ("normal","drop","slow","no_mark","no_scan")
    for side, tail in PRICES.items():
        market = fixtures.market(side,tail)
        for modes in itertools.product(variants,repeat=3):
            schedule = {0:"normal", **dict(zip((2,3,5),modes))}
            if schedule[5] in ("drop","no_scan","no_mark"):
                schedule[6] = "normal"
            ticks = [(n,m) for n,m in schedule.items() if m!="drop"]
            scans = [fixtures.snap(n,[] if m in ("no_scan","no_mark") else [("ETHUSDT",market)])
                     for n,m in ticks]
            yield side, modes, ticks, scans


def envelopes(side,ticks,states):
    quote = fixtures.market(side,PRICES[side])
    previous = 0
    seen = set()
    result = []
    for (n,mode),state in zip(ticks,states):
        row = state["log"][0]
        supply = {n} if n in (2,3,5) and mode!="no_mark" else set()
        for k,field in ((2,"entry"),(5,"exit")):
            if field in row and k not in seen:
                supply.add(k)
        seen.update(supply)
        t = state["last"]
        part = dict(journal="qa",previous=previous,last=t,recorded_at=t+(M if mode=="slow" else 3000),
                    rows=state["log"],plan_sha256=digest(states[0]["log"][0]) if n else None,
                    closes=[fixtures.bar(quote,i) for i in sorted(supply)])
        if n==5 and row["status"]=="closed" and len(part["closes"])<2:
            part["closes"].append(dict(fixtures.bar(quote,3),received_at=t+1500))
        if not n:
            part["comparison"] = frames.WAIT
        result.append(part)
        previous = t
    return result


def matrix():
    jobs = list(cases())
    records = fixtures.paper(*(case[-1] for case in jobs))
    for (side,modes,ticks,_),states in zip(jobs,records):
        yield side,modes,envelopes(side,ticks,states)


def without_wait(steps):
    copy = deepcopy(steps)
    del copy[0]["comparison"]
    for frame in copy:
        frame["closes"] = [c for c in frame["closes"] if c["open_time"] != fixtures.T0+2*M]
    return frames.replay("qa",copy)


def percent(side,entry,exit_price):
    x,y = Decimal(entry), Decimal(exit_price)
    return (side*(y-x)-Decimal("0.0007")*(x+y))*100/x


class PairTiming(unittest.TestCase):
    def test_matrix(self):
        summary = Counter()
        for side,modes,steps in matrix():
            with self.subTest(side=side,modes=modes):
                try:
                    report = frames.replay("qa",steps)
                except Bad as exc:
                    self.assertEqual(str(exc),"unexpected_wait_close")
                    self.assertIn(modes[0],("drop","no_scan","no_mark"))
                    self.assertEqual(modes[1],"no_scan")
                    summary["refused"] += 1
                    continue
                self.assertEqual(report["report"],without_wait(steps)["report"])
                self.assertEqual(report["report"]["counts"]["confirmed"],1)
                pair, = report["comparisons"]
                summary[pair["status"]] += 1
                expected = modes[0]=="normal" and modes[1] in ("normal","no_scan") and modes[2]=="normal"
                if expected:
                    self.assertEqual(pair["status"],"paired")
                    a,b,y = PRICES[side].values()
                    self.assertAlmostEqual(pair["delta_pp"],float(percent(side,b,y)-percent(side,a,y)),11)
                else:
                    self.assertEqual(pair["status"],"missing_timely_frame")
                    self.assertIsNone(pair["delayed"])
                    self.assertIsNone(pair["delta_pp"])
        self.assertEqual(summary,{"paired":4,"missing_timely_frame":216,"refused":30})

    def test_minute_edges_and_delayed_status(self):
        for side,modes,steps in matrix():
            if modes not in (("normal",)*3,("normal","normal","no_scan"),("no_scan","normal","normal")):
                continue
            if "no_scan" in modes:
                pair, = frames.replay("qa",steps)["comparisons"]
                self.assertEqual(pair["missing_minutes"],[2 if modes[0]=="no_scan" else 5])
                continue
            for i,n in enumerate((2,3,5),start=1):
                edge = deepcopy(steps)
                edge[i]["recorded_at"] = edge[i]["last"]+M-1
                self.assertEqual(frames.replay("qa",edge)["comparisons"][0]["status"],"paired")
                edge[i]["recorded_at"] += 1
                pair, = frames.replay("qa",edge)["comparisons"]
                self.assertEqual(pair["missing_minutes"],[n])
                self.assertIsNone(pair["delta_pp"])

    def test_price_must_match_exit_view_without_backfilling(self):
        steps = next(matrix())[2]
        original = frames.replay("qa",steps)
        for n in (1,2,3):
            pair, = frames.replay("qa",steps[:n])["comparisons"]
            self.assertIsNone(pair["delta_pp"])
        for index,field in ((2,0),(3,1)):
            edited = deepcopy(steps)
            edited[index]["closes"][field]["close"] = "1"
            report = frames.replay("qa",edited)
            pair, = report["comparisons"]
            self.assertEqual(report["report"],original["report"])
            self.assertEqual((pair["status"],pair["delta_pp"],pair["delayed"]),
                             ("conflicting_wait_close",None,None))
        for index,field,reason in ((2,0,"missing_timely_frame"),(3,1,"missing_wait_check")):
            partial = deepcopy(steps)
            partial[index]["closes"].pop(field)
            pair, = frames.replay("qa",partial)["comparisons"]
            self.assertEqual((pair["status"],pair["delta_pp"]),(reason,None))
        for change in ({"received_at":steps[3]["last"]-1},{"symbol":"SOLUSDT"},
                       {"received_at":steps[3]["recorded_at"]+1}):
            invalid = deepcopy(steps)
            invalid[3]["closes"][1].update(change)
            with self.assertRaises(Bad):
                frames.replay("qa",invalid)
