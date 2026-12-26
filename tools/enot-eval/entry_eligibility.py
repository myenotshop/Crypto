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


def _batch(plan, keys, fee):
    """Freeze all reservations for one batch. No outcomes or later rejections."""
    snap, inp = plan["source"][1], plan["input"]
    selected = [c for c in snap["candidates"]
                if (snap["id"],c["symbol"]) in keys]
    if not selected:
        return None
    limits = inp["limits"]
    return capital.Batch(dict(snap,candidates=selected),inp["decision_ms"],
                          limits["price"],limits["oi"],fee)


def _allocate(plan, keys, denied, initial, fee):
    batch = _batch(plan, keys-denied, fee)
    if batch is None:
        return []
    rows = capital.replay(initial,[batch],[],release_first=False)["ledger"]
    require(all(r["action"] in ("enter","skip") for r in rows),"Invalid reservation")
    return [dict(key=r["key"],action="reserve" if r["action"]=="enter" else "skip",
                 amount=r["before"]-r["after"],free=r["after"]) for r in rows]


def _choices(times, requests, refused, credits, permissions, receipts, messages=None):
    """Choose one feed prefix and one visibility bit per price message.

    Without message identity the independent-quote envelope is retained.
    All roles use the same choices. An unavailable permission can hold
    back one credit even though both prices are already known.
    """
    messages = messages or {}
    options, bound = [], 1
    for at in times:
        tied = {requests[k]["proof_index"] for k in refused
                if requests[k]["proof_ms"] == at and requests[k]["at_ms"] <= at}
        due = {k for k, x in credits.items() if x.available_ms == at}
        tied.update(permissions[k]["permission_index"] for k in due
                    if k in permissions and permissions[k]["permission_ms"] == at)
        prices = {k for k in due if receipts[k] == at}
        groups = {}
        for k in sorted(prices):
            # Missing IDs use distinct (snapshot, uid) tuples, disjoint from strings.
            groups.setdefault(messages.get(k, k), set()).add(k)
        bound *= (1 + len(tied)) * (1 << len(groups))
        if bound > capital.MAX_PATHS:
            return None
        choices = []
        for index in [None] + sorted(tied):
            permitted = {k for k in due if k not in permissions or permissions[k]["permission_ms"] < at
                         or (index is not None and permissions[k]["permission_index"] <= index)}
            # A quote alone cannot release funds. Collapse choices which
            # differ only by a quote still awaiting its listing permission.
            optional = [members & permitted for members in groups.values() if members & permitted]
            for mask in product((False, True), repeat=len(optional)):
                visible = permitted - prices
                for members, flag in zip(optional, mask, strict=True):
                    if flag:
                        visible.update(members)
                choices.append((index, visible))
        options.append(choices)
    return options


def _rounds(plans, keys, requests, cuts, credits, linked):
    """Freeze each batch at its own feed and credit cut."""
    reserved, rows, excluded = {}, [], set()
    for plan,(cut,prior) in zip(plans,cuts,strict=True):
        at = plan["input"]["decision_ms"]
        sid = plan["source"][1]["id"]

        def refused(key):
            req = requests[key]
            if req["status"] != "denied":
                return False
            proof = req["proof_ms"]
            return proof < at or (proof == at and cut is not None and req["proof_index"] <= cut)

        candidates = {k for k in keys if k[0]==sid}
        denied = {k for k in candidates if refused(k)}
        excluded.update(denied)
        # Keep every earlier reservation, including its fee, until refusal.
        # A positive response converts it to a purchase without freeing cash.
        free = linked.INITIAL-sum(v for k,v in reserved.items() if not refused(k))
        # Recompute from initial cash, so a sale funds at most one balance
        # and only if this role actually reserved the corresponding purchase.
        free += sum(x.price-x.fee for k,x in credits.items() if k in reserved
                    and (x.available_ms < at or k in prior))
        batch = _allocate(plan,candidates,denied,free,linked.FEE)
        for row in batch:
            row["at_ms"] = at
            row["free_before"] = row["free"]+row["amount"]
            if row["action"]=="reserve":
                reserved[row["key"]] = row["amount"]
        rows.extend(batch)
    return rows, set(reserved), excluded


def reservations(requests, sales, sessions, linked):
    """Causal reserves and settlements. Shared/separate remain retrospective."""
    plans = [p for p,_,_ in sessions]
    times = [p["input"]["decision_ms"] for p in plans]
    if not times or times!=sorted(set(times)):
        return dict(status="unordered_snapshots",variants=None)
    by_key = {(r["snapshot"],r["uid"]):r for r in requests}
    clocks = {p["source"][1]["id"]:t for p,t in zip(plans,times,strict=True)}
    require(len(by_key)==len(requests) and
            all(clocks.get(r["snapshot"])==r["at_ms"] for r in requests),
            "Invalid entry round")
    refused = {k for k,r in by_key.items() if r["status"]=="denied"}
    held = {(r["snapshot"],r["uid"]) for r in sales if r["status"]=="denied"}
    unknown = {k for k,r in by_key.items() if r["status"]=="unproven"}
    uncertain_sales = {(r["snapshot"],r["uid"]) for r in sales if r["status"]=="unproven"}
    intents = {}
    for role in plans[0]["versions"]:
        _,keys,gaps,_,_ = linked._intents(role,sessions)
        if gaps:
            return dict(status="incomplete_intent",variants=None)
        require(keys<=by_key.keys(),"Missing entry request")
        intents[role] = keys

    permissions = {(r["snapshot"],r["uid"]):r for r in sales}
    credits, receipts, messages = {}, {}, {}
    for plan,result,_ in sessions:
        sid = plan["source"][1]["id"]
        future = result["future"]
        for symbol,got in result.get("credit_ms",future["received_ms"]).items():
            key = (sid,symbol)
            if key not in by_key or key in refused or key in held:
                continue
            price = future["prices"][symbol]
            if got is None or price is None or key in unknown or key in uncertain_sales:
                if future["through_ms"] <= times[-1]:
                    return dict(status="possible_sale_before_or_at_decision",variants=None)
                continue
            receipt = future["received_ms"][symbol]
            proof = permissions[key]["permission_ms"] if key in permissions else receipt
            require(got == max(receipt,proof) and got > by_key[key]["at_ms"],
                    "Invalid joint credit clock")
            credits[key] = capital.Exit(key,got,price,linked.FEE)
            receipts[key] = receipt
            if symbol in future.get("price_message_ids", {}):
                messages[key] = future["price_message_ids"][symbol]

    options = _choices(times,by_key,refused,credits,permissions,receipts,messages)
    if options is None:
        return dict(status="reservation_path_limit",variants=None)
    joint = any(x.available_ms <= times[-1] for x in credits.values())
    variants = []
    for cuts in product(*options):
        accounts, excluded = {}, set()
        prior = {t:keys for t,(_,keys) in zip(times,cuts,strict=True)}
        for role,keys in intents.items():
            rows,reserved,denied = _rounds(plans,keys,by_key,cuts,credits,linked)
            excluded.update(denied)
            released = [dict(key=k,at_ms=by_key[k]["proof_ms"],fee=0)
                        for k in sorted(reserved & refused,key=lambda k:(by_key[k]["proof_ms"],k))]
            accepted = reserved-refused
            result = None
            if not accepted:
                result = dict(cash=linked.INITIAL,fees=0,net=0,ledger=[],open_keys=[])
            elif not accepted & (unknown | uncertain_sales):
                batches = [b for p in plans if (b := _batch(p,accepted,linked.FEE))]
                exits = [credits[k] for k in sorted(accepted) if k in credits]
                run = capital.replay_atomic(linked.INITIAL,batches,exits,prior)
                require({r["key"] for r in run["ledger"] if r["action"]=="enter"}==accepted,
                        "Wrong reserved entries")
                if not set(run["open_keys"])-held:
                    result = run
            accounts[role] = dict(decisions=rows,released=released,settled=result)
        variant = dict(known_denials=sorted(excluded),accounts=accounts)
        if len(times)==1:
            variant["after_tied_index"] = cuts[0][0]
        else:
            variant["cuts"] = [dict(at_ms=t,after_tied_index=i,tied_credits_before=sorted(keys))
                               for t,(i,keys) in zip(times,cuts,strict=True)]
        variants.append(variant)
    if len(times)==1:
        return dict(status="atomic_batch",at_ms=times[0],variants=variants)
    return dict(status="credit_batches" if joint else "pre_credit_batches",
                decision_ms=times,variants=variants)
