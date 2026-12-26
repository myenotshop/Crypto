"""First entry at exact decision time, synthetic one-unit accounts only.

A stop affects new entries only. A delisting is permanent for that UID.
Every initial listing starts enabled. No policy for forced exits.
"""
from itertools import product

from costs import require
import partial_results
import capital
import paired_order


def verdict(initial, events, marks, uid, attempt, *, closing=False):
    """Events are validated and already cut at the registered receipt deadline."""
    ordered = sorted(events.values())
    outs = [at for at, _, kind, u in ordered if kind == "delist" and u == uid]
    require(len(outs) <= 1, "Repeated terminal exclusion")
    cover = [n for w,n in marks if w >= attempt]
    need = min(cover,default=None)
    complete = need is not None and sum(i <= need for i in events) == need
    if not complete:
        if outs and outs[0] <= attempt:
            return "denied", "delisted"
        return "unproven", "gap" if cover else "no_mark"

    active = set(initial)
    disabled = {"entry": set(), "exit": set()}
    unclear = set()
    for at, _, kind, u in ordered:
        if at > attempt:
            break
        if kind == "list":
            require(not any(x.split("#")[0] == u.split("#")[0] for x in active),
                    "Overlapping listing at attempt")
            active.add(u)
        else:
            require(u in active, "Change to inactive listing")
            if kind == "delist":
                active.remove(u)
                for bucket in disabled.values():
                    bucket.discard(u)
            elif kind == "unclear":
                unclear.add(u)
            else:
                scope = "exit" if kind in ("stop_exit","go_exit") else "entry"
                bucket = disabled[scope]
                if kind in ("stop","stop_exit"):
                    require(u not in bucket, "Already stopped")
                    bucket.add(u)
                else:
                    require(kind in ("go","go_exit") and u in bucket, "Invalid resumption")
                    bucket.remove(u)
    if uid not in active:
        return "denied", "delisted"
    if uid in unclear:
        return "unproven", "unknown_scope"
    if uid in disabled["exit" if closing else "entry"]:
        return "denied", "stopped"
    return "allowed", "open"


def decisions(plan, messages, observed, read):
    records = []
    for m,row in zip(plan.moments,observed,strict=True):
        events,marks,_ = read(plan,messages,m.deadline_ms)
        p = m.decision_ms
        for uid in row["candidates"]:
            actors = sorted(a["actor"] for a in row.get("answers",[])
                            if a["symbol"] == uid and a["status"] == "idea")
            if not actors:
                continue
            state,why = verdict(plan.initial,events,marks,uid,p)
            later = sorted([at,kind] for at,_,kind,u in events.values()
                           if u == uid and kind in ("stop","delist") and at > p)
            records.append(dict(snapshot=m.snapshot,uid=uid,at_ms=p,deadline_ms=m.deadline_ms,
                                roles=actors,status=state,reason=why,changes_after=later))
    return records


def check_budget(records, capacity):
    gaps = sum(r["status"] == "unproven" for r in records)
    require(gaps <= partial_results.MAX_GAPS, "Too many uncertain entries")
    if gaps:
        factor = 2**gaps
        require(capacity["product_of_capped_bounds"] * factor <= paired_order.MAX_TRIPLES
                and all(r["path_bound_capped"] * factor <= capital.MAX_PATHS
                        for r in capacity["accounts"].values()), "Entry scenario budget exceeded")


def scenarios(records):
    """One common switch per snapshot and listing, never one per actor.

    An outer envelope only. Separate unknowns need not be jointly feasible.
    """
    refused = {(r["snapshot"],r["uid"]) for r in records if r["status"] == "denied"}
    uncertain = [(r["snapshot"],r["uid"]) for r in records if r["status"] == "unproven"]
    require(len(uncertain) <= partial_results.MAX_GAPS, "Too many uncertain entries")
    for mask in product((False,True),repeat=len(uncertain)):
        extra = {k for k,blocked in zip(uncertain,mask,strict=True) if blocked}
        yield frozenset(refused | extra)
