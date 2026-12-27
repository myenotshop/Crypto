"""Offline paper comparison. Rates and costs are fractions of entry notional."""
from dataclasses import dataclass
from math import isfinite


def number(x):
    if type(x) not in (int, float) or not isfinite(x):
        raise ValueError("Expected finite number")
    return x


@dataclass(frozen=True, order=True)
class Event:
    symbol: str
    settlement_ms: int

    def __post_init__(self):
        if (not isinstance(self.symbol, str) or not self.symbol.strip()
                or type(self.settlement_ms) is not int or self.settlement_ms <= 0):
            raise ValueError("Bad event")


@dataclass(frozen=True)
class Forecast:
    event: Event
    received_ms: int
    rate: float
    source: str  # archived exchange snapshot or reconstruction, never realized rate


def freeze(candidates, forecasts, lead_ms, source, threshold):
    """Record every candidate at one decision clock before looking at outcomes."""
    if type(lead_ms) is not int or lead_ms <= 0 or source not in ("snapshot", "model"):
        raise ValueError("Invalid clock or forecast source")
    number(threshold)
    roster = tuple(candidates)
    if not roster or len(set(roster)) != len(roster):
        raise ValueError("Empty or duplicate roster")
    latest = dict.fromkeys(roster)
    seen = {}
    for f in forecasts:
        if f.event not in latest or f.source != source or type(f.received_ms) is not int:
            raise ValueError("Unexpected event, source or time")
        if f.received_ms > f.event.settlement_ms - lead_ms:
            continue
        key = f.event, f.received_ms
        if seen.setdefault(key, number(f.rate)) != f.rate:
            raise ValueError("Conflicting forecast")
        old = latest[f.event]
        if old is None or f.received_ms > old.received_ms:
            latest[f.event] = f
    return tuple((event, f, "unknown" if f is None else
                  "included" if f.rate <= threshold else "outside")
                 for event, f in latest.items())


@dataclass(frozen=True)
class Leg:
    entry_ms: int
    exit_ms: int
    entry_price: float
    gross: float
    costs: float


@dataclass(frozen=True)
class Payment:
    at_ms: int
    rate: float
    mark: float | None


def long_net(leg, payments, covered_until_ms):
    """Caller certifies complete payment history over the lifetime of the leg."""
    if not all(type(t) is int for t in (leg.entry_ms, leg.exit_ms, covered_until_ms)):
        raise ValueError("Invalid timestamp")
    if (leg.entry_ms >= leg.exit_ms or leg.exit_ms > covered_until_ms
            or number(leg.entry_price) <= 0 or number(leg.costs) < 0):
        raise ValueError("Invalid leg or incomplete schedule")
    net = number(leg.gross) - leg.costs
    seen = set()
    for p in payments:
        if type(p.at_ms) is not int or p.at_ms in seen:
            raise ValueError("Duplicate or invalid settlement")
        seen.add(p.at_ms)
        if p.at_ms in (leg.entry_ms, leg.exit_ms):
            raise ValueError("Unknown fill order at settlement")
        if leg.entry_ms < p.at_ms < leg.exit_ms:
            if number(p.mark) <= 0:
                raise ValueError("Missing mark")
            net -= number(p.rate) * p.mark / leg.entry_price
    return number(net)


@dataclass(frozen=True)
class Result:
    event: Event
    net: float | None
    skip_reason: str = ""


def paired(roster, left, right):
    """One verified result per event per arm. Only a documented skip costs zero."""
    keys = tuple(roster)
    if not keys or len(set(keys)) != len(keys):
        raise ValueError("Empty or duplicate roster")

    def index(rows):
        values = {}
        for row in rows:
            if row.event in values:
                raise ValueError("Duplicate outcome")
            if not isinstance(row.skip_reason, str) or bool(row.skip_reason.strip()) != (row.net is None):
                raise ValueError("Unexplained absence or inconsistent skip")
            values[row.event] = 0.0 if row.net is None else number(row.net)
        if set(values) != set(keys):
            raise ValueError("Cohort mismatch")
        return values

    a, b = index(left), index(right)
    return tuple((key, a[key], b[key], b[key] - a[key]) for key in keys)
