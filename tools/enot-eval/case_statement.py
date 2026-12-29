"""Offline historical statement for the fixed one-unit synthetic screen.

Keep the registration, decision token, disclosure token and statement token
independently. The statements are not live state, never a source for orders,
reconciliation of a real balance, or repair. Single immutable reader copy.
"""
import json

import case_screen as case
import decision_witness as witness
import linked
import listing_radar as lr
import radar_rehearsal as radar
import trial
from costs import require
from memory import as_bytes


def register(root, pin):
    require(not (root/"released").exists(), "Disclosure already started")
    args = case._restore(root, pin)[0]
    return witness.issue(*args)


def _args(root, pin):
    frozen = (root/"frozen").read_bytes()
    require(trial.digest(frozen) == pin, "Wrong decision registration")
    key, head, trial_pin, listing, prefix, receipt, engine = json.loads(frozen)
    require(engine == case._engine(), "Screen changed")
    evidence = lr.Evidence(root/"listings", listing, {case.SID:prefix})
    scan = radar.Scan(root/"source", head, (root/"trial", trial_pin), root/"minute")
    return case.PLAN, key, evidence, {case.SID:scan}, receipt


def decisions(root, pin, token):
    return witness.read(*_args(root, pin), *token)["slots"][case.SID]


def _account(report, role):
    summary = report["single_case"]
    if summary is not None:
        account = summary["values"][role]
        rows = account["ledger"]
        state = account["state"]
        dd = account["valuation"]["drawdown"]
        net, denied = account["net"], account["denied"]
    else:
        # Only the common entry prefix survives uncertainty of exit permission.
        require(report["status"] == "unproven_exit" and report["exit_facts"],
                "No independently confirmed prefix")
        entry = report["exit_facts"]["entries"][role]
        rows, denied = entry["rows"], entry["denied"]
        if entry["key"]:
            state, dd, net = "entry_only", None, None
        else:
            require(not rows and not denied and role == "B", "Ambiguous account")
            state, dd, net = "pass", dict(lower=0, upper=0, exact=0), 0
    cash, locked, fees = linked.INITIAL, 0, 0
    for row in rows:
        require(row["before"] == cash, "Discontinuous balance")
        action, fee = row["action"], row["fee"]
        if action == "skip":
            require(fee == 0 and row["after"] == cash and row["locked"] == locked
                    and row["reason"] == "capital", "Unexplained skip")
        elif action == "enter":
            require(not locked and fee == linked.FEE and row["locked"] > 0
                    and row["after"] == cash - row["locked"] - fee, "Wrong entry cost")
        else:
            require(action == "exit" and locked and not row["locked"] and fee == linked.FEE
                    and row["after"]-linked.INITIAL == row["net"], "Wrong exit cost")
        cash, locked = row["after"], row["locked"]
        fees += fee
    if summary is not None:
        require(fees == account["fees"], "Wrong fee total")
    require((net is None and locked > 0) or (not locked and net == cash-linked.INITIAL),
            "Wrong final balance")
    return dict(state=state, ledger=rows, denied=denied, last_confirmed_cash=cash,
                locked_at_last_event=locked, fees_confirmed=fees, net=net, drawdown=dd)


def _names():
    # Only the known fixed fixture paths. Never traverse a user's directory.
    names = ["frozen", "source", "listings", "minute", "released"]
    names += ["trial/"+f for f in ("plan.json", "cohort.json", "efficiency.json",
              "brain.jsonl", "seal.json", "outcome.json", "outcome.started")]
    names += ["trial/"+role+ext for role in witness.ROLES for ext in (".receipt", ".json")]
    return names


def _sources(root):
    return {name:trial.digest((root/name).read_bytes()) for name in _names()}


def record(root, pin, token, disclosure):
    """Archive an already verified outcome. Never reveal or call a policy."""
    sources = _sources(root)
    before = decisions(root, pin, token)
    require(before["status"] in ("decided", "no_signal"), "Incomplete decision")
    _, report = case.view(root, pin, disclosure)
    values = {role:_account(report, role) for role in witness.ROLES}
    require(sources == _sources(root), "Sources changed while reading")
    data = as_bytes(dict(kind="synthetic-statement-v1", pin=pin, decision=token[1],
                         disclosure=disclosure, accounts=values, sources=sources))
    return data, trial.digest(data)


def read(root, pin, token, disclosure, statement):
    """An archived fact stays separate from a recomputed full replay."""
    raw, stamp = statement
    require(type(raw) is bytes and trial.digest(raw) == stamp, "Changed statement")
    doc = json.loads(raw)
    require(doc["kind"] == "synthetic-statement-v1" and doc["pin"] == pin
            and doc["decision"] == token[1] and doc["disclosure"] == disclosure,
            "Wrong statement binding")
    require(set(doc["sources"]) == set(_names()), "Wrong statement inventory")
    before = decisions(root, pin, token)
    missing = []
    for name, expected in doc["sources"].items():
        if witness._check(root/name, expected) is None:
            missing.append(name)
    if not missing:
        require(record(root, pin, token, disclosure)[0] == raw, "Replay changed")
    return dict(scope="archived_only" if missing else "replayed", missing=missing,
                decisions=before, historical_accounts=doc["accounts"])
