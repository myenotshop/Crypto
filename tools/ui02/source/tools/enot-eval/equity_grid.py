"""Retrospective synthetic account marks. Never a source of spendable cash.

Each account is conditional on its verified ledger (including sale permissions).
Deadlines apply to price evidence. First bound unknown marks as independent
nonnegative integers, positive before the horizon. Tighten the lower bound
for proven chains of adjacent pairs. Other dependencies may still make it conservative.
"""
from bisect import bisect_left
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

    @cache
    def fresh(key, h, wait):
        plan, result = by_key[key]
        cut = min(h+wait, plan["tape"]["cut_ms"])
        rows = result["tape_messages"].get(key[1], [])
        return _fresh_gap(rows, h, cut), cut

    @cache
    def spans(key, wait):
        plan, result = by_key[key]
        if "tape" not in plan:
            return None
        cfg = plan["tape"]
        return _price_spans(cfg["streams"][key[1]], cfg["cut_ms"], wait,
                            result["tape_messages"].get(key[1], []))

    read.spans = spans
    read.fresh = fresh
    read.shared = shared
    return read, {k: r["future"]["through_ms"] for k, (_, r) in by_key.items()}


def _price_spans(stream, cut, wait, rows):
    """Inclusive integer times where tick_horizon.read proves a local price."""
    reason = tape.read(1, cut, stream, rows)[2]
    require(reason in (None, "gap", "stale", "no_boundary"), "Invalid intrastep tape")
    trades, edges = {}, {}
    for row in rows:
        got = row["received_ms"]
        if got > cut:
            continue
        if row["kind"] == "trade":
            seq = row["seq"]
            if seq not in trades or got < trades[seq]["received_ms"]:
                trades[seq] = row
        else:
            edges.setdefault(row["last_seq"], []).append((got, row["through_ms"]))

    spans = []
    for seq in sorted(trades):
        trade = trades[seq]
        event = trade["event_ms"]
        proofs = edges.get(seq, [])
        successor = trades.get(seq+1)
        if successor:
            proofs.append((successor["received_ms"], successor["event_ms"]))
        # Earlier receipts win wherever the intervals overlap. A later
        # receipt can only extend the right edge, never the left.
        covered = event
        for got, edge in sorted(proofs):
            proof = max(trade["received_ms"], got)
            start = max(covered+1, proof-wait)
            end = min(edge, event+tape.AGE)
            if start <= end:
                spans.append((start, end, seq, trade["price"], proof))
                covered = end
    return spans


def _segments(left, right, books, boundaries):
    """Split the open grid interval at changes in proven prices or coverage."""
    changes = {left+1: {}, right: {}}
    for t in boundaries:
        if left < t < right:
            changes[t] = {}
    for key, spans in books:
        i = bisect_left(spans, left+1, key=lambda s: s[1])
        while i < len(spans):
            start, end, seq, price, proof = spans[i]
            if start >= right:
                break
            changes.setdefault(max(start, left+1), {})[key] = dict(
                key=key, seq=seq, price=price, proof_ms=proof)
            changes.setdefault(min(end+1, right), {})[key] = None
            i += 1
    active = {}
    times = sorted(changes)
    for h, stop in zip(times, times[1:]):
        for key, mark in changes[h].items():
            if mark is None:
                active.pop(key, None)
            else:
                active[key] = mark
        yield h, stop-h, [active[k] for k,_ in books if k in active]


def _inside(left, right, cash, books, due, exits, wait):
    """Reconstruct end-of-ms holdings on an interval without new entries."""
    times = set()
    for key, _ in books:
        times.add(due[key])
        if key in exits:
            credit = exits[key]["at_ms"]
            times.update((credit-wait, credit))

    for h, length, active in _segments(left, right, books, times):
        balance, missing, pending, proofs = cash, 0, [], []
        marks = [m for m in active if h < due[m["key"]]]
        for key, _ in books:
            if h < due[key]:
                if not any(m["key"] == key for m in marks):
                    missing += 1
                continue
            sale = exits.get(key)
            if sale is None or sale["at_ms"] > h+wait:
                # Unknown proceeds can be zero. No sale permission is inferred.
                pending.append(key)
                continue
            net = sale["after"] - sale["before"]
            if sale["at_ms"] <= h:
                balance += net
                proofs.append(sale["at_ms"])
            else:
                marks.append(dict(key=key, kind="receivable", value=net,
                                  proof_ms=sale["at_ms"]))
        known = balance + sum(m["price"] if "price" in m else m["value"] for m in marks)
        proofs.extend(m["proof_ms"] for m in marks)
        yield length, dict(kind="inside", at_ms=h, floor=known+missing,
                           equity=None if missing or pending else known, cash=balance,
                           marks=marks, missing_units=missing, unknown_exits=pending,
                           proof_ms=max(proofs, default=None))


@dataclass(frozen=True)
class _Reservation:
    key: tuple
    start: int
    proof: int
    amount: int
    bought: bool
    spans: list


def _pending_peak(point, clock, wait, due):
    """Remove the eventual outcome. Both a fill and a refusal remain possible."""
    h, floor = point["at_ms"], point["floor"]
    possibilities = []
    for r in clock:
        if not r.start <= h < r.proof-wait:
            continue
        if h >= due[r.key]:
            return None
        i = bisect_left(r.spans, h, key=lambda s: s[1])
        price = None
        if i < len(r.spans) and r.spans[i][0] <= h:
            price = r.spans[i][3]
        delta = (price or 1) - r.amount
        # Undo any booked fill, then retain only the smaller conditional floor.
        floor += min(0, delta) - (delta if r.bought else 0)
        possibilities.append(dict(key=r.key, amount=r.amount, price=price))
    return dict(kind="pending", at_ms=h, floor=floor, equity=None,
                unresolved=possibilities)


def _reserve_parts(left, right, ledger, cursor, held, cash, read, wait, clock):
    """Split once per timestamp. Only the final state in that millisecond exists."""
    times = {left+1, right}
    pending = False
    for r in clock:
        for t in (r.start, r.proof-wait):
            if left < t < right:
                times.add(t)
        lo, hi = max(left+1, r.start), min(right, r.proof-wait)
        if lo >= hi:
            continue
        pending = True
        # Even a later refusal needs the possible fill's price changes.
        i = bisect_left(r.spans, lo, key=lambda s: s[1])
        while i < len(r.spans) and r.spans[i][0] < hi:
            a, b = r.spans[i][:2]
            times.update((max(lo,a), min(hi,b+1)))
            i += 1
    i = cursor
    while i < len(ledger) and ledger[i]["at_ms"] < right:
        times.add(ledger[i]["at_ms"])
        i += 1
    if not held and i == cursor and not pending and len(times) == 2:
        return []
    positions = held.copy()
    parts = []
    ordered = sorted(times)
    for begin, end in zip(ordered, ordered[1:]):
        while cursor < i and ledger[cursor]["at_ms"] == begin:
            row = ledger[cursor]
            cursor += 1
            cash = row["after"]
            if row["action"] == "enter":
                positions.add(row["key"])
            elif row["action"] == "exit":
                positions.remove(row["key"])
            elif row["action"] != "skip":
                return []
        if len(positions) > 2:
            return []
        books = [(k, read.spans(k, wait)) for k in sorted(positions)]
        if any(spans is None for _, spans in books):
            return []
        parts.append((begin-1, end, cash, books))
    return parts


def _intrastep(nodes, windows, grid_lower, due, exits, wait, clock):
    """Keep the conditional ledger and the on-time evidence on separate paths."""
    def proof_at(h):
        return max((r.proof for r in clock if r.start <= h), default=None)

    def late(h):
        proof = proof_at(h)
        return proof is not None and proof > h+wait

    initial = dict(kind="initial", at_ms=None, floor=linked.INITIAL)
    peaks = [initial, initial]
    lower = [grid_lower, 0]
    witnesses = [None, None]
    eligible = proven = bridges = timely = delayed = 0
    if clock is not None and not any(late(n["at_ms"]) for n in nodes):
        lower[1] = grid_lower

    def observe(point, index):
        value, peak = point["equity"], peaks[index]
        if value is not None and peak["floor"]-value > lower[index]:
            lower[index] = peak["floor"]-value
            witnesses[index] = dict(peak=peak, trough=point)
        if point["floor"] > peak["floor"]:
            peaks[index] = point

    def accept(point, length):
        nonlocal proven, timely, delayed
        observe(point, 0)
        if point["equity"] is not None:
            proven += length
        if clock is None:
            return
        h = point["at_ms"]
        proof = proof_at(h)
        point["entry_proof_ms"] = proof
        # No peak or trough from an outcome unavailable by this slice's deadline.
        if proof is not None and proof > h+wait:
            delayed += length
            common = _pending_peak(point, clock, wait, due)
            if common is not None:
                observe(common, 1)
            return
        observe(point, 1)
        if point["equity"] is not None:
            timely += length

    for node in nodes:
        left = node["at_ms"]
        accept(dict(kind="grid", at_ms=left, floor=node["floor"], equity=node["equity"]), 0)
        if left not in windows:
            continue
        right, parts = windows[left]
        eligible += right-left-1
        bridges += any(due[k] < right for _, _, _, books in parts for k, _ in books)
        for start, end, cash, books in parts:
            for length, point in _inside(start, end, cash, books, due, exits, wait):
                accept(point, length)
    info = dict(basis="retrospective_no_entries" if clock is None else "settled_reservations",
                lower=lower[0], witness=witnesses[0], eligible_ms=eligible, proven_ms=proven,
                intervals=len(windows), exit_intervals=bridges)
    if clock is not None:
        info["by_deadline"] = dict(lower=lower[1], witness=witnesses[1], proven_ms=timely,
                                   entry_late_ms=delayed)
    return info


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


def _only_sales(ledger, cursor, right):
    while cursor < len(ledger) and ledger[cursor]["at_ms"] < right:
        if ledger[cursor]["action"] != "exit":
            return False
        cursor += 1
    return True


def _curve(grid, account, read, due, clock=None):
    ledger = account["ledger"]
    if ledger and ledger[-1]["at_ms"] > grid.last_ms:
        return dict(status="posting_after_grid", drawdown=None, nodes=[])
    exits = {r["key"]: r for r in ledger if r["action"] == "exit"}
    held, nodes, windows = set(), [], {}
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
        right = h + grid.step_ms
        if grid.step_ms > 1 and right <= grid.last_ms and hasattr(read, "spans"):
            if clock is not None:
                parts = _reserve_parts(h, right, ledger, cursor, held, cash, read,
                                       grid.wait_ms, clock)
                if parts:
                    windows[h] = right, parts
            elif 1 <= len(held) <= 2 and _only_sales(ledger, cursor, right):
                books = [(k, read.spans(k, grid.wait_ms)) for k in sorted(held)]
                if all(spans is not None for _, spans in books):
                    windows[h] = right, [(h, right, cash, books)]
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
    if windows:
        result["drawdown_scope"] = "grid_nodes"
        result["intrastep"] = _intrastep(nodes, windows, bounds["lower"],
                                            due, exits, grid.wait_ms, clock)
    return result


def _fresh_gap(rows, h, cut):
    """Sufficient evidence of a trade in [h-AGE,h) in a validated gap.

    An increase between exact marks proves existence without needing the
    missing trade's price or number. A successor alone does not suffice.
    """
    seqs = []
    for row in rows:
        if row["received_ms"] > cut:
            continue
        if row["kind"] == "trade":
            if h-tape.AGE <= row["event_ms"] < h:
                return "recent_trade"
        elif h-tape.AGE <= row["through_ms"] <= h:
            seqs.append(row["last_seq"])
    if seqs and max(seqs) > min(seqs):
        return "advanced_marks"
    return None


def _profile(curve):
    """Represent D(x) as max(base, down-x, up+x) on a settled path."""
    if curve["status"] != "gaps":
        return None
    nodes = curve["nodes"]
    holes = [i for i, v in enumerate(nodes) if v["missing"]]
    if len(holes) != 1 or holes[0] == len(nodes)-1:
        return None
    i = holes[0]
    v = nodes[i]
    if len(v["missing"]) != 1 or v["missing"][0]["reason"] != "gap":
        return None
    peak, base = linked.INITIAL, 0
    for node in nodes:
        if node["equity"] is not None:
            peak = max(peak, node["equity"])
            base = max(base, peak-node["equity"])
        else:
            down = peak-v["known"]
    up = v["known"]-min(node["equity"] for node in nodes[i+1:])
    return (v["missing"][0]["key"], v["at_ms"]), (base, down, up)


def _difference(first, second):
    """Extremes of left minus right, conditional on one free integer mark."""
    limit = 2**63-1
    knots = {1, limit}
    for base, down, up in (first, second):
        # base already includes the drop from the earlier peak to the
        # later minimum. The flat segment thus covers [down-base,base-up].
        knots.update(x for x in (down-base, base-up) if 1 < x < limit)

    def value(profile, x):
        base, down, up = profile
        return max(base, down-x, up+x)

    points = [(x, value(first,x)-value(second,x)) for x in sorted(knots)]
    lo = min(d for _,d in points)
    hi = max(d for _,d in points)
    # Opposite slopes can skip zero between consecutive integer prices.
    tie = any(d == 0 for _, d in points)
    for (x,a), (y,b) in zip(points, points[1:]):
        if a*b < 0 and (a*(y-x)) % (b-a) == 0:
            tie = True
    if lo == hi == 0:
        relation = "equal"
    elif lo >= 0:
        relation = "left_greater" if lo else "left_at_least"
    elif hi <= 0:
        relation = "right_greater" if hi else "right_at_least"
    else:
        relation = "both_signs"
    return dict(lower=lo, upper=hi, tie_possible=tie, relation=relation)


def _pairs(profiles, read, wait):
    # Indices refer to accounts in this witness only, in report role order.
    result = []
    for i, a in enumerate(profiles):
        for j in range(i+1, len(profiles)):
            b = profiles[j]
            if a is None or b is None or a[0] != b[0]:
                continue
            key, h = a[0]
            proof, cut = read.fresh(key, h, wait)
            if proof is None:
                continue
            result.append(dict(left=i, right=j, key=key, at_ms=h, cut_ms=cut,
                               evidence=proof, model="one_free_integer_mark",
                               **_difference(a[1], b[1])))
    return result


def annotate(grid, sessions, reports):
    """Attach marks to actual joint witnesses only, including conditional ones."""
    read, due = _reader(sessions)
    for report in reports:
        paths, profiles = {}, {}
        settled = len(reports) == 1 and report.get("status") in ("complete", "partial_ideas")
        for mode in ("shared", "separate"):
            for witness in report[mode] or ():
                for role, (index, account) in enumerate(zip(witness["indices"],
                                                            witness["accounts"], strict=True)):
                    if (role, index) not in paths:
                        paths[role, index] = _curve(grid, account, read, due)
                        if settled:
                            profiles[role, index] = _profile(paths[role, index])
                    account["valuation"] = paths[role, index]
                witness.pop("drawdown_pairs", None)
                if settled:
                    pairings = _pairs([profiles[r, ix] for r, ix in enumerate(witness["indices"])],
                                      read, grid.wait_ms)
                    if pairings:
                        witness["drawdown_pairs"] = pairings


def _pending_joint(grid, clock, decisions, start, due, ledger):
    """Two full paths before the second reservation's answer can be used.

    Only the fixed-cost, all-or-nothing model of the synthetic reserve ledger.
    A third attempt or an exit inside the prefix invalidates this calculation.
    """
    if len(clock) < 2:
        return None
    held, order = sorted(clock, key=lambda r: (r.start, r.key))[:2]
    last = order.proof - grid.wait_ms - 1
    if not (grid.first_ms <= held.start < order.start <= last <= grid.last_ms
            and held.bought and held.proof <= held.start + grid.wait_ms
            and last < min(due[held.key], due[order.key])):
        return None
    if any(start[d["key"]] <= last and d["key"] not in (held.key, order.key)
           for d in decisions):
        return None
    if any(row["at_ms"] <= last and row["action"] == "exit" for row in ledger):
        return None
    if any(type(r.amount) is not int or r.amount <= 0 for r in (held, order)):
        return None
    cash = linked.INITIAL - held.amount
    if cash < order.amount:
        return None

    def track():
        return dict(peak=linked.INITIAL, peak_ms=None, lower=0, witness=None)

    def update(state, h, floor, value):
        if value is not None and state["peak"]-value > state["lower"]:
            state.update(lower=state["peak"]-value, witness=dict(
                peak_ms=state["peak_ms"], peak_floor=state["peak"],
                trough_ms=h, equity=value))
        if floor > state["peak"]:
            state.update(peak=floor, peak_ms=h)

    refused, filled, frame = track(), track(), track()
    covered = 0
    books = [(r.key, r.spans) for r in (held, order)]
    for h, length, marks in _segments(held.start-1, last+1, books, (order.start,)):
        prices = {m["key"]: m["price"] for m in marks}
        base = prices.get(held.key)
        other = prices.get(order.key)
        r = cash + (base if base is not None else 1)
        f = r if h < order.start else r - order.amount + (other if other is not None else 1)
        complete = base is not None and (h < order.start or other is not None)
        update(refused, h, r, r if base is not None else None)
        update(filled, h, f, f if complete else None)
        update(frame, h, min(r, f), max(r, f) if complete else None)
        if complete:
            covered += length
    return dict(model="one_fixed_reserve", key=order.key, amount=order.amount,
                first_ms=held.start, start_ms=order.start, last_ms=last,
                covered_ms=covered, total_ms=last-held.start+1,
                lower=min(refused["lower"], filled["lower"]), frame_lower=frame["lower"],
                refused=refused, filled=filled)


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
            clock = [_Reservation(k, start[k], proofs[k], amounts[k], k in spent,
                                  read.spans(k, grid.wait_ms) or [])
                     for k in sorted(amounts)]
            curve = _curve(grid, settled, read, due, clock)
            account["valuation"] = curve
            if curve["nodes"]:
                bound = _pending_joint(grid, clock, account["decisions"], start,
                                       due, settled["ledger"])
                if bound is not None:
                    curve["pending_joint"] = [bound]
            balances = {p["at_ms"]: p["free_end_ms"] for p in account["cash_checkpoints"]}
            for node in curve["nodes"]:
                h = node["at_ms"]
                pending = {k for k in amounts if start[k] <= h < proofs[k]}
                reserved = sum(amounts[k] for k in pending)
                free = node["cash"]-sum(amounts[k] for k in pending if k in returned)
                require(free>=0, "Overdrawn reserve")
                if h in balances:
                    require(free == balances[h], "Reservation checkpoint disagrees with grid")
                proof = max((proofs[k] for k in amounts if start[k]<=h),default=None)
                late = proof is not None and proof>h+grid.wait_ms
                node.update(free=free,reserved=reserved,entry_proof_ms=proof,
                            entry_after_deadline=late,
                            equity_by_deadline=None if late else node["equity"])
            curve["drawdown_by_deadline"] = (None if any(
                n["entry_after_deadline"] for n in curve["nodes"]) else curve["drawdown"])
