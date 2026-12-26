"""Two attempts 90s apart. The first sale is due after 60s, at exact Q."""
from dataclasses import replace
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
from test_listing_radar import A,B,SOURCE,change
from test_m1_turnover import RULE,trade,count
from test_trial import T,fx,ROLES
from test_intent import decision

PLAN = lr.Plan("closing",SOURCE,(A,B),tuple(
    lr.Moment(f"s{i}:snap",at-1000,at,at+500,at+1000,
              replace(RULE,end_ms=T+i*60000,max_age_ms=40000))
    for i,at in enumerate((T+1000,T+91000))),exit_wait_ms=5000)
FIRST,SECOND = PLAN.moments
P = FIRST.decision_ms
Q = P+60000
F = Q+5000


def mark(t,n):
    return dict(kind="mark",source=SOURCE,through_ms=t,last=n,got_ms=t+100)


def feed(events,proof=True):
    cuts = [P,SECOND.decision_ms,SECOND.decision_ms+60000]
    if proof:
        cuts.append(Q)
    marks = [mark(t,max((e["seq"] for e in events if e["effective_ms"]<=t),default=0))
             for t in cuts]
    return sorted(events+marks,key=lambda x:x["got_ms"])


def prepare(root,messages):
    key = lr.pin(PLAN)
    scans, ids, prefixes = {}, [], {}
    for i,m in enumerate(PLAN.moments):
        at = m.at_ms
        names,prefixes[m.snapshot] = lr.before(PLAN,key,m.snapshot,
                                               [e for e in messages if e["got_ms"]<=at])
        roster,snap = fx.market(f"s{i}",at)
        roster.update(at_ms=at,source=SOURCE,symbols=list(names))
        selected = (A,B)[i]
        tape = []
        for uid in names:
            tape += [trade(1+i,m.rule.end_ms-1,1,100 if uid==selected else 80,
                           m.rule.end_ms,rule=m.rule,symbol=uid),
                     count(1,rule=m.rule,symbol=uid)]
        result = volume_scan.select(m.rule,m.snapshot,at,names,tape)
        snap.update(rejected=result["rejected"],candidates=[dict(symbol=selected,
            reason="volume",inputs=dict(price=fx.obs(90,at-400),oi=fx.obs(900,at-400)))])
        proof = root/f"proof{i}"
        snap = volume_scan.attach(proof,snap,result)
        path = root/f"source{i}"
        db = trial.j.Journal(":memory:",clock=lambda:at)
        try:
            db.add(roster)
            db.add(snap)
            head = db.export(path)
        finally:
            db.close()
        prefixes[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefixes[m.snapshot], path, head)
        folder = root/f"ideas{i}"
        pin = trial.start(folder,path,head,m.snapshot,m.decision_ms,dict.fromkeys(ROLES,"test"),
                          [dict(fx.obs(90,at+100),symbol=selected)],needs=["oi"])
        for role in ROLES:
            trial.run(folder,pin,role,lambda _: {selected:decision("now",m.decision_ms,90)})
        scans[m.snapshot] = radar.Scan(path,head,(folder,pin),proof)
        ids.append((m.snapshot,selected,selected))
    raw = as_bytes(messages)
    trial.persist(root/"listing",raw)
    src = lr.Evidence(root/"listing",trial.digest(raw),prefixes)
    rc = lr.freeze(PLAN,key,src,scans,ids)
    return key,src,scans,rc


def restore(root,payload):
    key,head,prefixes,refs,rc,done = json.loads(payload)
    src = lr.Evidence(root/"listing",head,prefixes)
    scans = {m.snapshot:radar.Scan(root/f"source{i}",h,(root/f"ideas{i}",pin),root/f"proof{i}")
             for i,(m,(h,pin)) in enumerate(zip(PLAN.moments,refs,strict=True))}
    return lr.compare(PLAN,key,src,scans,rc,done)


def play(events,proof=True,price=80,restart=False):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        key,src,scans,rc = prepare(root,feed(events,proof))
        done = []
        for m,uid,px in [(FIRST,A,100),(SECOND,B,price)]:
            q = m.decision_ms+60000
            data = dict(snapshot=m.snapshot,through_ms=q,prices={uid:px},received_ms={uid:q+5000})
            done.append(lr.release_next(PLAN,key,src,scans,rc,done,lambda:data))
        report = lr.compare(PLAN,key,src,scans,rc,done)
        if restart:
            refs = [[s.head,s.ref[1]] for s in scans.values()]
            payload = json.dumps([key,src.head,src.prefixes,refs,rc,done])
            child = """import sys,json
sys.path.insert(0,".")
from test_exit_eligibility import restore,Path
print(json.dumps(restore(Path(sys.argv[1]),sys.stdin.read()),sort_keys=True))"""
            other = subprocess.check_output([sys.executable,"-I","-B","-c",child,str(root)],
                                            input=payload,text=True,cwd=Path(__file__).parent)
            if other.strip() != json.dumps(report,sort_keys=True):
                raise ValueError("Changed after restart")
        return report


class Closing(TestCase):
    def assert_held(self,r):
        self.assertEqual(r["status"],"open_position")
        for mode in ("shared","separate"):
            for a in r[mode][0]["accounts"]:
                self.assertEqual((a["cash"],a["locked"],a["fees"],a["net"]),(10,90,1,None))
                self.assertEqual(a["open_keys"],[(FIRST.snapshot,A)])
                self.assertEqual([x["action"] for x in a["ledger"]],["enter","skip"])
                self.assertEqual(a["capital_skips"],1)
                self.assertIsNone(a["net_per_trade"])

    def test_held(self):
        for x,px in [(Q,80),(Q-1,120)]:
            self.assert_held(play([change(1,"stop_exit",A,x,F)],price=px,restart=True))
        self.assert_held(play([change(1,"delist",A,Q-30000,Q-30000)]))

    def test_allowed(self):
        for events in [[],[change(1,"stop",A,Q-1,Q)],
                       [change(1,"stop_exit",A,Q+1,Q+2)],
                       [change(1,"stop_exit",A,Q-1,Q),change(2,"go_exit",A,Q,F)]]:
            r = play(events)
            self.assertEqual(r["status"],"complete")
            self.assertEqual([a["cash"] for a in r["shared"][0]["accounts"]],[97]*3)

    def test_common_exit_uncertainty(self):
        for events,proof in [([],False),([change(1,"stop_exit",A,Q,F+1)],True),
                             ([change(1,"unclear",A,Q,Q)],True)]:
            r = play(events,proof,restart=True)
            self.assertEqual(r["status"],"unproven_exit")
            self.assertIsNone(r["shared"])
            choices = r["conditional_envelope"]
            self.assertEqual([tuple(a["cash"] for a in w["shared"][0]["accounts"])
                              for w in choices],[(97,)*3,(10,)*3])
            self.assert_held(choices[1])

    def test_before_loader_and_wrong_listing(self):
        with TemporaryDirectory() as tmp:
            key,src,scans,rc = prepare(Path(tmp),feed([]))
            loader = Mock()
            rc[3][0]["status"]="denied"
            with self.assertRaisesRegex(ValueError,"Exit journal"):
                lr.release_next(PLAN,key,src,scans,rc,[],loader)
            loader.assert_not_called()
            rc[3][0]["status"]="allowed"
            with self.assertRaises(ValueError):
                lr.release_next(PLAN,key,src,scans,rc,[],lambda:dict(snapshot=FIRST.snapshot,
                    through_ms=Q,prices={"TEST-A#2":100},received_ms={"TEST-A#2":F}))

    def test_new_listing_never_closes_old_position(self):
        # At the next scan the new listing would have only a partial M1.
        # Evaluate the original position independently at its own cut.
        msgs = feed([change(1,"delist",A,Q-1,Q-1),change(2,"list","TEST-A#2",Q,Q)])
        ev,mk,_ = lr._read(PLAN,msgs,F)
        self.assertEqual(entry.verdict((A,B),ev,mk,A,Q,closing=True),("denied","delisted"))
        self.assertEqual(entry.verdict((A,B),ev,mk,"TEST-A#2",Q,closing=True),("allowed","open"))

    def test_second_sale_refused_after_first_sale_paid(self):
        q2 = SECOND.decision_ms+60000
        r = play([change(1,"stop_exit",B,q2,q2)])
        self.assertEqual(r["status"],"open_position")
        a = r["shared"][0]["accounts"][0]
        self.assertEqual((a["cash"],a["locked"],a["fees"],a["net"]),(18,90,3,None))
        self.assertEqual(a["open_keys"],[(SECOND.snapshot,B)])

    def test_bounds(self):
        for x in (Q-1,Q,Q+1):
            for got in (Q,F,F+1):
                ev,mk,_ = lr._read(PLAN,feed([change(1,"stop_exit",A,x,got)]),F)
                state = entry.verdict((A,B),ev,mk,A,Q,closing=True)[0]
                want = "allowed" if x>Q else "denied" if got<=F else "unproven"
                self.assertEqual(state,want)
        with self.assertRaises(ValueError):
            lr.pin(replace(PLAN,exit_wait_ms=-1))


if __name__ == "__main__":
    print(json.dumps(play([change(1,"stop_exit",A,Q,F)],restart=True),indent=2))
