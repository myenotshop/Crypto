"""Replay three windows from external observations through cash accounting."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import audit_schedule as audit
import filter_evidence as ev
import radar_rehearsal as radar
import trial
import volume_scan
from test_trial import A,B,C,D,ROLES,fx
from test_intent import decision

U = (A,B,C,"TEST-D")
RULE = ev.Rule("synthetic-volume",100,60000)
PLAN = audit.Schedule("volume-rehearsal",tuple(
    radar.Window(f"v{i}:snap",d,U,d-30000,"synthetic-list",d-30000,RULE)
    for i,d in enumerate((D,D+30000,D+60000))))
VOLUMES = ((100,99,80,0),(80,0,99,50),(0,110,80,150))


def prepare(root, plan=PLAN, tape=None):
    expected = radar.pin(plan)
    scans, assignments = {}, []
    for i,slot in enumerate(plan.slots):
        at = slot.decision_ms-500
        roster,snap = fx.market(f"v{i}",at)
        if tape is None:
            obs = [dict(id=f"{i}-{s}",symbol=s,source=RULE.source,value=v,
                        event_ms=at-200,available_ms=at-10)
                   for s,v in zip(U,VOLUMES[i],strict=True)]
        else:
            obs = tape(i,slot.rule)
        result = volume_scan.select(slot.rule,slot.snapshot,at,U,obs)
        names = result["candidates"]
        snap["rejected"] = result["rejected"]
        snap["candidates"] = [dict(symbol=s,reason="volume",inputs=dict(
            price=fx.obs(40,at-400),oi=fx.obs(900,at-400))) for s in names]
        proof = root/f"proof-{i}"
        snap = volume_scan.attach(proof,snap,result)
        path = root/f"volume-{i}.jsonl"
        db = trial.j.Journal(":memory:",clock=lambda:at)
        try:
            db.add(roster)
            db.add(snap)
            head = db.export(path)
        finally:
            db.close()
        ref = None
        if names:
            folder = root/f"trial-{i}"
            quotes = [dict(fx.obs(40,at+100),symbol=s) for s in names]
            key = trial.start(folder,path,head,slot.snapshot,slot.decision_ms,
                              dict.fromkeys(ROLES,"test"),quotes,needs=["oi"])
            for role in ROLES:
                def answer(packet):
                    chosen = {"local":(A,B),"A":("TEST-D",),"B":()}[role]
                    return {x["symbol"]:decision("now" if x["symbol"] in chosen else "pass",
                                                 slot.decision_ms,40)
                            for x in json.loads(packet)["candidates"]}
                trial.run(folder,key,role,answer)
            ref = (folder,key)
            assignments.extend((slot.snapshot,s,s) for s in names)
        scans[slot.snapshot] = radar.Scan(path,head,ref,proof)
    return expected,scans,assignments


def resume(payload, plan=PLAN):
    pin,data,receipt,done = json.loads(payload)
    scans = {k:radar.Scan(Path(p),h,(Path(f[0]),f[1]) if f else None,Path(v))
             for k,(p,h,f,v) in data.items()}
    return radar.compare(plan,pin,scans,receipt,done)


def play(root, plan=PLAN, tape=None):
    pin,scans,assignments = prepare(root,plan,tape)
    receipt = radar.freeze(plan,pin,scans,assignments)
    done = []
    for idx,prices in [(0,{A:45}),(2,{B:39,"TEST-D":44})]:
        slot = plan.slots[idx]
        end = slot.decision_ms+60000
        payload = dict(snapshot=slot.snapshot,through_ms=end,prices=prices,
                       received_ms=dict.fromkeys(prices,end))
        done.append(radar.release_next(plan,pin,scans,receipt,done,lambda:payload))
    report = radar.compare(plan,pin,scans,receipt,done)
    data = {k:[v.path,v.head,v.ref,v.proof] for k,v in scans.items()}
    raw = json.dumps([pin,data,receipt,done],default=str)
    child = """import sys,json
sys.path.insert(0,".")
from test_verified_radar import resume
if sys.argv[1] == "minute":
    from test_m1_turnover import PLAN
else:
    from test_verified_radar import PLAN
print(json.dumps(resume(sys.stdin.read(),PLAN),sort_keys=True))"""
    other = subprocess.check_output([sys.executable,"-I","-B","-c",child,
                                     "minute" if tape else "scalar"],input=raw,
                                    text=True,cwd=Path(__file__).parent)
    if other.strip() != json.dumps(report,sort_keys=True):
        raise ValueError("Restart diverged")
    return report


class Verified(TestCase):
    def test_replay(self):
        with TemporaryDirectory() as tmp:
            r = play(Path(tmp))
        self.assertTrue(r["counts"]["selection_verified"])
        self.assertEqual(r["counts"]["selection"]["rejected"]["confirmed"],9)
        self.assertEqual(r["counts"]["selection"]["candidates"]["confirmed"],3)
        self.assertEqual(r["counts"]["slots"]["empty"],1)
        self.assertTrue(r["shared"])
        for w in r["shared"]:
            self.assertEqual([(a["net"],a["fees"],a["cash"]) for a in w["accounts"]],
                             [(0,4,101),(2,2,103),(0,0,101)])

    def test_empty_source_loss_blocks_adjacent_release(self):
        with TemporaryDirectory() as tmp:
            pin,scans,ids = prepare(Path(tmp))
            rc = radar.freeze(PLAN,pin,scans,ids)
            scans["v1:snap"].proof.unlink()
            loader = Mock()
            with self.assertRaisesRegex(ValueError,"filter_blocked"):
                radar.release_next(PLAN,pin,scans,rc,[],loader)
            loader.assert_not_called()

    def test_unknown_is_not_zero(self):
        row = dict(id="a",symbol=A,source=RULE.source,value=0,event_ms=D,available_ms=D)
        result = volume_scan.select(RULE,"s",D,(A,B),[row])
        self.assertEqual(result["rejected"],{A:ev.LABEL})
        self.assertEqual(result["unresolved"],{B:"no_data"})
        with self.assertRaisesRegex(ValueError,"Unresolved selection"):
            volume_scan.attach(None,dict(mode="fixture"),result)
        result = volume_scan.select(RULE,"s",D,(A,),[row,dict(row,id="b",value=150)])
        self.assertEqual(result["unresolved"],{A:"ambiguous"})
        with self.assertRaisesRegex(ValueError,"after snapshot"):
            volume_scan.select(RULE,"s",D,(A,),[dict(row,available_ms=D+1)])


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        print(json.dumps(play(Path(tmp)),ensure_ascii=False,indent=2))
