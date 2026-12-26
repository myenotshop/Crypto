"""Synthetic trade closes only. The interval is [D, D+60000), in UTC ms.

A nonempty minute proves age <= 60s, never a stricter freshness limit.
The producer must attest finality and receipt times. A close is not a fill.
"""
from costs import require

MINUTE = 60_000
SOURCE = "synthetic_m1_before"
FIELDS = frozenset(("symbol", "market", "price_type", "open_ms", "close_ms",
                    "closed", "trades", "close", "received_ms"))


def _positive(value):
    return type(value) is int and 0 < value < 2**63


def preflight(decision_ms, max_age_ms=MINUTE):
    require(_positive(decision_ms) and decision_ms % MINUTE == 0
            and _positive(decision_ms + MINUTE), "M1 requires a minute boundary")
    require(_positive(max_age_ms) and max_age_ms >= MINUTE, "M1 cannot prove freshness")


def _read(rows, end):
    if not rows:
        return None, None, "missing_candle"
    if len(rows) != 1:
        return None, None, "ambiguous_candle"
    b = rows[0]
    if set(b) != FIELDS:
        return None, None, "bad_fields"
    if not _positive(b["close_ms"]) or b["close_ms"] != end - 1:
        return None, None, "bad_interval"
    if b["closed"] is not True or not _positive(b["received_ms"]) or b["received_ms"] < end:
        return None, None, "not_closed"
    if not _positive(b["trades"]):
        return None, None, "no_trades"
    if not _positive(b["close"]):
        return None, None, "bad_price"
    return b["close"], b["received_ms"], None


def resolve(plan, evidence):
    """Recompute prices and explicit refusals from the externally pinned batch."""
    d = plan["input"]["decision_ms"]
    preflight(d)
    end = d + MINUTE
    snapshot = plan["source"][1]["id"]
    require(type(evidence) is dict and set(evidence) == {"snapshot", "bars"}
            and evidence["snapshot"] == snapshot and type(evidence["bars"]) is list,
            "Expected M1 batch for this snapshot")
    by_symbol = {x["symbol"]: [] for x in plan["input"]["candidates"]}
    malformed = False
    for b in evidence["bars"]:
        if (type(b) is not dict or not _positive(b.get("open_ms"))
                or not all(type(b.get(k)) is str and b[k] for k in ("symbol", "market", "price_type"))):
            # A row without an identity could be a conflicting correction.
            malformed = True
            break
        if (b["market"] == "synthetic" and b["price_type"] == "trade"
                and b["open_ms"] == d and b["symbol"] in by_symbol):
            by_symbol[b["symbol"]].append(b)
    prices, times, reasons = {}, {}, {}
    for symbol, hits in by_symbol.items():
        prices[symbol], times[symbol], reasons[symbol] = (
            (None, None, "bad_identity") if malformed else _read(hits, end))
    return dict(snapshot=snapshot, through_ms=end, prices=prices, received_ms=times), reasons
