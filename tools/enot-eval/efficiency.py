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


def freeze(refs, assignments):
    """Call before releasing any outcome. Retain the returned pair externally."""
    refs = list(refs)
    groups = _index(refs, assignments)
    frozen = linked.freeze(refs)
    raw = as_bytes(dict(cohort=frozen, version=_version(),
                        groups=[[*k, groups[k]] for k in sorted(groups)]))
    trial.persist(refs[0][0]/"efficiency.json", raw)
    return frozen, trial.digest(raw)


def _ratio(value, n):
    return str(Fraction(value, n)) if n else None


def _measure(run, decisions, groups, observations):
    # Do not infer the number of trades from the number of decisions.
    eligible = {k for k, d in decisions.items() if d["status"] == "idea"
                and d["entry"] == "now" and not d.get("excluded")}
    attempts, held, closed, totals, skipped = set(), {}, [], {}, []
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
                require(all(groups[open_key] != groups[k] for open_key in held),
                        "Overlapping entries of the same idea need fill-level accounting")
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
    return dict(net=net, fees=fees, gross=gross, cash=cash,
                trades=len(closed), ideas=len(totals), closed=closed, by_idea=totals,
                capital_skips=skipped, net_per_trade=_ratio(net,len(closed)),
                net_per_idea=_ratio(net,len(totals)), net_per_candidate=_ratio(net,len(groups)))


def report(refs, frozen, pin, receipts):
    """Every row is a possible path of one actor, never a paired comparison."""
    refs = list(refs)
    require(refs, "Empty group")
    raw = (refs[0][0]/"efficiency.json").read_bytes()
    require(trial.digest(raw) == pin, "Grouping changed")
    plan = json.loads(raw)
    require(plan["cohort"] == frozen and plan["version"] == _version(), "Wrong cohort or code")
    groups = _index(refs, plan["groups"])
    accounts = linked.evaluate(refs, frozen, receipts)
    _, sessions = linked._restore(refs, frozen, receipts)
    observations = {}
    for source, result, _ in sessions:
        snap = source["source"][1]
        future = result["future"]
        for c in snap["candidates"]:
            s = c["symbol"]
            observations[snap["id"],s] = (source["input"]["decision_ms"],
                c["inputs"]["price"]["value"], future["received_ms"][s], future["prices"][s])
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
            require(all(d["status"] in ("wait", "pass") for d in ds.values()), "Unknown entry")
            runs = [dict(ledger=[], cash=linked.INITIAL, gross_closed=0, net=0, fees=0, open_keys=[])]
        else:
            require(a["status"] in ("order_sensitive","same_in_all_runs"), "Unknown status")
            runs = a["diagnostic"]["runs"]
        require(runs, "No paths")
        item["paths"] = [_measure(run,ds,groups,observations) for run in runs]
    return output
