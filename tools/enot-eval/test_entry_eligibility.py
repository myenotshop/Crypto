"""End-to-end fixture. Two competing requests share the same cash and feed."""
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import entry_eligibility as entry
import listing_radar as lr
import radar_rehearsal as radar
import trial
import volume_scan
from memory import as_bytes
from test_listing_radar import A,B,SOURCE,FIRST,change,mark
from test_m1_turnover import trade,count
from test_trial import fx,ROLES
from test_intent import decision

P = FIRST.decision_ms
F = P + 5000
M = replace(FIRST,deadline_ms=F)
PLAN = lr.Plan("entry",SOURCE,(A,B),(M,),True,exit_wait_ms=None)


def seal(n):
    return dict(mark(M,n),through_ms=P,got_ms=P+100)


def prepare(root,messages,requests=(A,B)):
    key = lr.pin(PLAN)
    at = M.at_ms
    # Independent guarantee at snapshot time only.
    rows = sorted([mark(M,0)]+[x for x in messages if x["got_ms"]<=F],
                  key=lambda x:x["got_ms"])
    names,prefix = lr.before(PLAN,key,M.snapshot,[r for r in rows if r["got_ms"]<=at])
    roster,snap = fx.market("l0",at)
    roster.update(symbols=list(names),source=SOURCE,at_ms=at)
    tape = []
    for s in names:
        tape.extend([trade(1,M.rule.end_ms-1,1,100,at-100,rule=M.rule,symbol=s),
                     count(1,rule=M.rule,symbol=s)])
    selected = volume_scan.select(M.rule,M.snapshot,at,names,tape)
    snap.update(rejected=selected["rejected"],candidates=[dict(symbol=s,reason="volume",
                inputs=dict(price=fx.obs(90,at-400),oi=fx.obs(900-i,at-400)))
                for i,s in enumerate(selected["candidates"])])
    proof = root/"m1"
    snap = volume_scan.attach(proof,snap,selected)
    path = root/"source"
    db = trial.j.Journal(":memory:",clock=lambda:at)
    try:
        db.add(roster)
        db.add(snap)
        head = db.export(path)
    finally:
        db.close()
    prefix = lr.seal_snapshot(root, key, M.snapshot, prefix, path, head)
    folder = root/"ideas"
    quotes = [dict(fx.obs(90,at+100),symbol=s) for s in names]
    pin = trial.start(folder,path,head,M.snapshot,P,dict.fromkeys(ROLES,"test"),quotes,needs=["oi"])
    for role in ROLES:
        trial.run(folder,pin,role,lambda _: {s:decision("now" if s in requests else "pass",P,90)
                                              for s in names})
    scans = {M.snapshot:radar.Scan(path,head,(folder,pin),proof)}
    raw = as_bytes(rows)
    trial.persist(root/"changes",raw)
    feed = lr.Evidence(root/"changes",trial.digest(raw),{M.snapshot:prefix})
    rc = lr.freeze(PLAN,key,feed,scans,[(M.snapshot,s,s) for s in names])
    return key,feed,scans,rc


def restore(root,payload):
    key,feed_head,prefixes,head,pin,receipt,done = json.loads(payload)
    feed = lr.Evidence(root/"changes",feed_head,prefixes)
    scans = {M.snapshot:radar.Scan(root/"source",head,(root/"ideas",pin),root/"m1")}
    return lr.compare(PLAN,key,feed,scans,receipt,done)


def play(messages,requests=(A,B),restart=False):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        key,feed,scans,rc = prepare(root,messages,requests)
        end = P+60000
        out = dict(snapshot=M.snapshot,through_ms=end,prices={A:100,B:80},
                   received_ms={A:end,B:end})
        done = [lr.release_next(PLAN,key,feed,scans,rc,[],lambda:out)]
        report = lr.compare(PLAN,key,feed,scans,rc,done)
        if restart:
            scan = scans[M.snapshot]
            raw = json.dumps([key,feed.head,feed.prefixes,scan.head,scan.ref[1],rc,done])
            child = """import sys,json
sys.path.insert(0,".")
from test_entry_eligibility import restore,Path
print(json.dumps(restore(Path(sys.argv[1]),sys.stdin.read()),sort_keys=True))"""
            other = subprocess.check_output([sys.executable,"-I","-B","-c",child,str(root)],
                                             input=raw,text=True,cwd=Path(__file__).parent)
            if other.strip() != json.dumps(report,sort_keys=True):
                raise ValueError("Restart diverged")
        return report


def check(messages,who=A):
    events,marks,_ = lr._read(PLAN,sorted(messages,key=lambda r:r["got_ms"]),F)
    return entry.verdict(PLAN.initial,events,marks,who,P)[0]


class Entry(TestCase):
    def test_grid(self):
        for op,delta,lag in product(("delist","stop"),(-1,0,1),(-10,0,1,5000,5001)):
            msgs = [change(1,op,A,P+delta,P+lag),seal(1)]
            want = "unproven" if lag>5000 else "denied" if delta<=0 else "allowed"
            self.assertEqual(check(msgs),want)
        self.assertEqual(check([change(2,"delist",A,P,F)]),"denied")
        self.assertEqual(check([change(2,"stop",A,P,F)]),"unproven")
        self.assertEqual(check([change(1,"stop",A,P-1,P),change(2,"go",A,P,F),seal(2)]),
                         "allowed")
        self.assertEqual(check([change(1,"delist",A,P-1,P),
                                change(2,"list","TEST-A#2",P,P),seal(2)]),"denied")

    def test_conflict(self):
        for msg in [change(1,"go",A,P,P),change(1,"list",A,P,P),
                    change(1,"stop",A,P,P),change(2,"go",A,P,P)]:
            with self.assertRaises(ValueError):
                check([change(1,"delist",A,P,P),msg,seal(2)])
        with self.assertRaisesRegex(ValueError,"Broken mark"):
            check([seal(0),change(1,"stop",A,P,F)])

    def test_displacement(self):
        ok = play([seal(0)])
        blocked = play([change(1,"stop",A,P,F),seal(1)],restart=True)
        self.assertEqual(ok["status"],"complete")
        self.assertEqual(blocked["status"],"complete")
        for mode in ("shared","separate"):
            self.assertEqual([a["cash"] for a in ok[mode][0]["accounts"]],[109]*3)
            for a in blocked[mode][0]["accounts"]:
                self.assertEqual((a["cash"],a["requested"],a["capital_skips"],a["fees"]),
                                 (89,2,0,2))
                self.assertEqual(a["entry_denials"][0]["fee"],0)
                self.assertEqual([r["key"][1] for r in a["ledger"]],[B,B])
        for role in ROLES:
            self.assertEqual(ok["coverage"][0]["originals"][role]["response_json"],
                             blocked["coverage"][0]["originals"][role]["response_json"])

    def test_only_denial_is_not_pass(self):
        r = play([change(1,"delist",A,P,P+1),seal(1)],(A,))
        self.assertEqual(r["attempts"][0]["status"],"denied")
        for a in r["shared"][0]["accounts"]:
            self.assertEqual((a["requested"],a["trades"],a["fees"],a["cash"]),(1,0,0,101))
            self.assertEqual(len(a["entry_denials"]),1)

    def test_common_unknown(self):
        r = play([seal(1)],(A,),restart=True)
        self.assertEqual(r["status"],"unproven_entry")
        self.assertIsNone(r["shared"])
        self.assertEqual(r["attempts"][0]["status"],"unproven")
        self.assertEqual([tuple(a["cash"] for a in b["shared"][0]["accounts"])
                          for b in r["conditional_envelope"]],[(109,)*3,(101,)*3])

    def test_no_retroactive_cancellation(self):
        r = play([change(1,"delist",A,P+1,P-100),seal(1)],(A,))
        self.assertEqual(r["attempts"][0]["changes_after"],[[P+1,"delist"]])
        self.assertEqual(r["shared"][0]["accounts"][0]["cash"],109)

    def test_competing_requests_without_a_mark(self):
        r = play([])
        self.assertEqual(r["status"],"unproven_entry")
        self.assertEqual(len(r["conditional_envelope"]),4)
        for world in r["conditional_envelope"]:
            blocked = {uid for _,uid in world["denied"]}
            cash = 109 if A not in blocked else 89 if B not in blocked else 101
            for mode in ("shared","separate"):
                for a in world[mode][0]["accounts"]:
                    self.assertEqual(a["cash"],cash)
                    self.assertEqual(a["denied_count"],len(blocked))
                    self.assertEqual(a["fees"],0 if cash==101 else 2)

    def test_relisting_keeps_original_id_denied(self):
        r = play([change(1,"delist",A,P-1,P),change(2,"list","TEST-A#2",P,P),
                  seal(2)],(A,),restart=True)
        self.assertEqual(r["attempts"][0]["uid"],A)
        self.assertEqual(r["shared"][0]["accounts"][0]["cash"],101)

    def test_attempt_receipt_before_loader(self):
        with TemporaryDirectory() as tmp:
            key,feed,scans,rc = prepare(Path(tmp),[seal(0)])
            rc[2][0]["status"] = "denied"
            loader = Mock()
            with self.assertRaisesRegex(ValueError,"Attempt journal changed"):
                lr.release_next(PLAN,key,feed,scans,rc,[],loader)
            loader.assert_not_called()

    def test_budget(self):
        r = [dict(status="unproven",snapshot=str(i),uid=A) for i in range(7)]
        cap = dict(product_of_capped_bounds=1,accounts={"local":{"path_bound_capped":1}})
        with self.assertRaisesRegex(ValueError,"Too many"):
            entry.check_budget(r,cap)
        entry.check_budget(r[:-1],cap)
        self.assertEqual(len(list(entry.scenarios(r[:-1]))),64)
        with self.assertRaisesRegex(ValueError,"budget exceeded"):
            entry.check_budget(r[:-1],dict(cap,product_of_capped_bounds=1025))


if __name__ == "__main__":
    print(json.dumps(play([change(1,"stop",A,P,F),seal(1)],restart=True),indent=2))
