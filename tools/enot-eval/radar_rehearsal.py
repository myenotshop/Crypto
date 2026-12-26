"""Synthetic radar replay with an independent pre-filter schedule and pinned exports.

Single writer, immutable sources. Retain schedule pin and each receipt externally.
The caller supplies the plan before collection, not by enumerating trial folders.
"""
import json
from dataclasses import dataclass
from pathlib import Path

import audit_schedule as audit
import linked
import trial
from costs import require
from memory import as_bytes


@dataclass(frozen=True)
class Scan:
    path: Path
    head: str
    ref: tuple | None = None


def pin(plan):
    return trial.digest(as_bytes(["radar-v1", audit.pin(plan),
                                  trial.digest(Path(__file__).read_bytes()), trial._engine()]))


def _one(slot, scan):
    row = dict(snapshot=slot.snapshot, decision_ms=slot.decision_ms, symbols=slot.symbols)
    if scan is None:
        return dict(row, status="missing")
    require(type(scan) is Scan and trial.j.word(scan.head), "Missing source head")
    if not Path(scan.path).exists():
        return dict(row, status="missing")
    rows = trial.j.load(scan.path, scan.head)
    ids = {r["id"]:r for r in rows}
    require(len(rows) == len(ids), "Duplicate record")
    snap = ids.get(slot.snapshot)
    require(snap and snap["kind"] == "snapshot" and snap["mode"] == "fixture", "Wrong scan")
    roster = ids.get(snap["roster"])
    require(roster and roster["kind"] == "roster" and roster["_seq"] < snap["_seq"], "Wrong roster")
    source = [trial.plain(r) for r in (roster, snap)]
    received = max(r["_recorded_ms"] for r in (roster, snap))
    require(all(trial.j.stamp(r["_recorded_ms"]) and r["at_ms"] <= r["_recorded_ms"]
                for r in (roster, snap)), "Invalid capture time")
    db = trial.j.Journal(":memory:", clock=lambda: received)
    try:
        for r in source:
            db.add(r)
    finally:
        db.close()
    names = sorted(c["symbol"] for c in snap["candidates"])
    require(tuple(sorted(roster["symbols"])) == slot.symbols
            and tuple(sorted(names + list(snap["rejected"]))) == slot.symbols, "Incomplete roster")
    row.update(head=scan.head, received_ms=received, candidates=names, rejected=snap["rejected"])
    if received > slot.decision_ms:
        return dict(row, status="late")
    if not names:
        require(scan.ref is None, "Unexpected decisions on empty scan")
        return dict(row, status="empty")
    if scan.ref is None:
        return dict(row, status="missing_decisions")
    folder, key = scan.ref
    if not (folder / "plan.json").exists():
        return dict(row, status="missing_decisions")
    plan = trial._plan(folder, key)
    require(plan["head"] == scan.head and as_bytes(plan["source"]) == as_bytes(source)
            and plan["input"]["decision_ms"] == slot.decision_ms, "Wrong decision binding")
    require(set(plan["versions"]) == {"local", "A", "B"}, "Need three roles")
    cards = trial._read(folder, key, plan)
    if len(cards) != 3 * len(names):
        return dict(row, status="missing_decisions")
    # _read has checked the saved response against every generated card.
    originals = {}
    for role in plan["versions"]:
        raw = trial._path(folder, role).read_bytes()
        require(trial.digest(raw) == (folder/(role+".receipt")).read_text(), "Answer changed")
        body = json.loads(raw)["body"]
        originals[role] = dict(response_json=body["response_json"], failure=body["failure"],
                               version=body["version"], receipt=trial.digest(raw))
    answers = [dict(actor=c["row"]["actor"], symbol=c["row"]["symbol"],
                    status=c["status"], reason=c["row"]["reason"],
                    entry=c["row"].get("entry"), trigger=c["row"]["trigger"],
                    cancel=c["row"]["cancel"], target=c["row"]["target"]) for c in cards]
    state = "no_signal" if all(c["status"] == "pass" for c in cards) else "decided"
    return dict(row, status=state, answers=answers, originals=originals, plan_pin=key)


def inspect(plan, expected, scans):
    require(pin(plan) == expected, "Schedule changed")
    require(set(scans) <= {s.snapshot for s in plan.slots}, "Unscheduled scan")
    return [_one(s, scans.get(s.snapshot)) for s in plan.slots]


def _checked(plan, expected, scans):
    rows = inspect(plan, expected, scans)
    stops = [(r["snapshot"], r["status"]) for r in rows
             if r["status"] not in ("empty", "decided", "no_signal")]
    require(not stops, f"Unreconciled radar slots: {stops}")
    # Remove only proven empty slots from the *calculation*. They stay in
    # the outer schedule, capture digest and final coverage report.
    active = tuple(s for s, row in zip(plan.slots, rows, strict=True) if row["status"] != "empty")
    group = audit.Schedule(plan.experiment, active)
    refs = [scans[s.snapshot].ref for s in active]
    capture = trial.digest(as_bytes([expected, rows]))
    return rows, capture, group, refs


def freeze(plan, expected, scans, assignments):
    _, capture, group, refs = _checked(plan, expected, scans)
    if not refs:
        require(not list(assignments), "Ideas without candidates")
        return capture, None
    return capture, audit.freeze(group, audit.pin(group), refs, assignments)


def _restore(plan, expected, scans, receipt):
    rows, capture, group, refs = _checked(plan, expected, scans)
    require(capture == receipt[0] and (receipt[1] is None) == (not refs), "Capture changed")
    return rows, group, refs


def release_next(plan, expected, scans, receipt, outcomes, loader):
    _, group, refs = _restore(plan, expected, scans, receipt)
    require(refs, "No outcomes for empty scans")
    return audit.release_next(group, audit.pin(group), refs, receipt[1], outcomes, loader)


def compare(plan, expected, scans, receipt, outcomes):
    rows, group, refs = _restore(plan, expected, scans, receipt)
    outcomes = list(outcomes)
    if not refs:
        require(not outcomes, "Unexpected outcomes")
        return dict(status="empty", coverage=rows, shared=None, separate=None)
    report = audit.compare(group, audit.pin(group), refs, receipt[1], outcomes)
    report["coverage"] = rows
    if report["status"] == "complete":
        # Bind the ledger by the same path index; never reconstruct it by P&L.
        accounts = linked.evaluate(refs, receipt[1][1], outcomes)
        for mode in ("shared", "separate"):
            for witness in report[mode]:
                for role, idx, value in zip(report["roles"], witness["indices"],
                                            witness["accounts"], strict=True):
                    ledger = accounts[role]["diagnostic"]
                    run = ledger["runs"][idx] if ledger else None
                    value.update(cash=run["cash"] if run else linked.INITIAL,
                                 ledger=run["ledger"] if run else [])
                    require(value["cash"] == linked.INITIAL + value["net"], "Wrong final cash")
    return report
