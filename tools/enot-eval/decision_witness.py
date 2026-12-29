"""Historical facts for an isolated, immutable synthetic listing copy.

Issue once after freeze and before disclosure. Retain the returned digest and
the original external registration and receipt outside the mutable directory.
No filesystem writes. No fallback registration from damaged or older cases.
A match attests only to the decision at capture, never to execution or to
the consistency of later files. Keep recovery separate from release_next.
"""
import json
from pathlib import Path

import listing_radar as lr
import recovered_listing
import trial
from costs import require
from memory import as_bytes

ROLES = ("local", "A", "B")
FORMAT = "synthetic-decisions-v1"


def _binding(expected, evidence, receipt):
    return trial.digest(as_bytes([FORMAT, expected, evidence.head, evidence.prefixes, receipt]))


def _preflight(scans):
    for scan in scans.values():
        if scan.ref:
            folder, _ = scan.ref
            for name in ("brain.jsonl", "seal.json", "outcome.started", "outcome.json"):
                require(not (folder/name).exists(), "Disclosure already started")


def issue(plan, expected, evidence, scans, receipt):
    """Call under the same single-writer discipline as the original freeze."""
    _preflight(scans)
    report = recovered_listing.read(plan, expected, evidence, scans, receipt)
    require(report["status"] == "covered", "Need complete capture")
    slots = {}
    for moment in plan.moments:
        sid = moment.snapshot
        scan = scans[sid]
        checks = [c for c in report["decisions"] if c["snapshot"] == sid]
        item = dict(head=scan.head, source=trial.digest(Path(scan.path).read_bytes()),
                    minute=trial.digest(Path(scan.proof).read_bytes()),
                    routing={c["uid"]: c["confirmed"] for c in checks})
        if scan.ref:
            folder, key = scan.ref
            item["pin"] = key
            item["answers"] = {role: (folder/(role+".receipt")).read_text("ascii")
                               for role in ROLES}
        slots[sid] = item
    _preflight(scans)
    raw = as_bytes(dict(binding=_binding(expected, evidence, receipt), slots=slots))
    return raw, trial.digest(raw)


def _check(path, expected):
    try:
        data = Path(path).read_bytes()
    except FileNotFoundError:
        return None
    require(trial.digest(data) == expected, "Changed historical evidence")
    return data


def _answers(folder, saved):
    output = {}
    for role in ROLES:
        digest = saved["answers"][role]
        raw = _check(folder/(role+".json"), digest)
        try:
            marker = (folder/(role+".receipt")).read_bytes()
        except FileNotFoundError:
            marker = None
        require(marker is None or marker == digest.encode("ascii"), "Changed answer receipt")
        if raw is None or marker is None:
            continue
        # Exact bytes of an answer validated by the original complete replay.
        # No policy re-run, no regeneration from the latest code or price.
        cards = json.loads(raw)["body"]["cards"]
        output[role] = {c["row"]["symbol"]: dict(status=c["status"],
                         reason=c["row"]["reason"], entry=c["row"].get("entry"),
                         trigger=c["row"]["trigger"], cancel=c["row"]["cancel"],
                         target=c["row"]["target"])
                        for c in cards}
    return output


def _slot(scan, saved):
    def gap(status):
        return dict(status=status, answers={}, routing=None)

    if scan is None:
        return gap("missing_snapshot")
    require(scan.head == saved["head"], "Wrong source")
    if _check(scan.path, saved["source"]) is None:
        return gap("missing_snapshot")
    if scan.proof is None or _check(scan.proof, saved["minute"]) is None:
        return gap("missing_minute")
    routing = saved["routing"]
    if "pin" not in saved:
        require(scan.ref is None, "Unexpected answers")
        return dict(status="empty", answers={}, routing=routing)
    answers = {}
    if scan.ref:
        folder, key = scan.ref
        require(key == saved["pin"], "Wrong decision plan")
        if _check(folder/"plan.json", key) is not None:
            answers = _answers(folder, saved)
    if len(answers) != len(ROLES):
        status = "missing_decisions"
    elif all(c["status"] == "pass" for role in answers.values() for c in role.values()):
        status = "no_signal"
    else:
        status = "decided"
    return dict(status=status, answers=answers, routing=routing)


def read(plan, expected, evidence, scans, receipt, raw, trusted_digest):
    """Verify the historical input and each surviving answer independently."""
    require(type(raw) is bytes and trial.digest(raw) == trusted_digest, "Wrong witness")
    doc = json.loads(raw)
    require(doc["binding"] == _binding(expected, evidence, receipt), "Wrong external receipt")
    listings = lr.resolve(plan, expected, evidence)
    require(all(r["status"] == "verified" for r in listings), "Unverified listing")
    require(set(scans) <= set(doc["slots"]), "Unscheduled scan")
    slots, total, previous = {}, 0, set(plan.initial)
    for row in listings:
        sid = row["snapshot"]
        slot = _slot(scans.get(sid), doc["slots"][sid])
        names = set(row["actual"])
        slot.update(expected=sorted(names), added=sorted(names-previous),
                    removed=sorted(previous-names))
        total += len(names)
        previous = names
        slots[sid] = slot
    return dict(scope="historical_decisions_only", slots=slots, actual_pairs=total)
