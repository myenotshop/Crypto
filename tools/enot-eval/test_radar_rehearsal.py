"""Single synthetic rehearsal, no archive or network. Run directly for a JSON report."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import audit_schedule as audit
import radar_rehearsal as radar
import test_linked
import trial
from test_cohort import price
from test_trial import A, B, C, D, T, ROLES, fx

# Declared before any scan or candidate generation.
NAMES = ("one","empty","two","flat")
UNIVERSE = ("TEST-A","TEST-B","TEST-C","TEST-D")
PLAN = audit.Schedule("synthetic-199", tuple(radar.Window(s+":snap",D+dt,UNIVERSE,D+dt-30000,
                                  "synthetic-list",None)
                      for s,dt in zip(NAMES,(0,30000,60000,120000),strict=True)))
IDEAS = [(s+":snap",symbol,s+symbol) for s in ("one","two","flat") for symbol in (A,B,C)]


def make_scan(root, name, at, *, empty=False, delay=0):
    roster, snap = fx.market(name, at)
    for c in snap["candidates"]:
        if empty:
            snap["rejected"][c["symbol"]] = "нет сигнала фильтра"
        else:
            c["inputs"] = dict(price=fx.obs(90,at-600),oi=fx.obs(900,at-600))
    if empty:
        snap["candidates"] = []
    path = root/(name+str(delay)+".jsonl")
    db = trial.j.Journal(":memory:", clock=lambda:at+delay)
    try:
        db.add(roster)
        db.add(snap)
        head = db.export(path)
    finally:
        db.close()
    if empty:
        return radar.Scan(path,head)
    quotes = [dict(fx.obs(90,at+200),symbol=s) for s in (A,B,C)]
    f = root/name
    key = trial.start(f,path,head,snap["id"],at+500,dict.fromkeys(ROLES,"synthetic-1"),quotes,needs=["oi"])
    for role in ROLES:
        trial.run(f,key,role,lambda _: {s:dict(action="pass",reason="нет подтверждения сценария")
                                        for s in (A,B,C)})
    return radar.Scan(path,head,(f,key))


def prepare(root):
    expected = radar.pin(PLAN)
    scans = {}
    for n, at in (("one",T),("two",T+60000)):
        ref = test_linked.prepare(root,n,at)
        scans[n+":snap"] = radar.Scan(root/(n+".jsonl"),trial._plan(*ref)["head"],ref)
    scans["flat:snap"] = make_scan(root,"flat",T+120000)
    scans["empty:snap"] = make_scan(root,"empty",T+30000,empty=True,delay=500)
    return expected,scans


def resume(payload):
    expected, rows, receipt, outcomes = json.loads(payload)
    scans = {k:radar.Scan(Path(path),head,(Path(ref[0]),ref[1]) if ref else None)
             for k,(path,head,ref) in rows.items()}
    return radar.compare(PLAN,expected,scans,receipt,outcomes)


def play(root):
    expected, scans = prepare(root)
    receipt = radar.freeze(PLAN,expected,scans,IDEAS)
    outcomes = []
    for data in (price(0),price(1),dict(snapshot="flat:snap",through_ms=D+180000,
                 prices=dict.fromkeys((A,B,C),90),received_ms=dict.fromkeys((A,B,C),D+180000))):
        outcomes.append(radar.release_next(PLAN,expected,scans,receipt,outcomes,lambda:data))
    report = radar.compare(PLAN,expected,scans,receipt,outcomes)
    rows = {k:[v.path,v.head,v.ref] for k,v in scans.items()}
    payload = json.dumps([expected,rows,receipt,outcomes],default=str)
    child = """import sys,json
sys.path.insert(0,".")
from test_radar_rehearsal import resume
print(json.dumps(resume(sys.argv[1]),sort_keys=True))"""
    replay = subprocess.check_output([sys.executable,"-I","-B","-c",child,payload],
                                     cwd=Path(__file__).parent,text=True)
    if replay.strip() != json.dumps(report,sort_keys=True):
        raise ValueError("Rehearsal changed on restart")
    return report


class Rehearsal(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_original_answers_costs_and_restart(self):
        report = play(self.root)
        self.assertEqual(report["status"],"complete")
        rows = report["coverage"]
        self.assertEqual([r["status"] for r in rows],["decided","empty","decided","no_signal"])
        raw = json.loads(rows[0]["originals"]["local"]["response_json"])
        self.assertEqual(raw[A]["reason"],"one unit at D")
        self.assertEqual(raw[B]["action"],"pass")
        self.assertNotIn("originals",rows[1])
        self.assertEqual(set(rows[1]["rejected"]),set(UNIVERSE))
        self.assertEqual(sum(len(r.get("answers",[])) for r in rows),27)
        self.assertEqual({w["accounts"][0]["net"] for w in report["shared"]},{8,-4,9})
        for witness in report["shared"]:
            x,y,z = witness["accounts"]
            self.assertEqual((z["cash"],z["fees"],z["trades"]),(101,0,0))
            for account in (x,y):
                self.assertEqual(sum(e["fee"] for e in account["ledger"]),account["fees"])
                self.assertEqual(account["cash"],account["ledger"][-1]["after"])

    def test_missing_and_late_before_any_write(self):
        expected, scans = prepare(self.root)
        for source, why in [(None,"missing"),(make_scan(self.root,"empty",T+30000,
                                                   empty=True,delay=501),"late")]:
            changed = dict(scans)
            del changed["empty:snap"]
            if source:
                changed["empty:snap"] = source
            self.assertEqual(radar.inspect(PLAN,expected,changed)[1]["status"],why)
            with self.assertRaisesRegex(ValueError,why):
                radar.freeze(PLAN,expected,changed,IDEAS)
            self.assertFalse(list(self.root.rglob("cohort.json")))
        with self.assertRaisesRegex(ValueError,"missing"):
            radar.freeze(PLAN,expected,{},IDEAS)
        with self.assertRaisesRegex(ValueError,"missing_decisions"):
            bad = scans["one:snap"]
            radar.freeze(PLAN,expected,dict(scans, **{"one:snap":radar.Scan(bad.path,bad.head)}),IDEAS)

    def test_removed_empty_scan_and_replaced_binding_block_loader(self):
        expected, scans = prepare(self.root)
        receipt = radar.freeze(PLAN,expected,scans,IDEAS)
        loader = Mock()
        del scans["empty:snap"]
        with self.assertRaisesRegex(ValueError,"missing"):
            radar.release_next(PLAN,expected,scans,receipt,[],loader)
        scans["empty:snap"] = make_scan(self.root,"empty",T+30000,empty=True,delay=499)
        with self.assertRaisesRegex(ValueError,"Capture changed"):
            radar.release_next(PLAN,expected,scans,receipt,[],loader)
        loader.assert_not_called()

    def test_loss_of_files_on_restart(self):
        expected, scans = prepare(self.root)
        receipt = radar.freeze(PLAN,expected,scans,IDEAS)
        loader = Mock()
        scans["empty:snap"].path.unlink()
        (scans["two:snap"].ref[0]/"plan.json").unlink()
        rows = radar.inspect(PLAN,expected,scans)
        self.assertEqual([r["status"] for r in rows],
                         ["decided","missing","missing_decisions","no_signal"])
        with self.assertRaisesRegex(ValueError,"missing_decisions"):
            radar.release_next(PLAN,expected,scans,receipt,[],loader)
        loader.assert_not_called()

    def test_counts_do_not_multiply_by_paths(self):
        report = play(self.root)
        c = report["counts"]
        self.assertEqual(c["pairs"],dict(planned=16,missing=0,stale=0,unverified_roster=0,late=0,rejected=7,candidates=9))
        self.assertEqual([c["roles"][k]["requested"] for k in ROLES],[3,2,0])
        self.assertEqual([c["roles"][k]["valid"] for k in ROLES],[9,9,9])
        for mode in ("shared","separate"):
            seen = set()
            for w in report[mode]:
                x,y,z = w["accounts"]
                seen.add((x["requested"],x["capital_skips"],x["trades"],x["ideas"]))
                self.assertEqual(y["capital_skips"]+y["trades"],2)
                self.assertEqual((z["requested"],z["capital_skips"],z["trades"],z["ideas"]),(0,0,0,0))
            self.assertEqual(seen,{(3,2,1,1),(3,1,2,2)})

    def test_lost_opportunities_are_not_rejections(self):
        pin, scans = prepare(self.root)
        del scans["two:snap"]
        scans["empty:snap"] = make_scan(self.root,"empty",T+30000,empty=True,delay=501)
        one = scans["one:snap"]
        scans["one:snap"] = radar.Scan(one.path,one.head)
        c = radar.coverage_counts(PLAN,pin,scans)
        self.assertEqual(c["pairs"],dict(planned=16,missing=4,stale=0,unverified_roster=0,late=4,rejected=2,candidates=6))
        self.assertEqual(c["slots"],dict(planned=4,missing=1,stale=0,unverified_roster=0,late=1,empty=0,
                         filter_blocked=0,missing_decisions=1,no_signal=1,decided=0))
        for role in ROLES:
            self.assertEqual(c["roles"][role],dict(valid=3,passed=3,waiting=0,
                                                   requested=0,unresolved=3))

    def test_lost_role_does_not_erase_other_responses(self):
        pin, scans = prepare(self.root)
        folder, _ = scans["one:snap"].ref
        trial._path(folder,"B").unlink()
        (folder/"B.receipt").unlink()
        c = radar.coverage_counts(PLAN,pin,scans)
        self.assertEqual([c["roles"][k]["valid"] for k in ROLES],[9,9,6])
        self.assertEqual(c["roles"]["B"]["unresolved"],3)
        self.assertEqual(c["slots"]["missing_decisions"],1)
        with self.assertRaisesRegex(ValueError,"missing_decisions"):
            radar.freeze(PLAN,pin,scans,IDEAS)
        self.assertFalse(list(self.root.rglob("cohort.json")))

    def test_wholly_empty_still_needs_exact_roster(self):
        plan = audit.Schedule("only-empty",(PLAN.slots[1],))
        expected = radar.pin(plan)
        scans = {"empty:snap":make_scan(self.root,"empty",T+30000,empty=True)}
        receipt = radar.freeze(plan,expected,scans,[])
        self.assertEqual(radar.compare(plan,expected,scans,receipt,[])["status"],"empty")
        other = audit.Schedule("only-empty",(radar.Window("empty:snap",D+30000,(A,B,C),D,"synthetic-list",None),))
        with self.assertRaisesRegex(ValueError,"Incomplete roster"):
            radar.freeze(other,radar.pin(other),scans,[])


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        print(json.dumps(play(Path(temp)), ensure_ascii=False,indent=2))
