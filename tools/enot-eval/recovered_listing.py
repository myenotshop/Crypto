"""Read-only pre-outcome view for an externally registered synthetic replay.

diagnose() alone is a collection diagnostic. Partial groups cannot certify an
individual decision from a group digest. Return coverage gaps, never inferred
decisions or per-role totals, until the full capture matches the saved receipt.
Use a single, immutable copy, retaining registrations and receipts separately.
"""
import audit_schedule as audit
import listing_radar as lr
import radar_rehearsal as radar
from costs import require
from memory import as_bytes


def read(plan, expected, evidence, scans, receipt):
    status = lr.diagnose(plan, expected, evidence, scans)
    if status["status"] != "covered":
        # Restrict fields rather than copying raw answers or derived counts.
        gaps = {}
        for item in status["checks"] or ():
            if item["status"] not in ("no_signal", "decided", "empty"):
                gaps[item["snapshot"]] = item["status"]
        return dict(status=status["status"], actual_pairs=status["actual_pairs"],
                    gaps=gaps, decisions=None)
    require(isinstance(receipt, (list, tuple)) and len(receipt) ==
            2 + int(plan.check_entries) + int(plan.exit_wait_ms is not None),
            "Missing external listing receipt")
    require(isinstance(receipt[1], (list, tuple)) and len(receipt[1]) == 2,
            "Missing external capture")
    schedule, key, digest, _, requests, sales = lr._bind(plan, expected, evidence, scans)
    lr._validate(plan, receipt, digest, requests, sales)
    _, group, refs = radar._restore(schedule, key, scans, receipt[1])
    if refs:
        saved = receipt[1][1]
        require(isinstance(saved, (list, tuple)) and len(saved) == 3,
                "Missing external group")
        require(all((folder/"cohort.json").is_file() and
                    (folder/"cohort.json").read_bytes() == as_bytes(saved[1])
                    for folder, _ in refs), "Missing or changed group marker")
        audit._verify(group, audit.pin(group), refs, saved)
    return dict(status="covered", actual_pairs=status["actual_pairs"],
                gaps={}, decisions=status["checks"])
