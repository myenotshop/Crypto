"""Read-only recovery of synthetic, pre-snapshot M1 selection attempts.

Use record() instead of volume_scan.select at the original cut, then pass
the returned result to the usual attach. Single writer, trusted clocks and
separate immutable receipt directory retained from capture. No backfill.
Receipts here never substitute for listing_radar snapshot seals.
"""
import json
from pathlib import Path
import re

import listing_radar as lr
import m1_turnover as m1
import trial
import volume_scan
from costs import require
from memory import as_bytes


def _paths(folder, archive, key, sid):
    folder, archive = Path(folder).resolve(), Path(archive).resolve()
    require(folder.is_dir() and archive.is_dir() and not archive.is_relative_to(folder)
            and not folder.is_relative_to(archive), "Separate attempt and receipt directories required")
    name = trial.digest(as_bytes(["fixture-selection-v1", key, sid]))
    return folder / (name + ".selection"), archive / (name + ".receipt")


def _encode(expected, prefix, result):
    return as_bytes(dict(version="fixture-selection-v1", registration=expected,
                         prefix=prefix, proof=json.loads(result["proof"])))


def record(folder, archive, plan, expected, snapshot, listings, tape):
    """Publish a complete attempt before returning even an unresolved result.

    The caller retains the roster prefix in Evidence, including on refusal
    by attach. Neither file is a signal or evidence that a role was polled.
    """
    names, prefix = lr.before(plan, expected, snapshot, listings)
    m = next(m for m in plan.moments if m.snapshot == snapshot)
    result = volume_scan.select(m.rule, snapshot, m.at_ms, names, tape)
    raw = _encode(expected, prefix, result)
    path, receipt = _paths(folder, archive, expected, snapshot)
    head = trial.digest(raw).encode("ascii")
    # A retry cannot silently recreate a missing half or attest an orphan.
    if receipt.exists() or path.exists():
        require(receipt.is_file() and path.is_file() and receipt.read_bytes() == head
                and path.read_bytes() == raw, "Conflicting or incomplete attempt")
    else:
        trial.persist(path, raw)
        trial.persist(receipt, head)
    return prefix, result


def _read(folder, archive, expected, m, row):
    path, receipt = _paths(folder, archive, expected, m.snapshot)
    if not receipt.exists():
        return ("unanchored" if path.exists() else "unknown"), None
    head = receipt.read_bytes()
    require(re.fullmatch(b"[0-9a-f]{64}", head), "Invalid attempt receipt")
    if not path.exists():
        return "lost_evidence", None
    raw = path.read_bytes()
    require(trial.digest(raw).encode("ascii") == head, "Attempt changed")
    data = json.loads(raw)
    require(type(data) is dict and type(data.get("proof")) is dict
            and type(data["proof"].get("messages")) is list, "Malformed attempt")
    result = volume_scan.select(m.rule, m.snapshot, m.at_ms, row["known"], data["proof"]["messages"])
    require(raw == _encode(expected, row["prefix"], result), "Wrong attempt binding or replay")
    status = "unresolved_selection" if result["unresolved"] else "resolved_selection"
    return status, result


def _witness(m, result):
    # Only fully measured symbols participate in cross-minute checks.
    complete = {s: r for s, r in result["measured"].items() if r["status"] == "complete"}
    messages = json.loads(result["proof"])["messages"]
    return dict(status="attempt", selection=dict(rule=m1.definition(m.rule), selected=complete,
                _minute_prefix=[x for x in messages if x["symbol"] in complete]))


def diagnose(folder, archive, plan, expected, evidence):
    """Recover recorded filter facts only. No snapshot, answer or outcome reads.

    Count snapshot/uid pairs, not independent minutes. Only a verified
    roster with a full listing window for every uid contributes to totals.
    """
    listings = lr.resolve(plan, expected, evidence)
    slots, witnesses = [], []
    for m, row in zip(plan.moments, listings, strict=True):
        status, result = _read(folder, archive, expected, m, row)
        if result is not None:
            witnesses.append(_witness(m, result))
        facts = []
        known = set(row["known"])
        for uid in sorted(known.union(row["actual"] or [])):
            measure = result["measured"].get(uid) if result else None
            route = None
            if measure and measure["status"] == "complete":
                route = "rejected" if uid in result["rejected"] else "candidate"
            facts.append(dict(uid=uid, known=uid in known, measurement=measure, tape_route=route))
        slots.append(dict(snapshot=m.snapshot, status=status, listing=row, facts=facts))
    m1.reconcile(witnesses)
    verified = all(row["status"] == "verified" for row in listings)
    return dict(mode="fixture_selection_only", slots=slots,
                recorded_attempts=len(witnesses),
                planned=sum(len(s["facts"]) for s in slots) if verified else None,
                measured=sum(f["tape_route"] is not None for s in slots
                             for f in s["facts"]) if verified else None)
