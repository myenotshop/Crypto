"""Fixture counts are produced independently of any simulated delivery losses."""
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import audit_schedule as audit
import filter_evidence as ev
import radar_rehearsal as radar
import trial
import volume_scan
from memory import as_bytes
from test_verified_radar import U, VOLUMES, prepare, play
from test_trial import T

S = U[0]
R = 120000
L = R - 60000
CUT = R + 1000
RULE = ev.m1.Minute("fixture-tape",100,5000,R,"e1")
PLAN = audit.Schedule("m1-count", tuple(
    radar.Window(f"v{i}:snap",end+1500,U,end-28000,"synthetic-list",end-28000,
                 replace(RULE,end_ms=end))
    for i,end in enumerate((T,T+60000,T+120000))))


def count(n, *, rule=RULE, symbol=S):
    return dict(source=rule.source,symbol=symbol,epoch=rule.epoch,kind="count",
                got_ms=rule.end_ms+10,end_ms=rule.end_ms,count=n)


def trade(seq, event, price=10, qty=4, got=R+20, *, rule=RULE, symbol=S):
    return dict(source=rule.source,symbol=symbol,epoch=rule.epoch,kind="trade",
                seq=seq,event_ms=event,got_ms=got,price=price,qty=qty)


LEFT = trade(7,L-1)
X = trade(8,L)
Y = trade(9,R-1)
RIGHT = trade(10,R)


def scan(*msgs, at=CUT, rule=RULE):
    return volume_scan.select(rule,"snap",at,(S,),msgs)


def tape(i, rule):
    out = []
    for s,v in zip(U,VOLUMES[i],strict=True):
        out.append(count(2 if v else 0,rule=rule,symbol=s))
        if v:
            seq = 1+2*sum(bool(row[U.index(s)]) for row in VOLUMES[:i])
            x = trade(seq,rule.end_ms-60000,1,1,rule.end_ms-5,rule=rule,symbol=s)
            y = trade(seq+1,rule.end_ms-1,1,v-1,rule.end_ms+1000,rule=rule,symbol=s)
            out.extend([y,x,dict(x,got_ms=rule.end_ms+200)])
    return out


class MinuteChecks(TestCase):
    def test_prefix(self):
        full = scan(LEFT,X,Y,RIGHT,count(2))
        self.assertEqual(full["rejected"],{S:ev.LABEL})
        self.assertEqual(full["measured"][S],dict(status="complete",event_ms=R,
                         count=2,value=80,available_ms=R+20))
        self.assertEqual(scan(count(0))["measured"][S]["value"],0)
        for rows in [[],[X,Y],[count(3),X,Y],[count(2)],[count(1),LEFT,RIGHT]]:
            self.assertEqual(scan(*rows)["unresolved"],{S:"no_data"})
        self.assertEqual(scan(count(1),dict(X,qty=10))["candidates"],[S])
        self.assertEqual(scan(count(2),X,dict(Y,got_ms=CUT))["measured"][S]["available_ms"],CUT)
        self.assertEqual(scan(count(2),X,dict(Y,got_ms=CUT+1)),scan(count(2),X))
        self.assertEqual(scan(count(2),X,Y,dict(X,qty=9,got_ms=CUT+1)),scan(count(2),X,Y))
        self.assertEqual(scan(count(2),X,Y,at=R+5001)["unresolved"],{S:"no_data"})
        for at in (R-1,R+60000):
            with self.assertRaises(ValueError):
                scan(count(0),at=at)
        with self.assertRaises(ValueError):
            scan(count(0),rule=replace(RULE,end_ms=R+1))

    def test_conflicts(self):
        for m in [dict(X,qty=9),dict(X,seq=True),dict(X,qty=0),dict(X,got_ms=L-1),
                  dict(X,source="elsewhere"),dict(X,epoch="e2"),dict(X,event_ms=R),
                  dict(count(2),end_ms=L),count(3),dict(count(2),got_ms=R-1),
                  dict(count(2),count=2.0),trade(6,L+1),trade(11,L+1)]:
            self.assertEqual(scan(X,Y,count(2),m)["unresolved"],{S:"invalid_evidence"},m)
        self.assertEqual(scan(X,dict(Y,seq=10),count(2))["unresolved"],{S:"invalid_evidence"})
        self.assertEqual(scan(LEFT,RIGHT,count(3))["unresolved"],{S:"invalid_evidence"})
        with self.assertRaisesRegex(ValueError,"Unresolved"):
            volume_scan.attach(None,dict(mode="fixture"),scan(X,count(2)))

    def test_delivery_grid(self):
        # Loss, first receipt, exact duplicate, and arrival past the snapshot.
        source = [X,trade(9,L+1),trade(10,R-1),count(3)]
        proven = 0
        for modes in product(range(4),repeat=4):
            rows = []
            for m,k in zip(source,modes,strict=True):
                if k == 1:
                    rows.append(m)
                elif k == 2:
                    rows.extend([dict(m,got_ms=CUT),m])
                elif k == 3:
                    rows.append(dict(m,got_ms=CUT+1))
            v = scan(*reversed(rows))
            if all(k in (1,2) for k in modes):
                self.assertEqual(v["measured"][S]["value"],120)
                self.assertEqual(v["measured"][S]["available_ms"],R+20)
                self.assertEqual(v["candidates"],[S])
                proven += 1
            else:
                self.assertEqual(v["unresolved"],{S:"no_data"})
                self.assertFalse(v["rejected"] or v["candidates"])
        self.assertEqual(proven,16)

    def test_recompute_even_with_fresh_digest(self):
        payload = json.loads(scan(X,Y,count(2))["proof"])
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"proof"
            def check(obj, rejected=True):
                raw = as_bytes(obj)
                path.write_bytes(raw)
                snap = dict(id="snap",at_ms=CUT,filter_head=trial.digest(raw),
                            rejected={S:ev.LABEL} if rejected else {})
                return ev.replay(RULE,(S,),snap,path)["classes"][S]
            self.assertEqual(check(payload),"confirmed")
            self.assertEqual(check(payload,False),"refuted")
            self.assertEqual(check(json.loads(scan(count(2),X)["proof"])),"no_data")
            self.assertEqual(check(dict(payload,messages=[X,count(2)])),"invalid_evidence")
            self.assertEqual(check(dict(payload,messages=[X,Y,count(2),dict(Y,got_ms=CUT+1)])),
                             "invalid_evidence")
            for k,v in [("value",0),("available_ms",R),("count",1)]:
                self.assertEqual(check(dict(payload,measured={S:dict(payload["measured"][S],
                                            **{k:v})})),"invalid_evidence")

    def test_reused_or_skipped_sequence_between_complete_minutes(self):
        for delta,reason in [(-2,"Reused trade"), (1,"Missing trade between")]:
            def broken(i,rule):
                rows = tape(i,rule)
                for m in rows:
                    if i == 1 and m["symbol"] == S and m["kind"] == "trade":
                        m["seq"] += delta
                return rows
            with TemporaryDirectory() as tmp:
                pin,scans,ids = prepare(Path(tmp),PLAN,broken)
                with self.assertRaisesRegex(ValueError,reason):
                    radar.freeze(PLAN,pin,scans,ids)

    def test_empty_claim_vs_later_boundary_witness(self):
        def impossible(i,rule):
            rows = tape(i,rule)
            if i == 2:
                rows.append(trade(3,rule.end_ms-60001,got=rule.end_ms,rule=rule,symbol=U[1]))
                for m in rows:
                    if m["symbol"] == U[1] and m["kind"] == "trade" and m["event_ms"] >= rule.end_ms-60000:
                        m["seq"] += 1
            return rows
        with TemporaryDirectory() as tmp:
            pin,scans,ids = prepare(Path(tmp),PLAN,impossible)
            with self.assertRaisesRegex(ValueError,"contradicts a complete minute"):
                radar.freeze(PLAN,pin,scans,ids)

    def test_full_restart(self):
        with TemporaryDirectory() as tmp:
            report = play(Path(tmp),PLAN,tape)
        self.assertTrue(report["counts"]["selection_verified"])
        self.assertEqual(report["counts"]["selection"]["rejected"]["confirmed"],9)
        self.assertEqual(report["counts"]["selection"]["candidates"]["confirmed"],3)
        self.assertTrue(report["shared"])
        for w in report["shared"]:
            self.assertEqual([(a["net"],a["fees"],a["cash"]) for a in w["accounts"]],
                             [(0,4,101),(2,2,103),(0,0,101)])

    def test_empty_minute_tamper_blocks_first_outcome(self):
        with TemporaryDirectory() as tmp:
            pin,scans,ids = prepare(Path(tmp),PLAN,tape)
            rc = radar.freeze(PLAN,pin,scans,ids)
            path = scans["v1:snap"].proof
            data = json.loads(path.read_bytes())
            data["messages"].pop()
            path.write_bytes(as_bytes(data))
            loader = Mock()
            with self.assertRaisesRegex(ValueError,"filter_blocked"):
                radar.release_next(PLAN,pin,scans,rc,[],loader)
            loader.assert_not_called()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        print(json.dumps(play(Path(tmp),PLAN,tape),ensure_ascii=False,indent=2))
