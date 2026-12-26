"""HQ-ENOT-01. Synthetic long-only cash replay, one unit per candidate.

Prices and fees are integer minor units. No order placement. A snapshot has
BRAIN fixture shape. Settlement times mean funds available, not candle open.
"""
from collections import defaultdict
from dataclasses import dataclass
from itertools import product
import json

from panel import packet, _usable


@dataclass(frozen=True)
class Batch:
    snapshot: dict
    decision_ms: int
    price_limit_ms: int
    oi_limit_ms: int
    entry_fee: int
    # Only gaps known before the selection. Later reviews must not rewrite it.
    revoked: frozenset = frozenset()


@dataclass(frozen=True)
class Exit:
    key: tuple  # (snapshot id, symbol)
    available_ms: int
    price: int
    fee: int


def integer(x, low=0):
    if type(x) is not int or x < low:
        raise ValueError("Invalid integer amount or time")
    return x


def select(batch):
    """Rank by observable OI solely to test contention. No exit data here."""
    snap = batch.snapshot
    if (snap.get("mode") != "fixture" or type(snap.get("id")) is not str
            or not snap["id"].strip()):
        raise ValueError("Only labelled synthetic snapshots")
    integer(batch.decision_ms, integer(snap["at_ms"], 1))
    integer(batch.entry_fee)
    limits = {"price": integer(batch.price_limit_ms, 1), "oi": integer(batch.oi_limit_ms, 1)}
    rows = {}
    for candidate in snap["candidates"]:
        symbol = candidate["symbol"]
        if type(symbol) is not str or not symbol.strip():
            raise ValueError("Missing symbol")
        key = (snap["id"], symbol)
        data = json.loads(packet(snap, symbol, tuple(limits), limits=limits,
                                 decision_ms=batch.decision_ms))["inputs"]
        issue = "revoked" if symbol in batch.revoked else None
        for name in limits:
            if data[name] is None:
                # Diagnose a masked field without restoring its value to selection.
                raw = candidate["inputs"].get(name) or {}
                times = [raw.get(k) for k in ("event_ms","available_ms","verified_ms")]
                known = _usable(name, raw.get("value"), times, snap["at_ms"],
                                batch.decision_ms, None)
                issue = issue or name + ("_stale" if known else "_unavailable")
        if issue:
            rows[key] = (issue, None, None)
        else:
            rows[key] = (None, integer(data["price"]["value"], 1), data["oi"]["value"])
    if not rows or not batch.revoked <= {key[1] for key in rows}:
        raise ValueError("Missing candidates")
    return rows


def replay(initial, batches, exits, *, release_first):
    """Replay the same entry proposals under one explicit tie convention.

    Every timestamp is processed once. Skipped candidates never free cash.
    Missing exit means still held, not a zero return. No mark-to-market.
    """
    cash = integer(initial)
    if type(release_first) not in (bool, frozenset):
        raise ValueError("Ordering required")
    entries, releases = defaultdict(dict), defaultdict(list)
    decisions, closed, held = {}, set(), {}
    ledger = []
    incomplete = False
    gross = fees = 0
    snapshots = set()
    for batch in batches:
        proposals = select(batch)
        sid = batch.snapshot["id"]
        if sid in snapshots:
            raise ValueError("Repeated snapshot")
        snapshots.add(sid)
        for key, (issue, price, score) in proposals.items():
            decisions[key] = batch.decision_ms
            entries[batch.decision_ms][key] = issue, price, score, batch.entry_fee
    if not decisions:
        raise ValueError("No proposals")
    for x in exits:
        if x.key in closed or x.key not in decisions:
            raise ValueError("Duplicate or unknown exit")
        integer(x.available_ms, decisions[x.key] + 1)
        integer(x.fee)
        integer(x.price, max(1, x.fee))
        closed.add(x.key)
        releases[x.available_ms].append(x)

    def record(action, key, before, fee=0, pnl=None, reason=None):
        locked = sum(price for price, _ in held.values())
        if cash < 0 or cash + locked != initial + gross - fees:
            raise ArithmeticError("Unbalanced ledger")
        ledger.append(dict(at_ms=t, key=key, action=action, before=before,
                           after=cash, locked=locked, fee=fee, net=pnl, reason=reason))

    for t in sorted(entries.keys() | releases.keys()):
        first = release_first if type(release_first) is bool else t in release_first
        for release in (first, not first):
            if release:
                for x in sorted(releases[t], key=lambda item: item.key):
                    if x.key not in held:
                        continue
                    before = cash
                    cost, paid = held.pop(x.key)
                    gross += x.price - cost
                    fees += x.fee
                    cash += x.price - x.fee
                    record("exit", x.key, before, x.fee, x.price-cost-paid-x.fee)
            else:
                # Eligible first, descending OI, then a stable id and symbol.
                for key in sorted(entries[t], key=lambda k: (
                        entries[t][k][0] is not None, -(entries[t][k][2] or 0), k)):
                    issue, price, score, fee = entries[t][key]
                    before = cash
                    if issue:
                        incomplete = True
                        record("unknown", key, before, reason=issue)
                    elif price + fee > cash:
                        record("skip", key, before, pnl=0, reason="capital")
                    else:
                        cash -= price + fee
                        fees += fee
                        held[key] = price, fee
                        record("enter", key, before, fee)
    return dict(ledger=ledger, cash=cash, open_keys=sorted(held), fees=fees,
                gross_closed=gross, net=None if held or incomplete else cash-initial)


def compare(initial, batches, exits):
    batches, exits = tuple(batches), tuple(exits)
    # One atomic decision batch and one release batch per millisecond.
    # Uniform orders are not bounds if different ties resolve differently.
    ties = sorted({b.decision_ms for b in batches} & {x.available_ms for x in exits})
    if len(ties) > 8:
        raise ValueError("More than 8 potential ties: supply finer execution times")

    def path(result):
        return [(r["key"], r["action"], r["reason"]) for r in result["ledger"]
                if r["action"] != "exit"]

    scenarios = []
    sensitive = incomplete = False
    for flags in product((False, True), repeat=len(ties)):
        early = [t for t, flag in zip(ties, flags) if flag]
        run = replay(initial, batches, exits, release_first=frozenset(early))
        if not scenarios:
            before = run
        sensitive |= path(run) != path(before) or run["net"] != before["net"]
        incomplete |= run["net"] is None
        scenarios.append(dict(release_first_ms=early, net=run["net"], fees=run["fees"]))
    status = "incomplete" if incomplete else "order_sensitive" if sensitive else "same_in_all_runs"
    return dict(entry_first=before, exit_first=run, status=status,
                tie_ms=ties, scenarios=scenarios)
