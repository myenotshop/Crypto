"""HQ-ENOT-01. Synthetic long-only cash replay, one unit per candidate.

Prices and fees are integer minor units. No order placement. A snapshot has
BRAIN fixture shape. Settlement times mean funds available, not candle open.
"""
from collections import defaultdict
from copy import deepcopy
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
    resolution_ms: int = 1
    # When two snapshots share a bucket, flight order must be supplied.
    sequence: int | None = None


@dataclass(frozen=True)
class Exit:
    key: tuple  # (snapshot id, symbol)
    available_ms: int
    price: int
    fee: int
    resolution_ms: int = 1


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


def _timeline(batches, exits):
    entries, releases = defaultdict(dict), defaultdict(list)
    decisions, closed, snapshots = {}, set(), set()
    order = defaultdict(dict)
    resolution = None
    for batch in batches:
        proposals = select(batch)
        t = batch.decision_ms
        step = integer(batch.resolution_ms, 1)
        if (resolution is not None and resolution != step) or t % step:
            raise ValueError("Mixed or unaligned time resolution")
        resolution = step
        sid = batch.snapshot["id"]
        if sid in snapshots:
            raise ValueError("Repeated snapshot")
        snapshots.add(sid)
        seq = batch.sequence
        if seq is not None:
            integer(seq)
        if order[t] and (seq is None or None in order[t].values() or seq in order[t].values()):
            raise ValueError("Need explicit snapshot sequence")
        order[t][sid] = seq
        for key, (issue, price, score) in proposals.items():
            decisions[key] = t
            entries[t][key] = issue, price, score, batch.entry_fee
    if not decisions:
        raise ValueError("No proposals")
    for x in exits:
        if x.key in closed or x.key not in decisions:
            raise ValueError("Duplicate or unknown exit")
        integer(x.available_ms, decisions[x.key] + 1)
        if integer(x.resolution_ms, 1) != resolution or x.available_ms % resolution:
            raise ValueError("Mixed or unaligned time resolution")
        integer(x.fee)
        integer(x.price, max(1, x.fee))
        closed.add(x.key)
        releases[x.available_ms].append(x)

    for t in sorted(entries.keys() | releases.keys()):
        rows = entries[t]
        keys = sorted(rows, key=lambda k: (order[t][k[0]], rows[k][0] is not None,
                                            -(rows[k][2] or 0), k))
        yield t, [(k, rows[k]) for k in keys], sorted(releases[t], key=lambda x:x.key)


class _Account:
    def __init__(self, initial):
        self.initial = self.cash = integer(initial)
        self.held = {}
        self.ledger = []
        self.incomplete = False
        self.gross = self.fees = 0

    def record(self, t, action, key, before, fee=0, pnl=None, reason=None):
        locked = sum(price for price, _ in self.held.values())
        if self.cash < 0 or self.cash + locked != self.initial + self.gross - self.fees:
            raise ArithmeticError("Unbalanced ledger")
        self.ledger.append(dict(at_ms=t, key=key, action=action, before=before,
                                after=self.cash, locked=locked, fee=fee, net=pnl, reason=reason))

    def apply(self, t, rows, sales, slots):
        groups = defaultdict(list)
        for x, slot in zip(sales, slots, strict=True):
            groups[slot].append(x)
        for i in range(len(rows)+1):
            for x in groups[i]:
                before = self.cash
                cost, paid = self.held.pop(x.key)
                self.gross += x.price - cost
                self.fees += x.fee
                self.cash += x.price - x.fee
                self.record(t,"exit",x.key,before,x.fee,x.price-cost-paid-x.fee)
            if i == len(rows):
                break
            key,(issue,price,_,fee) = rows[i]
            before = self.cash
            if issue:
                self.incomplete = True
                self.record(t,"unknown",key,before,reason=issue)
            elif price + fee > self.cash:
                self.record(t,"skip",key,before,pnl=0,reason="capital")
            else:
                self.cash -= price + fee
                self.fees += fee
                self.held[key] = price,fee
                self.record(t,"enter",key,before,fee)

    def result(self):
        return dict(ledger=self.ledger, cash=self.cash, open_keys=sorted(self.held),
                    fees=self.fees, gross_closed=self.gross,
                    net=None if self.held or self.incomplete else self.cash-self.initial)


def replay(initial, batches, exits, *, release_first):
    """One explicit convention for controls. For bounds use compare."""
    if type(release_first) not in (bool, frozenset):
        raise ValueError("Ordering required")
    account = _Account(initial)
    for t, rows, exits_at_t in _timeline(batches, exits):
        first = release_first if type(release_first) is bool else t in release_first
        sales = [x for x in exits_at_t if x.key in account.held]
        account.apply(t, rows, sales, [0 if first else len(rows)]*len(sales))
    return account.result()


MAX_TIES = 8
MAX_PATHS = 4096


def compare(initial, batches, exits):
    """All distinct placements of held exits between fixed entry decisions.

    Exits in the same gap commute. Skipped positions generate no release.
    Fail before publishing any partial range if the search exceeds its limit.
    """
    frontier = [_Account(initial)]
    ties = []
    for t, rows, exits_at_t in _timeline(batches, exits):
        if rows and exits_at_t:
            ties.append(t)
            if len(ties) > MAX_TIES:
                raise ValueError(f"More than {MAX_TIES} potential ties: supply finer execution times")
        following = []
        for account in frontier:
            sales = [x for x in exits_at_t if x.key in account.held]
            if not rows or not sales:
                account.apply(t, rows, sales, [0]*len(sales))
                following.append(account)
                continue
            count = 1
            for _ in sales:
                count *= len(rows)+1
                if count+len(following) > MAX_PATHS:
                    raise ValueError("Too many paths: supply finer execution times")
            for slots in product(range(len(rows),-1,-1), repeat=len(sales)):
                child = deepcopy(account)
                child.apply(t, rows, sales, slots)
                following.append(child)
        if len(following) > MAX_PATHS:
            raise ValueError("Too many paths: supply finer execution times")
        frontier = following

    runs = [account.result() for account in frontier]
    paths = {tuple((r["key"],r["action"],r["reason"]) for r in a["ledger"]
                   if r["action"]!="exit") for a in runs}
    totals = {a["net"] for a in runs}
    sensitive = len(paths)>1 or len(totals)>1
    status = "incomplete" if None in totals else "order_sensitive" if sensitive else "same_in_all_runs"
    scenarios = [dict(net=a["net"], fees=a["fees"],
                      entered=[r["key"] for r in a["ledger"] if r["action"]=="enter"])
                 for a in runs]
    return dict(entry_first=runs[0], exit_first=runs[-1], status=status,
                tie_ms=ties, scenarios=scenarios, runs=runs)


def replay_atomic(initial, batches, exits, prior):
    """Replay selected purchases with explicit credits before each atomic batch.

    The caller has already allocated reserves. Never move a tied sale inside
    a batch to make an otherwise unaffordable allocation fit.
    """
    account = _Account(initial)
    for t, rows, exits_at_t in _timeline(batches, exits):
        sales = [x for x in exits_at_t if x.key in account.held]
        slots = [0 if x.key in prior.get(t, ()) else len(rows) for x in sales]
        account.apply(t, rows, sales, slots)
    return account.result()
