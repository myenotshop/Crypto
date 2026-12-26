"""Fixed-horizon fixture only. A quote is not evidence of permission to sell."""
from math import prod

import audit_schedule as audit
import entry_eligibility as entry
import linked
import paired_order
import radar_rehearsal as radar
from costs import require


def _permission_time(prefix, q):
    """First covering mark with its full sequence, in validated receipt order.

    Called only for a positive final verdict. Broken guarantees have already
    been rejected by the reader. Replays of a sequence cannot fill a gap.
    """
    seen = set()
    through, need = 0, None
    for row in prefix:
        if row["kind"] == "mark":
            if row["through_ms"] >= q:
                need = row["last"] if need is None else min(need, row["last"])
        else:
            seen.add(row["seq"])
            while through + 1 in seen:
                through += 1
        if need is not None and through >= need:
            return row["got_ms"]
    raise ValueError("Allowed sale without evidence")


def decisions(plan, messages, requests, read):
    rows = []
    for req in requests:
        if req["status"] == "denied":
            continue
        q = req["at_ms"] + linked.HORIZON
        deadline = q + plan.exit_wait_ms
        events,marks,prefix = read(plan,messages,deadline)
        uid = req["uid"]
        state,reason = entry.verdict(plan.initial,events,marks,uid,q,closing=True)
        rows.append(dict(snapshot=req["snapshot"], uid=uid, at_ms=q, deadline_ms=deadline,
                         roles=req["roles"], status=state, reason=reason,
                         permission_ms=_permission_time(prefix,q) if state=="allowed" else None))
    return rows


def _value(account,index,blocked):
    ledger = account["diagnostic"]
    run = ledger["runs"][index] if ledger else dict(ledger=[],cash=linked.INITIAL,
                                                     open_keys=[],fees=0,net=0,gross_closed=0)
    rows = run["ledger"]
    locked = rows[-1]["locked"] if rows else 0
    held = set(run["open_keys"])
    entries = {r["key"] for r in rows if r["action"] == "enter"}
    exits = {r["key"] for r in rows if r["action"] == "exit"}
    refused = [dict(key=d["key"],card=d["card"],action="denied",fee=0)
               for d in account["decisions"] if d.get("denied")]
    skips = sum(r["action"] == "skip" for r in rows)
    requested = account["counts"]["now"]
    require(requested == len(entries)+len(refused)+skips and held == entries & blocked
            and exits == entries-held and (run["net"] is None) == bool(held)
            and run["fees"] == (len(entries)+len(exits))*linked.FEE
            and run["cash"] + locked == linked.INITIAL + run["gross_closed"] - run["fees"],
            "Unbalanced open account")
    return dict(**run, locked=locked, requested=requested, capital_skips=skips,
                denied_count=len(refused), entry_denials=refused,
                closed_count=len(exits), net_per_trade=None, net_per_idea=None,
                withheld_exits=[dict(key=k,fee=0) for k in sorted(held)])


def replay(schedule,key,scans,receipt,outcomes,denied,blocked,sales=()):
    """Retain complete compatible postings, even after a refused exit."""
    blocked = blocked - denied
    if not blocked:
        return radar._compare(schedule,key,scans,receipt,outcomes,denied,sales=sales)
    rows,group,refs = radar._restore(schedule,key,scans,receipt)
    _,frozen,_,_ = audit._verify(group,audit.pin(group),refs,receipt[1])
    sessions = linked._scheduled(linked._verified(refs,frozen,outcomes),sales)
    plans = [p for p,_,_ in sessions]
    roles = ("local","A","B")
    accounts = [linked._account(role,sessions,denied=denied,blocked_exits=blocked)
                for role in roles]
    if any(a["partial"] for a in accounts):
        # Keep verified per-role prefixes in case_pairs. They do not
        # establish a common execution path or a joint ranking.
        return dict(status="incomplete", roles=roles, coverage=rows,
                    counts=radar._counts(rows), shared=None, separate=None)
    runs = tuple(paired_order._runs(a) for a in accounts)
    if not any(r.get("open_keys") for paths in runs for r in paths):
        # All refused exits belonged to entries skipped for lack of funds.
        return radar._compare(schedule,key,scans,receipt,outcomes,denied,sales=sales)
    require(prod(map(len,runs)) <= paired_order.MAX_TRIPLES, "Too many exit scenarios")
    report = dict(status="open_position",roles=roles,coverage=rows,counts=radar._counts(rows))
    for mode,order in (("shared",paired_order._common_order(plans)),("separate",None)):
        report[mode] = [dict(indices=idx,idea_counts_valid=False,accounts=tuple(
            _value(a,i,blocked) for a,i in zip(accounts,idx,strict=True)))
            for idx in paired_order._matches(runs,order)]
        require(report[mode],"No compatible open-account path")
    return report
