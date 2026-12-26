"""One synthetic trade stream per symbol. No venue or execution assumptions.

Within each stream, trades are immutable, consecutively numbered from 0
and nondecreasing in event time. A mark names the EXACT last sequence
strictly before through_ms. Receipt times belong to a synchronized reader.
These guarantees are inputs to the simulation, not inferred from silence.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from costs import require

SOURCE = "synthetic_tape_before"
AGE = 2000
HORIZON = 60000
COMMON = {"kind", "stream", "received_ms"}
TRADE = COMMON | {"seq", "event_ms", "price"}
MARK = COMMON | {"last_seq", "through_ms"}


def _int(x, low=1):
    return type(x) is int and low <= x < 2**63


def contract(d, wait_ms, candidates):
    require(_int(d) and _int(wait_ms, 0) and _int(d + HORIZON + wait_ms),
            "Need an explicit nonnegative tape wait")
    # The producer promises all deliveries, including repeats, in this
    # closed receiver-time window. Older evidence is optional.
    return dict(from_ms=d + HORIZON - AGE, cut_ms=d + HORIZON + wait_ms, age_ms=AGE,
                streams={c["symbol"]: "synthetic/trade/v1/" + c["symbol"] for c in candidates})


def _no(reason, known=None):
    return None, None, reason, known


def read(h, cut, stream, messages):
    """The first proof time is the later receipt of the price and its boundary."""
    return _read(h, cut, stream, messages)[:3]


def _read(h, cut, stream, messages):
    """Fourth field dates evidence, never credit. Reject malformed windows."""
    if type(messages) is not list:
        return _no("bad_fields")
    trades, marks = {}, {}
    for row in messages:
        if type(row) is not dict or not _int(row.get("received_ms")):
            return _no("bad_fields")
        got = row["received_ms"]
        if got > cut:
            continue
        if row.get("stream") != stream:
            return _no("bad_stream")
        if row.get("kind") == "trade" and row.keys() == TRADE:
            seq, event, price = row["seq"], row["event_ms"], row["price"]
            if not _int(price):
                return _no("bad_fields")
            table, key, value = trades, seq, (event, price)
        elif row.get("kind") == "mark" and row.keys() == MARK:
            seq, event = row["last_seq"], row["through_ms"]
            table, key, value = marks, event, seq
        else:
            return _no("bad_fields")
        if not _int(seq, 0) or not _int(event):
            return _no("bad_fields")
        if table is marks and event == 1:
            # A positive timestamp cannot precede the first possible millisecond.
            return _no("conflict")
        if got < event:
            return _no("clock")
        if key in table:
            previous, first = table[key]
            if value != previous:
                return _no("conflict")
            got = min(got, first)
        table[key] = value, got

    numbers = sorted(trades)
    events = [trades[n][0][0] for n in numbers]
    if any(a > b for a, b in zip(events, events[1:])):
        return _no("disorder")
    # Exact marks must partition observed trades identically by time and number.
    previous = -1
    for edge in sorted(marks):
        last, _ = marks[edge]
        if last < previous or bisect_left(events, edge) != bisect_left(numbers, last + 1):
            return _no("conflict")
        previous = last

    i = bisect_left(events, h)
    if i == len(events) and not any(edge >= h for edge in marks):
        return _no("no_boundary", cut)
    if not i:
        # A trade numbered zero at or beyond h excludes ANY earlier trade.
        # Otherwise even a missing last trade can still arrive at the cutoff.
        return _no("gap", trades[0][1] if 0 in trades else cut)
    n = numbers[i - 1]
    (event, price), got = trades[n]
    proof = [arrival for edge, (last, arrival) in marks.items() if edge >= h and last == n]
    if n + 1 in trades:
        proof.append(trades[n + 1][1])
    if not proof:
        return _no("gap", cut)
    known = max(got, min(proof))
    if h - event > AGE:
        return _no("stale", known)
    return price, known, None, known


def decision_evidence(h, cut, stream, messages, decision_ms):
    """Retrospective explanation for a single complete, verified tape window.

    Only strictly_before is safe without an ordering inside the decision ms.
    Pending concerns the exact tape outcome, not whether cash can be spent.
    """
    _, _, reason, known = _read(h, cut, stream, messages)
    require(known is not None, "Invalid tape evidence for decision")
    final = reason or "price"
    timing = ("before" if known < decision_ms else
              "same_ms" if known == decision_ms else "after")
    return dict(through_ms=h, cut_ms=cut, decision_ms=decision_ms,
                known_ms=known, known_at_decision=timing, final=final,
                strictly_before=final if known < decision_ms else "pending",
                through_decision_ms=final if known <= decision_ms else "pending")


def resolve(plan, evidence):
    cfg = plan["tape"]
    snapshot = plan["source"][1]["id"]
    h = plan["input"]["decision_ms"] + HORIZON
    require(type(evidence) is dict and set(evidence) == {"snapshot", "messages"}
            and evidence["snapshot"] == snapshot and type(evidence["messages"]) is dict
            and evidence["messages"].keys() <= cfg["streams"].keys(), "Expected tape batch")
    prices, times, reasons = {}, {}, {}
    for symbol, stream in cfg["streams"].items():
        rows = evidence["messages"].get(symbol, [])
        prices[symbol], times[symbol], reasons[symbol] = read(h, cfg["cut_ms"], stream, rows)
    return dict(snapshot=snapshot, through_ms=h, prices=prices, received_ms=times), reasons


def verify_group(portions):
    """Reject inconsistent receiver windows before computing any account.

    Every window must be complete for its stream even on a pass or a wait.
    This test cannot detect a delivery that is missing from every window.
    Neither the union nor any later proof contributes to a local price.
    """
    streams = defaultdict(list)
    valid = {None, "no_boundary", "gap", "stale"}
    for stream, start, cut, rows in portions:
        reason = read(cut, cut, stream, rows)[2]
        require(reason in valid, f"Broken tape portion ({reason}): {stream}")
        counts = Counter(tuple(sorted(row.items())) for row in rows if row["received_ms"] <= cut)
        visible = sum(start <= row["received_ms"] <= cut for row in rows)
        streams[stream].append((start, cut, counts, visible))

    for stream, windows in streams.items():
        # Maximum multiplicity is the smallest common receiver log. A known
        # delivery outside a mandatory window may still constrain another one.
        union = Counter()
        for _, _, counts, _ in windows:
            for row, n in counts.items():
                union[row] = max(union[row], n)
        reason = read(1, 2**63 - 1, stream, [dict(row) for row in union])[2]
        require(reason in valid, f"Incompatible tape content ({reason}): {stream}")
        times = sorted(dict(row)["received_ms"] for row in union.elements())
        for start, cut, _, visible in windows:
            # Each window is already a submultiset. Equal sizes on the
            # intersection imply equal contents, without pairwise scans.
            expected = bisect_right(times, cut) - bisect_left(times, start)
            require(visible == expected,
                    f"Incompatible tape receipts: {stream} [{start}, {cut}]")
