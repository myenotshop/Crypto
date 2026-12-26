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


def _proof(prefix, q, uid):
    """First covering mark with its full sequence, in validated receipt order.

    Final exclusions need no covering mark. Broken guarantees have already
    been rejected by the reader. Replays of a sequence cannot fill a gap.
    """
    seen = set()
    through, need = 0, None
    for index, row in enumerate(prefix):
        if row["kind"] == "mark":
            if row["through_ms"] >= q:
                need = row["last"] if need is None else min(need, row["last"])
        else:
            if row["kind"]=="delist" and row["uid"]==uid and row["effective_ms"]<=q:
                return row["got_ms"], index
            seen.add(row["seq"])
            while through + 1 in seen:
                through += 1
        if need is not None and through >= need:
            return row["got_ms"], index
    raise ValueError("Verdict without evidence")


def decisions(plan, messages, observed, read):
    records = []
    for m,row in zip(plan.moments,observed,strict=True):
        events,marks,prefix = read(plan,messages,m.deadline_ms)
        p = m.decision_ms
        for uid in row["candidates"]:
            actors = sorted(a["actor"] for a in row.get("answers",[])
                            if a["symbol"] == uid and a["status"] == "idea")
            if not actors:
                continue
            state,why = verdict(plan.initial,events,marks,uid,p)
            proof,seq = (None,None) if state=="unproven" else _proof(prefix,p,uid)
            later = sorted([at,kind] for at,_,kind,u in events.values()
                           if u == uid and kind in ("stop","delist") and at > p)
            records.append(dict(snapshot=m.snapshot,uid=uid,at_ms=p,deadline_ms=m.deadline_ms,
                                proof_ms=proof,proof_index=seq,roles=actors,status=state,reason=why,changes_after=later))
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


def _allocate(plan, keys, denied, initial, fee):
    """Freeze all reservations for one batch. No outcomes or later rejections."""
    snap, inp = plan["source"][1], plan["input"]
    selected = [c for c in snap["candidates"]
                if (snap["id"],c["symbol"]) in keys-denied]
    if not selected:
        return []
    limits = inp["limits"]
    batch = capital.Batch(dict(snap,candidates=selected),inp["decision_ms"],
                          limits["price"],limits["oi"],fee)
    rows = capital.replay(initial,[batch],[],release_first=False)["ledger"]
    require(all(r["action"] in ("enter","skip") for r in rows),"Invalid reservation")
    return [dict(key=r["key"],action="reserve" if r["action"]=="enter" else "skip",
                 amount=r["before"]-r["after"],free=r["after"]) for r in rows]


def reservations(requests, sales, sessions, linked):
    """One synthetic snapshot. The decision is atomic across candidates.

    A later refusal releases a reservation without revisiting skips. Tied
    messages can precede or follow the batch in recorded feed order.
    """
    if len(sessions)!=1:
        return dict(status="multiple_snapshots",variants=None)
    plan = sessions[0][0]
    at = plan["input"]["decision_ms"]
    by_key = {(r["snapshot"],r["uid"]):r for r in requests}
    require(len(by_key)==len(requests) and all(r["at_ms"]==at for r in requests),
            "Invalid entry round")
    refused = {k for k,r in by_key.items() if r["status"]=="denied"}
    held = {(r["snapshot"],r["uid"]) for r in sales if r["status"]=="denied"}
    unknown = {k for k,r in by_key.items() if r["status"]=="unproven"}
    uncertain_sales = {(r["snapshot"],r["uid"]) for r in sales if r["status"]=="unproven"}
    known = {k for k in refused if by_key[k]["proof_ms"]<at}
    ties = sorted({by_key[k]["proof_index"] for k in refused if by_key[k]["proof_ms"]==at})
    intents = {}
    for role in plan["versions"]:
        _,keys,gaps,_,_ = linked._intents(role,sessions)
        if gaps:
            return dict(status="incomplete_intent",variants=None)
        require(keys<=by_key.keys(),"Missing entry request")
        intents[role] = keys
    variants = []
    for index in [None]+ties:
        if index is not None:
            known.update(k for k in refused if by_key[k]["proof_index"]==index)
        accounts = {}
        for role,keys in intents.items():
            rows = _allocate(plan,keys,known,linked.INITIAL,linked.FEE)
            reserved = {r["key"] for r in rows if r["action"]=="reserve"}
            released = [dict(key=k,at_ms=by_key[k]["proof_ms"],fee=0)
                        for k in sorted(reserved & refused)]
            accepted = reserved-refused
            result = None
            if not accepted:
                result = dict(cash=linked.INITIAL,fees=0,net=0,ledger=[],open_keys=[])
            elif not accepted & (unknown | uncertain_sales):
                replay = partial_results._compare(sessions,accepted,linked.INITIAL,linked.FEE,
                                                  blocked_exits=held)
                run, = replay["runs"]
                require({r["key"] for r in run["ledger"] if r["action"]=="enter"}==accepted,
                        "Wrong reserved entries")
                if not set(run["open_keys"])-held:
                    result = run
            accounts[role] = dict(decisions=rows,released=released,settled=result)
        variants.append(dict(after_tied_index=index,known_denials=sorted(known),accounts=accounts))
    return dict(status="atomic_batch",at_ms=at,variants=variants)
