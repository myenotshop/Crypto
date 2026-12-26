"""Synthetic two-attempt replay. Price evidence and permission are independent."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import exit_eligibility
import listing_radar as lr
import test_exit_eligibility as fixture
from test_listing_radar import A, B, SOURCE, change

FIRST, SECOND = fixture.PLAN.moments
Q = FIRST.decision_ms + 60000
D = Q + 1000
SECOND = replace(SECOND, at_ms=D-500, open_ms=D-1500, decision_ms=D, deadline_ms=D+500,
                 rule=replace(FIRST.rule, end_ms=FIRST.rule.end_ms+60000))
PLAN = replace(fixture.PLAN, moments=(FIRST,SECOND))


def mark(at, last, got):
    return dict(kind="mark", source=SOURCE, through_ms=at, last=last, got_ms=got)


def replay(price, proof, denied=False, wait=5000, forge=False):
    plan = replace(PLAN, exit_wait_ms=wait)
    n = int(denied)
    feed = [fixture.mark(FIRST.decision_ms,0)]
    if denied:
        feed.append(change(1,"stop_exit",A,Q,proof))
    if proof < D:
        feed.append(mark(Q,n,proof))
    feed.extend([mark(D,n,max(D,proof)),mark(D+60000,n,D+60000)])
    with TemporaryDirectory() as tmp, patch.object(fixture,"PLAN",plan):
        key,src,scans,rc = fixture.prepare(Path(tmp),feed)
        done = []
        for m,uid,px,got in ((FIRST,A,100,price),(SECOND,B,80,D+60200)):
            fact = dict(snapshot=m.snapshot, through_ms=m.decision_ms+60000,
                        prices={uid:px}, received_ms={uid:got})
            done.append(lr.release_next(plan,key,src,scans,rc,done,lambda:fact))
        if forge:
            rc[3][0]["permission_ms"] = Q
        return lr.compare(plan,key,src,scans,rc,done)


class CreditClock(TestCase):
    def test_competing_attempt(self):
        for g in (500,900,999,1000,1001,1100,1500):
            for r in (1,200,999,1000,1001,1200):
                for denied in (False,True):
                    with self.subTest(g=g,r=r,denied=denied):
                        report = replay(Q+r,Q+g,denied)
                        credit = None if denied else Q+max(g,r)
                        row = report["credit_checks"][0]
                        self.assertEqual((row["price_ms"],row["permission_ms"],row["earliest_credit_ms"]),
                                         (Q+r,None if denied else Q+g,credit))
                        expected = ({"skip"} if denied or credit>D else
                                    {"enter"} if credit<D else {"skip","enter"})
                        for mode in ("shared","separate"):
                            for i in range(3):
                                actions = set()
                                for path in report[mode]:
                                    account = path["accounts"][i]
                                    rows = account["ledger"]
                                    sale = [v["at_ms"] for v in rows
                                            if v["action"]=="exit" and v["key"][1]==A]
                                    self.assertEqual(sale,[] if denied else [credit])
                                    attempt, = [v for v in rows if v["key"][1]==B and v["at_ms"]==D]
                                    actions.add(attempt["action"])
                                    self.assertEqual((account["cash"],account["fees"]),
                                                     (10,1) if denied else (97,4)
                                                     if attempt["action"]=="enter" else (109,2))
                                self.assertEqual(actions,expected)

    def test_gap_duplicate_and_late_mark(self):
        req = dict(status="allowed",snapshot=FIRST.snapshot,uid=A,
                   at_ms=FIRST.decision_ms,roles=["A"])
        event = change(2,"go_exit",A,Q,Q+100)
        messages = [event,mark(Q,2,Q+200),dict(event,got_ms=Q+300),
                    change(1,"stop_exit",A,Q-1,Q+400),mark(Q,2,Q+500)]
        for count,expected in ((3,None),(4,Q+400),(5,Q+400)):
            sale, = exit_eligibility.decisions(PLAN,messages[:count],[req],lr._read)
            self.assertEqual(sale["permission_ms"],expected)

    def test_deadline(self):
        report = replay(Q+200,D+100,wait=1099)
        self.assertEqual(report["status"],"unproven_exit")
        self.assertIsNone(report["credit_checks"][0]["earliest_credit_ms"])
        self.assertEqual(len(report["conditional_envelope"]),2)
        self.assertEqual(replay(Q+200,D+100,wait=1100)["credit_checks"][0]["earliest_credit_ms"],D+100)

    def test_tampering(self):
        with self.assertRaisesRegex(ValueError,"Exit journal"):
            replay(Q+200,D+100,forge=True)
