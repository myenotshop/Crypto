"""Append-only synthetic PAPER-01 scans. No writes to manual decisions or learning."""
import hashlib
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
    missing = [n for n in (2,3,5) if n not in evidence]
    if missing:
        return dict(result,status="missing_timely_frame",missing_minutes=missing)
    # A second view of the same M1 close at exit may corroborate the +3
    # observation. It can never replace a missing decision or original mark.
    if "reread" not in evidence:
        return dict(result,status="missing_wait_check")
    if evidence[3] != evidence["reread"]:
        return dict(result,status="conflicting_wait_close")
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
    # Do not silently re-seal a journal if only its control row disappears.
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='fixture_paper_heads'").fetchone():
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='fixture_paper_heads'").fetchone():
            db.execute("""CREATE TABLE fixture_paper_heads(
                journal TEXT PRIMARY KEY, n INTEGER NOT NULL, tip TEXT NOT NULL,
                legacy INTEGER NOT NULL)""")
            for name, in db.execute("SELECT DISTINCT journal FROM fixture_paper_frames"):
                try:
                    frames = read_frames(db,name)
                    tip = chain(name,frames)
                except (ValueError,KeyError,TypeError,OverflowError,RecursionError):
                    continue  # no head: reject damaged legacy rows on read or append
                db.execute("INSERT INTO fixture_paper_heads VALUES(?,?,?,?)",
                           (name,len(frames),tip,len(frames)))


def chain(journal, frames, witness=None):
    """Bind exact canonical packets to an ordered journal, including optional rules."""
    tip = hashlib.sha256(("fixture-m1-v1:"+journal).encode()).hexdigest()
    matched = witness is None or witness == "0:"+tip
    for n, frame in enumerate(frames,1):
        tip = hashlib.sha256(bytes.fromhex(tip)+canonical(frame).encode()).hexdigest()
        matched |= witness == f"{n}:{tip}"
    need(matched,"paper_checkpoint_mismatch")
    return tip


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
                prices = comparisons.get(active)
                price = Fraction(c["close"])
                if offset == 3:
                    need(prices is not None, "unexpected_wait_close")
                    if t == source["exitAt"] and row["status"] == "closed":
                        need(t <= c["received_at"] and "reread" not in prices,"invalid_wait_check")
                        prices["reread"] = price
                        continue
                    need(boundary == t and row["status"] == "entered","unexpected_wait_close")
                else:
                    need(offset in (2,5), "unrelated_close")
                    closes.append(c)
                if prices is None or boundary != t or at >= t+M:
                    continue
                expected = "closed" if offset == 5 else "entered"
                if row["status"] == expected:
                    need(prices.setdefault(offset,price) == price, "conflicting_pair_price")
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


def check_storage(db,journal,witness):
    frames = read_frames(db,journal)
    tip = chain(journal,frames,witness)
    head = db.execute("SELECT n,tip,legacy FROM fixture_paper_heads WHERE journal=?",(journal,)).fetchone()
    if head is None:
        need(not frames,"missing_head")
        return frames,tip,0
    n,stored,legacy = head
    need(n == len(frames) and tip == stored and type(legacy) is int and 0 <= legacy <= n,
         "damaged_chain")
    return frames,tip,legacy


def checked(journal,frames,tip,legacy):
    return dict(replay(journal,frames),checkpoint=f"{len(frames)}:{tip}",legacy_frames=legacy)


def snapshot(db, journal, witness=None):
    # A second connection may append between the two SELECTs.
    db.execute("SAVEPOINT paper_view")
    try:
        frames,tip,legacy = check_storage(db,journal,witness)
    finally:
        db.execute("RELEASE paper_view")
    return checked(journal,frames,tip,legacy)


def append(db, packet, witness=None):
    """Caller serializes use of this connection. SQLite serializes separate writers."""
    journal = packet["journal"]
    need(isinstance(journal,str) and ID.fullmatch(journal), "journal")
    raw = canonical(packet)
    with db:
        db.execute("BEGIN IMMEDIATE")
        frames,tip,legacy = check_storage(db,journal,witness)
        previous = next((f for f in frames if f["last"] == packet["last"]), None)
        if previous is not None:
            need(canonical(previous) == raw, "conflicting_frame")
            return checked(journal,frames,tip,legacy)
        frames.append(packet)
        tip = chain(journal,frames)
        result = checked(journal,frames,tip,legacy)
        db.execute("INSERT INTO fixture_paper_frames VALUES(?,?,?)",(journal,packet["last"],raw))
        db.execute("""INSERT INTO fixture_paper_heads VALUES(?,?,?,?)
            ON CONFLICT(journal) DO UPDATE SET n=excluded.n,tip=excluded.tip""",
            (journal,len(frames),tip,legacy))
        return result
