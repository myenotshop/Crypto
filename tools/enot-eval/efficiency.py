"""Read-only diagnostics for linked.py's one-unit synthetic accounts.

One entry and one exit constitute a trade in this fixture. A thesis can
include several trades. No path weighting, ranking, training or live input.
"""
from fractions import Fraction
from pathlib import Path
import json

import linked
import trial
from costs import require
from memory import as_bytes


def _index(refs, rows):
    expected = {(plan["source"][1]["id"], c["symbol"])
                for _, _, plan in linked._inputs(refs) for c in plan["input"]["candidates"]}
    groups, symbols = {}, {}
    for snapshot, symbol, idea in rows:
        key = (snapshot, symbol)
        require(key in expected and key not in groups and type(idea) is str
                and bool(idea) and idea == idea.strip(), "Invalid or duplicate idea assignment")
        require(symbols.setdefault(idea, symbol) == symbol, "Mixed instruments in one fixture idea")
        groups[key] = idea
    require(groups.keys() == expected, "Missing idea assignment")
    return groups


def _version():
    return trial.digest(Path(__file__).read_bytes().replace(b"\r\n", b"\n"))


POLICY = "retain-trades-withhold-overlapping-ideas-v1"


def _warnings(refs, groups):
    """Adjacent entries suffice to detect risk, not to count actual overlaps."""
    previous, warnings = {}, []
    for folder, pin, plan in sorted(linked._inputs(refs), key=lambda r:r[2]["input"]["decision_ms"]):
        at = plan["input"]["decision_ms"]
        snap = plan["source"][1]["id"]
        for card in trial._read(folder, pin, plan):
            if card["status"] != "idea":
                continue
            row = card["row"]
            group = groups[snap, row["symbol"]]
            key = (row["actor"], group)
            if key in previous:
                earlier, first, cut = previous[key]
                if cut is None or at <= cut:
                    warnings.append(dict(role=key[0], idea=group, first=first, repeat=snap,
                                         first_ms=earlier, repeat_ms=at, cut_ms=cut))
            previous[key] = (at, snap, plan.get("tape", {}).get("cut_ms"))
    return warnings


def preview(refs, assignments):
    """Never use future prices or assume the account remains at its initial cash."""
    refs = list(refs)
    return _warnings(refs, _index(refs, assignments))


def _binding(refs, groups, frozen):
    return as_bytes(dict(cohort=frozen, version=_version(), policy=POLICY,
                         warnings=_warnings(refs, groups),
                         groups=[[*k, groups[k]] for k in sorted(groups)]))


def verify(refs, frozen, pin):
    raw = (refs[0][0]/"efficiency.json").read_bytes()
    require(trial.digest(raw) == pin, "Grouping changed")
    plan = json.loads(raw)
    groups = _index(refs, plan["groups"])
    require(raw == _binding(refs, groups, frozen), "Wrong cohort, policy or code")
    return groups, plan["warnings"]


def freeze(refs, assignments):
    """Call before releasing any outcome. Retain the returned pair externally."""
    refs = list(refs)
    groups = _index(refs, assignments)
    inputs, frozen = linked._prepare_freeze(refs)
    # Commit the key mapping before any cohort marker. On interruption the
    # same assignment may finish the remaining files, but no other may win.
    binding = refs[0][0]/"efficiency.json"
    require(binding.is_file() or not any((f/"cohort.json").exists() for f,_ in refs),
            "Missing prior grouping")
    raw = _binding(refs, groups, frozen)
    trial.persist(binding, raw)
    linked._publish_cohort(inputs, frozen)
    return frozen, trial.digest(raw)


def _ratio(value, n):
    return str(Fraction(value, n)) if n else None


def _measure(run, decisions, groups, observations):
    # Do not infer the number of trades from the number of decisions.
    eligible = {k for k, d in decisions.items() if d["status"] == "idea"
                and d["entry"] == "now" and not d.get("excluded") and not d.get("denied")}
    attempts, held, closed, totals, skipped = set(), {}, [], {}, []
    overlaps = []
    cash, gross, fees, last = linked.INITIAL, 0, 0, 0
    for r in run["ledger"]:
        k, action, t = tuple(r["key"]), r["action"], r["at_ms"]
        require(k in eligible and last <= t and cash == r["before"], "Wrong posting")
        last = t
        at, price, available, sale = observations[k]
        if action == "exit":
            require(k in held and available == t and type(sale) is int, "Unmatched exit")
            gain = sale - held.pop(k)
            net = gain - 2*linked.FEE
            require(net == r["net"], "Exit net mismatch")
            cash += sale - linked.FEE
            gross += gain
            group = groups[k]
            totals[group] = totals.get(group, 0) + net
            closed.append(dict(key=list(k), idea=group, net=net))
        else:
            require(k not in attempts and at == t, "Duplicate or mistimed proposal")
            attempts.add(k)
            if cash < price + linked.FEE:
                require(action == "skip" and r["reason"] == "capital", "Insufficient cash")
                skipped.append(list(k))
            else:
                require(action == "enter", "Missing entry")
                open_same = [list(old) for old in held if groups[old] == groups[k]]
                if open_same:
                    overlaps.append(dict(idea=groups[k], at_ms=t, opened=open_same,
                                         repeat=list(k)))
                cash -= price + linked.FEE
                held[k] = price
        fee = 0 if action == "skip" else linked.FEE
        require(fee == r["fee"] and cash == r["after"]
                and sum(held.values()) == r["locked"], "Cash or fee mismatch")
        fees += fee
    net = sum(totals.values())
    require(attempts == eligible and not held and not run["open_keys"]
            and net == run["net"] == gross - fees == cash - linked.INITIAL
            and (cash, fees, gross) == (run["cash"], run["fees"], run["gross_closed"]),
            "Unbalanced or incomplete account")
    # Cash and per-trade amounts remain auditable. Never silently remove
    # one trade, re-key it, or use the remaining groups as a denominator.
    if overlaps:
        for row in closed:
            row["assigned_key"] = row.pop("idea")
    return dict(net=net, fees=fees, gross=gross, cash=cash,
                idea_status="overlap" if overlaps else "ok", overlaps=overlaps,
                trades=len(closed), ideas=None if overlaps else len(totals), closed=closed,
                by_idea=None if overlaps else totals,
                capital_skips=skipped, net_per_trade=_ratio(net,len(closed)),
                net_per_idea=None if overlaps else _ratio(net,len(totals)), net_per_candidate=_ratio(net,len(groups)))


def report(refs, frozen, pin, receipts, *, denied=frozenset(), sales=()):
    """Every row is a possible path of one actor, never a paired comparison."""
    refs = list(refs)
    require(refs, "Empty group")
    groups, _ = verify(refs, frozen, pin)
    accounts = linked.evaluate(refs, frozen, receipts, denied=denied, sales=sales)
    _, sessions = linked._restore(refs, frozen, receipts)
    observations = {}
    for source, result, _ in linked._scheduled(sessions, sales):
        snap = source["source"][1]
        future = result["future"]
        for c in snap["candidates"]:
            s = c["symbol"]
            observations[snap["id"],s] = (source["input"]["decision_ms"],
                c["inputs"]["price"]["value"], result.get("credit_ms",future["received_ms"])[s], future["prices"][s])
    output = {}
    for actor, a in accounts.items():
        ds = {tuple(d["key"]): d for d in a["decisions"]}
        require(ds.keys()==groups.keys() and len(ds)==len(a["decisions"]), "Wrong coverage")
        item = dict(status=a["status"], counts=a["counts"], candidates=len(ds), paths=None)
        output[actor] = item
        if a["status"] == "incomplete":
            item["reason"] = a["partial"]["reason"] or "conditional_only"
            continue
        if a["status"] == "no_entry":
            require(all(d["status"] in ("wait", "pass") or d.get("denied") for d in ds.values()), "Unknown entry")
            runs = [dict(ledger=[], cash=linked.INITIAL, gross_closed=0, net=0, fees=0, open_keys=[])]
        else:
            require(a["status"] in ("order_sensitive","same_in_all_runs"), "Unknown status")
            runs = a["diagnostic"]["runs"]
        require(runs, "No paths")
        item["paths"] = [_measure(run,ds,groups,observations) for run in runs]
    return output
