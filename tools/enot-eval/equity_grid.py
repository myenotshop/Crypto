"""Retrospective synthetic account marks. Never a source of spendable cash.

Each account is conditional on its verified ledger (including sale permissions).
Deadlines apply to price evidence. First bound unknown marks as independent
nonnegative integers, positive before the horizon. Tighten the lower bound
for proven chains of adjacent pairs. Other dependencies may still make it conservative.
"""
from dataclasses import dataclass
from functools import cache

import linked
import tick_horizon as tape
from costs import require


@dataclass(frozen=True)
class Grid:
    first_ms: int
    last_ms: int
    step_ms: int
    wait_ms: int


def validate(grid, moments):
    require(type(grid) is Grid and
            all(type(v) is int and 0 < v < 2**63
                for v in (grid.first_ms, grid.last_ms, grid.step_ms)) and
            type(grid.wait_ms) is int and 0 <= grid.wait_ms < 2**63 - grid.last_ms and
            all(grid.first_ms <= m.decision_ms and
                m.decision_ms + linked.HORIZON <= grid.last_ms for m in moments),
            "Invalid equity grid")
    steps, tail = divmod(grid.last_ms - grid.first_ms, grid.step_ms)
    require(not tail and 0 < steps < 10000, "Unaligned or oversized equity grid")


def _reader(sessions):
    by_key = {}
    for plan, result, _ in sessions:
        sid = plan["source"][1]["id"]
        for symbol in result["future"]["prices"]:
            by_key[sid, symbol] = plan, result

    @cache
    def read(key, h, wait):
        plan, result = by_key[key]
        if "tape" not in plan:
            return None, None, "no_trade_history"
        cfg = plan["tape"]
        # Messages outside the verified portion must never repair its gaps.
        return tape.read(h, min(h + wait, cfg["cut_ms"]), cfg["streams"][key[1]],
                         result["tape_messages"].get(key[1], []))

    @cache
    def shared(key, left, right, wait):
        # Called only after read() validated both local prefixes as gaps.
        plan, result = by_key[key]
        cfg = plan["tape"]
        rows = result["tape_messages"].get(key[1], [])
        cut = cfg["cut_ms"]
        return _same_trade(rows, left, right, min(left+wait, cut), min(right+wait, cut))

    read.shared = shared
    return read, {k: r["future"]["through_ms"] for k, (_, r) in by_key.items()}


def _same_trade(rows, left, right, cut1, cut2):
    """Sufficient evidence only. Never read a price or repair the earlier node."""
    if right-left >= tape.AGE:
        return None
    anchor = [r for r in rows if r["received_ms"] <= cut1 and
              r["kind"] == "mark" and r["through_ms"] == left]
    if not anchor:
        return None
    n = anchor[0]["last_seq"]
    # n was strictly before left. No intervening trade before right, and
    # the event time of n is bounded below by a preceding mark or trade.
    ends, starts = [], []
    for r in rows:
        got = r["received_ms"]
        if got > cut2:
            continue
        if r["kind"] == "mark":
            seq, t = r["last_seq"], r["through_ms"]
            if seq == n and t >= right:
                ends.append(got)
        else:
            seq, t = r["seq"], r["event_ms"]
            if seq == n+1 and t >= right:
                ends.append(got)
        if seq < n and right-tape.AGE <= t < left:
            starts.append(got)
    if ends and starts:
        return dict(seq=n, proof_ms=max(min(r["received_ms"] for r in anchor),
                                        min(starts), min(ends)))
    return None


def _shared_bounds(nodes, read, wait):
    """Link consecutive proofs on one account. Never fill a missing price."""
    suffix = [None] * len(nodes)
    minimum = None
    for i in range(len(nodes)-1, -1, -1):
        suffix[i] = minimum
        value = nodes[i]["equity"]
        if value is not None:
            minimum = value if minimum is None else min(value, minimum)

    peak = linked.INITIAL
    evidence = []
    chain = None
    for i, (a, b) in enumerate(zip(nodes, nodes[1:])):
        gaps = a["missing"]
        if len(gaps) == 1 and gaps[0]["reason"] == "gap" and b["missing"] == gaps:
            key = gaps[0]["key"]
            proof = read.shared(key, a["at_ms"], b["at_ms"], wait)
            if proof is not None:
                # Each pair proves equality of its unknowns. Transitivity
                # requires an overlapping node with the same key and seq.
                identity = key, proof["seq"]
                if chain != (i, identity):
                    start, prior = a["at_ms"], peak
                    smallest = largest = a["known"]
                    drop = proven = 0
                chain = i+1, identity
                proven = max(proven, proof["proof_ms"])
                value = b["known"]
                drop = max(drop, largest-value)
                smallest = min(smallest, value)
                largest = max(largest, value)
                # For common price x, two drops are at least prior-min-x
                # and max+x-end. Their sum cancels x. Within the chain
                # the worst ordered drop is also independent of x.
                lower = drop
                end = suffix[i+1]
                if end is not None:
                    lower = max(lower, (prior+largest-smallest-end+1)//2)
                evidence.append(dict(key=key, seq=proof["seq"], proof_ms=proven,
                                     left_ms=start, right_ms=b["at_ms"], peak_floor=prior,
                                     later_min=end, lower=lower))
        peak = max(peak, a["floor"])
    return evidence


def _bounds(nodes):
    peak = linked.INITIAL
    low = high = 0
    for i, node in enumerate(nodes):
        floor = node["floor"]
        if node["equity"] is None:
            # An earlier unknown can form an arbitrarily large peak. For the
            # minimum, fill it to the running peak or the floor, whichever is
            # larger. A higher fill can only increase subsequent drawdowns.
            if i < len(nodes)-1:
                high = None
            elif high is not None:
                high = max(high, peak-floor)
        else:
            low = max(low, peak-floor)
            if high is not None:
                high = low
        peak = max(peak, floor)
    return dict(lower=low, upper=high, exact=low if low == high else None)


def _curve(grid, account, read, due):
    ledger = account["ledger"]
    if ledger and ledger[-1]["at_ms"] > grid.last_ms:
        return dict(status="posting_after_grid", drawdown=None, nodes=[])
    exits = {r["key"]: r for r in ledger if r["action"] == "exit"}
    held, nodes = set(), []
    cash, cursor = linked.INITIAL, 0
    for h in range(grid.first_ms, grid.last_ms+1, grid.step_ms):
        while cursor < len(ledger) and ledger[cursor]["at_ms"] <= h:
            row = ledger[cursor]
            cursor += 1
            require(cash == row["before"], "Equity ledger discontinuity")
            cash = row["after"]
            if row["action"] == "enter":
                held.add(row["key"])
            elif row["action"] == "exit":
                held.remove(row["key"])
        known, minimum, missing = cash, 0, []
        marks = []
        for key in sorted(held):
            if h < due[key]:
                price, proof, reason = read(key, h, grid.wait_ms)
                if price is None:
                    missing.append(dict(key=key, reason=reason))
                    minimum += 1
                else:
                    known += price
                    marks.append(dict(key=key, kind="trade", value=price, proof_ms=proof))
            elif key not in exits:
                missing.append(dict(key=key, reason="exit_withheld"))
            elif exits[key]["at_ms"] > h + grid.wait_ms:
                # A sale can net zero after its fee.
                missing.append(dict(key=key, reason="receipt_after_deadline"))
            else:
                sale = exits[key]
                net = sale["after"] - sale["before"]
                known += net
                marks.append(dict(key=key, kind="receivable", value=net, proof_ms=sale["at_ms"]))
        nodes.append(dict(at_ms=h, cash=cash, marks=marks, missing=missing,
                          known=known, floor=known+minimum, equity=None if missing else known))
    require(cash == account["cash"] and (held or nodes[-1]["equity"] == cash),
            "Final equity mismatch")
    bounds = _bounds(nodes)
    result = dict(status="gaps" if any(n["missing"] for n in nodes) else "complete",
                  drawdown=bounds, nodes=nodes)
    if result["status"] == "gaps" and grid.step_ms < tape.AGE:
        pairs = _shared_bounds(nodes, read, grid.wait_ms)
        if pairs:
            # Two consecutive gaps always leave upper and exact open.
            result.update(independent_lower=bounds["lower"], shared_marks=pairs)
            bounds["lower"] = max(bounds["lower"], max(p["lower"] for p in pairs))
    return result


def annotate(grid, sessions, reports):
    """Attach marks to actual joint witnesses only, including conditional ones."""
    read, due = _reader(sessions)
    for report in reports:
        paths = {}
        for mode in ("shared", "separate"):
            for witness in report[mode] or ():
                for role, (index, account) in enumerate(zip(witness["indices"],
                                                            witness["accounts"], strict=True)):
                    if (role, index) not in paths:
                        paths[role, index] = _curve(grid, account, read, due)
                    account["valuation"] = paths[role, index]


def annotate_reserves(grid, sessions, batch, requests):
    """Revalue each reservation settlement. Never borrow another path's curve.

    cash and equity reflect the reconstructed fills. free and reserved describe
    the end of the millisecond, after all messages timestamped there. For a
    pending fill the amount is already absent from reconstructed cash. For a
    pending refusal it must still be subtracted from freely available cash.
    """
    if batch["status"] not in ("atomic_batch","pre_credit_batches","credit_batches"):
        return
    read, due = _reader(sessions)
    start = {(r["snapshot"],r["uid"]):r["at_ms"] for r in requests}
    proofs = {(r["snapshot"],r["uid"]):r["proof_ms"] for r in requests}
    for variant in batch["variants"]:
        for account in variant["accounts"].values():
            settled = account["settled"]
            if settled is None:
                account["valuation"] = None
                continue
            amounts = {r["key"]:r["amount"] for r in account["decisions"]
                       if r["action"]=="reserve"}
            returned = {r["key"]:r["at_ms"] for r in account["released"]}
            spent = {r["key"]:r["before"]-r["after"] for r in settled["ledger"]
                     if r["action"]=="enter"}
            require(returned.keys().isdisjoint(spent) and
                    returned.keys() | spent.keys() == amounts.keys() and
                    all(proofs[k] is not None for k in amounts) and
                    all(amounts[k]==v for k,v in spent.items()) and
                    all(proofs[k]==t for k,t in returned.items()), "Inconsistent reserve")
            curve = _curve(grid,settled,read,due)
            account["valuation"] = curve
            for node in curve["nodes"]:
                h = node["at_ms"]
                pending = {k for k in amounts if start[k] <= h < proofs[k]}
                reserved = sum(amounts[k] for k in pending)
                free = node["cash"]-sum(amounts[k] for k in pending if k in returned)
                require(free>=0, "Overdrawn reserve")
                proof = max((proofs[k] for k in amounts if start[k]<=h),default=None)
                late = proof is not None and proof>h+grid.wait_ms
                node.update(free=free,reserved=reserved,entry_proof_ms=proof,
                            entry_after_deadline=late,
                            equity_by_deadline=None if late else node["equity"])
            curve["drawdown_by_deadline"] = (None if any(
                n["entry_after_deadline"] for n in curve["nodes"]) else curve["drawdown"])
