"""Fixed-horizon fixture only. A quote is not evidence of permission to sell."""
from itertools import combinations
from math import prod

import audit_schedule as audit
import entry_eligibility as entry
import linked
import paired_order
import radar_rehearsal as radar
from costs import require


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
        proof,index = entry._proof(prefix,q,uid) if state=="allowed" else (None,None)
        rows.append(dict(snapshot=req["snapshot"], uid=uid, at_ms=q, deadline_ms=deadline,
                         roles=req["roles"], status=state, reason=reason,
                         permission_ms=proof, permission_index=index))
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


def _instrument(permission, price):
    """One common exit observation per UID. No credit for a withheld sale."""
    require(permission in ("allowed", "denied", "unproven"), "Unknown sale status")
    if permission == "denied":
        return dict(state="held", credit_if_sold=None)
    if price is None:
        state = "missing_price" if permission == "allowed" else "unproven_no_price"
        return dict(state=state, credit_if_sold=None)
    require(price >= linked.FEE, "Negative sale proceeds unsupported")
    state = "closed" if permission == "allowed" else "unproven"
    return dict(state=state, credit_if_sold=price-linked.FEE)


def _role_evidence(account, denied, instruments):
    """Marginal bounds only. Never combine extrema to infer a joint path."""
    bought, skipped, returned = [], [], []
    lower = upper = linked.INITIAL
    min_fees = max_fees = 0
    closed = True
    for row in account["decisions"]:
        uid = row["key"][1]
        if row["action"] == "skip":
            skipped.append(uid)
            continue
        if uid in denied:
            returned.append(uid)
            continue
        debit = row["amount"]
        bought.append(dict(uid=uid, debit=debit))
        lower -= debit
        if upper is not None:
            upper -= debit
        min_fees += linked.FEE
        max_fees += linked.FEE
        unit = instruments[uid]
        state, proceeds = unit["state"], unit["credit_if_sold"]
        if state == "closed":
            lower += proceeds
            min_fees += linked.FEE
        else:
            closed = False
        if state != "held":
            max_fees += linked.FEE
            upper = None if proceeds is None or upper is None else upper+proceeds

    require(lower >= 0 and (upper is None or upper >= lower), "Invalid exit bounds")
    net = lower-linked.INITIAL if closed else None
    settled = account["settled"]
    if settled is not None:
        require(lower == upper == settled["cash"] and min_fees == max_fees == settled["fees"]
                and net == settled["net"], "Exit evidence disagrees with reservation settlement")
    return dict(bought=bought, skipped=skipped, returned=returned,
                cash_min=lower, cash_max=upper, cash=lower if lower == upper else None,
                fees_min=min_fees, fees_max=max_fees, net=net)


def _pair_deltas(accounts, instruments, uncertain):
    """Within ONE verified session only. Never join reports by plan or UID.

    An unproven entry may be refused or remain open. Missing prices permit
    a hold or a sale. Keep conditional cancellation separate from facts
    that survive independent execution. All amounts are left minus right.
    """
    books = {}
    for role, account in accounts.items():
        book = {}
        for row in account["decisions"]:
            uid = row["key"][1]
            if row["action"] != "reserve" or uid not in instruments:
                continue
            require(uid not in book, "Repeated unit in one snapshot")
            book[uid] = row["amount"]
        books[role] = book

    def contribution(uid, debit):
        if uid in uncertain:
            return None, None, False
        item = instruments[uid]
        state, proceeds = item["state"], item["credit_if_sold"]
        if state == "closed":
            return proceeds-debit, 2*linked.FEE, True
        if state == "held":
            return -debit, linked.FEE, False
        # If the fee consumes the sale, cash alone cannot prove a fill.
        return (-debit if proceeds == 0 else None), None, False

    def add(total, value, sign):
        return None if total is None or value is None else total + sign*value

    rows = []
    order = [r for r in ("local", "A", "B") if r in books]
    for left, right in combinations(order, 2):
        a, b = books[left], books[right]
        shared = a.keys() & b.keys()
        require(all(a[k] == b[k] for k in shared), "Unequal cost of common unit")
        cash = fees = 0
        closed = True
        shared_cash, shared_fees = [], []
        for uid in sorted(a.keys() | b.keys()):
            money, cost, sold = contribution(uid, a.get(uid, b.get(uid)))
            closed &= sold
            if uid in shared:
                if money is None:
                    shared_cash.append(uid)
                if cost is None:
                    shared_fees.append(uid)
                continue
            sign = 1 if uid in a else -1
            cash = add(cash, money, sign)
            fees = add(fees, cost, sign)
        rows.append(dict(left=left, right=right, common_reserves=sorted(shared),
                         cash=None if shared_cash else cash, fees=None if shared_fees else fees,
                         net=cash if closed else None,
                         if_same_execution=dict(cash=cash, fees=fees,
                                                cash_depends_on=shared_cash,
                                                fees_depend_on=shared_fees)))
    return rows


def snapshot_evidence(batch, requests, sales, sessions):
    """Retrospective one-snapshot evidence, never a new source of spending power.

    Only invariant reservation decisions can be summarized. Bounds include
    unknown executions and need not be jointly attainable. None for an upper
    cash bound means no price ceiling can be inferred from this fixture.
    """
    (plan, result, _), = sessions
    sid = plan["source"][1]["id"]
    def unavailable(reason):
        return dict(snapshot=sid, status=reason, roles=None, instruments=None, pair_deltas=None)

    uncertain = {r["uid"] for r in requests if r["status"] == "unproven"}
    if batch["status"] != "atomic_batch" or not batch["variants"]:
        return unavailable("no_reservation_path")
    first, *others = batch["variants"]
    accounts = first["accounts"]
    if any(v["accounts"][role]["decisions"] != account["decisions"]
           for v in others for role, account in accounts.items()):
        return unavailable("entry_order")
    denied = {r["uid"] for r in requests if r["status"] == "denied"}
    prices = result["future"]["prices"]
    purchased = {r["key"][1] for a in accounts.values() for r in a["decisions"]
                 if r["action"] == "reserve" and r["key"][1] not in denied}
    instruments = {s["uid"]: _instrument(s["status"], prices[s["uid"]])
                   for s in sales if s["snapshot"] == sid and s["uid"] in purchased}
    require(instruments.keys() == purchased, "Missing exit observation")
    pairs = _pair_deltas(accounts, instruments, uncertain)
    if uncertain:
        # Fixed reservations still support comparisons. Do not claim
        # any uncertain reservation as a purchase in the role ledgers.
        return dict(unavailable("entry_unproven"), pair_deltas=pairs,
                    basis="retrospective_outer_bounds", unproven_entries=sorted(uncertain))
    roles = {role: _role_evidence(a, denied, instruments) for role, a in accounts.items()}
    status = "settled" if all(r["net"] is not None for r in roles.values()) else "partial"
    return dict(snapshot=sid, status=status, basis="retrospective_outer_bounds",
                instruments=instruments, roles=roles, pair_deltas=pairs)
