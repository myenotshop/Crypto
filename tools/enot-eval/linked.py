"""Offline synthetic one-minute execution probe. Not a signal or a fill model.

One unit, integer minor units, fixed fee on each side. Entry at D is simulated
only for an explicit long idea with quote == trigger == observed price.
Cash becomes available on receipt of each synthetic exit price.
Separate accounts for separate actors. No inferred stop/target path.
"""
from bisect import bisect_left
from collections import Counter, deque
from pathlib import Path
import capital
import partial_results
import paired_order
import tick_horizon
import trial
from costs import require
from memory import as_bytes

HORIZON = 60000
FEE = 1
INITIAL = 101


def _inputs(refs):
    seen = set()
    versions = None
    source = None
    wait = None
    for folder, pin in refs:
        plan = trial._plan(folder, pin)
        snap = plan["source"][1]
        require(snap["mode"] == "fixture" and plan["input"]["needs"] == ["oi"],
                "Only fixtures with mandatory OI")
        require(snap["id"] not in seen, "Duplicate snapshot")
        seen.add(snap["id"])
        delay = plan["tape"]["cut_ms"] - plan["input"]["decision_ms"] - HORIZON if "tape" in plan else None
        if versions is None:
            wait = delay
            versions = plan["versions"]
            source = plan["outcome_source"]
        require(source == plan["outcome_source"], "Different outcome sources")
        require(wait == delay, "Different tape waits")
        require(versions == plan["versions"], "Different participants")
        yield folder, pin, plan


def _check_snapshot_order(inputs):
    """A role may need cash across simultaneous snapshots even for unknown cards."""
    by_time = {}
    for folder, pin, plan in inputs:
        by_time.setdefault(plan["input"]["decision_ms"], []).append((folder, pin, plan))
    for ms, group in sorted(by_time.items()):
        if len(group) < 2:
            continue
        active = {}
        for folder, pin, plan in group:
            for card in trial._read(folder, pin, plan):
                if card["status"] not in ("pass", "wait"):
                    active.setdefault(card["row"]["actor"], set()).add(plan["source"][1]["id"])
        for actor, snapshots in sorted(active.items()):
            if len(snapshots) > 1:
                raise ValueError(f"Need explicit snapshot sequence for {actor} at {ms}: "
                                 f"{sorted(snapshots)}")


def _bounds(times, wait):
    """Envelope for one selected set with complete prices. No exit data."""
    widths = Counter(times)
    ds = sorted(widths)
    forced = possible = cursor = right = 0
    last = -1
    largest = deque()
    paths = 1
    for d in ds:
        start = d + HORIZON
        end = ds[-1] if wait is None else start + wait
        left = bisect_left(ds, start)
        # Both ends move right. Give each exit the earliest unused D it can
        # reach, leaving later moments available for later windows.
        cursor = max(cursor, left)
        while right < len(ds) and ds[right] <= end:
            while largest and widths[ds[largest[-1]]] <= widths[ds[right]]:
                largest.pop()
            largest.append(right)
            right += 1
        while largest and largest[0] < left:
            largest.popleft()
        used = min(widths[d], right - cursor)
        cursor += used
        possible += used
        # Only a window filled entirely by decisions forces a collision.
        # Its right endpoint also covers every overlapping later forced window.
        if wait is not None and right - left == wait + 1 and start > last:
            forced += 1
            last = end
        # Each held exit can be placed in at most width + 1 slots.
        if largest:
            for _ in range(widths[d]):
                paths *= 1 + widths[ds[largest[0]]]
                if paths > capital.MAX_PATHS:
                    paths = capital.MAX_PATHS + 1
                    break
    return forced, possible, paths


def _can_enter(x):
    price = (x["inputs"]["price"] or {}).get("value")
    return (not x["gap"] and type(price) is int and price > 0
            and x["confirmation"] is not None and x["confirmation"]["value"] == price)


def _capacity(inputs):
    require(inputs, "Empty trial")
    first = inputs[0][2]
    wait = (first["tape"]["cut_ms"] - first["input"]["decision_ms"] - HORIZON
            if "tape" in first else None)
    roles = {role: ([], []) for role in sorted(first["versions"])}
    for folder, pin, plan in inputs:
        d = plan["input"]["decision_ms"]
        candidates = {c["symbol"]: c for c in plan["input"]["candidates"]}
        cards = trial._read(folder, pin, plan)
        require(len(cards) == len(candidates)*len(roles), "Incomplete decisions")
        for card in cards:
            row, status = card["row"], card["status"]
            if status in ("pass", "wait"):
                continue
            known, gaps = roles[row["actor"]]
            x = candidates[row["symbol"]]
            valid = _can_enter(x)
            if status in ("idea", "unspecified"):
                valid = (valid and row["side"] == "long"
                         and row["trigger"]["level"] == x["confirmation"]["value"])
            if status == "idea" and valid:
                known.append(d)
            else:
                gaps.append((d, valid))
    report = {}
    for role, (known, gaps) in roles.items():
        # Mirror partial_results.calculate: unsupported cases compute a prefix
        # only. Otherwise all subsets of possible gaps share the path budget.
        prefix = len(gaps) > partial_results.MAX_GAPS or not all(ok for _, ok in gaps)
        if prefix:
            cutoff = min(d for d, _ in gaps)
            selected = [d for d in known if d < cutoff]
            variants = 1
        else:
            selected = known + [d for d, _ in gaps]
            variants = 2 ** len(gaps)
        lo, hi, paths = _bounds(selected, wait)
        if variants > 1:
            lo = _bounds(known, wait)[0]
        cap = min(paths * variants, capital.MAX_PATHS + 1)
        report[role] = dict(min_if_priced=lo, max_ties=hi, prefix_only=prefix, gaps=len(gaps),
                            ties="excluded" if hi <= capital.MAX_TIES else
                                 "forced_if_priced" if lo > capital.MAX_TIES else "possible",
                            path_bound_capped=cap,
                            paths="excluded" if cap <= capital.MAX_PATHS else "possible")
    return report


def capacity(refs):
    """Read-only per-account check. No guarantee about joint products or missing exits."""
    inputs = list(_inputs(refs))
    _check_snapshot_order(inputs)
    return _capacity(inputs)


def _require_capacity(inputs):
    for role, risk in _capacity(inputs).items():
        if risk["ties"] != "excluded" or risk["paths"] != "excluded":
            raise ValueError(f"Unresolved comparison capacity for {role}: {risk}")


def freeze(refs):
    """Before any release, bind all answers, including missing ones, externally."""
    return _publish_cohort(*_prepare_freeze(refs))


def _prepare_freeze(refs):
    """Validate the entire group without writing. Single writer only."""
    rows = []
    inputs = list(_inputs(refs))
    for folder, pin, plan in inputs:
        state = trial.progress(folder, pin)
        require(not state["revealed"] and not (folder/"outcome.json").exists()
                and not (folder/"outcome.started").exists() and not (folder/"brain.jsonl").exists()
                and state["done"] == state["total"], "Need complete unrevealed decisions")
        rows.append(_receipt(folder, pin, plan))
    require(rows, "Empty trial")
    _check_snapshot_order(inputs)
    _require_capacity(inputs)
    frozen = trial.digest(as_bytes(rows))
    # A previously bound suffix must not strand a new prefix (single writer).
    for folder, _, _ in inputs:
        binding = folder/"cohort.json"
        require(not binding.exists() or (binding.is_file() and binding.read_bytes() == as_bytes(frozen)),
                "Cannot replace a sealed file")
    return inputs, frozen


def _publish_cohort(inputs, frozen):
    for folder, _, _ in inputs:
        trial.persist(folder/"cohort.json", as_bytes(frozen))
    return frozen


def _receipt(folder, pin, plan):
    return dict(pin=pin, answers={k:trial.digest((folder/(k+".json")).read_bytes())
                                 for k in plan["versions"]},
                code=[trial.digest(Path(m.__file__).read_bytes()) for m in (capital,trial,partial_results,paired_order)]
                     + [trial.digest(Path(__file__).read_bytes())])


def _restore(refs, frozen, receipts, *, message_times=None):
    """Check the whole original group, then the externally acknowledged prefix."""
    inputs = list(_inputs(refs))
    require(inputs and len(receipts) <= len(inputs), "Missing references")
    require(trial.digest(as_bytes([_receipt(*row) for row in inputs])) == frozen,
            "Decision set changed")
    for i, (folder, pin, plan) in enumerate(inputs):
        binding = folder/"cohort.json"
        require(binding.is_file() and binding.read_bytes() == as_bytes(frozen), "Cohort changed")
        state = trial.progress(folder, pin)
        require(state["done"] == state["total"], "Incomplete decisions")
        if i >= len(receipts):
            require(not (folder/"outcome.json").exists() and not (folder/"outcome.started").exists(),
                    "Unacknowledged outcome")
            if i > len(receipts):
                require(not state["revealed"] and not (folder/"brain.jsonl").exists(),
                        "Out-of-order release")
    _check_snapshot_order(inputs)
    _require_capacity(inputs)
    sessions = []
    if message_times is None:
        message_times = {}
    for (folder, pin, plan), receipt in zip(inputs, receipts):
        require(isinstance(receipt, dict), "Need external outcome receipt")
        result = trial._release(folder, pin, None, frozen, receipt, horizon_ms=HORIZON,
                                message_times=message_times)
        log = trial.j.load(folder/"brain.jsonl", result["head"])
        sessions.append((plan, result, log))
    return inputs, sessions


def release_next(refs, frozen, receipts, loader):
    """Persist the returned receipt externally before asking for another outcome."""
    message_times = {}
    inputs, _ = _restore(refs, frozen, receipts, message_times=message_times)
    require(len(receipts) < len(inputs), "Group already complete")
    folder, pin, _ = inputs[len(receipts)]
    result = trial._release(folder, pin, loader, frozen, None, horizon_ms=HORIZON,
                            message_times=message_times)
    return result["receipt"]


def _verified(refs, frozen, receipts):
    """Only a complete group with all external receipts can be accounted."""
    inputs, sessions = _restore(refs, frozen, receipts)
    require(len(inputs) == len(sessions), "Missing outcome receipts")
    if inputs[0][2]["outcome_source"] == tick_horizon.SOURCE:
        tick_horizon.verify_group(
            (stream, plan["tape"]["from_ms"], plan["tape"]["cut_ms"],
             result["tape_messages"].get(symbol, []))
            for plan, result, _ in sessions
            for symbol, stream in plan["tape"]["streams"].items())
    return sessions


def _scheduled(sessions, sales):
    """Overlay permission times without changing any verified price evidence.

    An unproven permission has no unconditional credit. Its hypothetical
    allowed branch retains the price clock under the scenario envelope.
    """
    if not sales:
        return sessions
    clocks = {(r["snapshot"],r["uid"]):r["permission_ms"] for r in sales
              if r["status"] == "allowed"}
    scheduled = []
    for plan, result, log in sessions:
        sid = plan["source"][1]["id"]
        future = result["future"]
        times = dict(future["received_ms"])
        for symbol, price_time in times.items():
            proof = clocks.get((sid,symbol))
            if proof is not None and price_time is not None and future["prices"][symbol] is not None:
                times[symbol] = max(price_time, proof)
        scheduled.append((plan,dict(result,credit_ms=times),log))
    return scheduled


def evaluate(refs, frozen, receipts, *, denied=frozenset(), sales=()):
    sessions = _scheduled(_verified(refs, frozen, receipts), sales)
    return {role:_account(role,sessions,denied=denied) for role in sessions[0][0]["versions"]}


def compare_pair(refs, frozen, receipts, left, right):
    """Both accounts share one verified group. Differences are left minus right.

    Both models share exit events. Only 'shared' synchronizes the decisions.
    Neither model is selected by realized net. No third account is implied.
    """
    sessions = _verified(refs, frozen, receipts)
    plans = [plan for plan, _, _ in sessions]
    roles = plans[0]["versions"]
    require(left != right and left in roles and right in roles, "Need two different trial roles")
    accounts = {role: _account(role, sessions) for role in (left, right)}
    comparison = paired_order.compare(plans, accounts[left], accounts[right])
    return dict(frozen=frozen, left=left, right=right, accounts=accounts, **comparison)


def compare_three(refs, frozen, receipts, *, denied=frozenset(), sales=()):
    """Simultaneous results for three separately funded synthetic accounts.

    run_triples and net_triples follow roles. Index 0 for no_entry is the
    unique empty ledger. All charges remain in accounts[role].diagnostic.runs
    for active accounts. No role is imputed or ranked.
    """
    sessions = _scheduled(_verified(refs, frozen, receipts), sales)
    plans = [plan for plan, _, _ in sessions]
    roles = ("local", "A", "B")
    require(set(plans[0]["versions"]) == set(roles), "Need local, A and B")
    accounts = {role: _account(role, sessions, denied=denied) for role in roles}
    comparison = paired_order.compare_three(plans, [accounts[r] for r in roles])
    return dict(frozen=frozen, roles=roles, accounts=accounts, **comparison)


def _intents(role,sessions):
    decisions, known, gaps = [], set(), []
    intents = {"idea": "now", "wait": "wait", "unspecified": None}
    counts = dict.fromkeys(("now", "excluded", "wait", "pass", "unspecified", "unknown"), 0)
    for plan, result, log in sessions:
        snap = plan["source"][1]
        d = plan["input"]["decision_ms"]
        rows = {r["id"]:r for r in log if r["kind"] == "card"}
        projected = {c["symbol"]: c for c in plan["input"]["candidates"]}
        for card in result["cards"]:
            if card["actor"] != role:
                continue
            s = card["symbol"]
            status = card["status"]
            original = rows[card["id"]]
            expected = "idea" if status in intents else "pass" if status == "pass" else "unknown"
            require(card["action"] == original["action"] == expected
                    and card.get("entry") == original.get("entry") == intents.get(status),
                    "Journal and decision disagree")
            key = (snap["id"],s)
            record = dict(key=key, card=card["id"], status=status, entry=card.get("entry"),
                          reason=card["reason"])
            if result["exit_reasons"]:
                record["exit_reason"] = result["exit_reasons"][s]
            if "tape" in plan:
                record["cut_ms"] = plan["tape"]["cut_ms"]
                record["proof_ms"] = result["future"]["received_ms"][s]
            decisions.append(record)
            if status not in ("idea", "unspecified"):
                counts[status if status in ("wait", "pass", "unspecified") else "unknown"] += 1
                if status not in ("pass", "wait"):
                    x = projected[s]
                    gaps.append((key, d, _can_enter(x)))
                continue
            view = trial.card_view(rows[card["id"]],log)
            quote = view["confirmation"]
            candidate = next(c for c in snap["candidates"] if c["symbol"]==s)
            price = candidate["inputs"]["price"]["value"]
            eligible = (view["usable_then"] and view["usable_now"] and quote["state"]=="ok"
                        and card["side"]=="long" and type(price) is int
                        and price == quote["value"] == card["trigger"]["level"])
            if status == "unspecified":
                counts["unspecified"] += 1
                gaps.append((key, d, eligible))
            elif not eligible:
                counts["excluded"] += 1
                record["excluded"] = "outside_fixture_execution_rule"
                gaps.append((key, d, False))
            else:
                counts["now"] += 1
                known.add(key)
    expected_keys = {(plan["source"][1]["id"], c["symbol"])
                     for plan, _, _ in sessions for c in plan["input"]["candidates"]}
    require(sum(counts.values()) == len(decisions) == len(expected_keys)
            and {record["key"] for record in decisions} == expected_keys,
            "Decision coverage mismatch")
    return decisions, known, gaps, counts, expected_keys


def _account(role,sessions,*,denied=frozenset(),blocked_exits=frozenset()):
    decisions, known, gaps, counts, expected_keys = _intents(role,sessions)
    # The listing layer fixes the same unavailable keys for all roles.
    # Keep the original card, even when it produces no cash posting.
    require(denied <= expected_keys, "Unscheduled entry decision")
    for record in decisions:
        if record["key"] in known and record["key"] in denied:
            record["denied"] = True
    known.difference_update(denied)
    if blocked_exits:
        require(not gaps and blocked_exits <= expected_keys, "Incomplete entry or wrong exit key")
        # An intentionally absent posting is distinct from an unpriced sale.
        # A missing price of a different, potentially executed sale remains unknown.
        ledger = partial_results._compare(sessions,known,INITIAL,FEE,blocked_exits=blocked_exits)
        partial = None
        if ledger and any(set(run["open_keys"])-blocked_exits for run in ledger["runs"]):
            if len(sessions) > 1:
                # Never turn a withheld exit into a priced sale when computing
                # the prefix for a different, missing price. Stop before the
                # first possible missing credit, including same-ms decisions.
                eligible = known - blocked_exits
                missing = [result["future"]["through_ms"]
                           for p, result, _ in sessions
                           for symbol, price in result["future"]["prices"].items()
                           if price is None and (p["source"][1]["id"], symbol) in eligible]
                require(missing, "Unexpected open sale without a missing quote")
                cutoff = min(missing)
                prefix = partial_results._compare(sessions, known, INITIAL, FEE,
                                                  before=cutoff, blocked_exits=blocked_exits)
                partial = partial_results._summarize(partial_results._runs(prefix), cutoff, "missing_exit")
                ledger = None
            else:
                # Single-snapshot summaries assume no mixed open position.
                require(all(not (set(run["open_keys"]) & blocked_exits) for run in ledger["runs"]),
                        "Missing unrelated exit price")
                ledger, partial = partial_results.calculate(sessions, known, [], INITIAL, FEE)
            require(partial and partial["reason"]=="missing_exit","Expected missing sale")
    else:
        ledger, partial = partial_results.calculate(sessions, known, gaps, INITIAL, FEE)
    status = "incomplete" if partial else ledger["status"] if ledger else "no_entry"
    return dict(outcome_source=sessions[0][0]["outcome_source"],
                decisions=decisions, diagnostic=ledger, status=status, counts=counts, partial=partial)
