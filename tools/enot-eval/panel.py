"""Offline comparison protocol. No model client, broker code or network access.

Takes precomputed candidate forecasts or local test functions. A function sees
only the same serialized packet as its peers. This is not a security sandbox.
"""
from hashlib import sha256
from itertools import combinations
from math import isfinite
import json
from memory import as_bytes, persist
from costs import require


def packet(snapshot, symbol, fields):
    """Project a BRAIN snapshot to selected inputs, suppress later/unverified data."""
    at = snapshot["at_ms"]
    require(type(at) is int and at > 0 and snapshot["kind"] == "snapshot", "Bad time")
    options = [x for x in snapshot["candidates"] if x["symbol"] == symbol]
    require(len(options) == 1 and fields and set(fields) <= {"price","oi"}, "Bad selection")
    data = {}
    for name in sorted(fields):
        x = options[0]["inputs"].get(name) or {}
        times = [x.get(k) for k in ("event_ms","available_ms","verified_ms")]
        value = x.get("value")
        usable = (all(type(t) is int and 0 < t <= at for t in times)
                  and times == sorted(times)
                  and type(value) in (int,float) and isfinite(value)
                  and (value > 0 if name == "price" else value >= 0))
        data[name] = {"value":value,"times":times} if usable else None
    return as_bytes(dict(symbol=symbol, at=at, inputs=data))


def take(folder, snapshot, symbol, versions, enabled, callbacks, fields=("price","oi")):
    """Create a new offline trial. The local forecast is stored before either adviser."""
    require(isinstance(enabled, (set, frozenset)) and enabled <= {"A","B"}, "Unknown source")
    require("price" in fields, "Missing price field")
    public = packet(snapshot, symbol, fields)
    roles = ["local"] + sorted(enabled)
    require(all(type(versions.get(k)) is str and versions[k].strip() for k in roles),
            "Versions required")
    meta = dict(snapshot=snapshot["id"], symbol=symbol, enabled=sorted(enabled),
                versions={k:versions[k] for k in roles}, input_sha256=sha256(public).hexdigest())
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
                elif type(value) in (int,float) and isfinite(value):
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
    require(meta["input_sha256"] == sha256((folder/"input.json").read_bytes()).hexdigest(),
            "Input changed")
    require(receipt["plan"] == meta, "Plan changed")
    sources = meta["enabled"]
    require(sources == sorted(set(sources)) and set(sources) <= {"A","B"}, "Unknown source")
    roles = ["local"] + sources
    require(set(receipt["answers"]) == set(roles), "Missing participant")
    answers = {}
    for who in roles:
        raw = (folder/(who+".json")).read_bytes()
        require(sha256(raw).hexdigest() == receipt["answers"][who], "Answer changed")
        item = json.loads(raw)
        require(item["actor"] == who and all(item.get(k) == v for k,v in meta.items()),
                "Mismatched trial")
        require(item["status"] in {"ok","abstain","timeout","error","invalid","insufficient","unavailable"},
                "Unknown status")
        value = item["value"]
        require((type(value) in (int,float) and isfinite(value))
                if item["status"]=="ok" else value is None,"Invalid forecast")
        answers[who] = item
    # Arithmetic means are simple comparators, never a final trading decision.
    mixes = {}
    for size in range(2,len(roles)+1):
        for subset in combinations(roles,size):
            ready = all(answers[x]["status"]=="ok" for x in subset)
            mixes["+".join(subset)] = sum(answers[x]["value"]/size for x in subset) if ready else None
    return answers, mixes
