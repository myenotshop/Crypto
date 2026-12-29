"""Offline comparison protocol. No model client, broker code or network access.

Takes precomputed candidate forecasts or local test functions. A function sees
only the same serialized packet as its peers. This is not a security sandbox.
"""
from hashlib import sha256
from itertools import combinations
from statistics import mean
from sys import float_info
import json
from memory import as_bytes, persist
from costs import require


def _finite(value):
    # Comparing directly also handles integers too large to convert to float.
    return type(value) in (int, float) and -float_info.max <= value <= float_info.max


def _decision(at, fields, limits, decision_ms):
    require(type(at) is int and at > 0, "Bad time")
    decision = at if decision_ms is None else decision_ms
    require(type(decision) is int and at <= decision < 2**63, "Bad decision time")
    if limits is not None:
        require(isinstance(limits, dict) and set(fields) <= set(limits) <= {"price", "oi"}
                and all(type(v) is int and 0 < v < 2**63 for v in limits.values()),
                "Bad age limits")
    return decision


def _usable(name, value, times, at, decision, limits):
    return (isinstance(times, list) and len(times) == 3
            and all(type(t) is int and 0 < t <= at for t in times)
            and times == sorted(times)
            and (limits is None or decision - times[0] <= limits[name])
            and _finite(value) and (value > 0 if name == "price" else value >= 0))


def packet(snapshot, symbol, fields, *, limits=None, decision_ms=None):
    """Freeze availability at the snapshot. Measure event age at the decision."""
    at = snapshot["at_ms"]
    require(snapshot["kind"] == "snapshot", "Bad time")
    if "roster" in snapshot or "_seq" in snapshot:
        require(limits is not None and decision_ms is not None,
                "BRAIN requires explicit decision time and age limits")
    options = [x for x in snapshot["candidates"] if x["symbol"] == symbol]
    fields = tuple(fields)
    require(len(options) == 1 and fields and set(fields) <= {"price","oi"}, "Bad selection")
    decision = _decision(at, fields, limits, decision_ms)
    data = {}
    for name in sorted(fields):
        x = options[0]["inputs"].get(name) or {}
        times = [x.get(k) for k in ("event_ms","available_ms","verified_ms")]
        value = x.get("value")
        usable = _usable(name, value, times, at, decision, limits)
        data[name] = {"value":value,"times":times} if usable else None
    return as_bytes(dict(symbol=symbol, at=at, inputs=data))


def take(folder, snapshot, symbol, versions, enabled, callbacks, fields=("price","oi"),
         *, limits=None, decision_ms=None):
    """Create a new offline trial. The local forecast is stored before either adviser."""
    require(isinstance(enabled, (set, frozenset)) and enabled <= {"A","B"}, "Unknown source")
    fields = tuple(fields)
    require("price" in fields, "Missing price field")
    public = packet(snapshot, symbol, fields, limits=limits, decision_ms=decision_ms)
    roles = ["local"] + sorted(enabled)
    require(all(type(versions.get(k)) is str and versions[k].strip() for k in roles),
            "Versions required")
    meta = dict(snapshot=snapshot["id"], symbol=symbol, enabled=sorted(enabled),
                versions={k:versions[k] for k in roles}, input_sha256=sha256(public).hexdigest())
    if limits is not None:
        meta["limits"] = dict(limits)
    if decision_ms is not None:
        meta["decision_ms"] = decision_ms
    folder.mkdir(parents=True, exist_ok=False)
    persist(folder/"input.json", public)
    persist(folder/"plan.json", as_bytes(meta))
    hashes = {}
    for who in roles:
        if json.loads(public)["inputs"]["price"] is None:
            status, value = "insufficient", None
        elif who not in callbacks:
            status, value = "unavailable", None
        else:
            try:
                value = callbacks[who](public)
            except TimeoutError:
                status, value = "timeout", None
            except Exception:
                # A failed participant must not cancel later independent records.
                status, value = "error", None
            else:
                if value is None:
                    status = "abstain"
                elif _finite(value):
                    status = "ok"
                else:
                    status, value = "invalid", None
        raw = as_bytes(dict(actor=who,status=status,value=value,**meta))
        hashes[who] = sha256(raw).hexdigest()
        persist(folder/(who+".json"),raw)
    receipt = as_bytes(dict(plan=meta, answers=hashes))
    persist(folder/"receipt.json",receipt)
    return restore(folder,sha256(receipt).hexdigest())


def restore(folder, expected_receipt=None):
    """For an independent check, keep the receipt digest outside the folder."""
    raw = (folder/"receipt.json").read_bytes()
    if expected_receipt is not None:
        require(sha256(raw).hexdigest() == expected_receipt,"Receipt changed")
    receipt = json.loads(raw)
    meta = json.loads((folder/"plan.json").read_bytes())
    public = (folder/"input.json").read_bytes()
    require(meta["input_sha256"] == sha256(public).hexdigest(), "Input changed")
    require(as_bytes(receipt["plan"]) == as_bytes(meta), "Plan changed")
    if "limits" in meta or "decision_ms" in meta:
        require(all(meta[k] is not None for k in ("limits", "decision_ms") if k in meta),
                "Missing timing parameter")
        data = json.loads(public)
        at, inputs, limits = data["at"], data["inputs"], meta.get("limits")
        decision = _decision(at, inputs, limits, meta.get("decision_ms"))
        for name, obs in inputs.items():
            require(obs is None or (isinstance(obs, dict) and _usable(
                name, obs.get("value"), obs.get("times"), at, decision, limits)),
                "Invalid or stale input")
    sources = meta["enabled"]
    require(sources == sorted(set(sources)) and set(sources) <= {"A","B"}, "Unknown source")
    roles = ["local"] + sources
    require(set(receipt["answers"]) == set(roles), "Missing participant")
    answers = {}
    for who in roles:
        raw = (folder/(who+".json")).read_bytes()
        require(sha256(raw).hexdigest() == receipt["answers"][who], "Answer changed")
        item = json.loads(raw)
        require(item["actor"] == who and as_bytes({k:item.get(k) for k in meta}) == as_bytes(meta),
                "Mismatched trial")
        require(item["status"] in {"ok","abstain","timeout","error","invalid","insufficient","unavailable"},
                "Unknown status")
        value = item["value"]
        require(_finite(value) if item["status"]=="ok" else value is None,"Invalid forecast")
        answers[who] = item
    # Arithmetic means are simple comparators, never a final trading decision.
    mixes = {}
    for size in range(2,len(roles)+1):
        for subset in combinations(roles,size):
            ready = all(answers[x]["status"]=="ok" for x in subset)
            # mean accumulates exact ratios before rounding, even near float limits.
            mixes["+".join(subset)] = float(mean(answers[x]["value"] for x in subset)) if ready else None
    return answers, mixes
