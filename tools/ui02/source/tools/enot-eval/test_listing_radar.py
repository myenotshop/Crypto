"""Three synthetic minutes with an exclusion and a relisting of the same ticker."""
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import listing_radar as lr
import radar_rehearsal as radar
import trial
import volume_scan
from memory import as_bytes
from test_trial import T, fx, ROLES
from test_intent import decision
from test_m1_turnover import RULE, count, trade

A,B,C,D = BASE = tuple("TEST-"+c+"#1" for c in "ABCD")
NEW = "TEST-D#2"
SOURCE = "listing-fixture"
PLAN = lr.Plan("changes",SOURCE,BASE,tuple(
    lr.Moment(f"l{i}:snap",r-10000,r+1000,r+1500,r+1400,replace(RULE,end_ms=r))
    for i,r in enumerate((T,T+60000,T+180000))), check_entries=False, exit_wait_ms=None)
FIRST,MID,LAST = PLAN.moments


def change(seq,kind,uid,effective,got):
    return dict(seq=seq,kind=kind,uid=uid,effective_ms=effective,got_ms=got,source=SOURCE)


def mark(m,n):
    return dict(kind="mark",source=SOURCE,through_ms=m.at_ms,last=n,got_ms=m.at_ms+10)


def stream():
    return [mark(FIRST,0),change(1,"delist",D,MID.at_ms,MID.at_ms),
            mark(MID,1),change(2,"list",NEW,T+120000,T+100000),mark(LAST,2)]


def capture(root, plan, key, msgs):
    path = root/"events.json"
    prefixes = {}
    for m in plan.moments:
        prefix = [x for x in msgs if x["got_ms"] <= m.at_ms]
        _, prefixes[m.snapshot] = lr.before(plan,key,m.snapshot,prefix)
    raw = as_bytes(msgs)
    trial.persist(path,raw)
    return lr.Evidence(path,trial.digest(raw),prefixes)


def prepare(root, *, omit=False):
    key = lr.pin(PLAN)
    msgs = stream()
    scans, ids, seq, receipts = {}, [], {}, {}
    for i,m in enumerate(PLAN.moments):
        at = m.at_ms
        prefix = [x for x in msgs if x["got_ms"] <= at]
        names, receipts[m.snapshot] = lr.before(PLAN,key,m.snapshot,prefix)
        if omit and i == 1:
            names = names[:-1]
        roster,snap = fx.market(f"l{i}",at)
        roster.update(symbols=list(names),source=SOURCE,at_ms=at)
        tape = []
        for s in names:
            value = ({A:100},{},{B:110,NEW:150})[i].get(s,80)
            seq[s] = seq.get(s,0)+1
            tape.extend([trade(seq[s],m.rule.end_ms-1,1,value,at-50,rule=m.rule,symbol=s),
                         count(1,rule=m.rule,symbol=s)])
        result = volume_scan.select(m.rule,m.snapshot,at,names,tape)
        passed = result["candidates"]
        snap.update(rejected=result["rejected"],candidates=[
            dict(symbol=s,reason="fixture volume",inputs=dict(
                price=fx.obs(40,at-400),oi=fx.obs(900,at-400))) for s in passed])
        proof = root/f"volume-{i}"
        snap = volume_scan.attach(proof,snap,result)
        path = root/f"scan-{i}"
        db = trial.j.Journal(":memory:",clock=lambda:at)
        try:
            db.add(roster)
            db.add(snap)
            head = db.export(path)
        finally:
            db.close()
        receipts[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, receipts[m.snapshot], path, head)
        ref = None
        if passed:
            folder = root/f"trial-{i}"
            quotes = [dict(fx.obs(40,at+100),symbol=s) for s in passed]
            h = trial.start(folder,path,head,m.snapshot,m.decision_ms,
                            dict.fromkeys(ROLES,"test"),quotes,needs=["oi"])
            for role in ROLES:
                def answer(packet):
                    chosen = {"local":(A,B),"A":(NEW,),"B":()}[role]
                    return {x["symbol"]:decision("now" if x["symbol"] in chosen else "pass",
                                                 m.decision_ms,40)
                            for x in json.loads(packet)["candidates"]}
                trial.run(folder,h,role,answer)
            ref = (folder,h)
            ids.extend((m.snapshot,s,s) for s in passed)
        scans[m.snapshot] = radar.Scan(path,head,ref,proof)
    path = root/"listing.json"
    raw = as_bytes(msgs)
    trial.persist(path,raw)
    return key,lr.Evidence(path,trial.digest(raw),receipts),scans,ids


def restore(payload):
    key,path,head,prefixes,raw,rc,done = json.loads(payload)
    src = lr.Evidence(Path(path),head,prefixes)
    scans = {k:radar.Scan(Path(p),h,(Path(f[0]),f[1]) if f else None,Path(v))
             for k,(p,h,f,v) in raw.items()}
    return lr.compare(PLAN,key,src,scans,rc,done)


def play(root):
    key,src,scans,ids = prepare(root)
    rc = lr.freeze(PLAN,key,src,scans,ids)
    done = []
    for m,prices in [(FIRST,{A:45}),(LAST,{B:39,NEW:44})]:
        end = m.decision_ms+60000
        data = dict(snapshot=m.snapshot,through_ms=end,prices=prices,
                    received_ms=dict.fromkeys(prices,end))
        done.append(lr.release_next(PLAN,key,src,scans,rc,done,lambda:data))
    report = lr.compare(PLAN,key,src,scans,rc,done)
    raw = {k:[v.path,v.head,v.ref,v.proof] for k,v in scans.items()}
    payload = json.dumps([key,src.path,src.head,src.prefixes,raw,rc,done],default=str)
    child = """import sys,json
sys.path.insert(0,".")
from test_listing_radar import restore
print(json.dumps(restore(sys.stdin.read()),sort_keys=True))"""
    other = subprocess.check_output([sys.executable,"-I","-B","-c",child],
                                    input=payload,text=True,cwd=Path(__file__).parent)
    if other.strip() != json.dumps(report,sort_keys=True):
        raise ValueError("Restored report differs")
    return report


class Listings(TestCase):
    def row(self, msgs):
        plan = replace(PLAN,moments=(MID,))
        key = lr.pin(plan)
        with TemporaryDirectory() as tmp:
            src = capture(Path(tmp),plan,key,sorted(msgs,key=lambda m:m["got_ms"]))
            return lr.resolve(plan,key,src)[0]

    def test_boundaries(self):
        at = MID.at_ms
        for dt in (-1,0,1):
            for delay in (-1,0,1,400):
                r = self.row([change(1,"delist",D,at+dt,at+delay),mark(MID,1)])
                self.assertEqual(D in r["known"],dt>0 or delay>0)
                self.assertEqual(D in r["actual"],dt>0)
                self.assertEqual(r["gone"],[D] if dt<=0 and delay>0 else [])
        r = self.row([mark(MID,1),change(1,"list","TEST-E#1",at-1,at+400)])
        self.assertEqual(r["missed"],["TEST-E#1"])
        self.assertEqual(r["status"],"different")
        self.assertEqual(self.row([mark(MID,1)])["status"],"gap")
        self.assertIsNone(self.row([])["actual"])
        self.assertEqual(self.row([dict(mark(MID,0),through_ms=at-1)])["status"],"no_mark")

    def test_late_refetch_cannot_rewrite_earlier_cut(self):
        msgs = [mark(FIRST,0),mark(MID,1),change(1,"delist",D,MID.at_ms,MID.deadline_ms+1),
                mark(LAST,1)]
        with TemporaryDirectory() as tmp:
            key = lr.pin(PLAN)
            src = capture(Path(tmp),PLAN,key,msgs)
            rows = lr.resolve(PLAN,key,src)
            self.assertIsNone(rows[1]["actual"])
            self.assertEqual(rows[2]["actual"],[A,B,C])
            with self.assertRaisesRegex(ValueError,"Unverified"):
                lr.freeze(PLAN,key,src,{},[])

    def test_rejection(self):
        out = stream()[1]
        self.assertEqual(self.row([out,out,mark(MID,1)])["actual"],[A,B,C])
        for bad in [dict(out,uid=A),dict(out,seq=True),dict(out,source="other"),
                    dict(out,uid="TEST-D"),dict(out,kind="halt"),mark(MID,0),
                    dict(mark(MID,1),got_ms=MID.at_ms-1),
                    change(2,"list",D,MID.at_ms,MID.at_ms)]:
            with self.assertRaises(ValueError):
                self.row([out,bad,mark(MID,2)])
        r = self.row([out,change(2,"list",NEW,MID.at_ms,MID.at_ms),mark(MID,2)])
        self.assertEqual(r["status"],"partial_listing_minute")

    def test_loss_from_both_scan_and_roster(self):
        with TemporaryDirectory() as tmp:
            key,src,scans,ids = prepare(Path(tmp),omit=True)
            with self.assertRaisesRegex(ValueError,"Incomplete roster"):
                lr.freeze(PLAN,key,src,scans,ids)

    def test_before_loader(self):
        with TemporaryDirectory() as tmp:
            key,src,scans,ids = prepare(Path(tmp))
            rc = lr.freeze(PLAN,key,src,scans,ids)
            loader = Mock()
            rows = stream()
            rows[1]["got_ms"] -= 1
            raw = as_bytes(rows)
            src.path.write_bytes(raw)
            for alt in [src,replace(src,head=trial.digest(raw))]:
                with self.assertRaises(ValueError):
                    lr.release_next(PLAN,key,alt,scans,rc,[],loader)
            loader.assert_not_called()

    def test_two_histories_one_final_ticker_set(self):
        # Independently expected interval membership. An undelivered record
        # after F is omitted from the bounded archive.
        at = MID.at_ms
        checked = withheld = 0
        for start,end in [(at-2,at-1),(at-1,at),(at,at+1),(at+1,at+2)]:
            for a,b in product((-1,0,1,400,401),repeat=2):
                records = [change(1,"list","TEST-E#1",start,at+a),
                           change(2,"delist","TEST-E#1",end,at+b)]
                got = [m for m in records if m["got_ms"] <= MID.deadline_ms]
                r = self.row(got+[mark(MID,2)])
                if 401 in (a,b):
                    self.assertEqual(r["status"],"gap")
                    self.assertIsNone(r["actual"])
                    withheld += 1
                else:
                    self.assertEqual("TEST-E#1" in r["actual"],start <= at < end)
                    self.assertEqual("TEST-E#1" in r["known"],
                                     start <= at and a<=0 and not (end<=at and b<=0))
                    checked += 1
        self.assertEqual((checked,withheld),(64,36))

    def test_missing_snapshot_retains_verified_denominator(self):
        with TemporaryDirectory() as tmp:
            key,src,scans,ids = prepare(Path(tmp))
            del scans[MID.snapshot]
            self.assertEqual(sum(len(r["actual"]) for r in lr.resolve(PLAN,key,src)),11)
            with self.assertRaises(ValueError):
                lr.freeze(PLAN,key,src,scans,ids)
            with self.assertRaisesRegex(ValueError,"Registration changed"):
                lr.resolve(replace(PLAN,initial=BASE[:-1]),key,src)

    def test_final_receipt_binds_even_a_resealed_source(self):
        with TemporaryDirectory() as tmp:
            key,src,scans,ids = prepare(Path(tmp))
            rc = lr.freeze(PLAN,key,src,scans,ids)
            messages = stream()
            messages[-1]["got_ms"] += 1
            raw = as_bytes(messages)
            src.path.write_bytes(raw)
            src = replace(src,head=trial.digest(raw))
            loader = Mock()
            with self.assertRaisesRegex(ValueError,"Listing receipt changed"):
                lr.release_next(PLAN,key,src,scans,rc,[],loader)
            loader.assert_not_called()

    def test_late_delisting_shown_but_not_traded(self):
        with TemporaryDirectory() as tmp:
            key,src,scans,ids = prepare(Path(tmp))
            messages = stream()
            messages[1]["got_ms"] += 1
            altered = capture(Path(tmp),PLAN,key,messages)
            r = lr.resolve(PLAN,key,altered)[1]
            self.assertEqual(r["gone"],[D])
            with self.assertRaisesRegex(ValueError,"Unverified"):
                lr.freeze(PLAN,key,altered,scans,ids)

    def test_complete(self):
        with TemporaryDirectory() as tmp:
            r = play(Path(tmp))
        self.assertEqual(r["status"],"complete")
        self.assertEqual(r["actual_pairs"],11)
        self.assertEqual(r["counts"]["selection"]["rejected"]["confirmed"],8)
        self.assertEqual(r["counts"]["selection"]["candidates"]["confirmed"],3)
        self.assertEqual(r["listings"][2]["known"],[A,B,C,NEW])
        self.assertTrue(r["shared"])
        for w in r["shared"]:
            self.assertEqual([(a["net"],a["fees"],a["cash"]) for a in w["accounts"]],
                             [(0,4,101),(2,2,103),(0,0,101)])


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        print(json.dumps(play(Path(tmp)),ensure_ascii=False,indent=2))
