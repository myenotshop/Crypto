"""HQ-VISION-01. Run beside tools/brain01 at 927a297. Artificial data only."""
import json
from pathlib import Path
from contextlib import closing
from journal import append, connect
from session import audit

def run(case):
    rows = [json.loads(line) for line in Path("example.jsonl").read_text(encoding="utf8").splitlines()]
    d = {r["id"]:r for r in rows}
    p = d["p2"]
    if case == "late_price":
        p["inputs"]["price"]["available_ms"] = p["at_ms"] + 1
    if case == "omit_price":
        del p["inputs"]["price"]
    if case == "stale_price":
        p["inputs"]["price"]["status"] = "stale"
    if case == "omit_c":
        rows.remove(d["c"])
        rows.remove(d["revC"])
    if case == "lose_both":
        rows.remove(d["c"])
        rows.remove(d["revC"])
        d["s"]["candidates"].remove("TEST-C")
    if case == "lost_cancel":
        rows.remove(d["cancel2"])
    if case == "missing_stop":
        rows.remove(d["sl1"])
    if case == "wrong_stop_after":
        # New observation with the same quantity but a different stop level.
        rows.insert(rows.index(d["sl1"])+1,dict(d["sl1"],id="sl1b",at_ms=d["sl1"]["at_ms"]+1,price=90,evidence_ref="demo:sl1b"))
    if case == "stop_unknown":
        d["sl1"]["price"] = None
    with closing(connect(":memory:")) as db:
        for row in rows:
            append(db,row)
        return audit(db,"demo-01","fixture",2)

baseline = run("base")
print("base",baseline)
for case in "late_price omit_price stale_price omit_c lose_both lost_cancel missing_stop wrong_stop_after stop_unknown".split():
    try:
        a = run(case)
        print(case, "same_summary", a==baseline, "new_flags", sorted(set(a["flags"])-set(baseline["flags"])), "missing", a["missing"],"plans",a["attempts"])
    except ValueError as error:
        print(case,"rejected",error)
