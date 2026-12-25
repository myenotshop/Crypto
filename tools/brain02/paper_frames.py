"""Append-only synthetic PAPER-01 scans. No writes to manual decisions or learning."""
import json
from fractions import Fraction
from mono_gate import canonical
from paper_m1_result import ID, M, check_close, check_plan, money, ms, need, reconcile

WAIT = "wait_one_m1_v1"


def compare(item, evidence):
    """Same symbol, side, exit and costs. Never add a trade to the primary ledger."""
    result = dict(rule=WAIT, ref=item["ref"], symbol=item["symbol"], side=item["side"],
                  status="pending", delayed=None, delta_pp=None)
    if item["verdict"] != "confirmed":
        if item["status"] == "gap":
            result["status"] = "gap"
        return result
    if set(evidence) != {2,3,5}:
        return dict(result,status="missing_timely_frame")
    first, later, exit_price = (evidence[n] for n in (2,3,5))
    baseline = money(item["side"],first,exit_price)
    delayed = money(item["side"],later,exit_price)
    return dict(result,status="paired",entry=float(later),exit=float(exit_price),
                delayed={k:float(v) for k,v in delayed.items()},
                delta_pp=float(delayed["net"]-baseline["net"]))


def install(db):
    db.execute("""CREATE TABLE IF NOT EXISTS fixture_paper_frames(
        journal TEXT NOT NULL, minute INTEGER NOT NULL, packet TEXT NOT NULL,
        PRIMARY KEY(journal,minute))""")


def replay(journal, frames):
    """Restore Paper.step input and audit every envelope, including older receipts."""
    need(isinstance(journal, str) and ID.fullmatch(journal), "journal")
    plans, closes, results, log = [], [], [], []
    last = recorded = 0
    active = None
    comparisons = {}
    for packet in frames:
        need(isinstance(packet, dict) and set(packet)-{"comparison"} == {
            "journal","previous","last","recorded_at","plan_sha256","rows","closes"
        }, "packet_fields")
        t, at = packet["last"], packet["recorded_at"]
        need(packet["journal"] == journal and type(packet["previous"]) is int and
             packet["previous"] == last, "stale_snapshot")
        need(ms(t) and t % M == 0 and t > last and ms(at) and at >= t and at >= recorded, "frame_time")
        need(packet["plan_sha256"] == active, "plan_reference")
        rows = packet["rows"]
        need(isinstance(rows,list) and 1 <= len(rows) <= 2 and
             all(isinstance(r,dict) for r in rows), "frame_rows")
        marks = packet["closes"]
        if "comparison" in packet:
            need(packet["comparison"] == WAIT and rows[-1]["status"] == "planned"
                 and rows[-1]["T"] == t, "comparison_requires_new_plan")
        need(isinstance(marks,list) and len(marks) <= 2, "frame_closes")
        if active is not None:
            row = rows[0]
            source = plans[-1]["row"]
            need(row["T"] == source["T"] and row["status"] in ("planned","entered","closed","gap"), "wrong_row")
            for c in marks:
                pair, boundary = check_close(c)
                need(pair == source["symbol"] and boundary <= t and c["received_at"] <= at, "unrelated_close")
                offset = (boundary-source["T"])//M
                if active in comparisons and boundary == t and at < t+M:
                    prices = comparisons[active]
                    price = Fraction(c["close"])
                    need(prices.setdefault(offset,price) == price, "conflicting_pair_price")
                if offset == 3:
                    need(active in comparisons and boundary == t and row["status"] == "entered",
                         "unexpected_wait_close")
                    continue
                need(offset in (2,5), "unrelated_close")
                closes.append(c)
            results.append(dict(journal=journal, plan_sha256=active, last=t, recorded_at=at, row=row))
            log[-1] = row
            if row["status"] in ("closed","gap"):
                active = None
            rows = rows[1:]
        else:
            need(not marks, "bars_without_plan")
        # Paper.step also makes a fresh choice on the scan that finishes a plan.
        need(len(rows) == int(active is None), "missing_or_extra_choice")
        if rows:
            row = rows[0]
            need(row["T"] == t, "choice_not_current")
            if row["status"] == "planned":
                plan = dict(journal=journal, saved_at=at, row=row)
                active = check_plan(plan)
                need(not row["historical"] and at < row["entryAt"], "late_or_historical_plan")
                plans.append(plan)
                if "comparison" in packet:
                    comparisons[active] = {}
            else:
                need(row["status"] in ("skip","stale"), "plan_required")
                results.append(dict(journal=journal,plan_sha256=None,last=t,recorded_at=at,row=row))
            log.append(row)
        last, recorded = t, at
    report = reconcile(plans, closes, results)
    need(not report["rejected"] and not report["counts"]["error"], "invalid_paper_result")
    # A pending or gapped row may stay unpriced. Never close with unsupported prices.
    for item in report["items"]:
        need(item["status"] != "closed" or item["verdict"] == "confirmed", "unverified_close")
        need(not any(x.startswith(("late_close_", "missing_close_", "conflicting_close_"))
                     for x in item["reasons"]), "unverified_price")
    pairs = [compare(x,comparisons[x["ref"]]) for x in report["items"] if x["ref"] in comparisons]
    return dict(journal=journal, mode="fixture_paper", training_eligible=False, comparisons=pairs,
                state=dict(v=1,last=last,log=log), active=active, report=report)


def read_frames(db, journal):
    rows = db.execute("SELECT minute,packet FROM fixture_paper_frames WHERE journal=? ORDER BY minute",
                      (journal,)).fetchall()
    frames = []
    for minute, raw in rows:
        obj = json.loads(raw)
        need(obj["last"] == minute and canonical(obj) == raw, "damaged_frame")
        frames.append(obj)
    return frames


def snapshot(db, journal):
    return replay(journal, read_frames(db,journal))


def append(db, packet):
    """Caller serializes use of this connection. SQLite serializes separate writers."""
    journal = packet["journal"]
    need(isinstance(journal,str) and ID.fullmatch(journal), "journal")
    raw = canonical(packet)
    with db:
        db.execute("BEGIN IMMEDIATE")
        frames = read_frames(db,journal)
        previous = next((f for f in frames if f["last"] == packet["last"]), None)
        if previous is not None:
            need(canonical(previous) == raw, "conflicting_frame")
            return replay(journal,frames)
        result = replay(journal, frames+[packet])
        db.execute("INSERT INTO fixture_paper_frames VALUES(?,?,?)",(journal,packet["last"],raw))
        return result
