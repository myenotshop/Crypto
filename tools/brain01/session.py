"""Review training coverage. This is never a trading signal or a risk check."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from journal import connect

def audit(db, session, mode, expected_attempts=None):
    items=[(i,t,json.loads(b)) for i,t,b in db.execute("SELECT seq,recorded_ms,body FROM log ORDER BY seq")]
    rows=[r for i,t,r in items if r["session"]==session and r["mode"]==mode]
    flags=set()
    scans={}
    reviewed=set()
    seen=set()
    choices=Counter()
    plans={}
    events=defaultdict(list)
    attempts=defaultdict(list)
    end=set()
    protection_windows=[]
    last=None
    for r in rows:
        k=r["kind"]
        if last is not None and r["at_ms"]<last: flags.add("out_of_order")
        last=r["at_ms"]
        if k=="scan":
            scans[r["id"]]=r
            if r["coverage"]!="full": flags.add("coverage_"+r["coverage"])
        if k=="decision":
            choices[r["action"]]+=1
            seen.add((r["scan"],r["symbol"]))
            if r["action"]=="plan":
                plans[r["id"]]=r
                attempts[r["actor"],r["idea"],r["symbol"]].append(r["attempt"])
            if r["action"] in ("pass","unknown","plan"): end.add(r["id"])
        if k=="review":
            if r["status"]=="incomplete": flags.add("incomplete_horizon")
            else: reviewed.add(r["decision"])
        if k=="execution": events[r["decision"]].append(r)
    if not scans: flags.add("no_scan")
    for a in attempts.values():
        if a!=list(range(1,len(a)+1)): flags.add("attempt_gap")
    if expected_attempts is None: flags.add("attempt_count_unverified")
    elif len(plans)!=expected_attempts: flags.add("attempt_count_mismatch")
    for key,p in plans.items():
        if mode in ("shadow","replay"): continue
        fills=events[key]
        if not fills or fills[0]["event"]!="submitted": flags.add("submission_unverified")
        ordered=p["plan"]["qty"]
        accounted=0
        inventory=0
        protected=None
        pending=None
        for f in fills:
            typ=f["event"]
            if pending and typ!="stop_seen":
                flags.add("protection_not_next")
            if typ=="submitted" and f["qty"]!=ordered: flags.add("submitted_qty")
            if typ in ("fill_in","cancelled","rejected"):
                if f["qty"] is None: flags.add("order_qty_unknown")
                else: accounted+=f["qty"]
            if typ=="unconfirmed": flags.add("execution_unknown")
            if typ=="stop_seen":
                protected=f["qty"]
                if protected!=inventory: flags.add("stop_qty")
                if pending and protected==inventory and f["price"]==p["plan"]["stop"]:
                    delay=f["at_ms"]-pending["at_ms"]
                    protection_windows.append(dict(fill=pending["id"],observed_after_ms=delay))
                    if delay>0: flags.add("protection_gap_unverified")
                    pending=None
                elif pending: flags.add("protection_unverified")
            if typ in ("fill_in","fill_out"):
                if typ=="fill_out" and protected!=inventory: flags.add("stop_qty")
                if pending: flags.add("protection_unverified")
                inventory+=f["qty"]*(1 if typ=="fill_in" else -1)
                pending=f if inventory>0 else None
                protected=None
                if f["fee"] is None: flags.add("fee_unknown")
                if inventory<0 or abs(inventory-(f["remaining"] or 0))>1e-9 or f["remaining"] is None:
                    flags.add("position_mismatch")
            if typ=="fill_out" and inventory==0: protected=None
        if pending: flags.add("protection_unverified")
        if abs(ordered-accounted)>1e-9: flags.add("order_remainder")
        if abs(inventory)>1e-9: flags.add("position_open")
        if not any(f["event"] in ("fill_in","cancelled","rejected") for f in fills):
            flags.add("order_unresolved")
    missing=sorted([key,sym] for key,scan in scans.items() for sym in scan["candidates"] if (key,sym) not in seen)
    if missing: flags.add("no_decision")
    if end-reviewed: flags.add("review_missing")
    return dict(session=session,mode=mode,scans=len(scans),decisions=dict(choices),
                attempts=len(plans),protection_windows=protection_windows,missing=missing,pending_reviews=sorted(end-reviewed),flags=sorted(flags))

if __name__=="__main__":
    if len(sys.argv) not in (4,5) or not Path(sys.argv[1]).is_file():
        raise SystemExit("python session.py PATH.sqlite SESSION MODE [EXPECTED_ATTEMPTS]")
    db=connect(sys.argv[1])
    print(json.dumps(audit(db,*sys.argv[2:4],int(sys.argv[4]) if len(sys.argv)==5 else None),indent=2))
