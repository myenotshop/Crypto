"""HQ-AUDIT-METHOD-26. External coverage check for nonempty synthetic snapshots.

Checks the pinned schedule and bounds before releasing outcomes.
The caller must keep the pin and the later receipt outside the run directory.
This cannot attest how the schedule was derived or when it was pinned.
"""
from dataclasses import dataclass
from pathlib import Path
from math import prod

import paired_order

import efficiency

import linked
import trial
from costs import require
from memory import as_bytes


@dataclass(frozen=True)
class Slot:
    snapshot: str
    decision_ms: int
    symbols: tuple[str, ...]


@dataclass(frozen=True)
class Schedule:
    experiment: str
    slots: tuple[Slot, ...]


def _modules():
    # Supplement trial._engine() and linked._receipt(). This verifies source
    # snapshots on disk, not a trusted runtime or package environment.
    return [[name, trial.digest(Path(__file__).with_name(name).read_bytes())]
            for name in ("costs.py", "memory.py", "audit_schedule.py", "efficiency.py")]


def pin(plan):
    """Register externally before collecting references, never from refs."""
    require(type(plan) is Schedule and type(plan.experiment) is str
            and plan.experiment.strip() == plan.experiment and plan.experiment
            and type(plan.slots) is tuple and plan.slots, "Missing schedule")
    ids, rows = set(), []
    last = -1
    for s in plan.slots:
        require(type(s) is Slot and type(s.snapshot) is str and s.snapshot
                and s.snapshot == s.snapshot.strip() and s.snapshot not in ids
                and type(s.decision_ms) is int and last <= s.decision_ms and s.decision_ms >= 0
                and type(s.symbols) is tuple and s.symbols
                and all(type(x) is str and x and x == x.strip() for x in s.symbols)
                and tuple(sorted(set(s.symbols))) == s.symbols, "Invalid slot")
        ids.add(s.snapshot)
        last = s.decision_ms
        rows.append([s.snapshot, last, list(s.symbols)])
    return trial.digest(as_bytes(["schedule-v1", plan.experiment, rows, _modules()]))


def check(plan, expected, refs):
    """Reject an unaccounted slot before writing any cohort file or reading outcomes."""
    require(pin(plan) == expected, "Schedule changed")
    observed, coverage = [], []
    for _, _, item in linked._inputs(refs):
        roster, snap = item["source"]
        symbols = tuple(sorted(roster["symbols"]))
        observed.append(Slot(snap["id"], item["input"]["decision_ms"], symbols))
        names = [c["symbol"] for c in snap["candidates"]] + list(snap["rejected"])
        require(tuple(sorted(names)) == symbols, "Incomplete roster")
        coverage.append(dict(snapshot=snap["id"], symbols=symbols,
                             candidates=tuple(sorted(c["symbol"] for c in snap["candidates"])),
                             rejected=dict(snap["rejected"])))
    require(tuple(observed) == plan.slots, "Unreconciled schedule")
    return coverage


def joint_capacity(plan, expected, refs):
    """Read-only admission for a complete comparison, without any outcomes.

    The limit applies before filtering for compatible orders. A no-entry
    account contributes one empty run. A gap precludes a full comparison.
    A pass does not certify the arrival of future prices.
    """
    refs = list(refs)
    coverage = check(plan, expected, refs)
    roles = linked.capacity(refs)
    require(set(roles) == {"local", "A", "B"}, "Need local, A and B")
    product = prod(r["path_bound_capped"] for r in roles.values())
    if any(r["gaps"] for r in roles.values()):
        state = "incomplete_decisions"
    elif any(r["paths"] != "excluded" or r["ties"] != "excluded" for r in roles.values()):
        state = "account_limit_possible"
    elif product > paired_order.MAX_TRIPLES:
        state = "triple_limit_possible"
    else:
        state = "admitted"
    return dict(status=state, accounts=roles, coverage=coverage, product_of_capped_bounds=product,
                limit=paired_order.MAX_TRIPLES)


def _admit(plan, expected, refs):
    report = joint_capacity(plan, expected, refs)
    require(report["status"] == "admitted", f"Joint comparison refused: {report['status']} ({report['product_of_capped_bounds']}, limit {report['limit']})")
    return report["coverage"]


def freeze(plan, expected, refs, assignments):
    """Return the externally retained (schedule, cohort, grouping) receipt."""
    refs = list(refs)
    _admit(plan, expected, refs)
    return expected, *efficiency.freeze(refs, assignments)


def _verify(plan, expected, refs, receipt):
    coverage = _admit(plan, expected, refs)
    registered, frozen, grouping = receipt
    require(registered == expected, "Wrong schedule receipt")
    _, warnings = efficiency.verify(refs, frozen, grouping)
    return coverage, frozen, grouping, warnings


def release_next(plan, expected, refs, receipt, outcomes, loader):
    refs = list(refs)
    _, frozen, _, _ = _verify(plan, expected, refs, receipt)
    return linked.release_next(refs, frozen, list(outcomes), loader)


def compare(plan, expected, refs, receipt, outcomes, *, denied=frozenset(), sales=()):
    """Keep every compatible witness, including paths with identical net totals.

    The order is always local, A, B. Mean values are rational strings or None.
    No probabilities, no inference and no ranking. Use this module's release_next
    only after retaining the full receipt outside the run directory.
    """
    refs, outcomes = list(refs), list(outcomes)
    coverage, frozen, grouping, warnings = _verify(plan, expected, refs, receipt)
    joint = linked.compare_three(refs, frozen, outcomes, denied=denied, sales=sales)
    result = dict(status=joint["status"], roles=joint["roles"], coverage=coverage,
                  idea_policy=efficiency.POLICY, overlap_warnings=warnings,
                  shared=None, separate=None)
    if joint["status"] != "complete":
        return result
    # Both calls replay the same verified inputs. Keep path indices to join
    # the measures, never zip the individual accounts or match by net alone.
    metrics = efficiency.report(refs, frozen, grouping, outcomes, denied=denied, sales=sales)
    for mode in ("shared", "separate"):
        rows = []
        for ids in joint[mode]["run_triples"]:
            values = []
            for role, i in zip(joint["roles"], ids, strict=True):
                account = joint["accounts"][role]
                m = metrics[role]["paths"][i]
                if account["status"] == "no_entry":
                    require(i == m["trades"] == m["ideas"] == m["net"] == 0, "Bad abstention")
                else:
                    run = account["diagnostic"]["runs"][i]
                    exits = [list(r["key"]) for r in run["ledger"] if r["action"] == "exit"]
                    require([r["key"] for r in m["closed"]] == exits
                            and (m["net"], m["fees"]) == (run["net"], run["fees"]),
                            "Divergent account replays")
                values.append({k: m[k] for k in ("net", "fees", "trades", "ideas",
                                                  "net_per_trade", "net_per_idea",
                                                  "idea_status", "overlaps")})
            usable = all(m["idea_status"] == "ok" for m in values)
            if not usable:
                result["status"] = "partial_ideas"
            rows.append(dict(indices=ids, accounts=tuple(values), idea_counts_valid=usable))
        result[mode] = rows
    return result
