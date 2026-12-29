"""Synthetic radar replay with an independent pre-filter schedule and pinned exports.

Single writer, immutable sources. Retain schedule pin and each receipt externally.
The caller supplies the plan before collection, not by enumerating trial folders.
"""
import json
from dataclasses import dataclass
from pathlib import Path

import audit_schedule as audit
import filter_evidence as evidence
import volume_scan
import linked
import trial
from costs import require
from memory import as_bytes


@dataclass(frozen=True)
class Window(audit.Slot):
    """Observation belongs to (open_ms, decision_ms]. No implicit cadence."""
    open_ms: int
    # None explicitly selects the predeclared symbol list. Otherwise the
    # matching source observation must also be newer than this cut.
    roster_source: str
    roster_open_ms: int | None
    rule: evidence.Rule | evidence.m1.Minute | None = None  # None: diagnostic decisions only


@dataclass(frozen=True)
class Scan:
    path: Path
    head: str
    ref: tuple | None = None
    proof: Path | None = None


def _slot(w):
    return audit.Slot(w.snapshot, w.decision_ms, w.symbols)


def pin(plan):
    require(type(plan) is audit.Schedule and type(plan.slots) is tuple and plan.slots,
            "Missing radar schedule")
    last = 0
    bounds = []
    for w in plan.slots:
        require(type(w) is Window and type(w.open_ms) is int
                and type(w.decision_ms) is int and last <= w.open_ms < w.decision_ms,
                "Expected explicit non-overlapping radar windows")
        last = w.decision_ms
        require(type(w.roster_source) is str and w.roster_source.strip() == w.roster_source
                and w.roster_source and (w.roster_open_ms is None or
                (type(w.roster_open_ms) is int and 0 <= w.roster_open_ms < w.decision_ms)),
                "Invalid roster policy")
        bounds.append([w.snapshot, w.open_ms, w.roster_source, w.roster_open_ms,
                       evidence.definition(w.rule) if w.rule is not None else None])
    inner = audit.Schedule(plan.experiment, tuple(_slot(w) for w in plan.slots))
    return trial.digest(as_bytes(["radar-v5", audit.pin(inner), bounds,
                                  trial.digest(Path(evidence.__file__).read_bytes()),
                                  trial.digest(Path(evidence.m1.__file__).read_bytes()),
                                  trial.digest(Path(volume_scan.__file__).read_bytes()),
                                  trial.digest(Path(__file__).read_bytes()), trial._engine()]))


def _one(slot, scan):
    row = dict(snapshot=slot.snapshot, open_ms=slot.open_ms, decision_ms=slot.decision_ms,
               symbols=slot.symbols, at_ms=None, received_ms=None,
               expected_roster_source=slot.roster_source, roster_open_ms=slot.roster_open_ms,
               roster_mode="fixed" if slot.roster_open_ms is None else "refresh")
    if type(slot.rule) is evidence.m1.Minute:
        row["m1_end_ms"] = slot.rule.end_ms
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
    row.update(head=scan.head, at_ms=snap["at_ms"], received_ms=received,
               roster_source=roster["source"], roster_at_ms=roster["at_ms"],
               roster_recorded_ms=roster["_recorded_ms"], recorded_ms=snap["_recorded_ms"])
    # Late takes precedence when an old event is also recorded after D.
    # Never expose the rejected list as eligible coverage for either case.
    if received > slot.decision_ms:
        return dict(row, status="late")
    if snap["at_ms"] <= slot.open_ms:
        return dict(row, status="stale")
    if roster["source"] != slot.roster_source:
        return dict(row, status="unverified_roster", reason="source_mismatch")
    if (roster["at_ms"] > snap["at_ms"]
            or roster["_recorded_ms"] > snap["_recorded_ms"]):
        return dict(row, status="unverified_roster", reason="out_of_order")
    if slot.roster_open_ms is not None and roster["at_ms"] <= slot.roster_open_ms:
        return dict(row, status="unverified_roster", reason="stale_roster")
    if slot.roster_open_ms is not None and roster["_recorded_ms"] > snap["at_ms"]:
        return dict(row, status="unverified_roster", reason="roster_after_snapshot")
    proof = evidence.replay(slot.rule, slot.symbols, snap, scan.proof, include_prefix=True)
    row.update(candidates=names, rejected=snap["rejected"], selection=proof)
    expected_class = "confirmed" if slot.rule is not None else "unproven"
    if any(c != expected_class for c in proof["classes"].values()):
        return dict(row, status="filter_blocked")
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
    # Incomplete roles stay visible as gaps. A complete set must agree
    # with any journal already committed, without reading the outcome.
    if len(cards) == 3 * len(names):
        if (folder / "seal.json").exists():
            trial._verify_seal(folder, key, cards)
        else:
            require(not any((folder / f).exists() for f in
                            ("brain.jsonl", "outcome.started", "outcome.json")),
                    "Missing decision seal")
    # _read has checked the saved response against every generated card.
    originals = {}
    for role in sorted({c["row"]["actor"] for c in cards}):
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
    if len(cards) != 3 * len(names):
        state = "missing_decisions"
    return dict(row, status=state, answers=answers, originals=originals, plan_pin=key)


def _check_frozen_group(rows, scans):
    """A complete bound group must match even before the first disclosure."""
    if any(r["status"] not in ("empty", "no_signal", "decided") for r in rows):
        return  # Partial coverage cannot reconstruct the original group.
    refs = [scans[r["snapshot"]].ref for r in rows if r["status"] != "empty"]
    bindings = [folder / "cohort.json" for folder, _ in refs]
    if not any(path.exists() for path in bindings):
        return  # Standalone or not yet frozen.
    receipts = [linked._receipt(folder, key, trial._plan(folder, key)) for folder, key in refs]
    expected = as_bytes(trial.digest(as_bytes(receipts)))
    require(all(path.is_file() and path.read_bytes() == expected for path in bindings),
            "Decision set changed")


def inspect(plan, expected, scans):
    require(pin(plan) == expected, "Schedule changed")
    require(set(scans) <= {s.snapshot for s in plan.slots}, "Unscheduled scan")
    rows = [_one(s, scans.get(s.snapshot)) for s in plan.slots]
    evidence.m1.reconcile(rows)
    _check_frozen_group(rows, scans)
    return rows


def _counts(rows):
    """Count each scheduled opportunity once, outside the path enumeration."""
    total = sum(len(r["symbols"]) for r in rows)
    selection = {k:dict.fromkeys(evidence.CLASSES,0) for k in ("rejected","candidates")}
    roles = {k:dict(valid=0, passed=0, waiting=0, requested=0, unresolved=0)
             for k in ("local","A","B")}
    slots = dict(planned=len(rows), missing=0, stale=0, late=0, unverified_roster=0, empty=0, filter_blocked=0,
                 missing_decisions=0, no_signal=0, decided=0)
    pairs = dict(planned=total, missing=0, stale=0, late=0, unverified_roster=0, rejected=0, candidates=0)
    for row in rows:
        status = row["status"]
        slots[status] += 1
        if status in ("missing","stale","late","unverified_roster"):
            pairs[status] += len(row["symbols"])
            continue
        for symbol, tag in row["selection"]["classes"].items():
            side = "rejected" if symbol in row["rejected"] else "candidates"
            selection[side][tag] += 1
        pairs["rejected"] += len(row["rejected"])
        pairs["candidates"] += len(row["candidates"])
        answers = {(a["actor"], a["symbol"]): a["status"] for a in row.get("answers", [])}
        require(len(answers) == len(row.get("answers", [])), "Duplicate decision")
        for role, counts in roles.items():
            for symbol in row["candidates"]:
                action = answers.get((role,symbol))
                field = {"pass":"passed","wait":"waiting","idea":"requested"}.get(action)
                if field:
                    counts[field] += 1
                    counts["valid"] += 1
                else:
                    counts["unresolved"] += 1
    require(total == sum(pairs[k] for k in ("missing","stale","late","unverified_roster","rejected","candidates")),
            "Incomplete opportunity accounting")
    # pairs describes routing only. Quality is reported separately for
    # both sides. Missing observations are never counted as proven rejects.
    require(all(sum(selection[k].values()) == pairs[k] for k in selection),
            "Unbalanced filter evidence")
    verified = sum(c["confirmed"] for c in selection.values()) == total
    return dict(slots=slots, pairs=pairs, roles=roles, selection=selection,
                selection_verified=verified, m1=evidence.m1.observations(rows))


def coverage_counts(plan, expected, scans):
    """Pre-outcome counts. Missing/stale/late slots have no known eligible count."""
    return _counts(inspect(plan, expected, scans))


def _checked(plan, expected, scans):
    rows = inspect(plan, expected, scans)
    stops = [(r["snapshot"], r["status"]) for r in rows
             if r["status"] not in ("empty", "decided", "no_signal")]
    require(not stops, f"Unreconciled radar slots: {stops}")
    # Remove only proven empty slots from the *calculation*. They stay in
    # the outer schedule, capture digest and final coverage report.
    active = tuple(_slot(s) for s, row in zip(plan.slots, rows, strict=True) if row["status"] != "empty")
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
    return _compare(plan,expected,scans,receipt,outcomes,frozenset())


def _compare(plan, expected, scans, receipt, outcomes, denied, *, sales=()):
    rows, group, refs = _restore(plan, expected, scans, receipt)
    outcomes = list(outcomes)
    if not refs:
        require(not outcomes, "Unexpected outcomes")
        return dict(status="empty", coverage=rows, counts=_counts(rows), shared=None, separate=None)
    report = audit.compare(group, audit.pin(group), refs, receipt[1], outcomes, denied=denied, sales=sales)
    report["coverage"] = rows
    report["counts"] = _counts(rows)
    if report["status"] in ("complete", "partial_ideas"):
        # Bind the ledger by the same path index; never reconstruct it by P&L.
        accounts = linked.evaluate(refs, receipt[1][1], outcomes, denied=denied, sales=sales)
        for mode in ("shared", "separate"):
            for witness in report[mode]:
                for role, idx, value in zip(report["roles"], witness["indices"],
                                            witness["accounts"], strict=True):
                    ledger = accounts[role]["diagnostic"]
                    run = ledger["runs"][idx] if ledger else None
                    value.update(cash=run["cash"] if run else linked.INITIAL,
                                 ledger=run["ledger"] if run else [])
                    requested = report["counts"]["roles"][role]["requested"]
                    skips = sum(event["action"] == "skip" for event in value["ledger"])
                    refused = [dict(key=list(d["key"]), card=d["card"], action="denied", fee=0)
                               for d in accounts[role]["decisions"] if d.get("denied")]
                    value.update(entry_denials=refused, denied_count=len(refused))
                    require(requested == skips + value["trades"] + len(refused), "Unbalanced attempts")
                    if value["idea_status"] == "overlap":
                        require(value["ideas"] is None and value["net_per_idea"] is None
                                and value["overlaps"], "Ambiguous idea silently counted")
                    else:
                        require(value["ideas"] <= value["trades"], "Too many ideas")
                    value.update(requested=requested, capital_skips=skips)
                    require(value["cash"] == linked.INITIAL + value["net"], "Wrong final cash")
    return report
