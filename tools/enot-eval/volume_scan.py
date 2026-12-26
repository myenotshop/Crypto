"""Synthetic volume admission before candidate construction, one record per symbol.

Rule checks scalar observations only. Minute requires trades and final counts.
"""
from pathlib import Path

import filter_evidence as ev
import trial
from costs import require


def select(rule, snapshot, at_ms, symbols, observations):
    """Retain the entire input and identify the chosen row, never impute zero."""
    if type(rule) is ev.m1.Minute:
        return ev.m1.select(rule, snapshot, at_ms, symbols, observations, ev.LABEL)
    ev.definition(rule)
    require(trial.j.word(snapshot) and trial.j.stamp(at_ms), "Bad scan identity")
    symbols = tuple(symbols)
    require(symbols and all(map(trial.j.word,symbols)) and len(set(symbols)) == len(symbols),
            "Missing or duplicate instrument")
    rows = [dict(r) for r in observations]
    index = ev._observations(rows,symbols,rule)
    best, ties = {}, set()
    for row in index.values():
        key = row["symbol"]
        stamp = (row["event_ms"],row["available_ms"])
        require(stamp[1] <= at_ms, "Observation after snapshot")
        if key not in best or stamp > best[key][0]:
            best[key] = (stamp,row)
            ties.discard(key)
        elif stamp == best[key][0]:
            ties.add(key)
    used, candidates, rejected, unresolved = {}, [], {}, {}
    for symbol in symbols:
        used[symbol] = None
        if symbol in ties:
            unresolved[symbol] = "ambiguous"
        elif symbol not in best or at_ms-best[symbol][0][0] > rule.max_age_ms:
            unresolved[symbol] = "no_data"
        else:
            row = best[symbol][1]
            used[symbol] = row["id"]
            if row["value"] < rule.reject_below:
                rejected[symbol] = ev.LABEL
            else:
                candidates.append(symbol)
    return dict(candidates=candidates, rejected=rejected, unresolved=unresolved,
                proof=ev.encode(rule,snapshot,at_ms,rows,used))


def attach(path, snapshot, result):
    """Single writer. Publish the evidence before inserting the snapshot."""
    require(snapshot["mode"]=="fixture" and not result["unresolved"], "Unresolved selection")
    require("filter_head" not in snapshot and snapshot["rejected"] == result["rejected"]
            and sorted(c["symbol"] for c in snapshot["candidates"]) == sorted(result["candidates"]),
            "Filter output changed")
    raw = result["proof"]
    trial.persist(Path(path),raw)
    return dict(snapshot,filter_head=trial.digest(raw))
