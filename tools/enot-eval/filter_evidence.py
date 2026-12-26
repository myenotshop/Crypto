"""Replay a single synthetic volume filter. No market thresholds or live data."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path

from costs import require
from memory import as_bytes
import trial
import m1_turnover as m1

LABEL = "объём ниже порога"
CLASSES = ("confirmed", "refuted", "no_data", "after_decision", "invalid_evidence", "unproven")


@dataclass(frozen=True)
class Rule:
    source: str
    reject_below: int
    max_age_ms: int


def _uint(n):
    return type(n) is int and n >= 0


def definition(rule):
    if type(rule) is m1.Minute:
        return m1.definition(rule)
    require(type(rule) is Rule and type(rule.source) is str and rule.source.strip()
            and rule.source == rule.source.strip() and _uint(rule.reject_below)
            and _uint(rule.max_age_ms), "Invalid volume rule")
    return dict(version="fixture-volume-v1", **asdict(rule))


def encode(rule, snapshot, at_ms, observations, used):
    """Attach the digest of these exact bytes to the snapshot before db.add."""
    return as_bytes(dict(rule=definition(rule), snapshot=snapshot, at_ms=at_ms,
                         observations=observations, used=used))


def _observations(rows, symbols, rule):
    require(type(rows) is list, "Missing observations")
    index = {}
    for r in rows:
        require(type(r) is dict and set(r) ==
                {"id","symbol","source","event_ms","available_ms","value"}, "Bad raw row")
        require(type(r["id"]) is str and r["id"].strip() and r["id"] not in index
                and type(r["symbol"]) is str and r["symbol"] in symbols
                and r["source"] == rule.source and _uint(r["value"])
                and _uint(r["event_ms"]) and _uint(r["available_ms"])
                and r["event_ms"] <= r["available_ms"], "Invalid observation")
        index[r["id"]] = r
    return index


def _classify(symbol, used, index, snap, rule):
    at = snap["at_ms"]
    known = [r for r in index.values() if r["symbol"] == symbol and r["available_ms"] <= at]
    if used is None:
        return "invalid_evidence" if known else "no_data"
    if type(used) is not str or used not in index or index[used]["symbol"] != symbol:
        return "invalid_evidence"
    row = index[used]
    if row["available_ms"] > at:
        return "after_decision"
    # Never break a tie by file order or by a freely chosen observation id.
    latest = max((r["event_ms"],r["available_ms"]) for r in known)
    matches = [r for r in known if (r["event_ms"],r["available_ms"]) == latest]
    if len(matches) != 1 or matches[0]["id"] != used:
        return "invalid_evidence"
    if at - row["event_ms"] > rule.max_age_ms:
        return "no_data"
    rejected = symbol in snap["rejected"]
    if rejected and snap["rejected"][symbol] != LABEL:
        return "invalid_evidence"
    return "confirmed" if rejected == (row["value"] < rule.reject_below) else "refuted"


def replay(rule, symbols, snap, path, *, include_prefix=False):
    """Bind the whole input log, including unused observations, to this snapshot."""
    digest = snap.get("filter_head")
    def failed(status):
        return dict(head=digest, classes=dict.fromkeys(symbols,status))
    if rule is None and path is None and digest is None:
        return failed("unproven")
    if rule is None or path is None or digest is None:
        return failed("invalid_evidence")
    try:
        raw = Path(path).read_bytes()
        require(trial.digest(raw) == digest, "Filter evidence changed")
        data = json.loads(raw)
        if type(rule) is m1.Minute:
            require(type(data) is dict and type(data.get("messages")) is list,
                    "Missing source tape")
            rebuilt = m1.select(rule, snap["id"], snap["at_ms"], symbols,
                                data["messages"], LABEL)
            require(raw == rebuilt["proof"], "Changed minute or derived evidence")
            classes = {}
            for s in symbols:
                if s in rebuilt["unresolved"]:
                    classes[s] = rebuilt["unresolved"][s]
                elif s in snap["rejected"] and snap["rejected"][s] != LABEL:
                    classes[s] = "invalid_evidence"
                else:
                    agree = (s in snap["rejected"]) == (s in rebuilt["rejected"])
                    classes[s] = "confirmed" if agree else "refuted"
            result = dict(head=digest, classes=classes, rule=definition(rule),
                          selected=rebuilt["measured"])
            if include_prefix:
                result["_minute_prefix"] = data["messages"]
            return result
        require(type(data) is dict and set(data) ==
                {"rule","snapshot","at_ms","observations","used"}
                and type(data["used"]) is dict and set(data["used"]) == set(symbols),
                "Incomplete evidence")
        require(raw == encode(rule,snap["id"],snap["at_ms"],data["observations"],data["used"]),
                "Wrong snapshot or filter")
        index = _observations(data["observations"],symbols,rule)
        classes = {s:_classify(s,data["used"][s],index,snap,rule) for s in symbols}
        selected = {s:index[data["used"][s]] for s in symbols
                    if classes[s] in ("confirmed","refuted")}
        return dict(head=digest, classes=classes, used=data["used"], rule=data["rule"],
                    selected=selected)
    except (ValueError, TypeError, OSError, RecursionError, OverflowError):
        return failed("invalid_evidence")
