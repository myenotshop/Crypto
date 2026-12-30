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


def _boundary_findings(records):
    """Compare complete claims with trades retained outside their own window.

    A trade in another prefix can withdraw a claim, never add a measurement.
    Only a valid local prefix is evidence. Identity never crosses epochs.
    """
    outside = {}
    claims = []
    for m, result in records:
        rule = m.rule
        local = {}
        for msg in json.loads(result["proof"])["messages"]:
            uid = msg["symbol"]
            if msg["kind"] != "trade" or result["measured"][uid]["status"] == "invalid_evidence":
                continue
            end = (msg["event_ms"] // m1.MINUTE + 1) * m1.MINUTE
            trade = (msg["seq"], msg["event_ms"], msg["price"], msg["qty"])
            if end == rule.end_ms:
                local.setdefault(uid, set()).add(trade)
            else:
                streams = outside.setdefault((rule.source, uid, end), {})
                streams.setdefault(rule.epoch, {}).setdefault(trade, set()).add(m.snapshot)
        for uid, measurement in result["measured"].items():
            if measurement["status"] == "complete":
                claims.append((m, uid, local.get(uid, set())))

    findings = {}
    for m, uid, local in claims:
        rule = m.rule
        streams = outside.get((rule.source, uid, rule.end_ms), {})
        # The full local proof already accounts for every trade in the count.
        # Any absent identity or changed tuple contradicts that proof.
        bad = set()
        uncertain = set()
        for epoch, trades in streams.items():
            if epoch == rule.epoch:
                for trade, ids in trades.items():
                    if trade not in local:
                        bad.update(ids)
            elif not local:
                for ids in trades.values():
                    uncertain.update(ids)
        if bad or uncertain:
            findings[m.snapshot, uid] = dict(
                source=rule.source, epoch=rule.epoch, uid=uid, end_ms=rule.end_ms,
                snapshots=[m.snapshot], witnesses=sorted(bad or uncertain),
                reason="refuted_by_witness" if bad else "zero_unproven_other_epoch")
    return findings


def _review_minute_cuts(observations):
    """Compare valid prefixes inside one stream/uid/minute, even without a count.

    The union is a contradiction test only. Never publish a measurement from
    it. Keep the receipt clocks in each original fact for timing diagnostics.
    """
    groups = {}
    for m, result, facts in observations:
        by_uid = {}
        for fact in facts:
            measurement = fact["measurement"]
            if not measurement or measurement["status"] == "invalid_evidence":
                continue
            uid = fact["uid"]
            key = m.rule.source, m.rule.epoch, uid, m.rule.end_ms
            group = groups.setdefault(key, dict(cuts=[], messages=[], clocks=set()))
            group["cuts"].append((m, fact))
            if measurement["status"] == "complete":
                group["clocks"].add(measurement["available_ms"])
            by_uid[uid] = group
        for msg in json.loads(result["proof"])["messages"]:
            if msg["symbol"] in by_uid:
                by_uid[msg["symbol"]]["messages"].append(msg)

    conflicts, deliveries = [], []
    excluded = set()
    for (source, epoch, uid, end), group in sorted(groups.items()):
        cuts = group["cuts"]
        if len(cuts) < 2:
            continue
        context = dict(source=source, epoch=epoch, uid=uid, end_ms=end,
                       snapshots=[m.snapshot for m, _ in cuts])
        try:
            # _measure checks duplicate identities, time order, count agreement
            # and sequence bounds before freshness. Its return value is unused.
            last = max((m for m, _ in cuts), key=lambda m: m.at_ms)
            m1._measure(last.rule, group["messages"], last.at_ms)
        except ValueError as exc:
            conflicts.append(dict(context, reason=str(exc)))
            for m, fact in cuts:
                excluded.add((m.snapshot, uid))
                fact["conflict"] = str(exc)
                fact["tape_route"] = None
        else:
            if len(group["clocks"]) > 1:
                deliveries.append(dict(context, available_ms=sorted(group["clocks"])))

    boundary = _boundary_findings((m, result) for m, result, _ in observations)
    for m, _, facts in observations:
        for fact in facts:
            key = m.snapshot, fact["uid"]
            if key in boundary and key not in excluded:
                finding = boundary[key]
                excluded.add(key)
                fact["tape_route"] = None
                if finding["reason"] == "refuted_by_witness":
                    fact["conflict"] = finding["reason"]
                    conflicts.append(finding)
                else:
                    fact["uncertainty"] = finding["reason"]

    # Keep the existing cross-minute consistency checks on trusted facts.
    # Normalize only a diagnostic copy. Execution still uses the original
    # availability clocks and the strict witness in selection_binding.
    witnesses, first_clock = [], {}
    for m, result, _ in observations:
        witness = _witness(m, result)
        proof = witness["selection"]
        keep = {}
        for s, r in proof["selected"].items():
            if (m.snapshot, s) not in excluded:
                key = m.rule.source, m.rule.epoch, s, m.rule.end_ms
                keep[s] = dict(r, available_ms=first_clock.setdefault(key, r["available_ms"]))
        proof["selected"] = keep
        proof["_minute_prefix"] = [x for x in proof["_minute_prefix"]
                                   if x["symbol"] in proof["selected"]]
        witnesses.append(witness)
    m1.reconcile(witnesses)
    return conflicts, deliveries, list(boundary.values())


def diagnose(folder, archive, plan, expected, evidence):
    """Recover recorded filter facts only. No snapshot, answer or outcome reads.

    Count snapshot/uid pairs, not independent minutes. Only a verified
    roster with a full listing window for every uid contributes to totals.
    """
    listings = lr.resolve(plan, expected, evidence)
    slots, observations = [], []
    for m, row in zip(plan.moments, listings, strict=True):
        status, result = _read(folder, archive, expected, m, row)
        facts = []
        known = set(row["known"])
        for uid in sorted(known.union(row["actual"] or [])):
            measure = result["measured"].get(uid) if result else None
            route = None
            if measure and measure["status"] == "complete":
                route = "rejected" if uid in result["rejected"] else "candidate"
            facts.append(dict(uid=uid, known=uid in known, measurement=measure,
                              recorded_route=route, tape_route=route, conflict=None, uncertainty=None))
        if result is not None:
            observations.append((m, result, facts))
        slots.append(dict(snapshot=m.snapshot, status=status, listing=row, facts=facts))
    conflicts, deliveries, boundary = _review_minute_cuts(observations)
    verified = all(row["status"] == "verified" for row in listings)
    return dict(mode="fixture_selection_only", slots=slots,
                recorded_attempts=len(observations), conflicts=conflicts,
                delivery_differences=deliveries, boundary_findings=boundary,
                planned=sum(len(s["facts"]) for s in slots) if verified else None,
                measured=sum(f["tape_route"] is not None for s in slots
                             for f in s["facts"]) if verified else None)
