"""First entry at exact decision time, synthetic one-unit accounts only.

A stop affects new entries only. A delisting is permanent for that UID.
Every initial listing starts enabled. No policy for forced exits.
"""
from itertools import product
from sys import float_info

from costs import require
from memory import as_bytes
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


def _check_allocation(rows, queue, free, at):
    """Check every attempt, including zero debits, before prefix truncation."""
    expected = []
    for key, cost in queue:
        amount = cost if cost <= free else 0
        expected.append(dict(key=key, at_ms=at, free_before=free, free=free-amount,
                             action="reserve" if amount else "skip", amount=amount))
        free -= amount
    require(as_bytes(rows) == as_bytes(expected), "Reservation decisions changed")


def _check_postings(account, requests, credits, held, unresolved, initial, fee):
    """Reconcile reservations against actual postings, even without a grid."""
    reserved = {d["key"]: d for d in account["decisions"] if d["action"] == "reserve"}
    returned = sorted((requests[k]["proof_ms"], k) for k in reserved
                      if requests[k]["status"] == "denied")
    releases = [dict(at_ms=t, key=k, fee=0) for t, k in returned]
    require(as_bytes(account["released"]) == as_bytes(releases), "Reservation releases changed")
    bought = reserved.keys() - {k for _, k in returned}
    settled = account["settled"]
    # A missing sale price or permission leaves the entire account unsettled.
    pending = bought & unresolved or bought - credits.keys() - held
    require((settled is None) == bool(pending), "Unexpected reservation settlement")
    if settled is None:
        return
    cash, fees, entered, exited = initial, 0, set(), set()
    for row in settled["ledger"]:
        key = row["key"]
        require(key in bought and row["before"] == cash and row["fee"] == fee,
                "Unexpected reservation posting")
        if row["action"] == "enter":
            require(key not in entered and row["at_ms"] == reserved[key]["at_ms"],
                    "Unexpected reservation entry")
            entered.add(key)
            cash -= reserved[key]["amount"]
        else:
            require(row["action"] == "exit" and key in entered - exited and key in credits
                    and row["at_ms"] == credits[key].available_ms, "Unexpected reservation exit")
            exited.add(key)
            cash += credits[key].price - fee
        fees += fee
        require(cash >= 0 and row["after"] == cash, "Reservation balance changed")
    require(entered == bought and exited == bought & credits.keys()
            and settled["open_keys"] == sorted(bought & held)
            and (settled["cash"], settled["fees"]) == (cash, fees)
            and settled["net"] == (None if bought & held else cash-initial),
            "Reservation ledger incomplete")


def _rounds(plans, keys, requests, cuts, credits, linked, queues, uncertain=None):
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
        if uncertain and candidates - denied:
            # Stop BEFORE allocation. A different earlier purchase can make
            # even a future skip depend on the missing proceeds.
            gaps = sorted(k for k in reserved if k in uncertain and uncertain[k] <= at)
            if gaps:
                # Synthetic exits cannot debit cash (price >= fee).
                stop = dict(snapshot=sid, at_ms=at, unresolved=gaps, free_floor=free)
                return rows, set(reserved), excluded, stop
        batch = _allocate(plan,candidates,denied,free,linked.FEE)
        for row in batch:
            row["at_ms"] = at
            row["free_before"] = row["free"]+row["amount"]
            if row["action"]=="reserve":
                reserved[row["key"]] = row["amount"]
        queue = [(k, cost) for k, cost in queues[sid] if k in candidates and k not in denied]
        _check_allocation(batch, queue, free, at)
        rows.extend(batch)
    return rows, set(reserved), excluded, None


def _role_prefix(plans, keys, requests, options, credits, linked, queues, uncertain):
    """Only the identical reservation prefix across all allowed message cuts.

    The verified record fixes credit time: a later permission cannot
    fund a decision even when the price has arrived. This describes
    spendable cash under that clock, not a claim about a pending sale.
    A floor belongs to the start of the first unresolved batch only. Never
    deduce a fill, fees paid, or a settlement from these reservation facts.
    """
    common = None
    differs = False
    for cuts in product(*options):
        rows, _, denied, stop = _rounds(plans, keys, requests, cuts, credits, linked, queues, uncertain)
        if common is None:
            common, exclusions, boundary = rows, denied, stop
            continue
        if rows != common or denied != exclusions or stop != boundary:
            differs = True
            # Keep only facts that are identical even in receipt order ties.
            limit = next((i for i, (a, b) in enumerate(zip(common, rows)) if a != b),
                         min(len(common), len(rows)))
            del common[limit:]
            exclusions.intersection_update(denied)
            boundary = None
    status = "order_dependent" if differs else "unresolved_credit" if boundary else "complete"
    return dict(status=status, decisions=common, known_denials=sorted(exclusions),
                blocked_before=boundary, settled=None)


def _price_examples(conditions, keys, fee):
    """One integer price vector per feasible reserve set, with no price scan.

    A role depends on neither credit, one, or their sum. Intersect all
    inclusive integer intervals. The smallest feasible sum can be split
    greedily because there are no holes between either pair of bounds.
    """
    roles = ("local", "A", "B")
    examples = []
    # trial._validate_outcome accepts supplied prices through float_info.max.
    limit = int(float_info.max) - fee
    for flags in product((False, True), repeat=3):
        # Mask 0 has no proceeds, 1 and 2 are the axes, 3 is their sum.
        low = [0, 0, 0, 0]
        high = [0, limit, limit if len(keys) == 2 else 0, 2*limit]
        selected = []
        for role, buy in zip(roles, flags, strict=True):
            mask, need = conditions[role]
            if buy:
                low[mask] = max(low[mask], need)
                selected.append(role)
            else:
                high[mask] = min(high[mask], need-1)
        total = max(low[3], low[1]+low[2])
        if any(a > b for a, b in zip(low, high)) or total > min(high[3], high[1]+high[2]):
            continue
        first = max(low[1], total-high[2])
        proceeds = (first, total-first)
        prices = [v+fee for v in proceeds[:len(keys)]]
        examples.append(dict(reserve=selected, prices=prices))
    return examples


def _joint_funding(sessions, queues, requests, permissions, lost, variants, fee):
    """Counterfactual timely supplied prices. Never post hypothetical money."""
    if len(sessions) != 2 or len(variants) != 1 or not 1 <= len(lost) <= 2:
        return None
    if any(p["outcome_source"] != "supplied" or p["source"][1]["mode"] != "fixture"
           for p, _, _ in sessions):
        return None
    first, result, _ = sessions[0]
    second = sessions[1][0]
    start = first["source"][1]["id"]
    target = second["source"][1]["id"]
    at = second["input"]["decision_ms"]
    if len(queues[target]) != 1 or result["future"]["through_ms"] >= at:
        return None
    (key, required), = queues[target]
    roles = ("local", "A", "B")
    accounts = variants[0]["accounts"]
    if (set(accounts) != set(roles) or set(requests[key]["roles"]) != set(roles)
            or requests[key]["status"] != "allowed"):
        return None
    # The only variables here are the missing sale prices. A late or
    # ambiguous proof or quote needs a distinct ordering calculation.
    for prior, _ in queues[start]:
        sale = permissions.get(prior)
        entry = requests[prior]
        if (entry["status"] != "allowed" or entry["proof_ms"] >= at
                or not sale or sale["status"] != "allowed" or sale["permission_ms"] >= at):
            return None
        if prior not in lost and result["future"]["received_ms"][prior[1]] >= at:
            return None

    missing = sorted(lost)
    conditions = {}
    for role in roles:
        account = accounts[role]
        rows = account["decisions"]
        if not rows or rows[-1]["key"] != key:
            return None
        reserved = {r["key"] for r in rows[:-1] if r["action"] == "reserve"}
        mask = sum(1 << i for i, k in enumerate(missing) if k in reserved)
        conditions[role] = mask, required-rows[-1]["free_before"]
    examples = _price_examples(conditions, missing, fee)
    recorded = [r for r in roles if accounts[r]["decisions"][-1]["action"] == "reserve"]
    require(any(row["reserve"] == recorded and row["prices"] == [fee]*len(missing)
                for row in examples), "Missing zero-proceeds funding case")
    return dict(basis="if_supplied_sales_arrive_before_decision", key=key,
                required=required, missing=missing, examples=examples)


def _recorded_decision(variants, role, key):
    """Project a single verified reservation only if every path agrees."""
    common = None
    for path in variants:
        rows = [r for r in path["accounts"][role]["decisions"] if r["key"] == key]
        if len(rows) != 1 or (common is not None and rows[0] != common):
            return None
        common = rows[0]
    if common is not None:
        return dict(basis="confirmed_credits_only", action=common["action"],
                    free_before=common["free_before"], amount=common["amount"],
                    free_after=common["free"])


def _funding_check(prefix, keys, queues, requests, permissions, lost_prices, fee):
    """Affordability at the first stable stop, not a fill or a ledger row.

    Extra proceeds cannot hurt a single request. With a competing request,
    more cash can instead fund a higher priority unit and change the result.
    Compare only the recorded prefix, never independent cuts across roles.
    """
    stop = prefix["blocked_before"]
    if not stop:
        return None
    queue = [(key, debit) for key, debit in queues[stop["snapshot"]]
             if key in keys and key not in prefix["known_denials"]]
    if len(queue) != 1:
        return None
    (key, debit), = queue
    shortfall = max(0, debit - stop["free_floor"])
    result = dict(key=key, required=debit, shortfall=shortfall,
                  covered_at_floor=shortfall == 0, if_timely_sale=None)
    # A missing derived price is constrained by its frozen evidence. Its
    # final reason can depend on messages received AFTER the decision.
    missing = [lost_prices[k] for k in stop["unresolved"]
               if k in lost_prices and lost_prices[k]["source"] != "supplied"]
    if missing:
        result["retrospective_unpriced_exits"] = missing
        return result
    if len(stop["unresolved"]) == 1:
        prior, = stop["unresolved"]
        sale = permissions.get(prior)
        at = stop["at_ms"]
        # A price alone cannot establish an entry or release its proceeds.
        # A tied proof needs a separate order analysis.
        if (prior in lost_prices and requests[prior]["status"] == "allowed"
                and requests[prior]["proof_ms"] < at and sale
                and sale["status"] == "allowed" and sale["permission_ms"] < at):
            result["if_timely_sale"] = dict(key=prior, min_price=shortfall+fee)
    return result


def _cash_checkpoints(plans, cuts, rows, requests, credits, initial):
    """Replay free cash forward, independently of _rounds' cumulative balance.

    One path, one role. An outstanding debit is an identity to track, not a
    promise of proceeds. No future price, proof or status in a saved point.
    Only the registered report plus its source receipts can certify a replay.
    """
    points, outstanding = [], {}
    free, cursor = initial, 0
    for plan, (cut, prior) in zip(plans, cuts, strict=True):
        at = plan["input"]["decision_ms"]
        sid = plan["source"][1]["id"]

        def collect(through_end):
            nonlocal free
            changes = []
            for key in sorted(outstanding):
                request = requests[key]
                if request["status"] == "denied":
                    when = request["proof_ms"]
                    visible = cut is not None and request["proof_index"] <= cut
                    amount, kind = outstanding[key], "refund"
                elif key in credits:
                    sale = credits[key]
                    when = sale.available_ms
                    visible = key in prior
                    amount, kind = sale.price - sale.fee, "sale"
                else:
                    continue
                if when < at or (when == at and (visible or through_end)):
                    del outstanding[key]
                    free += amount
                    changes.append(dict(key=key, at_ms=when, kind=kind, amount=amount))
            # Simultaneous additions commute within each side of a decision.
            return sorted(changes, key=lambda item: (item["at_ms"], item["key"]))

        incoming = collect(False)
        before = free
        while cursor < len(rows) and rows[cursor]["at_ms"] == at:
            row = rows[cursor]
            key = row["key"]
            require(key[0] == sid and row["free_before"] == free,
                    "Reservation opening cash changed")
            if row["action"] == "reserve":
                require(key not in outstanding and 0 < row["amount"] <= free,
                        "Invalid outstanding debit")
                outstanding[key] = row["amount"]
                free -= row["amount"]
            else:
                require(row["action"] == "skip" and row["amount"] == 0,
                        "Invalid reservation skip")
            require(row["free"] == free, "Reservation closing cash changed")
            cursor += 1
        after = free
        remaining = collect(True)
        points.append(dict(snapshot=sid, at_ms=at, incoming=incoming, free_before=before,
                           free_after_group=after, after_group=remaining, free_end_ms=free,
                           outstanding=[dict(key=k, debit=outstanding[k]) for k in sorted(outstanding)]))
    require(cursor == len(rows), "Unmatched reservation row")
    return points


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

    # Freeze one priority list per snapshot before any outcome-dependent cut.
    # A role sees only its own requests. An early denial consumes no slot.
    for k, request in by_key.items():
        expected = sorted(role for role, keys in intents.items() if k in keys)
        require(expected and expected == request["roles"], "Reservation roles changed")
    queues = {}
    for plan in plans:
        batch = _batch(plan, by_key.keys(), linked.FEE)
        ranked = capital.select(batch) if batch is not None else {}
        require(all(issue is None for issue, _, _ in ranked.values()), "Missing reservation inputs")
        keys = sorted(ranked, key=lambda k: (-ranked[k][2], k))
        queues[plan["source"][1]["id"]] = [(k, ranked[k][1]+linked.FEE) for k in keys]

    require({k for queue in queues.values() for k, _ in queue} == by_key.keys(),
            "Reservation candidates changed")

    permissions = {(r["snapshot"],r["uid"]):r for r in sales}
    credits, receipts, messages, uncertain = {}, {}, {}, {}
    lost_prices = {}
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
                    uncertain[key] = future["through_ms"]
                    if price is None:
                        lost_prices[key] = dict(
                            key=key, source=plan["outcome_source"],
                            reason=result["exit_reasons"].get(symbol),
                            through_ms=future["through_ms"],
                            cut_ms=plan.get("tape", {}).get("cut_ms"))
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
            rows,reserved,denied,_ = _rounds(plans,keys,by_key,cuts,credits,linked,queues)
            excluded.update(denied)
            released = [dict(key=k,at_ms=by_key[k]["proof_ms"],fee=0)
                        for k in sorted(reserved & refused,key=lambda k:(by_key[k]["proof_ms"],k))]
            points = _cash_checkpoints(plans, cuts, rows, by_key, credits, linked.INITIAL)
            accepted = reserved-refused
            if uncertain:
                # Reconstruct only the reservation book under the registered
                # deadlines. No price or no proof means no spendable proceeds.
                # A request still ties up cash until its *recorded* refusal.
                # These paths do not establish a fill, position or P&L.
                accounts[role] = dict(decisions=rows, released=released, settled=None,
                                      cash_checkpoints=points,
                                      unproven_credits_due_by_last_decision=sorted(accepted & uncertain.keys()))
                continue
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
            accounts[role] = dict(decisions=rows, released=released, settled=result,
                                  cash_checkpoints=points)
            _check_postings(accounts[role], by_key, credits, held, unknown | uncertain_sales,
                            linked.INITIAL, linked.FEE)
        variant = dict(known_denials=sorted(excluded),accounts=accounts)
        if len(times)==1:
            variant["after_tied_index"] = cuts[0][0]
        else:
            variant["cuts"] = [dict(at_ms=t,after_tied_index=i,tied_credits_before=sorted(keys))
                               for t,(i,keys) in zip(times,cuts,strict=True)]
        variants.append(variant)
    if uncertain:
        prefixes = {role: _role_prefix(plans, keys, by_key, options, credits, linked, queues, uncertain)
                    for role, keys in intents.items()}
        for role, prefix in prefixes.items():
            check = _funding_check(prefix, intents[role], queues, by_key, permissions,
                                   lost_prices, linked.FEE)
            if check is not None:
                if "retrospective_unpriced_exits" in check:
                    check["recorded"] = _recorded_decision(variants, role, check["key"])
                prefix["funding_check"] = check
        # Keep conservative prefixes for claims that would have to survive
        # missing evidence. Replay the recorded policy separately, with the
        # same cut for every role. Never mix their independent projections.
        recorded = dict(basis="confirmed_credits_only", paths=variants)
        report = dict(recorded_reservations=recorded,
                      status="possible_sale_before_or_at_decision", variants=None,
                      prefix_basis="recorded_spendable_cash", reservation_prefixes=prefixes)
        funding = _joint_funding(sessions, queues, by_key, permissions, lost_prices,
                                 variants, linked.FEE)
        if funding is not None:
            report["joint_funding"] = funding
        return report
    if len(times)==1:
        return dict(status="atomic_batch",at_ms=times[0],variants=variants)
    return dict(status="credit_batches" if joint else "pre_credit_batches",
                decision_ms=times,variants=variants)
