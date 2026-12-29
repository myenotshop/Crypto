"""Synthetic roster changes for the pre-filter radar, with two clocks.

Trust a complete initial roster at sequence zero with no pending changes.
Each mark promises all changes effective through w have number <= last.
The caller retains the registration, each prefix and sealed snapshot receipt, then the
final feed digest and freeze receipt externally. Single immutable writer.
"""
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re

import audit_schedule as audit
import equity_grid as equity
import linked
import m1_turnover
import entry_eligibility as entry
import exit_eligibility as closing
import radar_rehearsal as radar
import trial
import tick_horizon
from costs import require
from memory import as_bytes


@dataclass(frozen=True)
class Moment:
    snapshot: str
    open_ms: int
    at_ms: int
    decision_ms: int
    deadline_ms: int
    rule: m1_turnover.Minute


@dataclass(frozen=True)
class Plan:
    experiment: str
    source: str
    initial: tuple[str, ...]
    moments: tuple[Moment, ...]
    check_entries: bool = True
    exit_wait_ms: int | None = 0  # None only for legacy admission diagnostics
    grid: equity.Grid | None = None


@dataclass(frozen=True)
class Evidence:
    path: Path
    head: str
    prefixes: dict


def _ticker(uid):
    require(type(uid) is str and re.fullmatch(r"[A-Z0-9-]+#[1-9][0-9]*",uid),
            "Missing listing identity")
    return uid.split("#")[0]


def _window(plan, moment, names):
    return radar.Window(moment.snapshot, moment.decision_ms, tuple(names),
                        moment.open_ms, plan.source, moment.open_ms, moment.rule)


def pin(plan):
    require(type(plan) is Plan and type(plan.check_entries) is bool and type(plan.initial) is tuple and plan.initial
            and len(set(map(_ticker, plan.initial))) == len(plan.initial)
            and tuple(sorted(plan.initial)) == plan.initial
            and type(plan.moments) is tuple and plan.moments, "Bad initial roster")
    require(plan.exit_wait_ms is None or (plan.check_entries and
            type(plan.exit_wait_ms) is int and 0 <= plan.exit_wait_ms < 2**63),
            "Invalid exit evidence policy")
    for m in plan.moments:
        require(type(m) is Moment and all(trial.j.stamp(x) for x in
                (m.at_ms, m.deadline_ms, m.decision_ms))
                and type(m.open_ms) is int and m.open_ms < m.at_ms <= m.decision_ms
                and m.at_ms <= m.deadline_ms
                and (not plan.check_entries or m.decision_ms <= m.deadline_ms < m.decision_ms+60000)
                and type(m.rule) is m1_turnover.Minute
                and m.rule.end_ms <= m.at_ms < m.rule.end_ms + m1_turnover.MINUTE,
                "Bad listing schedule")
        if plan.exit_wait_ms is not None:
            require(trial.j.stamp(m.decision_ms+60000+plan.exit_wait_ms),"Exit cutoff overflow")
    if plan.grid is not None:
        equity.validate(plan.grid, plan.moments)
    # Validate and pin the engine and windows with the initial names only.
    seed = audit.Schedule(plan.experiment,tuple(_window(plan,m,plan.initial)
                                               for m in plan.moments))
    return trial.digest(as_bytes(["fixture-listing-v5",asdict(plan),radar.pin(seed),
                                  trial.digest(Path(equity.__file__).read_bytes()),
                                  trial.digest(Path(closing.__file__).read_bytes()),
                                  trial.digest(Path(entry.__file__).read_bytes()),
                                  trial.digest(Path(__file__).read_bytes())]))


def _read(plan, messages, cut):
    events, marks, prefix = {}, [], []
    last_got = 0
    for r in messages:
        require(type(r) is dict and trial.j.stamp(r.get("got_ms")), "Bad receipt clock")
        got = r["got_ms"]
        if got > cut:
            continue
        require(got >= last_got and r.get("source") == plan.source, "Bad feed order or source")
        last_got = got
        prefix.append(r)
        common = {"kind","source","got_ms"}
        if r.get("kind") == "mark":
            require(set(r) == common | {"through_ms","last"}
                    and trial.j.stamp(r["through_ms"]) and r["through_ms"] <= got
                    and type(r["last"]) is int and 0 <= r["last"] < 2**63,
                    "Invalid mark")
            marks.append((r["through_ms"],r["last"]))
        else:
            require(set(r) == common | {"seq","uid","effective_ms"}
                    and (r["kind"] in ("list","delist") or
                         (plan.check_entries and r["kind"] in ("stop","go")) or
                         (plan.exit_wait_ms is not None and r["kind"] in
                          ("stop_exit","go_exit","unclear")))
                    and trial.j.stamp(r["seq"])
                    and trial.j.stamp(r["effective_ms"]), "Bad change")
            _ticker(r["uid"])
            event = (r["effective_ms"], r["seq"], r["kind"], r["uid"])
            require(events.setdefault(r["seq"], event) == event, "Conflicting sequence")
    # A late event may disprove a previous guarantee, never repair a past cut.
    for w,n in marks:
        require(not any(e[0] <= w and e[1] > n for e in events.values()), "Broken mark")
    listed = list(plan.initial) + [e[3] for e in events.values() if e[2] == "list"]
    require(len(set(listed)) == len(listed), "Reused listing identity")
    terminal = {}
    for at,n,kind,uid in sorted(events.values()):
        require(uid not in terminal, "Change after final exclusion")
        if kind == "delist":
            terminal[uid] = at
    return events, marks, prefix


def _members(initial, events, at, strict):
    live = {_ticker(uid):(uid,0) for uid in initial}
    for effective, _, kind, uid in sorted(events.values()):
        if effective > at:
            break
        if kind not in ("list","delist"):
            continue
        ticker = _ticker(uid)
        if kind == "list":
            require(not strict or ticker not in live, "Overlapping listings")
            live[ticker] = (uid,effective)
        elif ticker in live and live[ticker][0] == uid:
            del live[ticker]
        else:
            require(not strict, "Unknown delisting")
    return dict(sorted(live.values()))


def before(plan, expected, snapshot, messages):
    """Call at A with the received prefix, before selecting any candidates."""
    require(pin(plan) == expected, "Registration changed")
    match = [m for m in plan.moments if m.snapshot == snapshot]
    require(len(match) == 1, "Unscheduled listing snapshot")
    at = match[0].at_ms
    events, _, prefix = _read(plan,messages,at)
    names = tuple(_members(plan.initial, events, at, False))
    return names, trial.digest(as_bytes([expected,snapshot,at,prefix,names]))


def _seal(expected, snapshot, prefix, path, head):
    return trial.digest(as_bytes(["listing-snapshot-v1", expected, snapshot, prefix,
                                  head, trial.digest(Path(path).read_bytes())]))


def seal_snapshot(archive, expected, snapshot, prefix, path, head):
    """Call immediately after export, before polling roles. Retain externally.

    The archive is a single-writer, create-once store separate from the scans.
    The returned receipt replaces the bare prefix in Evidence.prefixes.
    Re-registration or replacement of the trusted archive is outside this model.
    """
    require(type(prefix) is str and type(head) is str and head, "Missing capture identity")
    rows = trial.j.load(path, head)
    require(sum(r["kind"] == "snapshot" and r["id"] == snapshot for r in rows) == 1,
            "Wrong snapshot export")
    receipt = dict(prefix=prefix, seal=_seal(expected, snapshot, prefix, path, head))
    name = trial.digest(as_bytes([expected, snapshot])) + ".capture"
    trial.persist(Path(archive)/name, as_bytes(receipt))
    return receipt


def _verify_scans(expected, evidence, scans, rows, *, allow_missing=False):
    require(set(scans) <= set(evidence.prefixes), "Unscheduled scan")
    for row in rows:
        sid = row["snapshot"]
        saved = evidence.prefixes[sid]
        require(type(saved) is dict and set(saved) == {"prefix", "seal"},
                f"Missing snapshot receipt: {sid}")
        scan = scans.get(sid)
        if scan is None or not Path(scan.path).exists():
            require(allow_missing, f"Missing snapshot: {sid}")
            continue
        require(saved["seal"] == _seal(expected, sid, row["prefix"], scan.path, scan.head),
                f"Snapshot changed after capture: {sid}")


def _messages(evidence):
    raw = Path(evidence.path).read_bytes()
    require(trial.digest(raw) == evidence.head, "Listing journal changed")
    msgs = json.loads(raw)
    require(type(msgs) is list and raw == as_bytes(msgs), "Incomplete listing capture")
    return msgs


def resolve(plan, expected, evidence):
    """Report unavailable denominators explicitly, independent of scan files."""
    require(pin(plan) == expected, "Registration changed")
    msgs = _messages(evidence)
    require(set(evidence.prefixes) == {m.snapshot for m in plan.moments},
            "Incomplete listing capture")
    deadline = max(m.deadline_ms for m in plan.moments)
    if plan.exit_wait_ms is not None:
        deadline = max(m.decision_ms+60000+plan.exit_wait_ms for m in plan.moments)
    _, _, kept = _read(plan,msgs,deadline)
    require(len(kept) == len(msgs), "Outside registered capture")
    rows = []
    for m in plan.moments:
        names, receipt = before(plan,expected,m.snapshot,msgs)
        saved = evidence.prefixes[m.snapshot]
        require(receipt == (saved.get("prefix") if type(saved) is dict else saved),
                "Changed pre-filter feed")
        events, marks, _ = _read(plan,msgs,m.deadline_ms)
        covers = [n for w,n in marks if w >= m.at_ms]
        row = dict(snapshot=m.snapshot, at_ms=m.at_ms, deadline_ms=m.deadline_ms,
                   known=list(names), actual=None, missed=None, gone=None,
                   prefix=receipt, status="no_mark")
        rows.append(row)
        if not covers:
            continue
        need = min(covers)
        if sum(n <= need for n in events) != need:
            row["status"] = "gap"
            continue
        live = _members(plan.initial,events,m.at_ms,True)
        row.update(actual=list(live), missed=sorted(set(live)-set(names)),
                   gone=sorted(set(names)-set(live)), status="verified")
        if list(live) != list(names):
            row["status"] = "different"
        elif not names:
            row["status"] = "empty_universe"
        elif any(start > m.rule.end_ms-m1_turnover.MINUTE for start in live.values()):
            row["status"] = "partial_listing_minute"
    return rows


def _capture_times(m, row):
    require(row["at_ms"] == m.at_ms and row.get("roster_at_ms") == m.at_ms
            and row.get("roster_recorded_ms") == m.at_ms, "Wrong roster capture time")


def diagnose(plan, expected, evidence, scans):
    """Read-only coverage. No outcomes, no execution, no inferred skips.

    A partial roster cannot certify the denominator. Keep known and actual
    membership separate even for a single missing mark. Never repair captures.
    """
    rows = resolve(plan, expected, evidence)
    if not all(r["status"] == "verified" for r in rows):
        return dict(status="unverified_listing", listings=rows, actual_pairs=None,
                    counts=None, checks=None)
    _verify_scans(expected, evidence, scans, rows, allow_missing=True)
    schedule = _schedule(plan, rows)
    observed = radar.inspect(schedule, radar.pin(schedule), scans)
    checks = []
    for m, row in zip(plan.moments, observed, strict=True):
        status = row["status"]
        if status != "missing":
            _capture_times(m, row)
        proof = row.get("selection")
        for uid in row["symbols"]:
            routing = None
            quality = proof["classes"][uid] if proof else None
            if proof:
                routing = "rejected" if uid in row["rejected"] else "candidate"
            answers = {a["actor"]:a["status"] for a in row.get("answers", [])
                       if a["symbol"] == uid}
            checks.append(dict(snapshot=m.snapshot, uid=uid, status=status,
                               recorded=routing, quality=quality,
                               confirmed=routing if quality == "confirmed" else None,
                               answers=answers or None))
    counts = radar._counts(observed)
    complete = all(r["status"] in ("empty", "no_signal", "decided") for r in observed)
    require(len(checks) == counts["pairs"]["planned"], "Broken listing denominator")
    return dict(status="covered" if complete else "partial", listings=rows,
                actual_pairs=len(checks), counts=counts, checks=checks)


def _schedule(plan, rows):
    return audit.Schedule(plan.experiment, tuple(
        _window(plan,m,r["known"]) for m,r in zip(plan.moments,rows,strict=True)))


def _bind(plan, expected, evidence, scans):
    rows = resolve(plan,expected,evidence)
    require(all(r["status"] == "verified" for r in rows), "Unverified listing coverage")
    _verify_scans(expected, evidence, scans, rows)
    schedule = _schedule(plan, rows)
    key = radar.pin(schedule)
    observed = radar.inspect(schedule,key,scans)
    for m, r in zip(plan.moments,observed,strict=True):
        require(r["status"] != "missing", f"Missing snapshot: {m.snapshot}")
        _capture_times(m, r)
    requests, sales = [], []
    if plan.check_entries:
        messages = _messages(evidence)
        requests = entry.decisions(plan,messages,observed,_read)
        if plan.exit_wait_ms is not None:
            sales = closing.decisions(plan,messages,requests,_read)
        if any(x["status"] == "unproven" for x in requests+sales):
            _,_,group,refs = radar._checked(schedule,key,scans)
            entry.check_budget(requests+sales,audit.joint_capacity(group,audit.pin(group),refs))
    digest = trial.digest(as_bytes([expected,evidence.head,rows,key,requests,sales]))
    return schedule,key,digest,rows,requests,sales


def freeze(plan, expected, evidence, scans, assignments):
    schedule,key,digest,_,requests,sales = _bind(plan,expected,evidence,scans)
    frozen = radar.freeze(schedule,key,scans,assignments)
    if plan.exit_wait_ms is not None:
        return digest,frozen,requests,sales
    return (digest,frozen,requests) if plan.check_entries else (digest,frozen)


def _validate(plan,receipt,digest,requests,sales):
    require(receipt[0] == digest, "Listing receipt changed")
    if plan.check_entries:
        require(len(receipt) == (4 if plan.exit_wait_ms is not None else 3)
                and as_bytes(receipt[2]) == as_bytes(requests),
                "Attempt journal changed")
    if plan.exit_wait_ms is not None:
        require(as_bytes(receipt[3]) == as_bytes(sales),"Exit journal changed")


def release_next(plan, expected, evidence, scans, receipt, outcomes, loader):
    schedule,key,digest,_,requests,sales = _bind(plan,expected,evidence,scans)
    _validate(plan,receipt,digest,requests,sales)
    return radar.release_next(schedule,key,scans,receipt[1],outcomes,loader)


def _by_net(witnesses):
    """Index compatible paths without taking a product of role marginals.

    Counts refer to witnesses, not frequencies. A missing drawdown stays
    unknown, even if another path with the same net has an exact value.
    """
    groups = {}
    seen = set()
    for row in witnesses:
        ids = tuple(row["indices"])
        accounts = row["accounts"]
        require(len(ids) == len(accounts) == 3 and ids not in seen,
                "Invalid joint path indices")
        seen.add(ids)
        net = tuple(a["net"] for a in accounts)
        require(all(type(n) is int for n in net), "Expected settled accounts")
        values = []
        for a in accounts:
            curve = a["valuation"]
            values.append(curve["drawdown"]["exact"] if curve["status"] == "complete" else None)
        groups.setdefault(net, {}).setdefault(tuple(values), []).append(ids)

    summary = []
    for net, variants in sorted(groups.items()):
        # Partial triples can still prove variation in a known component.
        changed = any(len({dd[i] for dd in variants if dd[i] is not None}) > 1
                      for i in range(3))
        missing = any(None in triple for triple in variants)
        rows = [dict(drawdown=triple, indices=sorted(ids))
                for triple, ids in variants.items()]
        summary.append(dict(net=net, complete=not missing,
                            varies_by_order=None if missing and not changed else changed,
                            variants=sorted(rows, key=lambda r: r["indices"][0])))
    return summary


def _summarize_drawdowns(report):
    """Keep settlement scenarios and the atomic reservation model separate."""
    if report["status"] not in ("complete", "partial_ideas"):
        return
    summary = dict(basis="retrospective_grid", varies_at_equal_net={})
    for mode in ("shared", "separate"):
        groups = _by_net(report[mode])
        summary[mode] = groups
        flags = {group["varies_by_order"] for group in groups}
        summary["varies_at_equal_net"][mode] = (
            True if True in flags else False if flags == {False} else None)
    report["drawdown_by_net"] = summary


def _permission_search(plan, messages, at, cut, joint):
    """Search one covered sequence gap at the requested deadline.

    Build a bounded search over effective times and identities. A change can
    refer to a known identity, or to a new listing. A new UID that occurs
    nowhere else cannot repair a visible change. Its only possible effect
    on these entries is neutral, represented by a fresh ticker.
    """
    m, = plan.moments
    events, marks, prefix = _read(plan, messages, cut)
    need = min((n for through, n in marks if through >= at), default=None)
    if need is None:
        return "no_mark", None, {}
    seen = [n for n in events if n <= need]
    if joint and len(seen) == need:
        if any(kind == "unclear" for _, _, kind, _ in events.values()):
            return "unknown_scope", None, {}
        return None, None, (prefix, (), ())
    if need - len(seen) != 1:
        return "not_one_gap", None, {}
    # Do not allocate a range up to an untrusted 63-bit sequence number.
    missing = need * (need + 1) // 2 - sum(seen)
    if any(kind == "unclear" for _, _, kind, _ in events.values()):
        return "unknown_scope", missing, {}
    if len(prefix) > 64 or len(plan.initial) > 64:
        return "search_limit", missing, {}
    start = 1 + max((w for w, n in marks if n < missing), default=0)
    if start <= m.at_ms or cut <= m.at_ms:
        return "unsealed_snapshot", missing, {}

    # Ordering by (effective_ms, seq) is constant inside every open
    # interval. Include the equal-time cuts and the first integer after.
    times = {start, at, at+1, m.decision_ms, m.decision_ms+1}
    names = set(plan.initial)
    for when, _, _, uid in events.values():
        times.update((when, when+1))
        names.add(uid)
    times = sorted(t for t in times if t >= start and trial.j.stamp(t))
    tickers = {_ticker(uid) for uid in names}
    ticker = "GAP"
    while ticker in tickers:
        ticker += "X"
    kinds = ("list", "delist", "stop", "go")
    if plan.exit_wait_ms is not None:
        kinds += ("stop_exit", "go_exit", "unclear")
    if len(times) * (1 + len(kinds) * len(names)) > 4096:
        return "search_limit", missing, {}
    changes = [("list", ticker + "#1")]
    changes.extend((kind, uid) for uid in sorted(names) for kind in kinds)
    return None, missing, (prefix, times, changes)


def _permission_support(plan, messages, requests, *, joint):
    """Use the same completed feed for both UIDs and, optionally, both clocks.

    The joint view is retrospective. It never supplies an entry receipt,
    an execution time, or funds available at the earlier decision.
    """
    if len(plan.moments) != 1 or len(requests) != 2:
        return "outside_pair", None, {}
    m, = plan.moments
    at = m.decision_ms + linked.HORIZON if joint else m.decision_ms
    cut = at + plan.exit_wait_ms if joint else m.deadline_ms
    reason, missing, search = _permission_search(plan, messages, at, cut, joint)
    if reason:
        return reason, missing, {}
    prefix, times, changes = search
    proposals = (dict(source=plan.source, seq=missing, kind=kind, uid=uid,
                      effective_ms=when, got_ms=cut)
                 for kind, uid in changes for when in times)

    def decisions(events, marks, when, closing):
        return [dict(snapshot=m.snapshot, uid=r["uid"],
                     status=entry.verdict(plan.initial, events, marks, r["uid"],
                                          when, closing=closing)[0]) for r in requests]

    witnesses = {}
    # A gap at the first deadline may have been filled by the second.
    for proposal in proposals if missing is not None else (None,):
        try:
            completed = prefix if proposal is None else prefix + [proposal]
            events, marks, _ = _read(plan, completed, cut)
            buys = decisions(events, marks, m.decision_ms, False)
            sales = decisions(events, marks, at, True) if joint else []
        except ValueError:
            continue  # Contradicts a mark, membership, or state transition.
        for denied in entry.scenarios(buys):
            exits = [r for r in sales if (m.snapshot, r["uid"]) not in denied]
            for blocked in entry.scenarios(exits):
                key = (denied, blocked) if joint else denied
                if any(r["status"] == "unproven" for r in buys + exits):
                    # An unclear event cannot prove a specific outcome.
                    witnesses.setdefault(key, None)
                elif witnesses.get(key) is None:
                    witnesses[key] = proposal
    if not witnesses:
        return "no_completion", missing, {}
    return None, missing, witnesses


def _entry_support(plan, messages, requests):
    return _permission_support(plan, messages, requests, joint=False)


def _annotate_joint(plan, messages, requests, report):
    """Classify the original outer envelope without changing its accounts."""
    if len(plan.moments) != 1 or len(requests) != 2:
        return
    m, = plan.moments
    reason, missing, witnesses = _permission_support(plan, messages, requests, joint=True)
    checked = set()
    for branch in report["conditional_envelope"]:
        key = frozenset(branch["denied"]), frozenset(branch["blocked_exits"])
        checked.add(key)
        proposal = witnesses.get(key)
        state = "unchecked"
        if not reason:
            if key not in witnesses:
                state = "impossible"
            elif missing is None:
                state = "observed"
            elif proposal is not None:
                state = "witnessed"
        branch["joint_support"] = dict(status=state, hypothetical_change=proposal)
    require(witnesses.keys() <= checked, "Missing joint permission scenario")
    status = "unchecked" if reason else "checked"
    if reason == "no_completion":
        status = "inconsistent"
    elif missing is not None and None in witnesses.values():
        status = "partial"
    report["joint_evidence"] = dict(scope="retrospective_permissions", status=status,
                                    entry_deadline_ms=m.deadline_ms,
                                    through_ms=m.decision_ms+linked.HORIZON+plan.exit_wait_ms,
                                    missing_seq=missing, reason=reason)


def _annotate_entries(plan, messages, requests, report):
    reason, missing, witnesses = _entry_support(plan, messages, requests)
    scenarios = report["conditional_envelope"]
    supported = []
    for branch in scenarios:
        key = frozenset(branch["denied"])
        witness = witnesses.get(key)
        state = "unchecked"
        if witness is not None:
            state = "witnessed"
        elif not reason and key not in witnesses:
            state = "impossible"
        branch["entry_support"] = dict(status=state, hypothetical_change=witness)
        if witness is not None:
            supported.append(branch)
    status = "unchecked" if reason else "checked"
    if reason == "no_completion":
        status = "inconsistent"
    elif None in witnesses.values():
        status = "partial"
    detail = dict(scope="entry_only", missing_seq=missing, reason=reason, status=status,
                  retrospective_cash=None)
    report["entry_evidence"] = detail
    # Do not turn an entry witness into proof of permission to sell.
    # Even without exit checks, a capital skip could distinguish the
    # retrospective ledger from the actual reservation order.
    variants = report["entry_round"]["variants"]
    if (reason or plan.exit_wait_ms is not None or not variants
            or any(d["action"] == "skip" for v in variants for a in v["accounts"].values()
                   for d in a["decisions"])
            or not all(s["status"] == "complete" and s["shared"] for s in supported)):
        return
    require(len(supported) == len(witnesses), "Missing entry scenario")
    detail["retrospective_cash"] = sorted({tuple(a["cash"] for a in row["accounts"])
                                           for s in supported for row in s["shared"]})


def compare(plan, expected, evidence, scans, receipt, outcomes):
    schedule,key,digest,rows,requests,sales = _bind(plan,expected,evidence,scans)
    _validate(plan,receipt,digest,requests,sales)
    outcomes = list(outcomes)
    scenarios = []
    for denied in entry.scenarios(requests):
        possible = [r for r in sales if (r["snapshot"],r["uid"]) not in denied]
        for blocked in entry.scenarios(possible):
            report = closing.replay(schedule,key,scans,receipt[1],outcomes,denied,blocked,sales=sales)
            scenarios.append(dict(denied=sorted(denied),blocked_exits=sorted(blocked),
                                  status=report["status"],shared=report["shared"],
                                  separate=report["separate"]))
    if plan.grid is not None or sales or requests:
        _, group, refs = radar._restore(schedule,key,scans,receipt[1])
        sessions = []
        if refs:
            _, frozen, _, _ = audit._verify(group,audit.pin(group),refs,receipt[1][1])
            sessions = linked._verified(refs,frozen,outcomes)
    if sales:
        prices = {(p["source"][1]["id"],symbol):got
                  for p,result,_ in sessions
                  for symbol,got in result["future"]["received_ms"].items()
                  if result["future"]["prices"][symbol] is not None}
        tapes = {p["source"][1]["id"]: (p["tape"], result)
                 for p, result, _ in sessions if p["outcome_source"] == tick_horizon.SOURCE}
        following = {m.snapshot: n for m, n in zip(plan.moments, plan.moments[1:])}
        report["credit_checks"] = []
        for sale in sales:
            sid,uid = sale["snapshot"],sale["uid"]
            got,proof = prices.get((sid,uid)),sale["permission_ms"]
            earliest = max(got,proof) if got is not None and proof is not None else None
            report["credit_checks"].append(dict(snapshot=sid,uid=uid,price_ms=got,
                                                permission_ms=proof,permission_index=sale["permission_index"],
                                                earliest_credit_ms=earliest))
            if sid in tapes and sid in following:
                # Keep knowledge of the quote separate from sale permission,
                # cash and execution. Never pool messages from other windows.
                cfg, result = tapes[sid]
                moment = following[sid]
                fact = tick_horizon.decision_evidence(
                    result["future"]["through_ms"], cfg["cut_ms"], cfg["streams"][uid],
                    result["tape_messages"].get(uid, []), moment.decision_ms)
                require(fact["final"] == (result["exit_reasons"][uid] or "price")
                        and (got is None or fact["known_ms"] == got),
                        "Tape clock disagrees with verified outcome")
                report["credit_checks"][-1]["tape_at_next_decision"] = dict(
                    next_snapshot=moment.snapshot, **fact)
    if plan.grid is not None:
        equity.annotate(plan.grid, sessions, scenarios)
        for scenario in (scenarios if len(scenarios) > 1 else [report]):
            _summarize_drawdowns(scenario)
        report["equity_grid"] = dict(**asdict(plan.grid), age_ms=equity.tape.AGE,
                                     initial=linked.INITIAL, unit="synthetic_minor")
    if len(scenarios) > 1:
        gap = "unproven_exit" if any(r["status"]=="unproven" for r in sales) else "unproven_entry"
        report.update(status=gap,shared=None,separate=None,conditional_envelope=scenarios)
    if requests:
        report["ledger_basis"] = "retrospective"
        report["spendable_basis"] = "entry_round"
        report["price_messages"] = dict(
            untagged="independent_quote_envelope",
            members=[dict(snapshot=result["future"]["snapshot"], uid=uid,
                          message_id=message, received_ms=result["future"]["received_ms"][uid])
                     for _, result, _ in sessions
                     for uid, message in sorted(result["future"].get("price_message_ids", {}).items())])
        report["entry_round"] = entry.reservations(
            requests,sales,linked._scheduled(sessions,sales),linked)
        if plan.exit_wait_ms is not None and len(plan.moments) == 1:
            report["snapshot_exit_evidence"] = closing.snapshot_evidence(
                report["entry_round"], requests, sales, sessions)
        if plan.grid is not None:
            equity.annotate_reserves(plan.grid,sessions,report["entry_round"],requests)
        if len(scenarios) > 1:
            messages = _messages(evidence)
            if any(r["status"] == "unproven" for r in requests):
                _annotate_entries(plan, messages, requests, report)
            if plan.exit_wait_ms is not None:
                _annotate_joint(plan, messages, requests, report)
    report["exit_checks"] = plan.exit_wait_ms is not None
    report["planned_exits"] = sales if plan.exit_wait_ms is not None else None
    report["entry_checks"] = plan.check_entries
    report["attempts"] = requests if plan.check_entries else None
    report["listings"] = rows
    report["actual_pairs"] = sum(len(r["actual"]) for r in rows)
    require(report["actual_pairs"] == report["counts"]["pairs"]["planned"],
            "Unbalanced listing denominator")
    return report


def verify_report(plan, expected, evidence, scans, receipt, outcomes, saved):
    """Verify canonical report bytes against independently retained sources.

    Rebuild all cuts, including order-dependent prefixes and unresolved roles.
    A match certifies reproducibility for this build, not completeness of the
    market data. Never use a parsed copy of the report as its own receipt.
    """
    require(type(saved) is bytes, "Expected canonical report bytes")
    replay = compare(plan, expected, evidence, scans, receipt, outcomes)
    require(as_bytes(replay) == saved, "Saved listing report changed")
    return replay
