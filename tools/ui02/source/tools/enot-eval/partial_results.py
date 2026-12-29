"""Conditional outcomes for the one-unit synthetic probe only.

A missing choice stays missing. The two hypothetical actions are used to
bound cash flows, never to edit a card, fill training data or rank actors.
"""
from itertools import product

import capital

MAX_GAPS = 6


def _compare(sessions, selected, initial, fee, before=None, *, blocked_exits=frozenset()):
    batches, exits = [], []
    for plan, result, _ in sessions:
        snap, inp = plan["source"][1], plan["input"]
        d = inp["decision_ms"]
        if before is not None and d >= before:
            continue
        candidates = [c for c in snap["candidates"] if (snap["id"], c["symbol"]) in selected]
        if not candidates:
            continue
        limits = inp["limits"]
        batches.append(capital.Batch(dict(snap, candidates=candidates), d,
                                     limits["price"], limits["oi"], fee))
        future = result["future"]
        for candidate in candidates:
            symbol = candidate["symbol"]
            # A known refusal keeps the buy and the original price evidence.
            if (snap["id"],symbol) in blocked_exits:
                continue
            value = future["prices"][symbol]
            # Horizon end alone never releases funds, even in a partial prefix.
            available = result.get("credit_ms",future["received_ms"])[symbol]
            if value is not None and (before is None or available < before):
                exits.append(capital.Exit((snap["id"], symbol), available, value, fee))
    return capital.compare(initial, batches, exits) if batches else None


def _runs(ledger):
    # No proposal is a possible zero cash flow in a hypothetical branch only.
    return ledger["runs"] if ledger else [dict(ledger=[], net=0, fees=0)]


def _summarize(runs, first, reason=None):
    # Identity of an entry is weaker than equality of the entire cash posting.
    # An entry may be certain while before/after balances remain unknown.
    common, entered_all, entered_any = None, None, set()
    for run in runs:
        rows = {tuple(sorted(r.items())) for r in run["ledger"]}
        common = rows if common is None else common & rows
        buys = {r["key"] for r in run["ledger"] if r["action"] == "enter"}
        entered_all = buys if entered_all is None else entered_all & buys
        entered_any.update(buys)
    bounded = reason is None
    nets = sorted({r["net"] for r in runs}) if bounded else None
    fees = sorted({r["fees"] for r in runs}) if bounded else None
    # Keep net, costs and filled keys together. Independent lists alone could
    # suggest impossible combinations, e.g. a positive result at zero fees.
    outcomes = None
    if bounded:
        unique = {(run["net"], run["fees"], tuple(r["key"] for r in run["ledger"]
                   if r["action"] == "enter")) for run in runs}
        outcomes = [dict(net=net, fees=paid, entered=list(keys)) for net, paid, keys in sorted(unique)]
    return dict(bounded=bounded, reason=reason, first_gap_ms=first, outcomes=outcomes,
                net=nets[0] if bounded and len(nets) == 1 else None,
                nets=nets, fees=fees, paths=len(runs) if bounded else None,
                sure=[r for r in runs[0]["ledger"] if tuple(sorted(r.items())) in common] if runs else [],
                certain_entries=sorted(entered_all or ()),
                dependent_entries=sorted(entered_any - entered_all) if bounded else None)


def calculate(sessions, known, gaps, initial, fee):
    """Return the ordinary ledger OR partial evidence. Never a pass-only baseline."""
    if not gaps:
        ledger = _compare(sessions, known, initial, fee)
        if not ledger or ledger["status"] != "incomplete":
            return ledger, None
        # An unpriced held exit can affect everything starting at its due time.
        open_keys = {key for run in ledger["runs"] for key in run["open_keys"]}
        first = min(result["future"]["through_ms"] for plan, result, _ in sessions
                    if any(sid == plan["source"][1]["id"] for sid, _ in open_keys))
    else:
        first = min(t for _, t, _ in gaps)

    def prefix(reason):
        # A gap can occur after a different missing exit. Never expose a
        # dependent row by truncating at the later boundary.
        cutoff = first
        for plan, result, _ in sessions:
            for symbol, value in result["future"]["prices"].items():
                if value is None and (plan["source"][1]["id"], symbol) in known:
                    cutoff = min(cutoff, result["future"]["through_ms"])
        try:
            earlier = _runs(_compare(sessions, known, initial, fee, before=cutoff))
        except ValueError:
            earlier = []
        return None, _summarize(earlier, cutoff, reason)

    if not gaps:
        return prefix("missing_exit")
    if len(gaps) > MAX_GAPS:
        return prefix("too_many_gaps")
    if not all(possible for _, _, possible in gaps):
        return prefix("unsupported_entry")

    runs = []
    for choices in product((False, True), repeat=len(gaps)):
        proposed = known | {key for (key, _, _), yes in zip(gaps, choices) if yes}
        try:
            variants = _runs(_compare(sessions, proposed, initial, fee))
        except ValueError:
            return prefix("unsupported_scenario")
        if len(runs) + len(variants) > capital.MAX_PATHS:
            return prefix("too_many_paths")
        if any(r["net"] is None for r in variants):
            return prefix("missing_exit")
        runs.extend(variants)
    return None, _summarize(runs, first)
