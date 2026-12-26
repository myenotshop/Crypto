"""Exact two- and three-account sensitivity to uncertain timing in synthetic replays.

Use linked.compare_pair or linked.compare_three for verified inputs. Both clocks are always reported.
A combination of path indices is a witness, not an observation or a weight.
"""
from graphlib import CycleError, TopologicalSorter
from itertools import groupby, product
from math import prod

from costs import require

MAX_PAIRS = 65536
MAX_TRIPLES = 65536


def _runs(account):
    if account["status"] == "no_entry":
        return [dict(ledger=[], net=0, fees=0)]
    return account["diagnostic"]["runs"]


def _constraints(run, owner):
    """Bound each release by the adjacent decisions within its millisecond.

    Releases with no decision separating them commute. Do not turn the
    rendering order of such rows into an extra constraint.
    """
    edges = set()
    for _, rows in groupby(run["ledger"], key=lambda r: r["at_ms"]):
        previous = None
        pending = []
        for row in rows:
            if row["action"] == "exit":
                sale = ("exit", row["key"])
                if previous is not None:
                    edges.add((previous, sale))
                pending.append(sale)
            else:
                require(row["action"] in ("enter", "skip"), "Incomplete action")
                decision = (owner, row["key"])
                if previous is not None:
                    edges.add((previous, decision))
                edges.update((sale, decision) for sale in pending)
                previous = decision
                pending = []
    return edges


def _common_order(plans):
    # Use the entire frozen ranking. Restricting it to the intersection
    # would lose constraints from candidates selected by only one role.
    edges = set()
    for plan in plans:
        sid = plan["source"][1]["id"]
        order = sorted((-c["inputs"]["oi"]["value"], c["symbol"])
                       for c in plan["input"]["candidates"] if c["inputs"]["oi"] is not None)
        keys = [("both", (sid, symbol)) for _, symbol in order]
        edges.update(zip(keys, keys[1:]))
    return edges


def _compatible(*groups):
    graph = TopologicalSorter()
    for edges in groups:
        for before, after in edges:
            graph.add(after, before)
    try:
        graph.prepare()
    except CycleError:
        return False
    return True


def _matches(runs, common):
    """One acyclic order must witness the entire tuple of ledger indices."""
    edges = []
    for owner, paths in enumerate(runs):
        actor = "both" if common is not None else owner
        edges.append([_constraints(path, actor) for path in paths])
    for indices in product(*(range(len(paths)) for paths in runs)):
        facts = (role_edges[i] for role_edges, i in zip(edges, indices, strict=True))
        if _compatible(*facts, common or ()):
            yield indices


def _project(left, right, common):
    pairs = list(_matches((left, right), common))
    require(pairs, "No compatible replay")
    deltas = {left[i]["net"] - right[j]["net"] for i, j in pairs}
    return dict(run_pairs=pairs, net_differences=sorted(deltas))


def _triples(runs, common):
    # Preserve every ledger witness, even when several give the same totals.
    indices = list(_matches(runs, common))
    require(indices, "No compatible replay")
    totals = {tuple(paths[i]["net"] for paths, i in zip(runs, ix, strict=True))
              for ix in indices}
    return dict(run_triples=indices, net_triples=sorted(totals))


def compare_three(plans, accounts):
    """The caller fixes account order. No projection of partial or truncated data."""
    require(len(accounts) == 3, "Need three accounts")
    if any(a["status"] == "incomplete" for a in accounts):
        return dict(status="incomplete", shared=None, separate=None)
    runs = tuple(_runs(a) for a in accounts)
    if prod(map(len, runs)) > MAX_TRIPLES:
        return dict(status="triple_limit", shared=None, separate=None)
    return dict(status="complete", shared=_triples(runs, _common_order(plans)),
                separate=_triples(runs, None))


def compare(plans, left, right):
    """Indices refer to diagnostic.runs. For no_entry index 0 denotes flat cash."""
    if "incomplete" in (left["status"], right["status"]):
        return dict(status="incomplete", shared=None, separate=None)
    a, b = _runs(left), _runs(right)
    if len(a) * len(b) > MAX_PAIRS:
        return dict(status="pair_limit", shared=None, separate=None)
    return dict(status="complete", shared=_project(a, b, _common_order(plans)),
                separate=_project(a, b, None))
