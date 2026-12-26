"""One closed fixture minute. Trust an independent final count per instrument.

Sequence numbers are consecutive per (source, symbol, epoch), ordered by
nondecreasing event time. A single epoch must cover the minute. No inference
about real feeds, no partial-volume admission or receiver-generated counts.
"""
from dataclasses import dataclass, asdict

from costs import require
from memory import as_bytes

MINUTE = 60_000


@dataclass(frozen=True)
class Minute:
    source: str
    reject_below: int
    max_age_ms: int
    end_ms: int
    epoch: str


def _name(x):
    return type(x) is str and x.strip() == x and bool(x)


def _uint(x):
    return type(x) is int and 0 <= x < 2**63


def definition(rule):
    require(type(rule) is Minute and _name(rule.source) and _name(rule.epoch)
            and _uint(rule.reject_below) and _uint(rule.max_age_ms)
            and _uint(rule.end_ms) and rule.end_ms >= MINUTE
            and rule.end_ms % MINUTE == 0, "Bad minute contract")
    return dict(version="fixture-m1-count-v1", **asdict(rule))


def _measure(rule, rows, at, *, trace=None):
    lo, hi = rule.end_ms - MINUTE, rule.end_ms
    trades = {}
    count = known = None
    common = {"source", "symbol", "epoch", "kind", "got_ms"}
    for m in rows:
        got = m["got_ms"]
        require(m.get("source") == rule.source and m.get("epoch") == rule.epoch,
                "Wrong feed or unlinked restart")
        if m.get("kind") == "count":
            require(set(m) == common | {"end_ms", "count"} and _uint(m["end_ms"])
                    and m["end_ms"] == hi and hi <= got and _uint(m["count"])
                    and count in (None, m["count"]), "Inconsistent final count")
            count = m["count"]
            known = got if known is None else min(known, got)
        else:
            require(m.get("kind") == "trade"
                    and set(m) == common | {"seq", "event_ms", "price", "qty"}
                    and all(_uint(m[k]) and m[k] > 0 for k in ("seq","price","qty"))
                    and _uint(m["event_ms"]) and m["event_ms"] <= got, "Bad trade")
            key = m["seq"]
            trade = (m["event_ms"], m["price"], m["qty"])
            old, first = trades.get(key, (trade, got))
            require(old == trade, "Changed trade")
            trades[key] = (trade, min(got, first))

    # Include boundary witnesses in consistency checks, never in the sum.
    seq = sorted(trades)
    require(all(trades[i][0][0] <= trades[j][0][0] for i,j in zip(seq, seq[1:])),
            "Time reversal")
    inside = [i for i in seq if lo <= trades[i][0][0] < hi]
    if count is None:
        return dict(status="no_data", reason="missing_count")
    if inside:
        require(inside[-1] - inside[0] + 1 <= count, "Count contradicts sequence")
    before = [i for i in seq if trades[i][0][0] < lo]
    after = [i for i in seq if trades[i][0][0] >= hi]
    if after:
        require(after[0] - (before[-1] if before else 0) - 1 >= count,
                "Count exceeds available sequence space")
    if len(inside) < count:
        return dict(status="no_data", reason="missing_trades")
    if at - hi > rule.max_age_ms:
        return dict(status="no_data", reason="stale")
    if trace is not None:
        # Exactly the same sequence as turnover. Event time is nondecreasing
        # by sequence and equal timestamps retain the source order.
        for i in inside:
            event,price,qty = trades[i][0]
            trace.append((event-lo,i,price,qty))
    return dict(status="complete", event_ms=hi, count=count,
                available_ms=max([known] + [trades[i][1] for i in inside]),
                value=sum(trades[i][0][1] * trades[i][0][2] for i in inside))


def select(rule, snapshot, at, symbols, messages, label):
    """Freeze only the received prefix. Derive every decision anew on replay."""
    policy = definition(rule)
    require(_name(snapshot) and _uint(at) and rule.end_ms <= at < rule.end_ms + MINUTE,
            "Expected the latest closed minute")
    symbols = tuple(symbols)
    require(symbols and all(map(_name, symbols)) and len(set(symbols)) == len(symbols),
            "Invalid roster")
    groups = {s: [] for s in symbols}
    prefix = []
    for m in messages:
        require(type(m) is dict and _uint(m.get("got_ms")), "Missing receive clock")
        if m["got_ms"] > at:
            continue
        require(_name(m.get("symbol")) and m["symbol"] in groups, "Unexpected instrument")
        groups[m["symbol"]].append(m)
        prefix.append(m)
    candidates, rejected, unresolved, measured = [], {}, {}, {}
    for s, rows in groups.items():
        try:
            result = _measure(rule, rows, at)
        except ValueError as exc:
            result = dict(status="invalid_evidence", reason=str(exc))
        measured[s] = result
        if result["status"] != "complete":
            unresolved[s] = result["status"]
        elif result["value"] < rule.reject_below:
            rejected[s] = label
        else:
            candidates.append(s)
    proof = as_bytes(dict(rule=policy, snapshot=snapshot, at_ms=at,
                          messages=prefix, measured=measured))
    return dict(candidates=candidates, rejected=rejected, unresolved=unresolved,
                measured=measured, proof=proof)


def reconcile(rows):
    """Check simultaneous feasibility of confirmed minutes before any release.

    Compare sequence identities, not just sums. A gap can hide trades only
    when at least one intervening minute is outside the verified sample.
    Never use later messages to fill an older snapshot.
    """
    streams = {}
    for row in rows:
        proof = row.get("selection", {})
        messages = proof.pop("_minute_prefix", None)
        if messages is None or row["status"] == "filter_blocked":
            continue
        policy = proof["rule"]
        end = policy["end_ms"]
        for symbol, result in proof["selected"].items():
            key = (policy["source"], policy["epoch"], symbol)
            minutes, trades = streams.setdefault(key, ({}, {}))
            claim = (result["count"], result["value"], result["available_ms"])
            require(minutes.setdefault(end, claim) == claim, "Inconsistent minute replay")
        for m in messages:
            if m["kind"] != "trade":
                continue
            key = (policy["source"], policy["epoch"], m["symbol"])
            trades = streams[key][1]
            fact = (m["event_ms"], m["price"], m["qty"])
            require(trades.setdefault(m["seq"], fact) == fact, "Reused trade sequence")

    for minutes, trades in streams.values():
        totals = dict.fromkeys(minutes, 0)
        for t, _, _ in trades.values():
            end = (t // MINUTE + 1) * MINUTE
            if end in totals:
                totals[end] += 1
        require(all(totals[end] == claim[0] for end, claim in minutes.items()),
                "Trade contradicts a complete minute")
        # Maximal runs allow a constant-time check even for huge sequence gaps.
        starts = {}
        for end in sorted(minutes):
            starts[end] = starts.get(end-MINUTE, end-MINUTE)
        last_t = last_n = None
        for n in sorted(trades):
            t = trades[n][0]
            if last_t is not None:
                require(last_t <= t, "Cross-window time reversal")
                end = (t // MINUTE + 1) * MINUTE
                if end in starts and starts[end] <= last_t:
                    require(n == last_n + 1, "Missing trade between complete minutes")
            last_t, last_n = t, n


def observations(rows):
    """Index reconciled checks, never infer independence or join different feeds.

    A listing-minute is a coverage coordinate. Its witnesses can belong to
    unrelated streams, even when trade counts and turnover agree.
    """
    groups = {}
    planned = 0
    excluded = {}
    for row in rows:
        if "m1_end_ms" not in row:
            continue
        size = len(row["symbols"])
        planned += size
        status = row["status"]
        if status not in ("empty", "no_signal", "decided", "missing_decisions"):
            # reconcile() skips the entire blocked snapshot, including any
            # locally confirmed symbols. Keep the scheduled denominator.
            excluded[status] = excluded.get(status, 0) + size
            continue
        proof = row["selection"]
        rule = proof["rule"]
        end = row["m1_end_ms"]
        require(rule["version"] == "fixture-m1-count-v1" and rule["end_ms"] == end
                and set(proof["selected"]) == set(row["symbols"]), "Wrong M1 coverage")
        for uid, result in proof["selected"].items():
            require(proof["classes"][uid] == "confirmed" and result["status"] == "complete",
                    "Unconfirmed M1 witness")
            groups.setdefault((end, uid), []).append(dict(
                snapshot=row["snapshot"], head=proof["head"], source=rule["source"],
                epoch=rule["epoch"], count=result["count"], value=result["value"],
                available_ms=result["available_ms"], reject_below=rule["reject_below"],
                rejected=uid in row["rejected"]))
    if not planned:
        return None

    index = []
    checks = stream_minutes = 0
    for (end, uid), refs in sorted(groups.items()):
        streams = len({(r["source"], r["epoch"]) for r in refs})
        checks += len(refs)
        stream_minutes += streams
        index.append(dict(uid=uid, end_ms=end, refs=refs,
                          unverified_identity=streams > 1,
                          conflicting_totals=len({(r["count"], r["value"]) for r in refs}) > 1))
    require(checks + sum(excluded.values()) == planned, "Unbalanced M1 coverage")
    return dict(planned=planned, checks=checks, excluded=excluded, listing_minutes=len(index),
                distinct_ends=len({end for end, _ in groups}), stream_minutes=stream_minutes,
                repeat_checks=checks-stream_minutes,
                unresolved_minutes=sum(item["unverified_identity"] for item in index),
                index=index)
