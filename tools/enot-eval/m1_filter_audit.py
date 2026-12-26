"""Read-only M1 filter diagnostics over verified listing_radar reports.

No ranking, decision changes, or imputation. Each distinct pair of stored
turnovers is evaluated only at the two thresholds used in those checks.
"""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path

import listing_radar
from costs import require


def _effect(a, b):
    x, y = a["value"], b["value"]
    u, v = a["reject_below"], b["reject_below"]
    different = (a["source"], a["epoch"]) != (b["source"], b["epoch"])
    require(different or (x, a["count"]) == (y, b["count"]), "Inconsistent stream")
    # Do not assume a change of epoch is independent corroboration.
    data = any((x < t) != (y < t) for t in (u, v))
    rule = any((z < u) != (z < v) for z in (x, y))
    if (x < u) != (y < v):
        return "mixed" if data and rule else "stream_split" if data else "rule_split"
    if data:
        return "hidden_stream_split"
    return "number_only" if (x, a["count"]) != (y, b["count"]) else "equal"


def _minute(uid, end, expected, refs):
    seen = set()
    unique = {}
    for i, r in enumerate(refs):
        sid = r["snapshot"]
        require(sid in expected and sid not in seen, "Unexpected filter check")
        seen.add(sid)
        require((r["value"] < r["reject_below"]) is r["rejected"], "Wrong filter side")
        # Compress identical decisions only for pairwise diagnostics. Keep
        # every original witness and attempt, including real repetitions.
        signature = tuple(r[k] for k in ("source", "epoch", "count", "value", "reject_below"))
        unique.setdefault(signature, i)
    evidence = {}
    for i, j in combinations(unique.values(), 2):
        kind = _effect(refs[i], refs[j])
        evidence.setdefault(kind, [refs[i]["snapshot"], refs[j]["snapshot"]])
    if len(unique) < len(refs):
        by_key = {}
        for r in refs:
            k = (r["source"], r["epoch"], r["reject_below"])
            if k in by_key:
                evidence.setdefault("equal", [by_key[k], r["snapshot"]])
                break
            by_key[k] = r["snapshot"]
    missing = sorted(expected - seen)
    split = len({r["rejected"] for r in refs}) > 1
    sensitive = any(k in evidence for k in ("stream_split", "mixed", "hidden_stream_split"))
    def verdict(found):
        if found:
            return True
        if missing or len(refs) < 2:
            return None
        return False
    return dict(uid=uid, end_ms=end, planned=len(expected), checks=len(refs),
                missing=missing, rejected=sum(r["rejected"] for r in refs),
                candidates=sum(not r["rejected"] for r in refs),
                decision_split=verdict(split), stream_sensitive=verdict(sensitive),
                examples=evidence)


def _attach(plan, report):
    """Resolve only known roster coordinates. Never invent absent listings."""
    counts = report["counts"]
    if counts is None or counts["m1"] is None:
        return dict(report, filter_audit=dict(status="unavailable", minutes=None))
    m = counts["m1"]
    ends = {slot.snapshot: slot.rule.end_ms for slot in plan.moments}
    expected = defaultdict(set)
    for listing in report["listings"]:
        sid = listing["snapshot"]
        require(listing["status"] == "verified", "Unverified roster")
        for uid in listing["actual"]:
            expected[ends[sid], uid].add(sid)
    index = {(r["end_ms"],r["uid"]): r["refs"] for r in m["index"]}
    require(len(index) == len(m["index"]) and index.keys() <= expected.keys(),
            "Unexpected M1 minute")
    minutes = [_minute(uid, end, expected[end, uid], index.get((end, uid), []))
               for end, uid in sorted(expected)]
    require(sum(x["planned"] for x in minutes) == m["planned"] and
            sum(x["checks"] for x in minutes) == m["checks"] and
            sum(len(x["missing"]) for x in minutes) == sum(m["excluded"].values()),
            "M1 coverage mismatch")
    reasons = Counter(k for x in minutes for k in x["examples"])
    audit = dict(status="partial" if any(m["excluded"].values()) else "covered",
                 planned_minutes=len(minutes), excluded=dict(m["excluded"]),
                 repeated_minutes=sum(x["planned"] > 1 for x in minutes),
                 proven_splits=sum(x["decision_split"] is True for x in minutes),
                 unknown_repeated=sum(x["planned"] > 1 and x["decision_split"] is None
                                      for x in minutes),
                 minutes_by_effect=dict(reasons), minutes=minutes)
    return dict(report, filter_audit=audit)


def _local_checks(plan, expected, evidence, scans, rows):
    """The engine returns early for incomplete listings. Verify before display."""
    lr = listing_radar
    if not scans:
        return {}
    lr._verify_scans(expected, evidence, scans, rows, allow_missing=True)
    # The radar does not register empty slots. Do not make a smaller schedule.
    if any(not row["known"] for row in rows):
        return {}
    schedule = lr._schedule(plan, rows)
    observed = lr.radar.inspect(schedule, lr.radar.pin(schedule), scans)
    checks = {}
    for m, obs in zip(plan.moments, observed, strict=True):
        status = obs["status"]
        if status != "missing":
            lr._capture_times(m, obs)
        proof = obs.get("selection")
        answers = defaultdict(dict)
        for a in obs.get("answers", []):
            answers[a["symbol"]][a["actor"]] = a["status"]
        for uid in obs["symbols"]:
            route = None
            if proof:
                route = "rejected" if uid in obs["rejected"] else "candidate"
            checks[m.snapshot, uid] = dict(
                status=status, recorded=route, quality=proof["classes"][uid] if proof else None,
                answers=answers.get(uid), value=(proof or {}).get("selected", {}).get(uid, {}).get("value"))
    return checks


def _windows(plan, expected, evidence, scans, report):
    """Count listing windows per snapshot, independently of tape availability.

    No admission or execution inference. A repeated snapshot of one minute is
    another scheduled observation, not another independent market minute.
    """
    lr = listing_radar
    rows = report["listings"]
    if report["checks"] is None:
        checks = _local_checks(plan, expected, evidence, scans, rows)
    else:
        # The engine has already checked receipts and reconciled the tapes.
        values = {(ref["snapshot"], row["uid"]): ref["value"]
                  for row in report["counts"]["m1"]["index"] for ref in row["refs"]}
        checks = {(c["snapshot"], c["uid"]): dict(c, value=values.get((c["snapshot"], c["uid"])))
                  for c in report["checks"]}
    raw = Path(evidence.path).read_bytes()
    require(lr.trial.digest(raw) == evidence.head, "Listing journal changed")
    messages = json.loads(raw)
    items = []
    totals = defaultdict(lambda: dict(memberships=0, full_windows=0))
    complete = True
    for m, row in zip(plan.moments, rows, strict=True):
        live = None
        if row["actual"] is None:
            complete = False
        else:
            events, _, _ = lr._read(plan, messages, m.deadline_ms)
            live = lr._members(plan.initial, events, m.at_ms, True)
            require(list(live) == row["actual"], "Listing membership changed")
        known = set(row["known"])
        for uid in sorted(known.union(live or {})):
            member = None if live is None else uid in live
            full = None
            if member:
                full = live[uid] <= m.rule.end_ms - lr.m1_turnover.MINUTE
                totals[uid]["memberships"] += 1
                totals[uid]["full_windows"] += int(full)
            c = checks.get((m.snapshot, uid), {})
            proven = full and c.get("quality") == "confirmed" and c["status"] != "filter_blocked"
            items.append(dict(snapshot=m.snapshot, end_ms=m.rule.end_ms, uid=uid,
                              known=uid in known, member=member, full_window=full,
                              scan_status=c.get("status"), tape_class=c.get("quality"),
                              tape_value=c.get("value"), recorded_route=c.get("recorded"),
                              recorded_answers=c.get("answers"),
                              confirmed_route=c["recorded"] if proven else None))
    return dict(memberships=sum(t["memberships"] for t in totals.values()) if complete else None,
                full_windows=sum(t["full_windows"] for t in totals.values()) if complete else None,
                by_uid=dict(totals) if complete else None, observations=items)


def diagnose(plan, expected, evidence, scans):
    """Before outcomes, keep unknown evidence distinct from a rejection."""
    result = _attach(plan, listing_radar.diagnose(plan, expected, evidence, scans))
    result["filter_audit"]["listing_windows"] = _windows(plan, expected, evidence, scans, result)
    return result


def compare(plan, expected, evidence, scans, receipt, outcomes):
    """After release, reuse the full replay checks and unchanged raw refs."""
    return _attach(plan, listing_radar.compare(plan, expected, evidence, scans, receipt, outcomes))
