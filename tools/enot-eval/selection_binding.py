"""Synthetic M1 selection and snapshot binding before any outcome.

Retain the registration, immutable archives and returned freeze receipt
externally. Single writer, no concurrent changes. Matching proofs attest
only the same received prefix, never write order or market authenticity.
"""
from pathlib import Path

import listing_radar as lr
import selection_attempt as attempts
import trial
from costs import require
from memory import as_bytes


def _observed(plan, expected, evidence, scans, listings):
    # An attempt may have stopped before attach. A bare listing prefix
    # is sufficient for that diagnosis, never for an existing snapshot.
    present = {sid for sid, scan in scans.items()
               if scan is not None and Path(scan.path).exists()}
    lr._verify_scans(expected, evidence, scans,
                     [r for r in listings if r["snapshot"] in present])
    if any(not row["known"] for row in listings):
        # An empty slot cannot be removed to build a smaller schedule.
        return [dict(status="unverified_schedule") for _ in listings]
    schedule = lr._schedule(plan, listings)
    observed = lr.radar.inspect(schedule, lr.radar.pin(schedule), scans)
    for m, obs in zip(plan.moments, observed, strict=True):
        if obs["status"] != "missing":
            lr._capture_times(m, obs)
    return observed


def diagnose(folder, archive, plan, expected, evidence, scans):
    """Read both sides without freezing or fetching any future prices."""
    listings = lr.resolve(plan, expected, evidence)
    observed = _observed(plan, expected, evidence, scans, listings)
    slots, witnesses, records = [], [], []
    for m, row, obs in zip(plan.moments, listings, observed, strict=True):
        state, result = attempts._read(folder, archive, expected, m, row)
        left = right = None
        if result is not None:
            records.append((m, result))
            witnesses.append(attempts._witness(m, result))
            left = trial.digest(result["proof"])
        # A stored filter_head by itself is not evidence of a valid tape.
        # inspect has replayed the proof and verified the recorded routes.
        if obs["status"] in ("empty", "no_signal", "decided", "missing_decisions"):
            right = obs["selection"]["head"]
            require(right, "Missing replayed filter head")
        if obs["status"] == "missing":
            relation = "missing_both" if left is None else "missing_snapshot"
        elif right is None:
            relation = "unverified_snapshot"
        elif left is None:
            relation = "missing_attempt"
        else:
            relation = "same_input" if left == right else "different_input"
        ready = (relation == "same_input" and row["status"] == "verified"
                 and state == "resolved_selection"
                 and obs["status"] in ("empty", "no_signal", "decided"))
        slots.append(dict(snapshot=m.snapshot, listing=row["status"], prefix=row["prefix"],
                          attempt=state, scan=obs["status"], relation=relation,
                          attempt_head=left, filter_head=right, ready=ready))
    # Preserve the strict engine checks. A zero unverified across epochs
    # must also stop release even though the engine treats streams separately.
    by_id = {s["snapshot"]: s for s in slots}
    for (sid, uid), finding in attempts._boundary_findings(records).items():
        by_id[sid]["ready"] = False
        by_id[sid].setdefault("boundary", {})[uid] = finding["reason"]
    attempts.m1.reconcile(witnesses)
    return dict(slots=slots, ready=all(s["ready"] for s in slots))


def _binding(folder, archive, plan, expected, evidence, scans):
    report = diagnose(folder, archive, plan, expected, evidence, scans)
    for row in report["slots"]:
        require(row["ready"], f"Selection binding failed: {row['snapshot']} {row['relation']} "
                f"{row['attempt']} {row['scan']} {row['listing']} {row.get('boundary', '')}")
    return trial.digest(as_bytes(["fixture-binding-v1", expected, evidence.head,
                                  evidence.prefixes, report["slots"]]))


def freeze(folder, archive, plan, expected, evidence, scans, assignments):
    """Complete all preflight checks before publishing any cohort files."""
    key = _binding(folder, archive, plan, expected, evidence, scans)
    frozen = lr.freeze(plan, expected, evidence, scans, assignments)
    return dict(binding=trial.digest(as_bytes([key, frozen])), frozen=frozen)


def _restore(folder, archive, plan, expected, evidence, scans, receipt):
    key = _binding(folder, archive, plan, expected, evidence, scans)
    require(type(receipt) is dict and set(receipt) == {"binding", "frozen"}
            and type(receipt["frozen"]) in (tuple, list)
            and len(receipt["frozen"]) >= 2
            and receipt["binding"] == trial.digest(as_bytes([key, receipt["frozen"]])), "Wrong selection binding receipt")
    return receipt["frozen"]


def release_next(folder, archive, plan, expected, evidence, scans, receipt, outcomes, loader):
    frozen = _restore(folder, archive, plan, expected, evidence, scans, receipt)
    return lr.release_next(plan, expected, evidence, scans, frozen, outcomes, loader)


def compare(folder, archive, plan, expected, evidence, scans, receipt, outcomes):
    frozen = _restore(folder, archive, plan, expected, evidence, scans, receipt)
    return lr.compare(plan, expected, evidence, scans, frozen, outcomes)
