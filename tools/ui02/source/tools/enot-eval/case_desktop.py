"""Енот v0.1 «Разведчик». One local writer, one fixed synthetic example.

Keep receipts and disclosures separate from sessions. A disclosure claim
survives loss of both outcome copies. A start receipt survives a files-only
transfer and blocks old readers. Whole-profile rollback is out of scope.
"""
from datetime import datetime
from typing import NamedTuple
from html import escape
from pathlib import Path
import json
import os
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import re
import shutil
from textwrap import wrap
import uuid

import case_export
import case_screen as case
from costs import require
from memory import as_bytes
from trial import digest, persist


def inventory(folder):
    """Bind every file, including the exports and the original role replies."""
    entries = []
    for path in sorted(folder.rglob("*"), key=lambda p: p.relative_to(folder).as_posix()):
        require(not path.is_symlink() and not getattr(path, "is_junction", lambda: False)(),
                "Linked entry")
        require(path.is_dir() or path.is_file(), "Unexpected file type")
        entries.append([path.relative_to(folder).as_posix(),
                        None if path.is_dir() else digest(path.read_bytes())])
    return digest(as_bytes(entries))


EPISODE = re.compile(r"[0-9]{8}-[0-9]{6}-[a-f0-9]{10}")


def _directory(path):
    require(not path.is_symlink() and not getattr(path, "is_junction", lambda: False)()
            and path.is_dir(), "Bad storage")


LEGACY_GUARD = "legacy-started"
START = "started"
REFUSAL = "quote-refused"
EXPIRED = "idea-expired"
INPUT_REFUSAL = "input-refused"
QUOTE_GAP = "quote-gap"
DECISION_GAP = "decision-gap"
ROLE_FAILURE = "role-failure"
SELECTION = "selection-refused"
UNRESOLVED = "m1-unresolved"
PRIORITY = "oi-refused"
BUDGET = "budget-refused"
ORIGIN = "price-origin"
LATE_LISTING = "listing-late"


class LateListing(ValueError):
    """A sealed refusal, not a partially saved plan."""
    def __init__(self, name, times):
        self.name = name
        got, deadline = times
        self.reason = (f"Лента допуска · получено {got-case.D:+d} мс · "
                       f"срок {deadline-case.D:+d} мс")
        super().__init__(self.reason)


def _late_listing(stage):
    """Verify a capture overrun independently of the error text. Never trim the feed."""
    journal = stage / "journal"
    _directory(journal)
    require({p.name for p in stage.iterdir()} == {"journal"} and
            not (journal / "frozen").exists() and not (journal / "released").exists(),
            "Unexpected plan after refusal")
    raw = (journal / "listings").read_bytes()
    rows = json.loads(raw)
    require(type(rows) is list and rows and as_bytes(rows) == raw, "Incomplete listing journal")
    deadline = case.Q + case.PLAN.exit_wait_ms
    _, _, kept = case.lr._read(case.PLAN, rows, deadline)
    require(len(kept) < len(rows), "No late listing")
    # Check even the excluded suffix for malformed or out-of-order rows.
    case.lr._read(case.PLAN, rows, max(row["got_ms"] for row in rows))
    return [rows[len(kept)]["got_ms"], deadline]


def confirmation(raw, marker):
    # Unprefixed seals predate start receipts. A missing receipt must
    # never turn a prefixed seal into a valid older one.
    return (marker + "\n").encode("ascii") + raw if marker else raw


class PlanChanged(ValueError):
    """The displayed plan no longer identifies the selected episode."""


class IncompleteSave(ValueError):
    """Missing or unexpected stage. This does not identify the cause."""


CONFLICT = "tape-conflict"


class TapeConflict(ValueError):
    """A verified refusal, never an outcome or permission to try again."""

    def __init__(self, symbol, seq, event, deliveries):
        super().__init__("Conflicting trade prices")
        self.symbol, self.seq, self.event = symbol, seq, event
        self.prices = tuple(price for _, price in deliveries)
        self.deliveries = deliveries


def _conflict_record(stage, pin, result, expected_stamp=None):
    """Replay the failed group check, then identify a specific price contradiction."""
    _directory(stage)
    stamp = inventory(stage)
    require(expected_stamp is None or expected_stamp == stamp, "Changed refusal files")
    require({p.name for p in stage.iterdir()} == {"journal"}, "Unexpected refused stage")
    journal = stage / "journal"
    try:
        case.view(journal, pin, result)
    except ValueError as exc:
        failure = exc
    else:
        raise ValueError("Outcome was accepted")
    trial = journal / "trial"
    cfg = json.loads((trial / "plan.json").read_bytes())["tape"]
    messages = json.loads((trial / "outcome.json").read_bytes())["future"]["messages"]
    for symbol in (case.A, case.B):
        stream = cfg["streams"][symbol]
        if str(failure) != f"Broken tape portion (conflict): {stream}":
            continue
        cut = cfg["cut_ms"]
        seen = {}
        for row in messages[symbol]:
            if row["received_ms"] > cut or row["kind"] != "trade":
                continue
            if (row.keys() != case.tape.TRADE or row["stream"] != stream
                    or not case.tape._int(row["seq"], 0)
                    or not all(case.tape._int(row[k]) for k in ("event_ms", "received_ms", "price"))
                    or row["event_ms"] > row["received_ms"]):
                raise failure
            key = row["seq"], row["event_ms"]
            first = seen.setdefault(key, {})
            price, got = row["price"], row["received_ms"]
            first[price] = min(got, first.get(price, got))
            if len(first) == 2:
                deliveries = sorted((t, p) for p, t in first.items())
                evidence = [symbol, *key, deliveries]
                require(inventory(stage) == stamp, "Changed conflict")
                raw = as_bytes([CONFLICT, stage.parent.name, pin, result, stamp, cut, evidence])
                return raw, TapeConflict(*evidence)
    raise failure


def _tied_pair(selection):
    scores = selection["measured"]
    return (selection["candidates"] == [case.A, case.B]
            and scores[case.A]["value"] == scores[case.B]["value"])


def _refuse_selection(selection):
    # The comparison requires a unique leader. Do not let input order break ties.
    return not selection["unresolved"] and (
        selection["candidates"] != [case.A, case.B] or _tied_pair(selection))


class SelectionRefused(ValueError):
    """A complete M1 selection that cannot enter the teaching comparison."""

    def __init__(self, name, selection):
        self.tied = _tied_pair(selection)
        super().__init__("No unique M1 leader" if self.tied else "Unsupported fixture candidates")
        self.name = name
        self.selected = tuple(selection["candidates"])
        self.turnovers = {s: row["value"] for s, row in selection["measured"].items()}


class MinuteUnresolved(ValueError):
    """No decision is possible. Only report what was known at selection."""
    def __init__(self, name, selection):
        super().__init__("Unresolved M1 selection")
        self.name = name
        self.reasons = {s: selection["measured"][s]["reason"] for s in selection["unresolved"]}
        labels = {"missing_trades": "Не хватает сделок M1 к отбору",
                  "missing_count": "Нет итогового числа сделок M1 к отбору",
                  "stale": "Минута устарела к отбору",
                  "Changed trade": "Противоречивые данные сделки M1",
                  "Inconsistent final count": "Противоречивые данные о числе сделок M1"}
        self.lines = [f"{symbol} · {labels.get(reason, 'Данные M1 не прошли проверку')}"
                      for symbol, reason in self.reasons.items()]


def _selection_failure(selection):
    if selection["unresolved"]:
        return UNRESOLVED, MinuteUnresolved
    if _refuse_selection(selection):
        return SELECTION, SelectionRefused
    return None


def _select_minute(messages):
    names, _ = case.lr.before(case.PLAN, case.lr.pin(case.PLAN), case.SID, [])
    return case.volume_scan.select(case.M.rule, case.SID, case.M.at_ms, names, messages)


def _fixture_minute():
    # case_screen is part of the historical reader fingerprint. Keep the desktop
    # preflight separate and check byte parity on every accepted fixture.
    messages = []
    for symbol, prices in ((case.A, (55, 58, 57, 60)), (case.B, (75, 70, 72, 70)),
                           (case.C, (24, 25, 25, 24))):
        for i, price in enumerate(prices):
            at = case.T - 60000 + i * 15000
            messages.append(case.trade(i+1, at, price, 1, at+30, rule=case.M.rule, symbol=symbol))
        messages.append(case.count(len(prices), rule=case.M.rule, symbol=symbol))
    return _select_minute(sorted(messages, key=lambda row: row["got_ms"]))


def _selection_problem(stage, kind):
    journal = stage / "journal"
    _directory(journal)
    require({p.name for p in stage.iterdir()} == {"journal"} and
            {p.name for p in journal.iterdir()} == {"minute"}, "Unexpected selection files")
    raw = (journal / "minute").read_bytes()
    selection = _select_minute(json.loads(raw)["messages"])
    failure = _selection_failure(selection)
    require(selection["proof"] == raw and failure and failure[0] == kind,
            "Unverified selection refusal")
    return selection, failure[1]


def _selection_receipt(kind, name, stamp, selection):
    # Keep the complete-selection format byte-exact. Missing evidence
    # is not a rejection for low turnover, even with two valid leaders.
    if kind == UNRESOLVED:
        evidence = {s: selection["measured"][s] for s in selection["unresolved"]}
    else:
        evidence = selection["candidates"]
    return as_bytes([kind, name, stamp, evidence])


class PriorityRefused(ValueError):
    """The teaching screen requires strictly higher OI for A."""

    def __init__(self, name, scores):
        super().__init__("Unsupported fixture OI order")
        self.name = name
        self.scores = scores


class BudgetRefused(ValueError):
    """A valid price pair outside the single-position demonstration."""

    def __init__(self, name, amounts):
        super().__init__("Unsupported fixture budget")
        self.name = name
        self.start, self.fee, *costs = amounts
        self.costs = tuple(costs)
        self.reason = ("На первую покупку A не хватает средств." if costs[0] > self.start
                       else "Средств хватает на обе покупки.")


class PriceOriginRefused(ValueError):
    def __init__(self, name, evidence):
        super().__init__("Inconsistent synthetic reference price")
        self.name = name
        self.symbol, self.seq, self.price, self.received, self.value, self.available = evidence
        self.reason = (f"Цена среза {self.value} отличается от цены сделки {self.price}."
                       if self.price != self.value else
                       f"Срез опережает получение сделки на {self.received-self.available} мс.")


class _Origin(NamedTuple):
    symbol: str
    seq: int
    price: int
    received: int
    value: int
    available: int

    def problem(self):
        return self.price != self.value or self.received > self.available


def _origins(journal, before):
    """Only this generator reuses the last M1 price. No rule for independent feeds."""
    raw = (journal / "minute").read_bytes()
    require(digest(raw) == before["snapshot"]["filter_head"], "Changed minute")
    messages = json.loads(raw)["messages"]
    origins = []
    for candidate in before["snapshot"]["candidates"]:
        symbol = candidate["symbol"]
        field = candidate["inputs"]["price"]
        offset, seq, price, qty = before["minutes"][symbol][-1]
        event = before["row"]["m1_end_ms"] - 60000 + offset
        arrivals = [r["got_ms"] for r in messages if r["kind"] == "trade"
                    and r["symbol"] == symbol and r["seq"] == seq and r["price"] == price
                    and r["qty"] == qty and r["event_ms"] == event and r["got_ms"] <= before["row"]["at_ms"]]
        require(arrivals and field["source"] == "synthetic", "Unverified synthetic reference")
        origins.append(_Origin(symbol, seq, price, min(arrivals), field["value"], field["available_ms"]))
    return origins


def _origin_lines(before, origins):
    decision = before["row"]["decision_ms"]
    lines = ["Синтетика · срез повторяет цену последней сделки M1. Времена указаны до решения.",
             "Возраст среза относится к учебной записи. Свежесть рыночной цены не подтверждена."]
    for item in origins:
        offset = before["minutes"][item.symbol][-1][0]
        age = decision - (before["row"]["m1_end_ms"] - 60000 + offset)
        lines.append(f"{item.symbol} · сделка №{item.seq} по {item.price} · возраст {age} мс · "
                     f"получена {decision-item.received} мс · срез {item.value} получен {decision-item.available} мс")
        if item.problem():
            lines.append(f"{item.symbol} · Нарушение в записи. " + PriceOriginRefused("", item).reason)
    return lines


def _fixture_limit(stage, pin):
    # Only the sealed, pre-outcome journal can support this diagnosis. Do not
    # infer it from a rendering exception (the budget check shares its message).
    journal = stage / "journal"
    _directory(journal)
    require({p.name for p in stage.iterdir()} == {"journal"} and
            not (journal / "released").exists(), "Unexpected priority stage")
    _check_registration(journal, pin)
    before, _ = case.view(journal, pin)
    plan = case.trial._plan(journal / "trial", before["row"]["plan_pin"])["input"]
    visible = {r["symbol"]: r["inputs"]["oi"] for r in plan["candidates"]}
    raw = {r["symbol"]: r["inputs"]["oi"] for r in before["snapshot"]["candidates"]}
    require(set(visible) == set(raw) == {case.A, case.B} and
            all(visible[s] is not None and visible[s]["value"] == raw[s]["value"]
                for s in raw), "Unverified fixture OI")
    scores = visible[case.A]["value"], visible[case.B]["value"]
    if scores[0] <= scores[1]:
        return PRIORITY, scores, PriorityRefused
    start, fee = case.linked.INITIAL, case.linked.FEE
    snapshot = {r["symbol"]: r["inputs"]["price"]["value"]
                for r in before["snapshot"]["candidates"]}
    costs = {}
    for item in plan["candidates"]:
        symbol = item["symbol"]
        quote = item["confirmation"]
        price = snapshot[symbol]
        require(item["confirmation_state"] == "ok" and quote and quote["symbol"] == symbol
                and quote["value"] == price == item["inputs"]["price"]["value"],
                "Unverified fixture budget")
        costs[symbol] = price + fee
    if costs[case.A] > start or sum(costs.values()) <= start:
        return BUDGET, (start, fee, costs[case.A], costs[case.B]), BudgetRefused
    for item in _origins(journal, before):
        if item.problem():
            return ORIGIN, item, PriceOriginRefused
    return None


class QuoteMismatch(ValueError):
    """A rejected attempt has no accepted plan and cannot be revealed."""

    def __init__(self, name, differences):
        super().__init__("Entry quote mismatch")
        self.name = name
        self.differences = differences


class ExpiredIdea(ValueError):
    def __init__(self, name, differences):
        super().__init__("Idea expired at decision")
        self.name = name
        self.differences = differences


class InputRefused(ValueError):
    """Verified input gaps are distinct from a low score or an expired idea."""
    def __init__(self, name, differences):
        super().__init__("Required observation unavailable at decision")
        self.name = name
        self.differences = differences
        self.lines = []
        for symbol, field, reason, age, limit in differences:
            label = {"oi": "OI", "price": "Цена среза"}[field]
            message = {"missing": "нет наблюдения", "unavailable": "нет пригодных данных на срезе",
                       "revoked": "наблюдение отозвано",
                       "stale": f"возраст к решению {age} мс превышает предел {limit} мс"}[reason]
            self.lines.append(f"{symbol} · {label} · {message}")


def _field_reason(field, raw, at, decision, limits, revoked):
    if field in revoked:
        return "revoked", None
    if not raw or raw["value"] is None:
        return "missing", None
    times = [raw[key] for key in ("event_ms", "available_ms", "verified_ms")]
    if not case.trial.panel._usable(field, raw["value"], times, at, decision, None):
        return "unavailable", None
    age = decision - times[0]
    require(age > limits[field], "Usable input marked missing")
    return "stale", age


def _checked_snapshot(journal, plan):
    payload = plan["input"]
    limits = case.trial.j.LIMITS["scalp"]
    require(plan["style"] == "scalp" and payload["needs"] == ["oi"]
            and payload["limits"] == limits and payload["decision_ms"] == case.D
            and payload["at_ms"] == case.M.at_ms, "Wrong input contract")
    source, revoked = case.trial._source(journal/"source", plan["head"], case.SID, case.D)
    snap = source[1]
    require(as_bytes(source) == as_bytes(plan["source"]) and snap["mode"] == "fixture"
            and snap["at_ms"] == case.M.at_ms
            and digest((journal/"minute").read_bytes()) == snap["filter_head"],
            "Changed input source")
    return snap, revoked


def _input_problems(journal, plan, cards):
    """Replay the sealed source and masked inputs. Do not rank missing fields."""
    snap, revoked = _checked_snapshot(journal, plan)
    payload = plan["input"]
    limits = case.trial.j.LIMITS["scalp"]
    problems = []
    for candidate, item in zip(snap["candidates"], payload["candidates"], strict=True):
        symbol = candidate["symbol"]
        require(item["symbol"] == symbol, "Wrong input symbol")
        visible = json.loads(case.trial.packet(snap, symbol, case.trial.FIELDS,
                                               limits=limits, decision_ms=case.D))["inputs"]
        for field in case.trial.FIELDS:
            if field in revoked[symbol]:
                require(plan["audit"][symbol][field]["refs"] == revoked[symbol][field],
                        "Wrong input revocation")
                visible[field] = None
        require(as_bytes(visible) == as_bytes(item["inputs"]), "Changed participant inputs")
        if all(x is not None for x in visible.values()):
            continue
        group = [x for x in cards if x["row"]["symbol"] == symbol]
        require(item["gap"] and item["confirmation_state"] == "ok"
                and {x["row"]["actor"] for x in group} == set(case.ROLES)
                and all(x["status"] == "insufficient" and x["row"]["action"] == "unknown"
                        and x["row"]["reason"] == item["gap"] for x in group),
                "Unverified input refusal")
        for field in case.trial.FIELDS:
            if visible[field] is None:
                reason, age = _field_reason(field, candidate["inputs"].get(field), snap["at_ms"],
                                            case.D, limits, revoked[symbol])
                problems.append((symbol, field, reason, age, limits[field]))
    return problems


class QuoteUnconfirmed(ValueError):
    """Only report facts observable at the time of the decision."""
    def __init__(self, name, differences):
        super().__init__("No usable confirmation at decision")
        self.name = name
        self.differences = differences
        self.lines = []
        for symbol, state, value, event, received, decision in differences:
            if state == "missing":
                message = "к решению нет пригодной котировки"
            else:
                message = (f"котировка получена за {decision-received} мс до решения, "
                           "но к решению не подтверждена")
            self.lines.append(f"{symbol} · {message}")


def _quote_gaps(journal, plan, cards):
    """Replay only single observations. Never infer a late verification time."""
    snap, revoked = _checked_snapshot(journal, plan)
    quotes = []
    for symbol in (case.A, case.B):
        proof = plan["quote_evidence"][symbol]
        if proof is None:
            continue
        option, = proof["alternatives"]
        tick = option["quote"]
        require(option["count"] == 1 and not option["refs"] and tick
                and tick["symbol"] == symbol and type(tick["value"]) is int
                and tick["value"] > 0, "Unsupported quote evidence")
        quotes.append(tick)
    evidence = {}
    payload, audit = case.trial._project(snap, case.D, case.trial.j.LIMITS["scalp"],
                                         quotes, revoked, ["oi"], evidence=evidence)
    require(as_bytes(payload) == as_bytes(plan["input"])
            and as_bytes(audit) == as_bytes(plan["audit"])
            and as_bytes(evidence) == as_bytes(plan["quote_evidence"]),
            "Changed quote projection")
    gaps = []
    for item in payload["candidates"]:
        symbol, state = item["symbol"], item["confirmation_state"]
        if state == "ok":
            continue
        group = [x for x in cards if x["row"]["symbol"] == symbol]
        require(state in ("unverified", "missing") and item["confirmation"] is None
                and {x["row"]["actor"] for x in group} == set(case.ROLES)
                and all(x["status"] == "insufficient" and x["row"]["action"] == "unknown"
                        and x["row"]["confirmation"] is None and x["row"]["reason"] == item["gap"]
                        for x in group), "Unverified quote gap")
        proof = evidence[symbol]
        if state == "missing":
            require(proof is None, "Ambiguous missing quote")
            gaps.append((symbol, state, None, None, None, case.D))
        else:
            tick = proof["alternatives"][0]["quote"]
            gaps.append((symbol, state, tick["value"], tick["event_ms"], tick["available_ms"], case.D))
    return gaps


class DecisionMissing(ValueError):
    """The stored reply lacks a decision. Its cause is unknown."""
    def __init__(self, name, differences):
        super().__init__("Missing decision in recorded response")
        self.name = name
        self.differences = differences
        self.lines = []
        for symbol, role, kind in differences:
            detail = {"absent": "нет ключа", "null": "значение пустое"}[kind]
            self.lines.append(f"Роль «{case.NAMES[role]}» · нет решения по {symbol} · {detail}")


class RoleFailure(ValueError):
    """A failure applies to a role's entire response, not to each card."""
    def __init__(self, name, differences):
        super().__init__("Participant response unavailable")
        self.name = name
        self.differences = differences
        self.lines = []
        for role, failure, interrupted in differences["roles"]:
            detail = {
                "unavailable": ("есть след начала, неизвестно, состоялся ли вызов"
                                if interrupted else "участник недоступен, вызова не было"),
                "timeout": "один вызов, время ответа истекло",
                "error": "один вызов завершился ошибкой",
                "invalid": "один вызов, ответ не удалось записать в формате JSON",
            }[failure]
            self.lines.append(f"Роль «{case.NAMES[role]}» · {detail} · нет решений по обеим монетам")
        for symbol, price, quote in differences["prices"]:
            self.lines.append(f"{symbol} · цена среза {price}, котировка {quote}")


def _role_failures(journal, plan, cards):
    """_read already checked each reply and its two canonical cards."""
    trial = journal/"trial"
    failures = []
    for role in case.ROLES:
        body = json.loads(case.trial._path(trial, role).read_bytes())["body"]
        failure = body["failure"]
        if failure is None:
            continue
        interrupted = body["interrupted"]
        require(type(interrupted) is bool and (not interrupted or failure == "unavailable"),
                "Inconsistent call history")
        marker = trial/(role+".started")
        if failure == "unavailable" and not interrupted:
            require(not marker.exists(), "Unexpected prior call")
        else:
            start = json.loads(marker.read_bytes())
            require(start["pin"] == body["pin"] and start["role"] == role
                    and type(start["began_ns"]) is int
                    and (interrupted or start["began_ns"] == body["began_ns"]),
                    "Changed call marker")
        group = [x for x in cards if x["row"]["actor"] == role]
        require([x["row"]["symbol"] for x in group] == [case.A, case.B]
                and all(x["status"] == failure and x["row"]["action"] == "unknown" for x in group),
                "Incomplete role failure")
        failures.append((role, failure, interrupted))
    if not failures:
        return None
    failed = {role for role, _, _ in failures}
    require(set(plan["versions"]) == set(case.ROLES)
            and all(x["row"]["actor"] in failed or x["status"] in ("idea", "pass") for x in cards),
            "Mixed decision gaps")
    # Replay source, quotes and participant inputs before reporting prices.
    require(not _quote_gaps(journal, plan, cards), "Unconfirmed input")
    prices = []
    for item in plan["input"]["candidates"]:
        symbol = item["symbol"]
        price = item["inputs"]["price"]["value"]
        quote = item["confirmation"]["value"]
        require(type(price) is int and type(quote) is int and min(price, quote) > 0,
                "Invalid price comparison")
        if price != quote:
            prices.append((symbol, price, quote))
    return dict(roles=failures, prices=prices)


def _admission_problem(stage, *, legacy_quote=False):
    """Classify only a recorded discrepancy. Never turn a refusal into a plan."""
    journal = stage / "journal"
    require({p.name for p in stage.iterdir()} == {"journal"} and
            not (journal / "frozen").exists(), "Unexpected refusal stage")
    trial = journal / "trial"
    pin = digest((trial / "plan.json").read_bytes())
    plan = case.trial._plan(trial, pin)
    cards = case.trial._read(trial, pin, plan)
    candidates = plan["input"]["candidates"]
    require([x["symbol"] for x in candidates] == [case.A, case.B]
            and len(cards) == 2 * len(case.ROLES), "Unexpected refusal inputs")
    if any(item["inputs"][field] is None for item in candidates for field in case.trial.FIELDS):
        problems = _input_problems(journal, plan, cards)
        require(problems, "Missing input evidence")
        return INPUT_REFUSAL, problems
    if any(item["confirmation_state"] in ("missing", "unverified") for item in candidates):
        return QUOTE_GAP, _quote_gaps(journal, plan, cards)
    if not legacy_quote:
        failures = _role_failures(journal, plan, cards)
        if failures:
            return ROLE_FAILURE, failures
    invalid = [card["row"] for card in cards if card["status"] == "invalid"]
    if invalid:
        # Invalid cards lose their deadline. _read has verified the raw response
        # against the participant receipt and rebuilt each canonical card.
        expired = []
        missing = []
        for row in invalid:
            role, symbol = row["actor"], row["symbol"]
            if role not in case.ROLES:
                return None, []
            body = json.loads(case.trial._path(trial, role).read_bytes())["body"]
            if body["failure"] is not None:
                return None, []
            response = json.loads(body["response_json"])
            if not isinstance(response, dict):
                return None, []
            if symbol not in response or response[symbol] is None:
                missing.append((symbol, role, "absent" if symbol not in response else "null"))
                continue
            idea = response[symbol]
            if not isinstance(idea, dict) or idea.get("action") != "idea":
                return None, []
            end = idea.get("expires_ms")
            if type(end) is not int or not 0 < end <= row["at_ms"]:
                return None, []
            expired.append((symbol, role, end - row["at_ms"]))
        if missing:
            # Only explain a uniform gap. Mixed or interrupted replies are not
            # proof that missing keys alone stopped the comparison.
            if (expired or set(plan["versions"]) != set(case.ROLES)
                    or any(x["status"] not in ("idea", "pass", "invalid") for x in cards)
                    or any(x["gap"] for x in candidates)):
                return None, []
            _checked_snapshot(journal, plan)
            return DECISION_GAP, missing
        return EXPIRED, expired
    differences = []
    for item in candidates:
        symbol = item["symbol"]
        local, = [card for card in cards if card["row"]["actor"] == "local"
                  and card["row"]["symbol"] == symbol]
        quote = item["confirmation"]
        price = item["inputs"]["price"]["value"]
        require(not item["gap"] and item["confirmation_state"] == "ok"
                and quote and quote["symbol"] == symbol
                and local["status"] == "idea" and local["row"]["confirmation"] == quote
                and local["row"]["trigger"]["level"] == price
                and type(price) is int and type(quote["value"]) is int
                and min(price, quote["value"]) > 0, "Unverified quote refusal")
        if quote["value"] != price:
            differences.append((symbol, price, quote["value"]))
    return REFUSAL, differences


class StorageProbeFailed(OSError):
    """The profile failed a disposable write before the episode was touched."""


def _probe_paths(home):
    """Exercise the actual filesystem before reserving a plan or a reveal.

    The longest directory in this fixture ends in view/tmpXXXXXXXX (118
    relative ASCII characters). Its temporary file ends in /complete (127).
    The longest component is a 64-character identifier plus .capture.
    Test the resolved path too: exports use resolve(), the journal need not.
    """
    try:
        home.mkdir(parents=True, exist_ok=True)
        _directory(home)
        for parent in dict.fromkeys((home.absolute(), home.resolve(strict=True))):
            with TemporaryDirectory(dir=parent, prefix=".probe-") as tmp:
                root = Path(tmp)
                padding = 118 - len(root.name) - 2 - 72
                if padding < 1:
                    raise StorageProbeFailed("Unexpected temporary name")
                deepest = root / ("p" * padding) / ("x" * 72)
                deepest.mkdir(parents=True)
                with (deepest / "complete").open("xb"):
                    pass
    except OSError as exc:
        raise StorageProbeFailed("Profile write check failed") from exc


def _publish_receipt(target, receipt):
    """Publish once, with no cleanup pending inside the strict episode index.

    Use the same filesystem and the existing durable file writer. A process
    exit after the final link leaves only an unrelated index-level directory.
    Never reclaim or trust an old temporary directory during recovery.
    """
    with TemporaryDirectory(dir=target.parent.parent, prefix=".receipt-") as tmp:
        staged = Path(tmp) / "receipt"
        persist(staged, receipt)
        require(staged.read_bytes() == receipt, "Incomplete receipt")
        os.link(staged, target)


class RegistrationMismatch(ValueError):
    """The saved registration does not match the current reader."""


def _check_registration(journal, pin):
    # Diagnostic only. Do not change case_screen or its engine fingerprint.
    # No version number is stored, and mismatch alone cannot prove integrity.
    data = (journal / "frozen").read_bytes()
    require(digest(data) == pin, "Wrong external registration")
    record = json.loads(data)
    require(type(record) is list and len(record) == 7 and
            all(isinstance(x, str) and re.fullmatch(r"[a-f0-9]{64}", x)
                for x in (record[0], record[-1])), "Bad registration")
    if record[-1] != case._engine() or record[0] != case.lr.pin(case.PLAN):
        raise RegistrationMismatch("Registration changed")


def _missing_fee_labels(text, ext, missing):
    """Revise only the three adjacent rows of a verified missing-price card.

    Keep the pinned engine's renderer intact for earlier receipts. Preserve
    the SVG coordinates and never replace a cash line on its own: a known
    prohibition can have exactly the same recorded cash and fee.
    """
    boundary = r"(<br>)" if ext == "html" else r"(</text><text [^>]*>)"
    for account in missing:
        rows = account["ledger"]
        entry, = (row for row in rows if row["action"] == "enter")
        require(account["net"] is None and account["fees"] == entry["fee"]
                and not any(row["action"] == "exit" for row in rows),
                "Ambiguous missing-price fee")
        cash, fee = rows[-1]["after"], entry["fee"]
        symbol, price = account["key"][1], entry["locked"]
        original = (f"Свободно {cash} · комиссии {fee}", "Нет цены выхода",
                    f"{symbol} · вход по {price}")
        revised = (f"По журналу свободно {cash}", f"Комиссия за вход {fee}, за выход — ?",
                   f"{symbol} · вход {price}, нет цены выхода")
        pattern = ">" + boundary.join(re.escape(escape(s)) for s in original) + "<"
        a, b, c = map(escape, revised)
        text, changed = re.subn(pattern, lambda m: ">" + a + m[1] + b + m[2] + c + "<",
                                text, count=1)
        require(changed == 1, "Missing fee label in export")
    return text


def _comparison_panel(text, ext, report):
    """The legacy renderer prints pairs only for partial results."""
    cards, _ = case._accounts(report)
    lines = _comparison_lines(report, cards)
    title = "Разница чистых итогов. Без общего рейтинга."
    if ext == "html":
        panel = f"<section><h2>{title}</h2>"
        panel += "".join(f"<p>{escape(line)}</p>" for line in lines) + "</section>"
        require(text.count("<footer>") == 1, "Unexpected HTML footer")
        return text.replace("<footer>", panel + "\n<footer>")

    # Edit only our freshly generated SVG. Retain all nested chart offsets
    # and shift the entire tail (including an optional reserve) as one unit.
    root = ET.fromstring(text)
    namespace = "http://www.w3.org/2000/svg"
    for node in root.iter():
        node.tag = node.tag.removeprefix("{" + namespace + "}")
    root.set("xmlns", namespace)
    entry_note = case._entry_note(report)
    (parent, first), = [(g, i) for g in root.iter("g") for i, t in enumerate(g)
                        if t.tag == "text" and t.text == entry_note]
    tail = list(parent)[first:]
    del parent[first:]
    height = 38 + 22 * len(lines)
    ET.SubElement(parent, "rect", x="22", y="644", width="1036", height=str(height),
                  fill="#e4f6f2", rx="12")
    for i, value in enumerate([title, *lines]):
        label = ET.SubElement(parent, "text", x="38", y=str(668 + 22*i), fill="#152f49",
                              attrib={"font-family": "DejaVu Sans,sans-serif", "font-size": "16",
                                      "font-weight": "700" if not i else "400"})
        label.text = value
    ET.SubElement(parent, "g", transform=f"translate(0 {height})").extend(tail)
    total = int(root.attrib["height"]) + height
    require(root[0].tag == "rect" and root[0].get("height") == root.get("height"),
            "Unexpected SVG background")
    root[0].set("height", str(total))
    root.set("height", str(total))
    root.set("viewBox", f"0 0 {root.attrib['width']} {total}")
    return ET.tostring(root, encoding="unicode") + "\n"


# Keep the original engine and saved desktop v1–v4 pages byte-exact.
# Three plots need 3 * (304 + 40 padding + 2 border) + 2 * 12 gap.
# Use actual available width. Without container queries, keep a single column.
_M1_STYLE = """
main{container-type:inline-size}
.grid{grid-template-columns:minmax(0,1fr);gap:0}
article svg{max-width:456px;margin-inline:auto}
@container (min-width:1062px){.grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}
@media(max-width:380px){main{padding:4px}article{padding-inline:6px}article svg .time{font-size:13px}}
"""


def _readable_html(text):
    require(text.count("</style>") == 1, "Unexpected desktop stylesheet")
    text = text.replace("</style>", _M1_STYLE + "</style>")
    # An account without a gross result has no block separating these lines.
    return re.sub(r"(?<!>)<small>Вход ", "<br><small>Вход ", text)


def _turnover_lines(before, symbol):
    """Use the same verified, ordered minute points as the chart."""
    points = before["minutes"][symbol]
    evidence = before["row"]["selection"]["selected"][symbol]
    total = sum(price * qty for _, _, price, qty in points)
    require(evidence["status"] == "complete" and len(points) == evidence["count"]
            and total == evidence["value"], "Inconsistent M1 breakdown")
    terms = " + ".join(f"{price} × {qty}" for _, _, price, qty in points)
    return (f'Сделок M1 · {len(points)} из {evidence["count"]} · цена × количество',
            f"{terms or '0'} = {total}")


def _idea_deadlines(journal, before):
    """Read deadlines only from the registered replies, never from outcomes."""
    folder = journal / "trial"
    decision = before["row"]["decision_ms"]
    pin = before["row"]["plan_pin"]
    plan = case.trial._plan(folder, pin)
    require(plan["input"]["decision_ms"] == decision, "Wrong idea clock")
    result = {symbol: [] for symbol in case.PLAN.initial}
    for card in case.trial._read(folder, pin, plan):
        if card["status"] != "idea":
            continue
        row = card["row"]
        end = row["expires_ms"]
        require(row["at_ms"] == decision and type(end) is int and end > decision,
                "Invalid registered expiry")
        role = "Енот" if row["actor"] == "local" else case.NAMES[row["actor"]]
        result[row["symbol"]].append(
            f"{role} · срок идеи до +{end-decision} мс от решения, не включая границу.")
    return result


_EXPIRY_NOTE = "Срок идеи не закрывает позицию. Его проверяют при записи плана."


def _turnover_html(text, before, deadlines=None):
    for symbol in case.PLAN.initial:
        chart = case._chart(symbol, before["minutes"][symbol])
        require(text.count(chart) == 1, "Expected one M1 chart per symbol")
        heading, formula = _turnover_lines(before, symbol)
        detail = f"<small>{escape(heading)}</small><p>{escape(formula)}</p>"
        if deadlines:
            detail += "".join(f"<p>{escape(line)}</p>" for line in deadlines[symbol])
        text = text.replace(chart, chart + detail)
    if deadlines:
        text = text.replace("</header>", f"</header><section>{_EXPIRY_NOTE}</section>", 1)
    return text


_PROTECTION_NOTE = "Уровень отмены — часть плана. Защитное действие не моделируется."
_EXIT_LIMIT = "При запрете выхода позиция останется открытой. В плане только одна попытка."
_NO_RETRY = "Повторный выход не задан. Следующая проверка не назначена."


def _verified_holds(journal, result, report):
    """Recover only positions held under every possible exit verdict."""
    holds = {}
    if report["status"] != "unproven_exit":
        return holds
    facts = report["exit_facts"]
    for role in case.ROLES:
        if _branch_state(facts, role) != "withheld":
            continue
        entry = facts["entries"][role]
        key = entry["key"]
        sid, symbol = key
        buy, = (row for row in entry["rows"] if row["action"] == "enter")
        cash, fee = buy["after"], buy["fee"]
        evidence = report["snapshot_exit_evidence"]
        unit = evidence["instruments"][symbol]
        balance = evidence["roles"][role]
        check, = (r for r in report["credit_checks"] if (r["snapshot"], r["uid"]) == key)
        require(sid == evidence["snapshot"] == case.SID and buy["key"] == key
                and buy["before"] == case.linked.INITIAL == cash + fee + buy["locked"]
                and fee == case.linked.FEE and buy["at_ms"] == case.D
                and all(r["action"] in ("enter", "skip") for r in entry["rows"])
                and unit["state"] == "held" and unit["credit_if_sold"] is None
                and check["permission_ms"] is None and check["earliest_credit_ms"] is None
                and balance["cash_min"] == balance["cash_max"] == balance["cash"] == cash
                and balance["fees_min"] == balance["fees_max"] == fee and balance["net"] is None,
                "Disputed open position")
        for blocked, branch in facts["branches"].items():
            require(key in blocked and branch[role]["cash"] == cash and branch[role]["fees"] == fee,
                    "Disputed holding across exit branches")
        for variant in report["conditional_envelope"]:
            if variant["shared"] is None:
                continue
            run, = variant["shared"]
            account = run["accounts"][case.ROLES.index(role)]
            require(account["ledger"] == entry["rows"] and account["net"] is None
                    and account["cash"] == cash and account["fees"] == fee, "Disputed holding ledger")
        registration, _, _ = _released_tape(journal, result)
        notes = _withheld_lines(journal, registration[3], report["planned_exits"], role, buy)
        holds[role] = (buy, notes)
    return holds


def _open_balances(report):
    """Confirmed residuals in the single-unit demo, never inferred from missing quotes."""
    summary = report and report.get("single_case")
    balances = {}
    for role, (buy, _) in (report or {}).get("verified_holds", {}).items():
        balances[role] = (f'Открыта 1 ед. {buy["key"][1]}. Свободно {buy["after"]}. '
                          f'Комиссия за вход {buy["fee"]}. Чистый итог неизвестен.')
    if summary:
        for role in case.ROLES:
            account = summary["values"][role]
            if account["state"] != "withheld":
                continue
            rows = account["ledger"]
            entry, = [row for row in rows if row["action"] == "enter"]
            require(entry["key"] == account["key"] and account["net"] is None
                    and not any(row["action"] == "exit" for row in rows)
                    and rows[-1]["after"] == entry["after"], "Inconsistent open balance")
            balances[role] = (f'Открыта 1 ед. {entry["key"][1]}. Свободно {entry["after"]}. '
                              f'Комиссия за вход {entry["fee"]}. Итог неизвестен.')
    return balances


def _exit_reason(journal, result, report):
    """Replay the sealed feed at the exit cutoff. Do not infer a missing event's uid."""
    registration, _, _ = _released_tape(journal, result)
    raw = (journal / "listings").read_bytes()
    require(digest(raw) == registration[3], "Changed exit evidence")
    rows = json.loads(raw)
    sales = case.lr.closing.decisions(case.PLAN, rows, report["attempts"], case.lr._read)
    require(sales == report["planned_exits"], "Disputed exit reasons")
    unknown = [r for r in sales if r["status"] == "unproven"]
    deadline = case.Q + case.PLAN.exit_wait_ms
    require(unknown and all(r["at_ms"] == case.Q and r["deadline_ms"] == deadline
                            and r["snapshot"] == case.SID for r in unknown), "Wrong exit cutoff")
    events, _, prefix = case.lr._read(case.PLAN, rows, deadline)
    reasons = {r["reason"] for r in unknown}
    symbols = ", ".join(r["uid"] for r in unknown)
    lines = [f"Допуск выхода не подтверждён · {symbols} · срок {deadline-case.D:+d} мс"]
    if reasons == {"no_mark"}:
        summary = "нет отметки на момент выхода"
        lines.append(f"К сроку нет отметки полноты за период до {case.Q-case.D:+d} мс включительно.")
    elif reasons == {"gap"}:
        # Use the least demanding covering mark. Count distinct events only.
        last, got = min((r["last"], r["got_ms"]) for r in prefix
                        if r["kind"] == "mark" and r["through_ms"] >= case.Q)
        first = 1
        while first in events:
            first += 1
        require(first <= last, "No missing sequence")
        missing = last - sum(n <= last for n in events)
        summary = f"нет сообщения №{first}"
        lines.extend([f"Отметка полноты получена {got-case.D:+d} мс · до №{last} включительно",
                      f"Нет сообщения №{first} · всего пропущено {missing}",
                      "К какому инструменту относится пропуск, неизвестно."])
    else:
        require(reasons == {"unknown_scope"}, "Unexpected exit reason")
        summary = f"неясен охват · {symbols}"
        for sale in unknown:
            uid = sale["uid"]
            notice = next(r for r in prefix if r["kind"] == "unclear" and r["uid"] == uid
                          and r["effective_ms"] <= case.Q)
            lines.append(f"{uid} · неясен охват сообщения №{notice['seq']} · "
                         f"получено {notice['got_ms']-case.D:+d} мс")
    return {"summary": summary, "lines": lines}


def _conditional_prices(journal, result, report):
    """Only a proven entry with unknown sale permission and a proven quote."""
    facts = report["exit_facts"]
    evidence = report.get("snapshot_exit_evidence")
    if not facts or not evidence or evidence["snapshot"] != case.SID:
        return {}
    _, contract, tape = _released_tape(journal, result)
    notes = {}
    for role, account in facts["entries"].items():
        key = account["key"]
        if not key or key[0] != case.SID:
            continue
        symbol = key[1]
        unit = evidence["instruments"].get(symbol)
        if not unit or unit["state"] != "unproven":
            continue
        check, = (r for r in report["credit_checks"] if (r["snapshot"], r["uid"]) == key)
        price, proof, reason = case.tape.read(case.Q, contract["cut_ms"],
                                             contract["streams"][symbol], tape.get(symbol, []))
        require(reason is None and proof == check["price_ms"] and check["permission_ms"] is None
                and check["earliest_credit_ms"] is None
                and price - case.linked.FEE == unit["credit_if_sold"], "Inconsistent conditional price")
        lines = notes[role] = [f"{symbol} · цена {price} подтверждена +{proof-case.D} мс"]
        if unit["credit_if_sold"] != 0:
            continue
        balance = evidence["roles"][role]
        cash = balance["cash"]
        pair, = (p for p in evidence["pair_deltas"] if p["left"] == role and p["right"] == "B")
        entry, = (r for r in account["rows"] if r["action"] == "enter")
        outcomes = [branch[role] for branch in facts["branches"].values()]
        require(entry["key"] == key and balance["net"] is None and cash is not None
                and balance["cash_min"] == cash == balance["cash_max"] == entry["after"]
                and {r["state"] for r in outcomes} == {"closed", "withheld"}
                and all(r["cash"] == cash and r["key"] == key for r in outcomes)
                and pair["cash"] == cash - case.linked.INITIAL and pair["net"] is None
                and pair["fees"] is None, "Disputed zero-credit balance")
        delta = f'{pair["cash"]:+d}'.replace("-", "−")
        lines.extend(["Цена равна комиссии за выход. Продажа не изменила бы остаток.",
                      f"Остаток точно {cash} в обоих случаях. Была ли продажа, неизвестно.",
                      f"Разница с полным отказом по свободным средствам {delta}. Чистый итог неизвестен."])
    return notes


def _joint_exit_lines(report):
    """Compare the two accounts inside each compatible branch, never across bounds."""
    facts = report.get("exit_facts")
    evidence = report.get("snapshot_exit_evidence")
    if not facts or not evidence or report["status"] != "unproven_exit":
        return []
    roles = ("local", "A")
    left, right = (facts["entries"][role] for role in roles)
    key = left["key"]
    if not key or key != right["key"] or key[0] != evidence["snapshot"]:
        return []
    symbol = key[1]
    unit = evidence["instruments"].get(symbol)
    if not unit or unit["state"] not in ("unproven", "unproven_no_price"):
        return []
    fills = [[r for r in entry["rows"] if r["action"] == "enter"] for entry in (left, right)]
    if len(fills[0]) != 1 or fills[0] != fills[1] or fills[0][0]["key"] != key:
        return []
    entry = fills[0][0]
    pair, = (p for p in evidence["pair_deltas"] if (p["left"], p["right"]) == roles)
    same = pair["if_same_execution"]
    require(pair["common_reserves"] == [symbol] and pair["net"] is None
            and same["cash"] == same["fees"] == 0
            and all(evidence["roles"][role]["net"] is None for role in roles),
            "Disputed common execution")
    outcomes = {}
    for blocked, branch in facts["branches"].items():
        a, b = (branch[r] for r in roles)
        require(a == b and a["key"] == key and (a["state"] == "withheld") == (key in blocked)
                and outcomes.setdefault(a["state"], a) == a, "Inconsistent shared branch")
    held = outcomes.get("withheld")
    require(held and held["cash"] == entry["after"] and held["fees"] == entry["fee"],
            "Missing common holding")
    prices = report["conditional_prices"]
    require(prices.get("local") == prices.get("A"), "Disputed shared quote")
    lines = [f"Енот и Лидер оборота · Общая покупка {symbol} · одно наблюдение",
             *prices.get("local", []),
             f"Если выход запрещён · у обоих по {held['cash']} · комиссия каждого {held['fees']}"]
    credit = unit["credit_if_sold"]
    if credit is None:
        missing = outcomes.get("missing_exit")
        require(len(outcomes) == 2 and missing and missing["minimum"] == held["cash"]
                and missing["cash"] is None and missing["fees"] is None and not prices
                and pair["cash"] is None and pair["fees"] is None, "Disputed shared floor")
        lines.extend(["При запрете разница свободных средств 0, разница комиссий 0",
                      f"Цена не подтверждена. При допуске у каждого не меньше {held['cash']}, верх неизвестен.",
                      "При допуске обе разницы равны нулю только при одинаковом исполнении."])
    else:
        sold = outcomes.get("closed")
        require(len(outcomes) == 2 and sold and prices.get("local")
                and sold["cash"] == held["cash"] + credit
                and sold["fees"] == held["fees"] + case.linked.FEE, "Disputed shared sale")
        lines.extend([f"Если продажа разрешена · у обоих по {sold['cash']} · комиссии каждого {sold['fees']}",
                      "В обоих вариантах разница свободных средств 0, разница комиссий 0."])
    return [*lines, "Чистый итог каждого счёта неизвестен."]


def _branch_state(facts, role):
    """A permission gap for another instrument need not affect this account."""
    key = facts["entries"][role]["key"]
    rows = [b[role] for b in facts["branches"].values()]
    require(rows and all(r["key"] == key for r in rows), "Inconsistent branch keys")
    states = {r["state"] for r in rows}
    return rows[0]["state"] if len(states) == 1 else "conditional"


def _verified_settlement(journal, result, report, role):
    facts = report["exit_facts"]
    entry = facts["entries"][role]
    buy, = (r for r in entry["rows"] if r["action"] == "enter")
    key = entry["key"]
    sid, symbol = key
    snapshot = report["snapshot_exit_evidence"]
    unit, balance = snapshot["instruments"][symbol], snapshot["roles"][role]
    check, = (r for r in report["credit_checks"] if (r["snapshot"], r["uid"]) == key)
    allowed, = (r for r in report["planned_exits"] if (r["snapshot"], r["uid"]) == key)
    _, contract, tape = _released_tape(journal, result)
    price, proof, reason = case.tape.read(case.Q, contract["cut_ms"], contract["streams"][symbol],
                                          tape.get(symbol, []))
    permit = check["permission_ms"]
    require(sid == case.SID == snapshot["snapshot"] and buy["key"] == key
            and allowed["status"] == "allowed" and role in allowed["roles"]
            and permit is not None and permit == allowed["permission_ms"]
            and reason is None and price is not None and proof == check["price_ms"]
            and unit["state"] == "closed", "Unverified settled exit")
    at = max(proof, permit)
    fee = case.linked.FEE
    credit = price - fee
    cash = buy["after"] + credit
    fees = buy["fee"] + fee
    net = cash - buy["before"]
    require(at == check["earliest_credit_ms"] and credit == unit["credit_if_sold"]
            and cash == balance["cash"] == balance["cash_min"] == balance["cash_max"]
            and fees == balance["fees_min"] == balance["fees_max"]
            and net == balance["net"] and buy["before"] == case.linked.INITIAL,
            "Inconsistent settled balance")
    for branch in facts["branches"].values():
        row = branch[role]
        require(row["state"] == "closed" and row["key"] == key and row["cash"] == cash
                and row["fees"] == fees, "Settlement differs between branches")
    # A missing quote on the other account can prevent a complete joint ledger.
    for variant in report["conditional_envelope"]:
        if variant["shared"] is None:
            continue
        run, = variant["shared"]
        account = run["accounts"][case.ROLES.index(role)]
        sale, = (r for r in account["ledger"] if r["action"] == "exit")
        require(sale["key"] == key and sale["before"] == buy["after"] and sale["after"] == cash
                and sale["at_ms"] == at and sale["fee"] == fee and sale["net"] == net
                and account["net"] == net and account["fees"] == fees, "Disputed settled ledger")
    value = f"{net:+d}" if net else "0"
    return [f"{symbol} · выход {price} · зачислено {credit} в {at-case.D:+d} мс",
            f"Допуск выхода {permit-case.D:+d} мс · цена подтверждена {proof-case.D:+d} мс",
            f"свободно {cash} · комиссии {fees} · чистыми {value}",
            f"Разница чистого итога с полным отказом {value}"]


def _desktop_settlements(journal, result, report):
    """Project equal, fully verified account paths without deciding an unused permission."""
    facts = report.get("exit_facts")
    if (not facts or report["status"] != "unproven_exit" or report["single_case"]
            or any(r["status"] != "allowed" for r in report["attempts"])
            or any(_branch_state(facts, role) != "closed" for role in ("local", "A"))
            or _branch_state(facts, "B") != "pass"):
        return report
    unknown = [r for r in report["planned_exits"] if r["status"] == "unproven"]
    if len(unknown) != 1 or unknown[0]["reason"] != "unknown_scope":
        return report
    peer = (unknown[0]["snapshot"], unknown[0]["uid"])
    if any(entry["key"] == peer for entry in facts["entries"].values()):
        return report

    variants = report["conditional_envelope"]
    expected = {frozenset(), frozenset([peer])}
    require(set(facts["branches"]) == expected and len(variants) == 2
            and {frozenset(v["blocked_exits"]) for v in variants} == expected,
            "Incomplete unused exit evidence")
    runs = variants[0]["shared"]
    require(runs and len(runs) == 1 and all(
        not v["denied"] and v["status"] == "complete" and v["shared"] == v["separate"] == runs
        for v in variants), "Disputed unused exit accounts")
    values = {}
    for role, account in zip(case.ROLES, runs[0]["accounts"], strict=True):
        entry = facts["entries"][role]
        rows = account["ledger"]
        buy = None
        if role == "B":
            require(not rows and not account["net"] and not account["fees"]
                    and account["cash"] == case.linked.INITIAL, "Disputed refusal")
        else:
            _verified_settlement(journal, result, report, role)
            buy, = (r for r in rows if r["action"] == "enter")
            require(rows[:-1] == entry["rows"] and rows[-1]["action"] == "exit"
                    and rows[-1]["after"] == account["cash"], "Disputed settled path")
        values[role] = dict(state="closed" if buy else "pass", key=entry["key"],
                            net=account["net"], fees=account["fees"], ledger=rows,
                            valuation=account["valuation"], denied=entry["denied"],
                            paid=buy["before"]-buy["after"] if buy else None,
                            skipped=[r["key"] for r in rows if r["action"] == "skip"])
    summary = dict(leader=case.case_pairs.validate_choices(report["coverage"][0]),
                   values=values, pairs=case.case_pairs._differences(values))
    return dict(report, single_case=summary, unused_permission=peer)


def _unused_permissions(report):
    bought = {v["key"] for v in report["single_case"]["values"].values()}
    notes = []
    for sale in report["planned_exits"]:
        key = sale["snapshot"], sale["uid"]
        if key in bought:
            continue
        if key == report.get("unused_permission"):
            notes.append(f"{key[1]} · без покупки · допуск продажи неизвестен · на итог не влияет")
        elif sale["status"] == "denied":
            notes.append(f"{key[1]} · без покупки · продажа запрещена · на итог не влияет")
    return notes


def _mixed_exit_lines(journal, result, report):
    facts = report["exit_facts"]
    roles = ("local", "A")
    states = {role: _branch_state(facts, role) for role in roles}
    holds = report.get("verified_holds", {})
    if "conditional" not in states.values() or ("closed" not in states.values() and not holds):
        return []
    known, = (role for role in roles if states[role] == "closed" or role in holds)
    other, = (role for role in roles if role != known)
    symbol = facts["entries"][other]["key"][1]
    details = holds[known][1] if known in holds else _verified_settlement(journal, result, report, known)
    lines = [f"{case.NAMES[known]} · {line}" for line in details]
    lines.extend([f"{case.NAMES[other]} · {symbol} · чистый итог неизвестен",
                  "Енот − Лидер оборота · Разница чистых итогов неизвестна."])
    # Keep the condition attached to each difference. Cash alone is not profit.
    pairs = {}
    for branch in facts["branches"].values():
        a, b = (branch[r] for r in roles)
        status = branch[other]["state"]
        if status == "missing_exit":
            continue
        delta = (a["cash"] - b["cash"], a["fees"] - b["fees"])
        require(pairs.setdefault(status, delta) == delta, "Disputed branch delta")
    for state, condition in (("withheld", "запрещён"), ("closed", "разрешён")):
        if state not in pairs:
            continue
        amount, fees = pairs[state]
        label = f"Если выход {symbol} {condition}"
        lines.append(f"{label} · разница свободных средств {amount:+d} · комиссий {fees:d}")
        if state == "closed" and not holds:
            # Both accounts started with the same cash and have no remaining position.
            lines.append(f"{label} · разница чистых итогов {amount:+d}")
    return lines


def _conditional_labels(report, names):
    if not report:
        return []
    if report.get("joint_exit"):
        return report["joint_exit"]
    lines = [f"{names[role]} · {note}" for role, notes in report.get("conditional_prices", {}).items()
             for note in notes]
    return lines + report.get("mixed_exit", [])


def _protection(report, *, branch_states=True):
    """This synthetic engine has no protection acknowledgements. Never infer
    them from a quote, a profitable exit, or an exit permission event.
    """
    if not report:
        return {}
    summary, facts = report.get("single_case"), report.get("exit_facts")
    lines = {}
    for role in case.ROLES:
        if summary:
            account = summary["values"][role]
            rows = account["ledger"]
            state = account["state"]
        elif facts:
            account = facts["entries"][role]
            rows = account["rows"]
            state = _branch_state(facts, role) if branch_states else "conditional"
        else:
            lines[role] = "Нет данных для проверки позиции и защиты."
            continue
        entries = [r for r in rows if r["action"] == "enter"]
        if not entries:
            require(account["key"] is None, "Position without entry")
            lines[role] = "Входа не было. Защита не требуется."
            continue
        entry, = entries
        require(entry["key"] == account["key"], "Entry instrument mismatch")
        status = {"closed": "Позиция закрыта", "withheld": "Позиция открыта, выход запрещён",
                  "missing_exit": "Состояние позиции неизвестно",
                  "conditional": "Исход зависит от допуска и цены"}[state]
        if state == "conditional" and role in report.get("conditional_prices", {}):
            status = "Исход зависит от допуска выхода"
        lines[role] = f'{entry["key"][1]} · {status}. Защита не подтверждена.'
    return lines


_NO_FILL = {"pass": "без входа", "denied": "вход запрещён", "capital": "мало средств"}


def _leader_reserve(report):
    """Show only a verified release, never a reconstructed purchase."""
    leader = report["single_case"]["values"]["A"]
    variants = report["entry_round"]["variants"]
    if leader["state"] != "denied" or len(variants) != 1:
        return []
    account = variants[0]["accounts"]["A"]
    if not account["released"]:
        return []
    hold, = account["decisions"]
    release, = account["released"]
    settled = account["settled"]
    key, = leader["denied"]
    attempt, = (r for r in report["attempts"] if "A" in r["roles"]
                and (r["snapshot"], r["uid"]) == key)
    lag = release["at_ms"] - case.D
    require(hold["action"] == "reserve" and hold["key"] == key == release["key"]
            and hold["at_ms"] == case.D and lag > 0 and attempt["status"] == "denied"
            and release["at_ms"] == attempt["proof_ms"] and release["fee"] == 0
            and not leader["ledger"] and not settled["ledger"] and settled["fees"] == 0
            and hold["free_before"] == hold["amount"] + hold["free"]
            == settled["cash"] == case.linked.INITIAL, "Disputed leader release")
    return [f"Лидер оборота · резерв на {key[1]} · отложено {hold['amount']}, свободно {hold['free']}",
            f"Через {lag} мс запрет подтверждён · резерв снят · свободно {settled['cash']} · покупок нет"]


_TIED_ENTRY = "Запрет и решение в одну миллисекунду · порядок неизвестен."
_TIED_CONTEXT = "В пересчёте одна сделка на двух счетах. При неизвестном порядке возможен пропуск."


def _entry_alternatives(report):
    """Display the journal's causal branches, not a second retrospective calculation."""
    variants = report["entry_round"]["variants"]
    if not variants or len(variants) < 2:
        return []
    lines = [_TIED_ENTRY, "Ни один из вариантов не подтверждён как единственный."]
    names = dict(case.NAMES, local="Енот с резервом")
    for i, variant in enumerate(variants, 1):
        known = ", ".join(key[1] for key in variant["known_denials"])
        order = f"до решения известен запрет {known}" if known else "решение до подтверждения запрета"
        lines.append(f"Порядок {i} · {order}")
        for role in case.ROLES:
            account = variant["accounts"][role]
            prefix = f"Порядок {i} · {names[role]}"
            for row in account["decisions"]:
                symbol = row["key"][1]
                if row["action"] == "reserve":
                    lines.append(f"{prefix} · {symbol} · резерв {row['amount']} · свободно {row['free']}")
                elif row["action"] == "skip":
                    lines.append(f"{prefix} · {symbol} · пропуск · свободно {row['free']}")
                else:
                    raise ValueError("Unknown reserve decision")
            for row in account["released"]:
                lines.append(f"{prefix} · {row['key'][1]} · резерв снят +{row['at_ms']-case.D} мс")
            result = account["settled"]
            if result is None:
                lines.append(f"{prefix} · окончательный остаток и чистый итог не подтверждены")
                continue
            for row in result["ledger"]:
                if row["action"] in ("enter", "exit"):
                    action = "покупка" if row["action"] == "enter" else "продажа"
                    lines.append(f"{prefix} · {row['key'][1]} · {action} · свободно {row['before']} → {row['after']}")
            net = result["net"]
            value = "неизвестен" if net is None else f"{net:+d}" if net else "0"
            no_buy = " · покупок нет" if not any(r["action"]=="enter" for r in result["ledger"]) else ""
            lines.append(f"{prefix} · остаток {result['cash']} · комиссии {result['fees']}{no_buy}")
            lines.append(f"{prefix} · чистый итог {value}")
            if result["open_keys"]:
                lines.append(f"{prefix} · открыты: " + ", ".join(k[1] for k in result["open_keys"]))
        local = variant["accounts"]["local"]["settled"]
        for role in ("A", "B"):
            peer = variant["accounts"][role]["settled"]
            if local is None or peer is None or local["net"] is None or peer["net"] is None:
                lines.append(f"Порядок {i} · сравнение Енота и {names[role]}: чистый итог неизвестен")
            else:
                diff = local["net"] - peer["net"]
                lines.append(f"Порядок {i} · Енот с резервом − {names[role]} = {diff:+d}")
    return lines


def _retrospective(report):
    return bool(report.get("entry_alternatives") or case._reserve_lines(report))


def _net_title(account, title):
    if account["net"] != 0:
        return title
    state = account["state"]
    return "0 · сделка" if state == "closed" else "0 · " + _NO_FILL[state]


def _net_line(account):
    """The one-unit demo charges only the two recorded side fees."""
    entry, = [r for r in account["ledger"] if r["action"] == "enter"]
    sale, = [r for r in account["ledger"] if r["action"] == "exit"]
    fees = entry["fee"] + sale["fee"]
    gross = sale["after"] - sale["before"] + sale["fee"] - entry["locked"]
    net = account["net"]
    require(fees == account["fees"] and gross - fees == net, "Inconsistent fee breakdown")
    value = f"{net:+d}" if net else "0"
    return f"До затрат {gross:+d} · комиссии {fees} · чистыми {value}"


_SCENARIO_RULE = "При позднем запрете отдельно показываем, что можно было купить с резервом."
_RETRO = "Енот задним числом"
_PAIRS = "Разница чистых итогов по карточкам, без варианта с резервом. Без общего рейтинга."
_EQUAL = "Сделка и отказ дали одинаковый чистый итог. Расходы и риск у них разные."


def _equal_participants(report, cards):
    summary = report["single_case"]
    trades, passes = [], []
    for role, card in zip(case.ROLES, cards, strict=True):
        v = summary["values"][role]
        if v["net"] == 0:
            (trades if v["state"] == "closed" else passes).append(card[0])
    require(trades and passes, "Missing zero participants")
    return f"Ноль после комиссий — {', '.join(trades)}. Без покупки — {', '.join(passes)}."


def _scenario_export(text, report):
    """Only edit generated outcome labels. Before pages and older versions stay independent."""
    cards, note = case._accounts(report)
    reserve = case._reserve_lines(report)
    if _retrospective(report):
        local = cards[0][0]
        require(local == case.NAMES["local"] and text.count(">"+local+"<") == 1,
                "Unexpected reconstructed card")
        # Generated card title, observations, fees and the complete comparison rows.
        text = text.replace(">"+local+"<", ">"+_RETRO+"<")
        for separator in (" · ", " − "):
            text = text.replace(">"+local+separator, ">"+_RETRO+separator)
        if report["status"] == "complete":
            title = "Разница чистых итогов. Без общего рейтинга."
            require(text.count(">"+title+"<") == 1, "Missing comparison panel")
            text = text.replace(">"+title+"<", ">"+_PAIRS+"<")
        else:
            # Partial results have a single native row including conditional pairs.
            require(text.count(">"+escape(note)+"<") == 1, "Missing conditional comparison")
            text = text.replace(">"+escape(note)+"<", ">"+escape(note.replace(local, _RETRO))+"<")
        if reserve:
            require(text.count(">"+reserve[0]+"<") == 1, "Missing reserve")
            text = text.replace(">"+reserve[0]+"<", ">"+reserve[0]+" · покупок не было<")
        text = text.replace(">"+case._entry_note(report)+"<",
                            ">Карточки и пары рассчитаны задним числом, без варианта с резервом.<")
        cards[0] = (_RETRO, *cards[0][1:])
    if ">"+_EQUAL+"<" in text:
        text = text.replace(">"+_EQUAL+"<", ">"+escape(_equal_participants(report, cards))+"<")
    return text


_SHARED_TRADE = "Одна сделка на двух виртуальных счетах · одно наблюдение"


def _shared_purchase(report):
    """Compare verified fills within this decision. A skip is not a fill."""
    summary = report["single_case"]
    local, leader = (summary["values"][role] for role in ("local", "A"))
    if local["state"] != "closed" or leader["state"] != "closed":
        return []
    if not any({p["left"], p["right"]} == {"local", "A"} and not p["conditional"]
               for p in summary["pairs"]):
        return []

    def fills(account):
        return [row for row in account["ledger"] if row["action"] in ("enter", "exit")]

    trade = fills(local)
    if (not local["key"] or local["key"] != leader["key"] or trade != fills(leader)
            or [r["action"] for r in trade] != ["enter", "exit"]
            or any(r["key"] != local["key"] for r in trade)):
        return []
    entry, sale = trade
    price = sale["after"] - sale["before"] + sale["fee"]
    reserve = case._reserve_lines(report)
    who = _RETRO if _retrospective(report) else "Енот"
    context = (_TIED_CONTEXT if report.get("entry_alternatives") else
               "Одно наблюдение в пересчёте. В варианте с резервом Енот не входил."
               if reserve else _SHARED_TRADE)
    return [f"{who} и Лидер оборота · {entry['key'][1]} · вход {entry['locked']} · выход {price}",
            context, "Разница 0 из-за совпадения сделок. Комиссии учтены на каждом счёте."]


_NO_NET_PAIRS = "Нет подтверждённых пар для сравнения чистых итогов."
_HELD_EQUAL = "Остатки и комиссии равны. Чистые итоги неизвестны."
_SAME_PRICE = "Разница 0 только если обе роли продали по одной цене. Прибыль неизвестна."


def _unfinished_pair(report):
    """Keep conditional execution separate from proven balances in this snapshot."""
    summary = report["single_case"]
    local, leader = (summary["values"][r] for r in ("local", "A"))
    state, key = local["state"], local["key"]
    if (state not in ("withheld", "missing_exit") or state != leader["state"]
            or not key or key != leader["key"]):
        return []
    facts = report.get("snapshot_exit_evidence")
    if not facts or facts["snapshot"] != key[0]:
        return []
    pair = next((p for p in facts["pair_deltas"] or ()
                 if (p["left"], p["right"]) == ("local", "A")
                 and p["common_reserves"] == [key[1]]), None)
    if not pair or pair["net"] is not None:
        return []
    if state == "withheld":
        if pair["cash"] == pair["fees"] == 0:
            return [f"Енот и Лидер оборота держат {key[1]} · продажа запрещена",
                    "Разница свободных средств 0 · разница комиссий 0", _HELD_EQUAL]
        return []
    same = pair["if_same_execution"]
    if (same["cash"] == same["fees"] == 0
            and any(p["conditional"] and p["delta"] == 0
                    and {p["left"], p["right"]} == {"local", "A"} for p in summary["pairs"])):
        return [f"Енот и Лидер оборота купили {key[1]} · продажа не подтверждена",
                _SAME_PRICE]
    return []


def _unused_quotes(journal, result, report):
    """A skipped intention is not a position. Only describe released prices."""
    bought = {row["key"] for account in report["single_case"]["values"].values()
              for row in account["ledger"] if row["action"] == "enter"}
    checks = [r for r in report.get("credit_checks", ()) if r["snapshot"] == case.SID
              and (r["snapshot"], r["uid"]) not in bought]
    if not checks:
        return {}
    _, contract, tape = _released_tape(journal, result)
    notes = {}
    for check in checks:
        uid = check["uid"]
        key = (case.SID, uid)
        price, proof, reason = case.tape.read(case.Q, contract["cut_ms"],
                                              contract["streams"][uid], tape.get(uid, []))
        require(key not in notes and proof == check["price_ms"], "Inconsistent unused quote")
        if reason is None:
            detail = f"цена {price} подтверждена +{proof-case.D} мс"
        else:
            why = {"no_boundary": "нет отметки полноты", "gap": "пропуск в ленте",
                   "stale": "сделка устарела"}.get(reason, "ошибка данных")
            detail = f"цена не подтверждена · {why}"
        notes[key] = f"{uid} · без покупки · {detail}"
    return notes


def _outcome_context(report):
    lines = _unfinished_pair(report)
    if report.get("entry_alternatives"):
        lines = ["В пересчёте · " + line for line in lines]
    if "unused_quotes" not in report:  # Saved screens through version 35
        return lines
    lines.extend(report.get("leader_reserve", ()))
    lines.extend(report.get("entry_alternatives", ()))
    lines.extend(report.get("permission_notes", ()))
    if report.get("unused_permission"):
        lines.extend(report["exit_reason"]["lines"])
    if _SAME_PRICE in lines:
        lines.append("Без цены выхода сравнение с полным отказом невозможно.")
    if report.get("unused_quotes"):
        lines.append("Цена к моменту выхода по монетам без покупки не влияет на итог счетов.")
        lines.extend(report["unused_quotes"].values())
    return lines


def _pair_context(report, cards, *, named=False, shared=True):
    summary = report["single_case"]
    values = summary["values"]
    lines = _shared_purchase(report) if shared else []
    if named:
        lines.extend(_outcome_context(report))
    if any(p["delta"] == 0 and {values[p[k]]["state"] for k in ("left", "right")}
           == {"closed", "pass"} for p in summary["pairs"]):
        lines.append(_equal_participants(report, cards) if named else _EQUAL)
    for role, card in zip(case.ROLES, cards, strict=True):
        if values[role]["state"] == "missing_exit" and not any(
                role in (p["left"], p["right"]) for p in summary["pairs"]):
            lines.append(f"{card[0]} · без цены выхода нет сравнения чистых итогов.")
    return lines


def _net_panel(text, ext, report, *, shared=False):
    if report is None:
        return text, ["В чистом итоге закрытой сделки учтены комиссии за вход и выход."]
    if not report["single_case"]:
        return text, []
    cards, _ = case._accounts(report)
    lines, zero_titles = [], []
    for role, (name, title, _, net) in zip(case.ROLES, cards, strict=True):
        account = report["single_case"]["values"][role]
        if net == 0:
            zero_titles.append(_net_title(account, title))
        if account["state"] == "closed":
            lines.append(f"{name} · {_net_line(account)}")
    # Replace only exact generated card titles, in the original renderer's role order.
    tag = "strong" if ext == "html" else "text"
    pattern = re.compile(rf">0 чистыми</{tag}>")
    require(len(pattern.findall(text)) == len(zero_titles), "Unexpected zero titles")
    titles = iter(zero_titles)
    text = pattern.sub(lambda _: f">{next(titles)}</{tag}>", text)
    return text, lines + _pair_context(report, cards, shared=shared)


_THRESHOLD_NOTE = ("Одна единица по цене среза. Порог учитывает две комиссии. "
                   "Исполнение требует допуска и цены.")


def _plan_costs(before):
    """One hypothetical purchase per candidate. Use only the original decision snapshot."""
    fee = case.linked.FEE
    lines = {}
    for candidate in before["snapshot"]["candidates"]:
        symbol = candidate["symbol"]
        if symbol in before["row"]["rejected"]:
            continue
        price = candidate["inputs"]["price"]["value"]
        debit = price + fee
        lines[symbol] = (f"На вход с комиссией {debit} · "
                         f"Выход в ноль {debit + fee} (+{2 * fee})")
    return lines


_OI_LIMIT = "Для этого примера OI у A должен быть выше B. При равенстве план не открывается."


def _priority_note(before):
    data = {r["symbol"]: r["inputs"] for r in before["snapshot"]["candidates"]}
    a, b = (data[s]["oi"]["value"] for s in (case.A, case.B))
    first, second = (data[s]["price"]["value"] + case.linked.FEE for s in (case.A, case.B))
    start = case.linked.INITIAL
    local = {r["symbol"] for r in before["row"]["answers"]
             if r["actor"] == "local" and r["entry"] == "now"}
    if local != {case.A, case.B}:
        return f"Старт {start}. Енот не планирует оба входа. С комиссией A стоит {first}, B стоит {second}."
    require(a > b and first <= start < first + second, "Unsupported fixture priority")
    return (f"Сначала A по OI ({a} против {b}). Если из {start} списать {first}, "
            f"останется {start-first}. На B нужно {second}, не хватит {second-start+first}.")


_BUDGET_LIMIT = "Условие примера с учётом комиссий — хватает на A, на обе покупки не хватает."


def _opening_gap(account):
    """Use only the verified mark at entry. Never substitute a later price."""
    entries = [r for r in account["ledger"] if r["action"] == "enter"]
    nodes = account["valuation"]["nodes"]
    if not entries or not nodes:
        return []
    entry, = entries
    node = nodes[0]
    if node["at_ms"] != entry["at_ms"]:
        return []
    marks = [m for m in node["marks"] if m["key"] == entry["key"] and m["kind"] == "trade"]
    if not marks:
        return []
    mark, = marks
    price = entry["before"] - entry["after"] - entry["fee"]
    gap = mark["value"] - price
    if gap == 0:
        return []
    lines = [f"Разрыв {gap:+d} · вход {price}, оценка по ленте {mark['value']}. "
             "Это расхождение синтетических цен."]
    if account["state"] == "closed":
        sale, = [r for r in account["ledger"] if r["action"] == "exit"]
        move = sale["after"] - sale["before"] + sale["fee"] - mark["value"]
        require(gap + move - account["fees"] == account["net"], "Inconsistent opening mark")
        lines.append(f"Чистыми {account['net']:+d} · разрыв {gap:+d}, движение {move:+d}, "
                     f"комиссии {account['fees']}. Сравнение стратегий ненадёжно.")
    return lines


def _plan_context(before, *, include_reasons=False):
    local = [a for a in before["row"]["answers"] if a["actor"] == "local"]
    passes = [a for a in local if a["status"] == "pass"]
    if not passes:
        return []
    lines = []
    if include_reasons:
        for a in passes:
            lines.append(f'Енот · {a["symbol"]} · отказ до движения')
            lines.extend(wrap(f'Причина «{a["reason"]}»', 62, subsequent_indent="… "))
    ideas = [a for a in local if a["status"] == "idea"]
    if len(ideas) == 1:
        lines.append(f"В плане только один вход · {ideas[0]['symbol']}")
        if ideas[0]["reason"] == "Обе заявки по убыванию OI, пока хватает средств":
            lines.append("Слова «Обе заявки» в записанной причине расходятся с планом.")
    elif not ideas:
        lines.append("Енот отказался от обоих входов до движения.")
    return lines


def _role_names(report, before=None):
    if report and report["single_case"]:
        cards, _ = case._accounts(report)
        return {r: card[0] for r, card in zip(case.ROLES, cards, strict=True)}
    if before and any(a["actor"] == "local" and a["status"] == "pass"
                      for a in before["row"]["answers"]):
        return dict(case.NAMES, local="Енот · выбор по плану")
    return case.NAMES


def _protection_panel(text, ext, report, *, followup=False, costs=False, plan=None, priority=False,
                      budget=False, evidence=False, exit_age=False, observations=False,
                      intrastep=False, edge=False, entry_clock=False, scenarios=False, receipts=False,
                      origin_lines=(), level_clock=False, sequence=False, delivery=False,
                      decisions=None, exit_evidence=False):
    lines = [_PROTECTION_NOTE, *origin_lines]
    names = case.NAMES
    if decisions is not None:
        names = _role_names(report, decisions)
        lines.extend(_plan_context(decisions, include_reasons=True))
    protection = _protection(report, branch_states=bool(report and "mixed_exit" in report))
    lines.extend(f"{names[role]} · {value}" for role, value in protection.items())
    if report and report.get("exit_reason") and not report.get("unused_permission"):
        lines.extend(report["exit_reason"]["lines"])
    lines.extend(_conditional_labels(report, names))
    if followup:
        if report is None:
            lines.append(_EXIT_LIMIT)
        for role, balance in _open_balances(report).items():
            lines.extend((f"{names[role]} · {balance}", _NO_RETRY))
    if costs:
        text, notes = _net_panel(text, ext, report, shared=decisions is not None)
        lines.extend(notes)
    if plan is not None:
        lines.append(_THRESHOLD_NOTE)
        lines.extend(f"{symbol} · {line}" for symbol, line in _plan_costs(plan).items())
        if priority:
            lines.extend((_priority_note(plan), _OI_LIMIT))
        if budget:
            lines.append(_BUDGET_LIMIT)
        if evidence:
            lines.append(_GRID_WAIT)
        if exit_age:
            lines.append(_EXIT_AGE)
        if observations:
            lines.append(_OBSERVATION_RULE)
        if intrastep:
            lines.append(_INSIDE_RULE)
        if edge:
            lines.append(_EDGE_RULE)
        if entry_clock:
            lines.append(_ENTRY_RULE)
        if scenarios:
            lines.append(_SCENARIO_RULE)
        if receipts:
            lines.append(_RECEIPT_RULE)
        if level_clock:
            lines.append(_LEVEL_RULE)
        if sequence:
            lines.append(_SEQUENCE_RULE)
        if delivery:
            lines.append(_DELIVERY_RULE)
    if exit_evidence and report and report["single_case"]:
        lines.extend(_outcome_context(report))
    if budget and report and report["single_case"]:
        for role, account in report["single_case"]["values"].items():
            lines.extend(f"{names[role]} · {line}" for line in _opening_gap(account))
            if evidence:
                notes = _missing_lines(account["valuation"]) + report["mark_notes"][role]
                if intrastep:
                    notes.extend(_between_steps(account["valuation"],
                                                report.get("entry_proofs", {}).get(role),
                                                show_peak=level_clock))
                if exit_age:
                    notes.extend(report["exit_notes"][role])
                if observations:
                    notes.extend(report["observation_notes"].get(role, []))
                lines.extend(f"{names[role]} · {line}" for line in notes)
    if ext == "html":
        require(text.count("</header>") == 1, "Unexpected HTML header")
        panel = '<section class="alert">' + "".join(f"<p>{escape(s)}</p>" for s in lines)
        return text.replace("</header>", "</header>" + panel + "</section>")

    # Insert a separate band below the header. Move the entire remainder,
    # including any existing chart, comparisons and reserve, as a unit.
    root = ET.fromstring(text)
    ns = "http://www.w3.org/2000/svg"
    for node in root.iter():
        node.tag = node.tag.removeprefix("{" + ns + "}")
    root.set("xmlns", ns)
    first, = [i for i, node in enumerate(root)
              if node.tag == "text" and node.get("y") == "130"]
    tail = list(root)[first:]
    del root[first:]
    shift = 24 + 22 * len(lines)
    height = int(root.get("height")) + shift
    require(root[0].tag == "rect" and root[0].get("height") == root.get("height"),
            "Unexpected SVG background")
    root[0].set("height", str(height))
    root.set("height", str(height))
    root.set("viewBox", f"0 0 {root.get('width')} {height}")
    ET.SubElement(root, "rect", x="22", y="108", width="1036", height=str(shift-4),
                  rx="12", fill="#fff4e2")
    for i, value in enumerate(lines):
        ET.SubElement(root, "text", x="38", y=str(133+22*i), fill="#613516",
                      attrib={"font-family": "DejaVu Sans,sans-serif", "font-size": "16",
                              "font-weight": "400" if i else "700"}).text = value
    ET.SubElement(root, "g", transform=f"translate(0 {shift})").extend(tail)
    return ET.tostring(root, encoding="unicode") + "\n"


def _desktop_export(journal, pin, result, *, check=None):
    """Keep the registration in receipts, off the visible pre-outcome plan.

    The original engine and CLI format remain byte-exact for old profiles.
    A format tag selects a renderer, never a substitute for verification.
    """
    version = None
    if check is not None:
        _directory(check)
        manifest = check / "receipts.json"
        require(not manifest.is_symlink() and manifest.is_file(), "Missing screen receipt")
        metadata = json.loads(manifest.read_bytes())
        require(type(metadata) is dict, "Bad screen receipt")
        if metadata.get("version") == 1:
            return case.export(journal, pin, result, check=check)
        version = metadata.get("version")
        require(version in range(2, 40), "Unknown desktop screen")

    before, report = case.view(journal, pin, result)
    if version is None:
        version = 39
    if version >= 37 and result is not None:
        report = _desktop_settlements(journal, result, report)
    summary = report and report["single_case"]
    missing = [account for account in summary["values"].values()
               if account["state"] == "missing_exit"] if summary else []
    origin_lines = _origin_lines(before, _origins(journal, before)) if version >= 22 else ()
    if version >= 30 and result is not None and report["status"] == "unproven_exit":
        report["exit_reason"] = _exit_reason(journal, result, report)
    if version >= 28 and result is not None and report.get("exit_facts"):
        report["conditional_prices"] = _conditional_prices(journal, result, report)
        if version >= 31:
            report["joint_exit"] = _joint_exit_lines(report)
        if version >= 33:
            report["verified_holds"] = _verified_holds(journal, result, report)
        if version >= 32:
            report["mixed_exit"] = _mixed_exit_lines(journal, result, report)
    if version >= 14 and result is not None and summary:
        if version >= 39:
            report["entry_alternatives"] = _entry_alternatives(report)
        if version >= 38:
            report["leader_reserve"] = _leader_reserve(report)
        if version >= 37:
            report["permission_notes"] = _unused_permissions(report)
        if version >= 36:
            report["unused_quotes"] = _unused_quotes(journal, result, report)
        if version >= 19:
            report["entry_proofs"] = _entry_proofs(report)
        report["mark_notes"], report["exit_notes"] = _tape_notes(
            journal, result, summary, exit_age=version >= 15, proofs=report.get("entry_proofs"),
            receipts=version >= 21)
        if version >= 16:
            report["observation_notes"] = _position_notes(journal, result, before, report,
                                                           observations_only=True, successor=version >= 17,
                                                           edge=version >= 18, receipts=version >= 21,
                                                           level_clock=version >= 23, sequence=version >= 24,
                                                           delivery=version >= 25, exit_evidence=version >= 27,
                                                           permission_clock=version >= 29,
                                                           partial=version >= 34, levels=version >= 35)
    deadlines = _idea_deadlines(journal, before) if version >= 7 else None
    require(version != 3 or bool(missing), "Unexpected missing-price screen")

    def render(ext, outcome):
        draw = case._html if ext == "html" else case._svg
        # The outcome folder contains its own copy of the original plan.
        # Only the account panel is complete. Preserve the unresolved feed in the report.
        panel = report if outcome else None
        if panel and panel.get("unused_permission"):
            panel = dict(panel, status="complete")
        text = draw(before, panel, pin if outcome else "без кода", outcome)
        if outcome and version >= 3 and missing:
            text = _missing_fee_labels(text, ext, missing)
        if version >= 4:
            if outcome and summary and panel["status"] == "complete":
                text = _comparison_panel(text, ext, report)
            if version >= 5 and ext == "html":
                text = _readable_html(text)
                if version >= 6:
                    text = _turnover_html(text, before, deadlines)
            if version >= 8:
                text = _protection_panel(text, ext, report if outcome else None,
                                         followup=version >= 9, costs=version >= 10,
                                         plan=before if version >= 11 and not outcome else None,
                                         priority=version >= 12, budget=version >= 13,
                                         evidence=version >= 14, exit_age=version >= 15,
                                         observations=version >= 16, intrastep=version >= 17,
                                         edge=version >= 18, entry_clock=version >= 19,
                                         scenarios=version >= 20, receipts=version >= 21,
                                         origin_lines=origin_lines, level_clock=version >= 23, sequence=version >= 24,
                                         delivery=version >= 25, decisions=before if version >= 26 else None,
                                         exit_evidence=version >= 27)
                if version >= 20 and outcome and summary:
                    text = _scenario_export(text, report)
                    if version >= 27 and not summary["pairs"]:
                        text = text.replace(">Без общего рейтинга. Нет подтверждённых пар.<",
                                            ">Без общего рейтинга. " + _NO_NET_PAIRS + "<")
            return text.replace("Сверьте квитанции через read --check.",
                                "Для проверки нажмите «Открыть прежний».")
        return text.replace("Сверьте квитанции через read --check.",
                            "Проверьте запись в приложении через «Открыть прежний».")

    files = case_export.bundle(render, pin, result)
    receipt = json.loads(files["receipts.json"])
    receipt["version"] = version
    files["receipts.json"] = (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode()
    if check is not None:
        case_export.check(check, files)
        return check.absolute()
    return case_export.publish(journal.resolve().parent, files, pin, result)


class Episodes:
    def __init__(self, home):
        self.home = Path(home)
        self.receipts = self.home / "receipts"
        self.sessions = self.home / "sessions"
        self.disclosures = self.home / "disclosures"

    def paths(self, name):
        require(EPISODE.fullmatch(name), "Bad episode")
        return self.sessions / name, self.receipts / name

    def names(self):
        # Only index directories may contain unrelated names. Keep
        # one-sided or damaged episodes visible so read can reject them.
        names = set()
        for parent in (self.home, self.receipts, self.sessions, self.disclosures):
            try:
                parent.lstat()
            except FileNotFoundError:
                continue
            _directory(parent)
            if parent != self.home:
                names.update(p.name for p in parent.iterdir() if EPISODE.fullmatch(p.name))
        return sorted(names, reverse=True)

    def new(self):
        self.names()  # Don't start a write when the index cannot be read.
        name = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:10]
        folder, anchors = self.paths(name)
        # A partial episode owns the name, including a disclosure on its
        # own. Probe exact paths before writing, using native case rules.
        # lstat sees dangling links too. Only absence permits creation.
        for entry in (anchors, folder, self.disclosures / name):
            try:
                entry.lstat()
            except FileNotFoundError:
                continue
            raise FileExistsError("Reserved episode name")
        _probe_paths(self.home)
        anchors.mkdir(parents=True)
        folder.mkdir(parents=True)
        stage = folder / "plan"
        stage.mkdir()
        minute = _fixture_minute()
        failure = _selection_failure(minute)
        if failure:
            kind, _ = failure
            journal = stage / "journal"
            journal.mkdir()
            persist(journal / "minute", minute["proof"])
            stamp = inventory(stage)
            checked, refusal = _selection_problem(stage, kind)
            require(checked["proof"] == minute["proof"] and inventory(stage) == stamp,
                    "Changed M1 at creation")
            _publish_receipt(anchors / kind, _selection_receipt(kind, name, stamp, checked))
            raise refusal(name, checked)
        try:
            pin = case.prepare(stage / "journal")
        except ValueError as exc:
            if str(exc) == "Outside registered capture":
                stamp = inventory(stage)
                times = _late_listing(stage)
                require(inventory(stage) == stamp, "Changed listing refusal")
                _publish_receipt(anchors / LATE_LISTING, as_bytes([LATE_LISTING, name, stamp, times]))
                raise LateListing(name, times) from exc
            # Other admission failures and interrupted writes remain unclassified.
            if not str(exc).startswith("Joint comparison refused: incomplete_decisions "):
                raise
            stamp = inventory(stage)
            kind, differences = _admission_problem(stage)
            if not differences:
                raise
            require(inventory(stage) == stamp, "Changed refused attempt")
            _publish_receipt(anchors / kind, as_bytes([kind, name, stamp, differences]))
            if kind == ROLE_FAILURE:
                raise RoleFailure(name, differences)
            if kind == DECISION_GAP:
                raise DecisionMissing(name, differences)
            if kind == QUOTE_GAP:
                raise QuoteUnconfirmed(name, differences)
            if kind == INPUT_REFUSAL:
                raise InputRefused(name, differences) from exc
            if kind == EXPIRED:
                raise ExpiredIdea(name, differences) from exc
            raise QuoteMismatch(name, differences) from exc
        require((stage / "journal" / "minute").read_bytes() == minute["proof"],
                "Desktop and fixture minutes disagree")
        limit = _fixture_limit(stage, pin)
        if limit:
            kind, amounts, refusal = limit
            stamp = inventory(stage)
            require(_fixture_limit(stage, pin) == limit and inventory(stage) == stamp,
                    "Changed fixture evidence")
            _publish_receipt(anchors / kind, as_bytes([kind, name, stamp, pin, list(amounts)]))
            raise refusal(name, amounts)
        self._commit(stage, anchors, pin, None)
        return name

    @staticmethod
    def _commit(stage, anchors, pin, result):
        journal = stage / "journal"
        generated = _desktop_export(journal, pin, result)
        generated.rename(stage / "screen")
        generated.parent.rmdir()
        _desktop_export(journal, pin, result, check=stage / "screen")
        receipt = as_bytes([pin, result, inventory(stage), anchors.name])
        _publish_receipt(anchors / stage.name, receipt)

    def _claim(self, name):
        """A separate, exclusive directory records the attempt before reveal."""
        claim = self.disclosures / name
        for path in (self.disclosures, claim):
            try:
                path.lstat()
            except FileNotFoundError:
                return None
            _directory(path)
        return claim

    def read(self, name):
        folder, anchors = self.paths(name)
        for p in (self.home, self.sessions, self.receipts, folder, anchors):
            try:
                p.lstat()
            except FileNotFoundError as exc:
                raise IncompleteSave("Incomplete save") from exc
            _directory(p)
        stages = {p.name for p in folder.iterdir()}
        receipts = {p.name for p in anchors.iterdir()}
        refused = receipts & {REFUSAL, EXPIRED, INPUT_REFUSAL, QUOTE_GAP, DECISION_GAP, ROLE_FAILURE,
                              SELECTION, UNRESOLVED, PRIORITY, BUDGET, ORIGIN, LATE_LISTING}
        if refused:
            require(len(refused) == 1, "Conflicting refusal types")
            kind, = refused
            stage, record = folder / "plan", anchors / kind
            require(stages == {"plan"} and receipts == {kind}
                    and self._claim(name) is None and record.is_file() and not record.is_symlink(),
                    "Conflicting refusal")
            _directory(stage)
            stamp = inventory(stage)
            raw = record.read_bytes()
            fields = json.loads(raw)
            require(type(fields) is list and fields[:3] == [kind, name, stamp],
                    "Wrong refusal receipt")
            if kind == LATE_LISTING:
                times = _late_listing(stage)
                require(raw == as_bytes([kind, name, stamp, times]) and inventory(stage) == stamp,
                        "Changed listing refusal")
                raise LateListing(name, times)
            if kind in (PRIORITY, BUDGET, ORIGIN):
                require(len(fields) == 5, "Wrong fixture receipt")
                pin = fields[3]
                limit = _fixture_limit(stage, pin)
                require(limit and limit[0] == kind, "Unverified priority or budget refusal")
                _, amounts, refusal = limit
                require(inventory(stage) == stamp and
                        raw == as_bytes([kind, name, stamp, pin, list(amounts)]),
                        "Changed fixture refusal")
                raise refusal(name, amounts)
            if kind in (SELECTION, UNRESOLVED):
                selection, refusal = _selection_problem(stage, kind)
                require(raw == _selection_receipt(kind, name, stamp, selection)
                        and inventory(stage) == stamp, "Changed M1 refusal")
                raise refusal(name, selection)
            actual, differences = _admission_problem(stage)
            if kind == REFUSAL and actual == ROLE_FAILURE:
                # Older readers recorded only the price mismatch. Verify that
                # exact receipt before showing the additional bound evidence.
                old, prices = _admission_problem(stage, legacy_quote=True)
                require(old == REFUSAL and prices and prices == differences["prices"]
                        and raw == as_bytes([kind, name, stamp, prices]) and inventory(stage) == stamp,
                        "Changed legacy quote refusal")
                raise RoleFailure(name, differences)
            require(actual == kind and differences and raw == as_bytes([kind, name, stamp, differences])
                    and inventory(stage) == stamp, "Changed refusal")
            if kind == ROLE_FAILURE:
                raise RoleFailure(name, differences)
            if kind == DECISION_GAP:
                raise DecisionMissing(name, differences)
            if kind == QUOTE_GAP:
                raise QuoteUnconfirmed(name, differences)
            if kind == INPUT_REFUSAL:
                raise InputRefused(name, differences)
            if kind == EXPIRED:
                raise ExpiredIdea(name, differences)
            raise QuoteMismatch(name, differences)
        markers = receipts & {LEGACY_GUARD, START}
        require(len(markers) <= 1, "Conflicting disclosure receipts")
        marker = next(iter(markers), None)
        conflict = CONFLICT in receipts
        if conflict:
            require(marker and receipts == {"plan", marker, CONFLICT}
                    and stages == {"plan", "outcome"}, "Mixed conflict receipts")
        elif stages != receipts - markers or stages not in ({"plan"}, {"plan","outcome"}):
            raise IncompleteSave("Incomplete save")
        claim = self._claim(name)
        if marker or claim is not None:
            if "outcome" not in stages:
                raise IncompleteSave("Unfinished disclosure")
        checked = []
        original = None
        legacy_plan = False
        for step in ("plan","outcome"):
            if step == "outcome" and conflict:
                break
            if step not in stages:
                break
            stage, anchor = folder / step, anchors / step
            require(stage.is_dir() and not stage.is_symlink() and not anchor.is_symlink()
                    and not getattr(stage,"is_junction",lambda: False)(), "Linked stage")
            raw = anchor.read_bytes()
            fields = json.loads(raw)
            require(type(fields) is list and len(fields) in (3, 4), "Bad receipt")
            pin, result, expected = fields[:3]
            legacy = len(fields) == 3
            require(legacy or fields[3] == name, "Wrong episode")
            require(raw == as_bytes(fields) and inventory(stage) == expected,
                    "Changed episode")
            if step == "plan":
                require(result is None, "Premature disclosure")
                original = pin
                legacy_plan = legacy
                if marker:
                    guard = anchors / marker
                    require(marker == (LEGACY_GUARD if legacy else START)
                            and not guard.is_symlink() and guard.is_file()
                            and guard.read_bytes() == as_bytes([name, pin]), "Wrong start receipt")
            else:
                require(pin == original and result, "Mismatched outcome")
                if legacy:
                    require(legacy_plan and claim is None and not marker, "Mixed receipt versions")
                else:
                    require(claim is not None and
                            {p.name for p in claim.iterdir()} == {"complete"},
                            "Unfinished disclosure")
                    seal = claim / "complete"
                    require(not seal.is_symlink() and seal.is_file() and
                            seal.read_bytes() == confirmation(raw, marker), "Disclosure mismatch")
            checked.append((stage, result))
        # A foreign plan may also have a damaged outcome. Check both inventories
        # and the disclosure seal before diagnosing a registration mismatch.
        _check_registration(folder / "plan" / "journal", original)
        saved_outcome = None
        for stage, result in checked:
            screen = stage / "screen"
            if result is None:
                _desktop_export(stage / "journal", original, result, check=screen)
                continue
            # Keep the exact receipt checked against the fresh render. A version
            # alone cannot tell whether the two after-pages actually differ.
            _directory(screen)
            receipt = screen / "receipts.json"
            require(receipt.is_file() and not receipt.is_symlink(), "Missing screen receipt")
            raw = receipt.read_bytes()
            _desktop_export(stage / "journal", original, result, check=screen)
            require(receipt.read_bytes() == raw, "Changed screen receipt")
            saved_outcome = json.loads(raw)
        if conflict:
            require(claim is not None and {p.name for p in claim.iterdir()} == {"refused"},
                    "Unfinished conflict")
            anchor, seal = anchors / CONFLICT, claim / "refused"
            require(all(p.is_file() and not p.is_symlink() for p in (anchor, seal)),
                    "Bad conflict receipt")
            raw = anchor.read_bytes()
            require(seal.read_bytes() == confirmation(raw, marker), "Conflict seal mismatch")
            fields = json.loads(raw)
            require(type(fields) is list and len(fields) == 7
                    and fields[:3] == [CONFLICT, name, original], "Wrong conflict receipt")
            expected, error = _conflict_record(folder / "outcome", original, fields[3], fields[4])
            require(raw == expected, "Changed refusal evidence")
            raise error
        before, report = case.view(stage / "journal", original, result)
        if saved_outcome is not None:
            report["saved_outcome"] = saved_outcome
        before["input_notes"] = _input_notes(stage / "journal", before)
        origins = _origins(stage / "journal", before)
        before["origin_lines"] = _origin_lines(before, origins)
        before["origin_problem"] = next((item for item in origins if item.problem()), None)
        before["deadlines"] = _idea_deadlines(stage / "journal", before)
        if result is not None:
            report = _desktop_settlements(stage / "journal", result, report)
        if result is not None and report["single_case"] is not None:
            report["leader_reserve"] = _leader_reserve(report)
            report["entry_alternatives"] = _entry_alternatives(report)
            report["permission_notes"] = _unused_permissions(report)
            report["entry_proofs"] = _entry_proofs(report)
            report["unused_quotes"] = _unused_quotes(stage / "journal", result, report)
            report["held_quotes"] = {}
            report["position_notes"] = _position_notes(
                stage / "journal", result, before, report, held_quotes=report["held_quotes"])
            report["mark_notes"], report["exit_notes"] = _tape_notes(
                stage / "journal", result, report["single_case"], proofs=report["entry_proofs"])
        if result is not None and report["status"] == "unproven_exit":
            report["exit_reason"] = _exit_reason(stage / "journal", result, report)
        if result is not None and report.get("exit_facts"):
            report["conditional_prices"] = _conditional_prices(stage / "journal", result, report)
            report["joint_exit"] = _joint_exit_lines(report)
            report["verified_holds"] = _verified_holds(stage / "journal", result, report)
            report["mixed_exit"] = _mixed_exit_lines(stage / "journal", result, report)
        return original, result, before, report

    def reveal(self, name, *, expected_pin=None):
        """Window callers must supply the full pin of the displayed plan."""
        folder, anchors = self.paths(name)
        pin, result, before, _ = self.read(name)
        if expected_pin is not None and pin != expected_pin:
            raise PlanChanged("Reopen the restored plan")
        require(result is None, "Already revealed")
        if before.get("origin_problem"):
            raise PriceOriginRefused(name, before["origin_problem"])
        _probe_paths(self.home)
        # Publish the first irreversible step as a regular file. Empty
        # directories can disappear in transit. Keep the old three-field
        # format's marker and block readers unaware of the new one.
        legacy = len(json.loads((anchors / "plan").read_bytes())) == 3
        marker = LEGACY_GUARD if legacy else START
        _publish_receipt(anchors / marker, as_bytes([name, pin]))
        self.disclosures.mkdir(exist_ok=True)
        _directory(self.disclosures)
        claim = self.disclosures / name
        # Reserve before accessing the future. Never remove on failure.
        claim.mkdir()
        stage = folder / "outcome"
        stage.mkdir()
        journal = stage / "journal"
        shutil.copytree(folder / "plan" / "journal", journal)
        result = case.reveal(journal, pin, "demo")
        try:
            self._commit(stage, anchors, pin, result)
        except ValueError as exc:
            if not str(exc).startswith("Broken tape portion (conflict): "):
                raise
            # Do not turn a failed export or an unrelated mark error into a price diagnosis.
            raw, _ = _conflict_record(stage, pin, result)
            _publish_receipt(anchors / CONFLICT, raw)
            _publish_receipt(claim / "refused", confirmation(raw, marker))
            self.read(name)  # Only verified records can raise TapeConflict.
            raise
        raw = (anchors / "outcome").read_bytes()
        _publish_receipt(claim / "complete", confirmation(raw, marker))
        return result


_OBSERVATION_RULE = ("Повторы одной сделки считаются один раз. Наблюдение цены "
                     "не подтверждает исполнение по уровню.")


def _unique_trades(symbol, rows):
    """Use the earliest receipt of each immutable event. Keep the journal intact."""
    stream = "synthetic/trade/v1/" + symbol
    first = {}
    repeats = 0
    for row in rows:
        if row.get("stream") != stream:
            return None
        if row["kind"] != "trade":
            continue
        if row.keys() != case.tape.TRADE:
            return None
        seq = row["seq"]
        previous = first.get(seq)
        if previous is not None:
            if any(row[k] != previous[k] for k in case.tape.TRADE if k != "received_ms"):
                return None
            repeats += 1
            if row["received_ms"] >= previous["received_ms"]:
                continue
        first[seq] = row
    # Validate the original deliveries, including clocks and mark consistency.
    if rows:
        cut = max(r["received_ms"] for r in rows)
        _, _, reason = case.tape.read(case.Q, cut, stream, rows)
        if reason not in (None, "stale", "gap", "no_boundary"):
            return None
    return [first[n] for n in sorted(first)], repeats


_EDGE_RULE = "Сделка на границе минуты или позже может подтвердить границу. Её цена в минуту не входит."


def _minute_edge(trades, rows):
    """Only called on a verified stream within the registered receipt cutoff."""
    minute = [t for t in trades if t["event_ms"] < case.Q]
    if not minute or (len(minute) == len(trades) and minute[-1]["received_ms"] <= case.Q):
        return None
    last = minute[-1]
    seq = last["seq"]
    # A later exact boundary naming the same number is also sufficient.
    marks = [r["received_ms"] for r in rows if r["kind"] == "mark"
             and r["through_ms"] >= case.Q and r["last_seq"] == seq]
    next_trade = next((t for t in trades if t["seq"] == seq+1 and t["event_ms"] >= case.Q), None)
    following = next_trade["received_ms"] if next_trade else None
    mark = min(marks, default=None)
    if mark is None and following is None:
        return None
    if mark == following:
        source = f"отметкой и сделкой №{seq+1}"
        arrived = mark
    elif following is not None and (mark is None or following < mark):
        source, arrived = f"сделкой №{seq+1}", following
    else:
        source, arrived = "отметкой", mark
    lines = [f"Граница подтверждена {source} +{arrived-case.D} мс",
             f"Последняя цена до границы · №{seq} · {last['price']} · "
             f"доказано +{max(arrived, last['received_ms'])-case.D} мс"]
    if len(minute) >= 2 and last["event_ms"] == minute[-2]["event_ms"]:
        lines.append(f"Порядок по номеру · №{seq-1} перед №{seq} при одном времени события")
    if following is not None:
        lines.append(f"Сделка №{seq+1} вне минуты · её цена не учитывается")
    repeats = sum(r["kind"] == "trade" and r["event_ms"] < case.Q for r in rows) - len(minute)
    return minute, repeats, lines


_LEVEL_RULE = "Время сделки и получения цены сравниваем с подтверждением входа отдельно."


def _level_clock(trade, label, decision, permission):
    """Entry permission is evidence about the position, not a sale."""
    if permission is None or trade is None or trade["event_ms"] > permission:
        return []
    if trade["event_ms"] < permission:
        event = f"Сделка {label} произошла до подтверждения входа"
    else:
        event = f"Сделка {label} и допуск в одну миллисекунду · порядок неизвестен"
    received = trade["received_ms"]
    if received == permission:
        delivery = f"Цена {label} и допуск получены в одну миллисекунду · порядок неизвестен"
    else:
        order = "до" if received < permission else "после"
        delivery = f"Цена {label} получена {order} подтверждения входа"
    return [event, delivery, f"Допуск входа +{permission-decision} мс · продажа по уровню не задана"]


_DELIVERY_RULE = "Порядок событий и поступления может различаться. Опоздавшие цены не меняют прежние оценки."
_SEQUENCE_RULE = "При одном времени сделки идут по номерам. В оценку на конец миллисекунды входит последняя цена."


def _overlapping_trades(trades, rows, slots, scheduled):
    """Bind extra observations to an exact mark without filling any grid slots.

    The stream was validated by _unique_trades. The caller still requires
    consecutive numbers and ordered receipts for these extra trades.
    """
    covered, lines = set(), []
    marks = {(r["last_seq"], r["through_ms"]) for r in rows if r["kind"] == "mark"}
    cut = max((r["received_ms"] for r in rows), default=0)
    start = 0
    while start < len(trades):
        end = start
        while (end+1 < len(trades) and slots[end] not in scheduled
               and slots[end+1] not in scheduled
               and trades[end+1]["event_ms"] < trades[end]["received_ms"]):
            end += 1
        group = trades[start:end+1]
        start = end+1
        if len(group) < 2:
            continue
        first, last = group[0], group[-1]
        at = last["event_ms"]+1
        if (not case.D < first["event_ms"] < at < case.Q
                or last["received_ms"] >= case.Q or (last["seq"], at) not in marks):
            continue
        price, proof, reason = case.tape.read(at, cut, last["stream"], rows)
        if reason is not None or price != last["price"]:
            continue
        covered.update(t["seq"] for t in group)
        for index, tick in enumerate(group):
            n = tick["seq"]
            if index and group[index-1]["event_ms"] == tick["event_ms"]:
                lines.append(f"Порядок по номеру · №{n-1} перед №{n} при одном времени события")
            lines.append(f"№{n} · цена {tick['price']} · событие +{tick['event_ms']-case.D} мс · "
                         f"получено +{tick['received_ms']-case.D} мс")
        lines.append(f"Цена среза +{at-case.D} мс · №{last['seq']} · {price} · доказано +{proof-case.D} мс")
        if first["event_ms"] == last["event_ms"]:
            lines.append("В оценку вошла только последняя цена этой миллисекунды")
        lines.append("Обе цены наблюдались без продажи по уровням" if len(group) == 2
                     else "Наблюдения без продажи по уровням")
    return covered, lines


def _prefix_levels(samples, decision, level, target, permission):
    """Only consecutive, verified post-decision trades before the first gap."""
    require(level < target, "Invalid observation levels")
    lines = [f"Уровни на проверенном участке · отмена {level} · цель {target}"]
    hits = []
    touched = set()
    seen = set()
    known = decision
    for trade in samples:
        # A late intervening number can change which threshold came first.
        known = max(known, trade["received_ms"])
        price, seq = trade["price"], trade["seq"]
        if price in (level, target) and price not in touched:
            touched.add(price)
            lines.append(f"Касание {price} · сделка №{seq} · правило равенства не задано")
            continue
        label = "выше цели" if price > target else "ниже отмены" if price < level else None
        if not label or label in seen:
            continue
        seen.add(label)
        hits.append((label, trade))
        lines.extend([f"Первая цена {label} · {price} · сделка №{seq}",
                      f"Событие +{trade['event_ms']-decision} мс · получено +{trade['received_ms']-decision} мс"])
        lines.extend(_level_clock(trade, label, decision, permission))
        if len(hits) == 2:
            (first, a), (second, b) = hits
            if a["event_ms"] == b["event_ms"]:
                lines.append("События в одну миллисекунду · порядок по номерам сделок")
            if a["received_ms"] > b["received_ms"]:
                lines.append(_DELIVERY_RULE)
            lines.extend([f"Порядок наблюдений · сначала {first}, затем {second}",
                          f"Порядок доказан +{known-decision} мс"])
            break
    if len(hits) < 2:
        lines.append("До разрыва цена вышла за один уровень." if hits else
                     "До разрыва цены оставались в пределах уровней.")
        lines.append("После разрыва порядок неизвестен.")
    lines.append("Это наблюдения. Продажи по уровням нет.")
    return lines


def _held_prefix(trades, rows, entry_ms, *, level=None, target=None, permission=None):
    """Retrospective only. Stop at the first grid interval without complete evidence."""
    if (entry_ms != case.D or not trades or trades[0]["seq"] != 0
            or not trades[0]["event_ms"] < entry_ms == trades[0]["received_ms"]):
        return []
    marks = {}
    for row in rows:
        if row["kind"] == "mark":
            at = row["through_ms"]
            if at not in marks or row["received_ms"] < marks[at]["received_ms"]:
                marks[at] = row
    if entry_ms not in marks or marks[entry_ms]["last_seq"] != 0:
        return []

    # _unique_trades verified the stream and chose the first receipt per number.
    # Proving the minimum needs every trade, not only the last price at the mark.
    end, last, known = entry_ms, 0, marks[entry_ms]["received_ms"]
    by_seq = {t["seq"]: t for t in trades}
    for at in range(entry_ms + 10000, case.Q + 1, 10000):
        point = f"+{at-entry_ms} мс"
        if at not in marks:
            reason = f"Нет отметки полноты на {point}"
            break
        mark = marks[at]
        n = mark["last_seq"]
        if n <= last:
            reason = f"Нет новой сделки к точке {point}"
            break
        missing = next((i for i in range(last+1, n+1) if i not in by_seq), None)
        if missing is not None:
            reason = f"Сделки №{missing} нет в записи · отметка на {point}"
            break
        group = trades[last+1:n+1]
        if any(t["event_ms"] <= entry_ms or not end <= t["event_ms"] < at for t in group):
            return []
        known = max(known, mark["received_ms"], max(t["received_ms"] for t in group))
        end, last = at, n
    else:
        # This fallback does not override other full-minute validation failures.
        return []
    if not last:
        return [reason]
    samples = trades[1:last+1]
    low = min(samples, key=lambda t: t["price"])
    observations = (_prefix_levels(samples, entry_ms, level, target, permission)
                    if target is not None else [])
    return [f"Проверено до +{end-entry_ms} мс · сделок после решения {last}",
            f"Минимум проверенного участка {low['price']} · сделка №{low['seq']}",
            f"Событие +{low['event_ms']-entry_ms} мс · получено +{low['received_ms']-entry_ms} мс",
            f"Участок подтверждён +{known-entry_ms} мс", reason,
            f"Минимум всей минуты неизвестен, не выше {low['price']}", *observations]


def _observed_prices(symbol, rows, entry_ms, level, target=None, *, successor=True, edge=True,
                     permission=None, receipts=True, level_clock=True, sequence=True, delivery=True,
                     partial=False, levels=True):
    """Only the synthetic minute with all scheduled samples and confirmed extra trades."""
    prefix = f"{symbol} · уровень отмены {level}"
    unique = _unique_trades(symbol, rows)
    if unique is None:
        return [prefix, "Данных недостаточно для проверки всей минуты. Несогласованная лента."]
    trades, repeats = unique
    boundary = _minute_edge(trades, rows) if edge else None
    edge_notes = []
    if boundary:
        trades, repeats, edge_notes = boundary
    # The exit quote alone does not establish coverage of the minute.
    # Each trade must fall in its own confirmed interval. A fixed transport
    # delay is not evidence of coverage. Keep ambiguous entry timing out.
    scheduled = set(range(case.D, case.Q + 1, 10000))
    received = [t["received_ms"] for t in trades]
    marks = {(r["last_seq"], r["through_ms"]) for r in rows if r["kind"] == "mark"}
    # An exact mark can name a sample before its trade is delivered.
    # Bind only an interior sample to its own slot. Never shift the
    # actual receipt clock, entry, exit or a later grid sample.
    slots = received.copy()
    anchored = set()
    if receipts and delivery:
        for i, trade in enumerate(trades):
            # Disjoint event intervals identify at most one slot. A receipt
            # coinciding with the next slot cannot supply its price.
            event = trade["event_ms"]
            at = case.D + ((event - case.D)//10000 + 1)*10000
            if (case.D < at < case.Q and at <= received[i] < case.Q
                    and (trade["seq"], at) in marks):
                slots[i] = at
                anchored.add(i)
    elif receipts:  # Reproduce saved screens through version 24.
        for i, trade in enumerate(trades):
            if received[i] not in scheduled:
                for at in scheduled:
                    if (case.D < at < case.Q and trade["event_ms"] < at < received[i] < at+10000
                            and (trade["seq"], at) in marks):
                        slots[i] = at
                        break

    covered, sequence_notes = (_overlapping_trades(trades, rows, slots, scheduled)
                               if sequence else (set(), []))

    def grid_pair(i):
        return i in anchored and i-1 in anchored and slots[i] == slots[i-1]+10000

    def confirmed(i):
        if i in covered:
            return True
        if boundary and received[i] >= case.Q:
            # Contiguous sequence numbers and the proven final number bound the tail.
            return True
        if (i, slots[i]) in marks:
            return True
        # In a validated consecutive stream, the very next number can bound
        # an extra trade retrospectively. It cannot backdate a grid mark.
        return (successor and received[i] not in scheduled and i+1 < len(trades)
                and trades[i+1]["seq"] == i+1 and trades[i+1]["event_ms"] >= received[i])

    if (entry_ms != case.D or not scheduled.issubset(slots)
            or received[0] != case.D
            or (not boundary and received[-1] != case.Q)
            or any(t["seq"] != i or t["event_ms"] >= received[i]
                   or (i and t["event_ms"] <= entry_ms)
                   or (i and received[i] <= received[i-1] and not grid_pair(i))
                   or (i and t["event_ms"] < received[i-1]
                       and not grid_pair(i)
                       and not (i in covered and i-1 in covered)
                       and not (boundary and received[i-1] >= case.Q))
                   or not confirmed(i) for i, t in enumerate(trades))):
        detail = (_held_prefix(unique[0], rows, entry_ms, level=level,
                               target=target if levels else None, permission=permission)
                  if partial else [])
        return [prefix, "Данных недостаточно для проверки всей минуты.", *detail]
    # Trade 0 occurred before the decision, although received exactly at D.
    samples = trades[1:]
    low = min(samples, key=lambda t: t["price"])
    first = next((t for t in samples if t["price"] <= level), None)
    if first is None:
        description = f"Все {len(samples)} цен выше уровня"
    elif first["price"] == level:
        description = "Первое касание · правило равенства не задано"
    else:
        description = "Первая цена ниже уровня"

    def timing(t):
        return (f"Событие +{t['event_ms']-entry_ms} мс · "
                f"получено +{t['received_ms']-entry_ms} мс")

    lines = [prefix, description,
             f"Уникальных сделок {len(trades)} · повторных доставок {repeats} · после решения {len(samples)}"]
    lines.extend(edge_notes)
    lines.extend(sequence_notes)
    for i in range(1, len(trades)):
        if not grid_pair(i):
            continue
        if received[i] < received[i-1]:
            lines.append(f"№{i} получена раньше №{i-1}")
        elif received[i] == received[i-1]:
            lines.append(f"№{i-1} и №{i} получены в одну миллисекунду · порядок поступления неизвестен")
    if first is not None:
        lines.extend([f"Цена {first['price']}", timing(first)])
    if first is not low:
        lines.extend([f"Минимум наблюдений {low['price']}", timing(low)])
    if target is None:
        return lines

    # This fixture is long only. Equality does not imply a strict observation
    # and must not hide a later sample beyond either level.
    require(level < target, "Invalid observation levels")
    below = next((t for t in samples if t["price"] < level), None)
    above = next((t for t in samples if t["price"] > target), None)
    touch = next((t for t in samples if t["price"] == target), None)
    if level_clock:
        lines.extend(_level_clock(below, "ниже отмены", entry_ms, permission))
    elif below and permission is not None and below["received_ms"] <= permission:
        if below["received_ms"] < permission:
            lines.append("Цена ниже отмены получена до подтверждения входа")
        else:
            lines.append("Цена ниже отмены и допуск получены в одну миллисекунду · порядок неизвестен")
        lines.append(f"Допуск входа +{permission-entry_ms} мс · продажа по уровню не задана")
    if first is not None and first["price"] == level:
        if below is None:
            lines.append("Среди наблюдений нет цены ниже уровня отмены")
        else:
            lines.extend([f"Первая цена строго ниже отмены · {below['price']}", timing(below)])
    lines.append(f"{symbol} · цель {target}")
    if touch is not None and (above is None or touch["seq"] < above["seq"]):
        lines.extend(["Цена равна цели · правило равенства не задано", timing(touch)])
    if above is None:
        lines.append("Среди наблюдений нет цены выше цели")
    else:
        lines.extend([f"Первая цена выше цели · {above['price']}", timing(above)])
        if level_clock:
            lines.extend(_level_clock(above, "выше цели", entry_ms, permission))
    if above is not None and below is not None:
        # Number order breaks ties in event time. Receipts here are strictly ordered.
        order = ("сначала выше цели, затем ниже отмены" if above["seq"] < below["seq"]
                 else "сначала ниже отмены, затем выше цели")
        lines.append("Порядок наблюдений · " + order)
    return lines


def _cash_lines(account, checks, rows, contract):
    """Distinguish seeing a trade, proving a price and booking proceeds."""
    if account["state"] not in ("closed", "missing_exit"):
        return []
    key = account["key"]
    check, = (c for c in checks if (c["snapshot"], c["uid"]) == tuple(key))
    proof, permit = check["price_ms"], check["permission_ms"]
    sales = [r for r in account["ledger"] if r["action"] == "exit"]
    cut = contract["cut_ms"]
    trades = [r for r in rows if r["kind"] == "trade" and r["received_ms"] <= cut
              and r["stream"] == contract["streams"][key[1]]
              and contract["from_ms"] <= r["event_ms"] < case.Q]
    lines = []
    if trades:
        tick = max(trades, key=lambda t: (t["event_ms"], t["seq"], -t["received_ms"]))
        lines.append(f"Наблюдение {tick['price']} · событие +{tick['event_ms']-case.D} мс · "
                     f"получено +{tick['received_ms']-case.D} мс")
    else:
        lines.append("В окне выхода нет свежей цены")
    if permit is not None:
        lines.append(f"Допуск выхода подтверждён +{permit-case.D} мс")
    if account["state"] == "missing_exit":
        require(not sales and proof is None and check["earliest_credit_ms"] is None,
                "Unexpected credit without price")
        if case.tape.read(case.Q, cut, contract["streams"][key[1]], rows)[2] != "stale":
            lines.append(f"До +{cut-case.D} мс включительно цена не подтверждена")
        return lines
    sale, = sales
    require(sale["key"] == key and proof is not None and permit is not None
            and sale["at_ms"] == check["earliest_credit_ms"] == max(proof, permit),
            "Inconsistent exit credit")
    lines.append(f"Цена подтверждена +{proof-case.D} мс")
    if proof == permit:
        lines.append("Подтверждения в одну миллисекунду · порядок неизвестен")
    else:
        lines.append("Ждали подтверждения " + ("цены" if proof > permit else "допуска"))
    lines.append(f"Свободно до проводки {sale['before']} · после {sale['after']}")
    return lines


def _permission_gap(journal, listing_pin, check):
    """Explain an allowed exit only if the proof actually filled a sequence gap."""
    raw = (journal / "listings").read_bytes()
    require(digest(raw) == listing_pin, "Changed exit evidence")
    uid = check["uid"]
    proof = check["permission_ms"]
    require(check["snapshot"] == case.SID and case.Q <= proof <= case.Q + case.PLAN.exit_wait_ms,
            "Wrong permission clock")
    events, marks, prefix = case.lr._read(case.PLAN, json.loads(raw), proof)
    at, index = case.lr.entry._proof(prefix, case.Q, uid)
    require((at, index) == (proof, check["permission_index"]) and
            case.lr.entry.verdict(case.PLAN.initial, events, marks, uid, case.Q,
                                  closing=True) == ("allowed", "open"), "Disputed permission")
    row = prefix[index]
    if row["kind"] == "mark":
        return []
    prior = [r for r in prefix[:index] if r["kind"] == "mark"
             and r["through_ms"] >= case.Q and r["last"] >= row["seq"] and r["got_ms"] < proof]
    if not prior:
        return []
    ev, mk, _ = case.lr._read(case.PLAN, prefix, proof-1)
    require(case.lr.entry.verdict(case.PLAN.initial, ev, mk, uid, case.Q,
                                  closing=True) == ("unproven", "gap"), "No earlier gap")
    return [f"Общая лента допуска · отметка полноты {prior[0]['got_ms']-case.D:+d} мс",
            f"Не хватало сообщения №{row['seq']} · {row['uid']} · получено {proof-case.D:+d} мс",
            f"До его получения допуск {uid} был неизвестен"]


def _withheld_lines(journal, listing_pin, exits, role, entry):
    """A negative verdict has no sale permission timestamp. Replay its proof."""
    snapshot, symbol = entry["key"]
    sale, = (r for r in exits if (r["snapshot"], r["uid"]) == (snapshot, symbol))
    due = sale["at_ms"]
    start = entry["at_ms"]
    require(role in sale["roles"] and sale["status"] == "denied" and due == case.Q
            and sale["deadline_ms"] == due + case.PLAN.exit_wait_ms, "Wrong blocked exit")
    raw = (journal / "listings").read_bytes()
    require(digest(raw) == listing_pin, "Changed exit evidence")
    events, marks, prefix = case.lr._read(case.PLAN, json.loads(raw), sale["deadline_ms"])
    decision = case.lr.entry.verdict(case.PLAN.initial, events, marks, symbol, due, closing=True)
    require(decision == ("denied", sale["reason"]), "Disputed exit evidence")
    proof, _ = case.lr.entry._proof(prefix, due, symbol)
    # For a reinstated and then stopped instrument, show the last active stop.
    # Repeated deliveries of that exact change are not new notifications.
    kind = "delist" if sale["reason"] == "delisted" else "stop_exit"
    effective, seq = max((at, n) for at, n, action, uid in events.values()
                         if uid == symbol and action == kind and at <= due)
    got = next(r["got_ms"] for r in prefix if r.get("seq") == seq)
    require(got <= proof, "Verdict precedes notice")
    label = "Снятие с торгов" if kind == "delist" else "Запрет выхода"
    if got < due:
        when = f"за {due-got} мс до планового выхода"
    elif got > due:
        when = f"через {got-due} мс после планового выхода"
    else:
        when = "в ту же миллисекунду, порядок неизвестен"
    return [f"{symbol} · {label} с {effective-start:+d} мс",
            f"Сообщение получено {got-start:+d} мс · {when}",
            f"Итог запрета подтверждён {proof-start:+d} мс",
            "Продажи и зачисления нет"]


def _released_tape(journal, result):
    """Read only an acknowledged outcome. Never invoke the future provider."""
    released = (journal / "released").read_bytes()
    require(digest(released) == result, "Changed disclosure")
    pin, receipt = json.loads(released)
    frozen = (journal / "frozen").read_bytes()
    require(digest(frozen) == pin, "Changed registration")
    registration = json.loads(frozen)
    contract = case.trial._plan(journal / "trial", registration[2])["tape"]
    raw = (journal / "trial" / "outcome.json").read_bytes()
    require(digest(raw) == receipt["outcome_sha256"], "Changed observation path")
    tape = json.loads(raw)["future"]["messages"]
    return registration, contract, tape


_GRID_WAIT = (f"Для оценки счёта ждём подтверждение до {case.PLAN.grid.wait_ms} мс "
              "после каждой точки включительно.")


_EXIT_AGE = (f"Для выхода нужна сделка строго до срока выхода, возрастом не более "
             f"{case.tape.AGE} мс на этот момент.")


def _exit_age_lines(account, contract, tape):
    """Explain the verified quote decision, not a hypothetical fill."""
    if account["state"] not in ("closed", "missing_exit"):
        return []
    sid, symbol = account["key"]
    require(sid == case.SID and contract["age_ms"] == case.tape.AGE, "Unknown exit contract")
    stream, cut = contract["streams"][symbol], contract["cut_ms"]
    rows = tape.get(symbol, [])
    price, proof, reason, known = case.tape._read(case.Q, cut, stream, rows)
    require((price is not None) == (account["state"] == "closed"), "Inconsistent exit evidence")
    received = [r for r in rows if r["received_ms"] <= cut and r["stream"] == stream]
    trades = [r for r in received if r["kind"] == "trade" and r["event_ms"] < case.Q]
    if reason == "gap":
        exact = {r["last_seq"] for r in received if r["kind"] == "mark" and r["through_ms"] == case.Q}
        missing = exact - {r["seq"] for r in trades}
        if missing:
            seq, = missing
            return [f"Нет сообщения о последней сделке №{seq} · проверено +{known-case.D} мс"]
        return [f"Пропуск в ленте выхода · проверено +{known-case.D} мс"]
    if reason == "no_boundary":
        return [f"Нет подтверждения полноты ленты выхода к +{cut-case.D} мс"]
    if reason not in (None, "stale"):
        return ["Данные ленты для выхода не прошли проверку"]
    last = max(trades, key=lambda t: (t["event_ms"], t["seq"], -t["received_ms"]))
    age = case.Q - last["event_ms"]
    require((age > contract["age_ms"]) == (reason == "stale"), "Inconsistent exit age")
    if reason == "stale":
        return [f"Сделка устарела · цена {last['price']} · событие +{last['event_ms']-case.D} мс",
                f"Возраст {age} мс при пределе {contract['age_ms']} мс · известно +{known-case.D} мс"]
    require(last["price"] == price and proof == known, "Inconsistent exit price")
    return [f"Возраст сделки {age} мс · предел {contract['age_ms']} мс · цена допущена"]


_ENTRY_RULE = "Чтобы подтвердить оценку позиции, нужны и цена, и допуск входа."


def _entry_proofs(report):
    """Match a retrospective position to its own permission, never a skipped order."""
    proofs = {}
    for role, account in report["single_case"]["values"].items():
        entered = [x for x in account["ledger"] if x["action"] == "enter"]
        if not entered:
            continue
        entry, = entered
        attempt, = (x for x in report["attempts"] if role in x["roles"]
                    and (x["snapshot"], x["uid"]) == tuple(entry["key"])
                    and x["at_ms"] == entry["at_ms"])
        proof = attempt["proof_ms"]
        require(attempt["status"] == "allowed" and type(proof) is int
                and proof <= attempt["deadline_ms"] and entry["key"] == account["key"],
                "Missing position permission")
        proofs[role] = proof
    return proofs


_RECEIPT_RULE = "Сделка, полученная после срока оценки, видна в журнале и не меняет оценку задним числом."


def _grid_receipts(account, contract, tape, permission):
    """Explain the lowest recorded point and distinguish absent from late trades."""
    nodes = account["valuation"]["nodes"]
    if not account["key"]:
        return []
    symbol = account["key"][1]
    stream = contract["streams"][symbol]
    rows = [r for r in tape.get(symbol, []) if r["received_ms"] <= contract["cut_ms"]]
    unique = _unique_trades(symbol, rows)
    if unique is None:
        return []
    trades = {t["seq"]: t for t in unique[0]}
    lowest = min((n for n in nodes if n["equity"] is not None),
                 key=lambda n: n["equity"], default=None)
    lines = []
    for node in nodes:
        at = node["at_ms"]
        if not case.D < at < case.Q:
            continue
        cutoff = min(at + case.PLAN.grid.wait_ms, contract["cut_ms"])
        seq = next((r["last_seq"] for r in rows if r["kind"] == "mark"
                    and r["through_ms"] == at and r["received_ms"] <= cutoff), None)
        trade = trades.get(seq)
        if seq is not None and any(x["reason"] == "gap" and x["key"] == account["key"]
                                   for x in node["missing"]):
            if trade is None:
                lines.append(f"Точка +{at-case.D} мс · Сделки №{seq} нет в записи")
            elif trade["received_ms"] > cutoff:
                lines.extend([f"Точка +{at-case.D} мс · цена {trade['price']} не вошла в оценку",
                              f"Сделка №{seq} пришла +{trade['received_ms']-case.D} мс · срок +{cutoff-case.D} мс"])
            continue
        if node is not lowest and not (trade and trade["received_ms"] > at):
            continue
        for mark in node["marks"]:
            if mark["kind"] != "trade" or mark["key"] != account["key"]:
                continue
            price, proof, reason = case.tape.read(at, cutoff, stream, rows)
            require(reason is None and price == mark["value"] and proof == mark["proof_ms"]
                    and node["equity"] == node["cash"] + price, "Disputed grid proof")
            known = max(proof, permission)
            lines.append(f"Счёт {node['equity']} на +{at-case.D} мс · доказано +{known-case.D} мс")
    return lines


def _tape_notes(journal, result, summary, *, exit_age=True, proofs=None, receipts=True):
    """Explain receipt times without feeding delayed evidence back into the grid."""
    _, contract, tape = _released_tape(journal, result)
    notes, exits = {}, {}
    for role, account in summary["values"].items():
        exits[role] = _exit_age_lines(account, contract, tape) if exit_age else []
        lines = notes[role] = []
        for node in account["valuation"]["nodes"]:
            at = node["at_ms"]
            cutoff = min(at + case.PLAN.grid.wait_ms, contract["cut_ms"])
            deadline = f"срок {cutoff-case.D:+d} мс"
            for mark in node["marks"]:
                if at != case.D or mark["kind"] != "trade" or mark["key"] != account["key"]:
                    continue
                proof = mark["proof_ms"]
                require(proof <= cutoff and node["equity"] == node["cash"] + mark["value"],
                        "Invalid opening valuation")
                known = proof
                if proofs is not None:
                    permission = proofs[role]
                    known = max(proof, permission)
                    if permission >= proof:
                        lines.append(f"Цена для оценки доказана {proof-at:+d} мс · "
                                     f"допуск входа {permission-at:+d} мс")
                        if permission == proof:
                            lines.append("Цена и допуск в одну миллисекунду · порядок неизвестен")
                lines.append(f"Оценка счёта {node['equity']} · подтверждена {known-at:+d} мс · {deadline}")
            for item in node["missing"]:
                if item["reason"] != "no_boundary":
                    continue
                sid, symbol = item["key"]
                require(sid == case.SID and item["key"] == account["key"], "Wrong valuation key")
                rows = tape.get(symbol, [])
                stream = contract["streams"][symbol]
                # A later trade can bound the interval too. It is not a mark
                # for this instant. Count only the first exact receipt in scope.
                arrivals = [r["received_ms"] for r in rows
                            if r["kind"] == "mark" and r["stream"] == stream
                            and r["through_ms"] == at and r["received_ms"] <= contract["cut_ms"]]
                when = f"Точка {at-case.D:+d} мс"
                if arrivals:
                    got = min(arrivals)
                    require(got > cutoff, "Contradictory boundary time")
                    lines.append(f"{when} · Отметка пришла {got-case.D:+d} мс · {deadline}")
                else:
                    lines.append(f"{when} · Нет отметки на этот момент в записи · {deadline}")
        if receipts and proofs and role in proofs:
            lines.extend(_grid_receipts(account, contract, tape, proofs[role]))
    return notes, exits


def _held_price(account, checks, contract, rows):
    """A verified quote can exist even though the sale was forbidden."""
    sid, symbol = account["key"]
    check, = (r for r in checks if (r["snapshot"], r["uid"]) == (sid, symbol))
    cut = contract["cut_ms"]
    price, proof, reason = case.tape.read(case.Q, cut, contract["streams"][symbol], rows)
    require(account["state"] == "withheld" and not any(r["action"] == "exit" for r in account["ledger"])
            and check["earliest_credit_ms"] is None and check["permission_ms"] is None
            and proof == check["price_ms"], "Disputed blocked sale")
    if reason is not None:
        return f"При запрете цена выхода также не доказана к +{cut-case.D} мс", None
    # The boundary trade can prove completeness but is outside this minute.
    last = max((r for r in rows if r["kind"] == "trade" and r["stream"] == contract["streams"][symbol]
                and r["event_ms"] < case.Q and r["received_ms"] <= proof),
               key=lambda r: (r["event_ms"], r["seq"]))
    require(last["price"] == price, "Disputed held quote")
    return f"Цена {price} подтверждена +{proof-case.D} мс · продажи нет", last["event_ms"]


def _position_notes(journal, result, before, report, *, observations_only=False, successor=True,
                    edge=True, receipts=True, level_clock=True, sequence=True, delivery=True,
                    exit_evidence=True, permission_clock=True, held_quotes=None, partial=True, levels=True):
    registration, contract, tape = _released_tape(journal, result)
    notes = {}
    for role, account in report["single_case"]["values"].items():
        entries = [row for row in account["ledger"] if row["action"] == "enter"]
        if not entries:
            continue
        entry, = entries
        snapshot, symbol = entry["key"]
        require(snapshot == case.SID, "Wrong minute")
        idea, = (a for a in before["row"]["answers"] if a["actor"] == role
                 and a["symbol"] == symbol and a["status"] == "idea")
        rows = tape.get(symbol, [])
        notes[role] = [] if observations_only else _cash_lines(account, report["credit_checks"], rows, contract)
        if permission_clock and account["state"] in ("closed", "missing_exit"):
            check, = (r for r in report["credit_checks"] if (r["snapshot"], r["uid"]) == entry["key"])
            if check["permission_ms"] is not None:
                gap = _permission_gap(journal, registration[3], check)
                # Keep ordinary closed comparisons compact. Show the two clocks for
                # a delayed or tied permission, or a blocked peer on the same feed.
                if observations_only and account["state"] == "closed" and (
                        gap or check["permission_ms"] >= check["price_ms"] or
                        any(s["status"] == "denied" for s in report["planned_exits"])):
                    notes[role].extend(_cash_lines(account, report["credit_checks"], rows, contract))
                notes[role].extend(gap)
        if exit_evidence and observations_only and account["state"] == "missing_exit":
            check, = (r for r in report["credit_checks"] if (r["snapshot"], r["uid"]) == entry["key"])
            if check["permission_ms"] is not None:
                notes[role].append(f"Допуск выхода подтверждён +{check['permission_ms']-case.D} мс")
        if (not observations_only or exit_evidence) and account["state"] == "withheld":
            notes[role].extend(_withheld_lines(journal, registration[3], report["planned_exits"],
                                               role, entry))
            if exit_evidence:
                quote, event = _held_price(account, report["credit_checks"], contract, rows)
                notes[role].append(quote)
                if held_quotes is not None:
                    require(account["key"] == entry["key"] and account["net"] is None,
                            "Inconsistent open position")
                    held_quotes[role] = (quote, event, entry["after"], entry["fee"])
        observed = [r for r in rows if r["received_ms"] <= contract["cut_ms"]]
        notes[role].extend(_observed_prices(symbol, observed, entry["at_ms"],
                                            idea["cancel"]["level"], idea["target"]["level"],
                                            successor=successor, edge=edge, receipts=receipts,
                                            partial=partial and account["state"] == "withheld", levels=levels,
                                            level_clock=level_clock, sequence=sequence, delivery=delivery,
                                            permission=report.get("entry_proofs", {}).get(role)))
    return notes


_INSIDE_RULE = "Между шагами видна только доказанная часть просадки. Оценка счёта не означает выход."


def _between_steps(valuation, permission=None, *, show_peak=True):
    """Show the stronger retrospective lower bound beside the original grid."""
    grid, inside = valuation["drawdown"], valuation.get("intrastep")
    if not grid or not inside or inside["lower"] <= grid["lower"]:
        return []
    lines = [f"Просадка с учётом движения между шагами ≥ {inside['lower']}"]
    witness = inside.get("witness")
    if witness:
        peak = witness.get("peak")
        if show_peak and peak and peak["kind"] == "inside" and peak["equity"] is not None:
            lines.append(f"Вершина {peak['equity']} на +{peak['at_ms']-case.D} мс · оценка без продажи")
            for mark in peak["marks"]:
                if "price" in mark:
                    lines.append(f"{mark['key'][1]} · цена {mark['price']} · свободно {peak['cash']}")
            if permission is not None and peak["proof_ms"] is not None:
                known = max(permission, peak["proof_ms"])
                lines.append(f"Оценка известна с +{known-case.D} мс · допуск входа +{permission-case.D} мс")
        trough = witness["trough"]
        if trough["kind"] == "inside" and trough["equity"] is not None:
            lines.append(f"Счёт {trough['equity']} на +{trough['at_ms']-case.D} мс · оценка задним числом")
            for mark in trough["marks"]:
                if "price" in mark:
                    lines.append(f"{mark['key'][1]} · цена {mark['price']} · "
                                 f"доказано +{mark['proof_ms']-case.D} мс")
            if permission is not None and trough["proof_ms"] is not None:
                known = max(permission, trough["proof_ms"])
                lines.append(f"Счёт {trough['equity']} известен с +{known-case.D} мс · "
                             f"допуск входа +{permission-case.D} мс")
                if permission == trough["proof_ms"]:
                    lines.append("Цена и допуск в одну миллисекунду · порядок неизвестен")
    lines.append(f"{case._drawdown(grid)} · шаг {case.PLAN.grid.step_ms/1000:g} с")
    return lines


def _drawdown_lines(valuation, permission=None):
    """Keep retrospective grid bounds distinct from evidence inside intervals."""
    grid = valuation["drawdown"]
    if not grid:
        return ["Просадка неизвестна"]
    step = case.PLAN.grid.step_ms / 1000
    lines = _between_steps(valuation, permission) or [f"{case._drawdown(grid)} · шаг {step:g} с"]
    return lines + _missing_lines(valuation)


def _missing_lines(valuation):
    lines = []
    reasons = {
        "gap": "пропуск в ленте",
        "missing_exit": "цена выхода не подтверждена",
        "exit_withheld": "выход запрещён",
        "receipt_after_deadline": "позднее зачисление",
        "stale": "цена устарела",
        "no_boundary": "нет подтверждения полноты",
    }
    for node in valuation["nodes"]:
        delta = (node["at_ms"] - case.D) / 1000
        for item in node["missing"]:
            reason = reasons.get(item["reason"], "недостаточно данных")
            lines.append(f"Нет оценки {item['key'][1]} в {delta:+g} с · {reason}")
    return lines


def _input_notes(journal, before):
    """Read the pinned plan and minute only, even when the outcome is open."""
    row = before["row"]
    decision = row["decision_ms"]
    payload = case.trial._plan(journal / "trial", row["plan_pin"])["input"]
    require(payload["decision_ms"] == decision == case.D, "Wrong decision")
    raw = (journal / "minute").read_bytes()
    require(digest(raw) == before["snapshot"]["filter_head"], "Changed minute")
    messages = json.loads(raw)["messages"]
    notes = {}
    for symbol, points in before["minutes"].items():
        lines = notes[symbol] = []
        if points:
            offset, seq, price, qty = points[-1]
            event = row["m1_end_ms"] - 60000 + offset
            arrivals = [m["got_ms"] for m in messages if m["kind"] == "trade"
                        and m["symbol"] == symbol and m["seq"] == seq and m["price"] == price
                        and m["qty"] == qty and m["event_ms"] == event and m["got_ms"] <= row["at_ms"]]
            require(arrivals, "Unmatched chart point")
            lines.append(f"Последняя точка {price} · событие {decision-event} · "
                         f"получено {decision-min(arrivals)} мс")
    for candidate in payload["candidates"]:
        symbol = candidate["symbol"]
        lines = notes[symbol]
        for key, label in (("price", "Цена среза"), ("oi", "OI")):
            field = candidate["inputs"][key]
            if field is None:
                lines.append(f"{label} · нет пригодных данных")
                continue
            event, got, verified = field["times"]
            require(event <= got <= verified <= decision, "Invalid input times")
            lines.append(f"{label} · возраст {decision-event} из {payload['limits'][key]} мс · "
                         f"получено {decision-got} · проверено {decision-verified} мс")
        quote = candidate["confirmation"]
        if candidate["confirmation_state"] != "ok" or quote is None:
            lines.append("Нет подтверждённой котировки входа")
            continue
        require(quote["symbol"] == symbol and quote["event_ms"] <= quote["available_ms"]
                <= quote["verified_ms"] <= decision, "Invalid plan quote")
        lines.append(f"Котировка входа {quote['value']} · возраст {decision-quote['event_ms']} мс · "
                     f"получено {decision-quote['available_ms']} · проверено {decision-quote['verified_ms']} мс")
    return notes


def _comparison_lines(report, cards):
    """Only compare pairs established by the verified one-decision report."""
    names = {role: card[0] for role, card in zip(case.ROLES, cards, strict=True)}
    pairs = report["single_case"]["pairs"]
    if not pairs:
        return [_NO_NET_PAIRS]
    lines = []
    for pair in pairs:
        left, right = names[pair["left"]], names[pair["right"]]
        suffix = " только при общей цене исполнения" if pair["conditional"] else ""
        lines.append(f"{left} − {right} = {pair['delta']:+d}{suffix}")
    return lines


def _intent_lines(answers, inputs):
    """Recorded reasons describe intentions, never account balances."""
    lines = [f'Цена {inputs["price"]["value"]}    OI {inputs["oi"]["value"]}']
    for role, label in zip(case.ROLES, ("Енот", "Лидер оборота", "Полный отказ"), strict=True):
        answer = answers[role]
        require(answer["status"] in ("idea", "pass"), "Unconfirmed intent")
        action = "план входа" if answer["status"] == "idea" else "отказ до движения"
        lines.append(f'{label} · {action} · причина «{answer["reason"]}»')
        if role == "local" and answer["status"] == "idea":
            lines.extend([f'Вход {answer["trigger"]["level"]}', f'Отмена {answer["cancel"]["level"]}',
                          f'Цель {answer["target"]["level"]}'])
    return lines


def _entry_details(details, account, data, fee):
    for row in account["ledger"]:
        symbol = row["key"][1]
        if row["action"] == "enter":
            details.append(f'{symbol} · виртуальный вход · свободно {row["before"]} → {row["after"]}')
        elif row["action"] == "skip" and row["reason"] == "capital":
            need = data[symbol]["price"]["value"] + fee
            available = row["before"]
            require(need > available and row["after"] == available, "Inconsistent capital skip")
            index = details.index(f"{symbol} · пропуск, доступно {available}")
            details[index] = (f"{symbol} · не хватило средств · нужно {need} с комиссией, "
                              f"доступно {available}")


def content(before, report):
    """Presentation derived only from the verified fixture, in decision order."""
    row = before["row"]
    data = {c["symbol"]: c["inputs"] for c in before["snapshot"]["candidates"]}
    costs = _plan_costs(before)
    cards = []
    for symbol in case.PLAN.initial:
        turnover = row["selection"]["selected"][symbol]["value"]
        prices = [p for _, _, p, _ in before["minutes"][symbol]]
        if symbol in row["rejected"]:
            lines = ["Отсев радара", row["rejected"][symbol], "До оценки не дошёл"]
        else:
            answers = {a["actor"]: a for a in row["answers"] if a["symbol"] == symbol}
            lines = _intent_lines(answers, data[symbol])
            lines.append(costs[symbol])
            lines.extend(before.get("deadlines", {}).get(symbol, []))
        lines.extend(_turnover_lines(before, symbol))
        lines.extend(before.get("input_notes", {}).get(symbol, []))
        cards.append((symbol, turnover, prices, lines))
    fee = case.linked.FEE
    leader = {case.A: "A", case.B: "B"}[case.case_pairs.validate_choices(row)]
    oi_a, oi_b = (data[s]["oi"]["value"] for s in (case.A, case.B))
    oi = "одинаков у A и B" if oi_a == oi_b else ("выше у A" if oi_a > oi_b else "выше у B")
    notes = [
        f"Открытый интерес (OI) {oi}, оборот выше у {leader}. Порог отбора {case.M.rule.reject_below}.",
        _priority_note(before),
        *_plan_context(before),
        _OI_LIMIT,
        _BUDGET_LIMIT,
        _GRID_WAIT,
        _EXIT_AGE,
        _OBSERVATION_RULE,
        _INSIDE_RULE,
        _EDGE_RULE,
        _ENTRY_RULE,
        _SCENARIO_RULE,
        _RECEIPT_RULE,
        _LEVEL_RULE,
        _SEQUENCE_RULE,
        _DELIVERY_RULE,
        f"Причины в кавычках записаны до движения. Фактические входы и пропуски видны после раскрытия. Комиссия за сторону {fee}.",
        "Плановый выход через 60 секунд. Зачисление требует подтверждения цены и допуска. Исполнение по уровням отмены и цели не моделируется. Нет данных о стакане и проскальзывании.",
        case._timing(before),
        _PROTECTION_NOTE,
        _EXIT_LIMIT,
        _THRESHOLD_NOTE,
        "Уровень входа и затраты рассчитаны по цене среза. Котировка нужна для сверки. "
        "OI задан вручную. Независимого подтверждения рынка нет.",
        *before.get("origin_lines", [])]
    results = case._accounts(report)[0] if report is not None and report["single_case"] else []
    if results:
        protection = _protection(report)
        balances = _open_balances(report)
        reserve = _retrospective(report)
        for i, (role, card) in enumerate(zip(case.ROLES, results, strict=True)):
            account = report["single_case"]["values"][role]
            valuation = account["valuation"]
            details = card[2]
            name = _RETRO if reserve and role == "local" else card[0]
            results[i] = (name, _net_title(account, card[1]), details, card[3])
            if account["state"] == "closed":
                details.append(_net_line(account))
            details.extend(_opening_gap(account))
            _entry_details(details, account, data, fee)
            if account["state"] == "missing_exit":
                details[0] = "По журналу · " + details[0]
                details[details.index("Нет цены выхода")] = "Зачисления нет · состояние позиции неизвестно"
                details.insert(1, "Комиссия за выход неизвестна")
            index = details.index(case._drawdown(valuation["drawdown"]))
            details[index:index+1] = _drawdown_lines(valuation, report.get("entry_proofs", {}).get(role))
            details.extend(report.get("mark_notes", {}).get(role, []))
            details.extend(report.get("exit_notes", {}).get(role, []))
            details.extend(report.get("position_notes", {}).get(role, []))
            details.append(protection[role])
            if role in balances:
                details.extend((balances[role], _NO_RETRY))
    return cards, notes, results


NAVY, TEAL, PAPER, MUTED = "#142c45", "#087563", "#eff4f7", "#445e72"


def chart_geometry(width, line_height, text_width, count):
    """Place points above a separate band tall enough for all price glyphs."""
    inset = (text_width + 1) // 2 + 5
    xs = [inset + i * (width - 2 * inset) / (count - 1) for i in range(count)]
    return xs, 37 + line_height // 2, 44 + line_height


def bind_navigation(root, canvas, picker):
    """Keep native combobox selection, including its own popup bindings."""
    def move(event, method, *args):
        if event.widget is picker:
            return None
        method(*args)
        return "break"

    for key, direction, step in (("Prior",-1,"pages"), ("Next",1,"pages"),
                                 ("Up",-1,"units"), ("Down",1,"units")):
        root.bind(f"<{key}>", lambda event, n=direction, unit=step:
                  move(event, canvas.yview_scroll, n, unit))
    for key, fraction in (("Home",0), ("End",1)):
        root.bind(f"<{key}>", lambda event, pos=fraction:
                  move(event, canvas.yview_moveto, pos))
    root.bind("<MouseWheel>", lambda e:
              move(e, canvas.yview_scroll, -1 if e.delta > 0 else 1, "units"))
    if root.tk.call("tk", "windowingsystem") == "x11":
        for number, n in ((4,-1),(5,1)):
            root.bind(f"<Button-{number}>", lambda event, units=n:
                      move(event, canvas.yview_scroll, units, "units"))


def _copy_value(account):
    """Compare displayed evidence, without treating an unknown amount as zero."""
    net = account["net"]
    total = "итог неизвестен" if net is None else f"чистыми {net:+d}" if net else "чистыми 0"
    valuation = account["valuation"]
    grid = valuation["drawdown"]
    state = {**_NO_FILL, "pass": "без покупки", "closed": "закрыта", "withheld": "выход запрещён",
             "missing_exit": "нет цены выхода"}[account["state"]]
    text = f"{total} · {case._drawdown(grid)} · {state}"
    inside = valuation.get("intrastep")
    if inside and grid and inside["lower"] > grid["lower"]:
        text += f" · с учётом движения между шагами ≥ {inside['lower']}"
    return text


def _copy_role_value(report, role, key):
    """Only compare facts corroborated for this role in the same verified snapshot."""
    facts, evidence = report["exit_facts"], report["snapshot_exit_evidence"]
    sid, symbol = key
    unit = evidence["instruments"].get(symbol)
    balance = evidence["roles"].get(role)
    outcomes = [branch.get(role) for branch in facts["branches"].values()]
    checks = [r for r in report["credit_checks"] if (r["snapshot"], r["uid"]) == key]
    entries = [r for r in facts["entries"][role]["rows"] if r["action"] == "enter"]
    if (sid != case.SID or not unit or not balance or not outcomes or len(checks) != 1
            or len(entries) != 1 or entries[0]["key"] != key
            or any(not r or r["key"] != key for r in outcomes)):
        return None
    entry, check = entries[0], checks[0]
    proof, permit = check["price_ms"], check["permission_ms"]
    credit, at = unit["credit_if_sold"], check["earliest_credit_ms"]
    floor, ceiling = balance["cash_min"], balance["cash_max"]
    states = {r["state"] for r in outcomes}
    fees = balance["fees_min"]
    if unit["state"] == "held":
        holding = report.get("verified_holds", {}).get(role)
        if (not holding or holding[0] != entry or states != {"withheld"}
                or any(x is not None for x in (credit, at, permit, balance["net"]))
                or floor != ceiling or floor != balance["cash"] or floor != entry["after"]
                or fees != balance["fees_max"] or fees != entry["fee"]
                or any(r["cash"] != floor or r["fees"] != fees for r in outcomes)):
            return None
        return ("позиция открыта", " · ".join([*holding[1], f"свободно {floor}",
                                               f"комиссия {fees}", "чистый итог неизвестен"]))
    if unit["state"] == "closed":
        net = balance["net"]
        if (states != {"closed"} or None in (proof, permit, credit, at, net)
                or at != max(proof, permit) or floor != ceiling or floor != balance["cash"]
                or floor != entry["after"] + credit or net != floor - entry["before"]
                or fees != balance["fees_max"] or fees != entry["fee"] + case.linked.FEE
                or any(r["cash"] != floor or r["fees"] != fees for r in outcomes)):
            return None
        value = f"{net:+d}" if net else "0"
        return ("продажа подтверждена",
                f"зачислено {credit} · свободно {floor} · комиссии {fees} · чистыми {value} · "
                f"цена выхода {credit+case.linked.FEE} подтверждена {proof-case.D:+d} мс · "
                f"зачисление {at-case.D:+d} мс")
    if (at is not None or balance["net"] is not None or floor != entry["after"]
            or fees != entry["fee"] or balance["fees_max"] != fees + case.linked.FEE):
        return None
    if credit is None:
        missing = unit["state"] == "missing_price" and permit is not None
        if (not missing and (unit["state"] != "unproven_no_price" or permit is not None)
                or states != ({"missing_exit"} if missing else {"withheld", "missing_exit"})
                or proof is not None or ceiling is not None or balance["cash"] is not None
                or any(r["minimum"] != floor for r in outcomes)):
            return None
        cash = f"не ниже {floor}, верх неизвестен"
        price = "цена выхода не подтверждена"
        if missing:
            price += f" · допуск подтверждён {permit-case.D:+d} мс"
    else:
        amounts = {r["cash"] for r in outcomes}
        if (unit["state"] != "unproven" or permit is not None or proof is None
                or states != {"withheld", "closed"} or amounts != {floor, floor + credit}
                or max(amounts) != ceiling or balance["cash"] != (floor if len(amounts) == 1 else None)
                or any((r["cash"], r["fees"]) != (
                    (floor + credit, fees + case.linked.FEE) if r["state"] == "closed"
                    else (floor, fees)) for r in outcomes)):
            return None
        cash = (f"точно {floor}" if len(amounts) == 1
                else " или ".join(str(n) for n in sorted(amounts)))
        price = f"цена выхода {credit+case.linked.FEE} подтверждена {proof-case.D:+d} мс"
    return ("продажа не доказана",
            f"свободно {cash} · {price} · комиссии {fees} или {balance['fees_max']}")


def _conditional_copy_values(report):
    if not report or report.get("status") != "unproven_exit":
        return None
    facts, evidence = report.get("exit_facts"), report.get("snapshot_exit_evidence")
    if (not facts or not evidence or evidence["snapshot"] != case.SID
            or not evidence["roles"] or not evidence["instruments"]):
        return None
    values = {}
    for role in case.ROLES:
        key = facts["entries"][role]["key"]
        if key:
            values[role] = (key, _copy_role_value(report, role, key))
    return values or None


def _conditional_copy_differences(left, right):
    first, second = map(_conditional_copy_values, (left, right))
    unavailable = "Недостаточно данных для сравнения карточек."
    if not first or not second or first.keys() != second.keys():
        return unavailable
    lines = []
    for role, (key, value) in first.items():
        other_key, other = second[role]
        name = "Енот" if role == "local" else case.NAMES[role]
        if key != other_key or not value or not other:
            lines.append(f"{name} · {unavailable}")
            continue
        if value == other:
            continue
        status, current = value
        other_status, alternative = other
        title = f"{name} · {key[1]}"
        if status == other_status:
            if status in ("продажа подтверждена", "позиция открыта"):
                title += f" · {status}"
            elif all(v and v[0] == status for group in (first, second) for _, v in group.values()):
                title += " · Факт продажи и чистый итог неизвестны."
            else:
                title += f" · {status} · чистый итог неизвестен"
        else:
            current = f"{status} · {current}"
            alternative = f"{other_status} · {alternative}"
            if status == "продажа не доказана":
                current += " · чистый итог неизвестен"
            if other_status == "продажа не доказана":
                alternative += " · чистый итог неизвестен"
        lines.extend([title, f"Текущая · {current}", f"Вторая · {alternative}"])
    if not lines:
        return "Данные о цене выхода и свободных средствах совпадают. Записи исхода различаются."
    return "\n".join(lines)


def _held_quote_text(evidence):
    quote, event, cash, fee = evidence
    clock = "" if event is None else f" · событие {event-case.D:+d} мс"
    return f"{quote}{clock}\nСвободно {cash} · комиссия за вход {fee}"


def _credit_for_copy(account, report):
    """Only a verified single-unit sale can establish when cash was available."""
    key = account["key"]
    checks = [r for r in report.get("credit_checks", ()) if (r["snapshot"], r["uid"]) == key]
    sales = [r for r in account["ledger"] if r["action"] == "exit"]
    if len(checks) != 1 or len(sales) != 1 or sales[0]["key"] != key:
        return None
    check, sale = checks[0], sales[0]
    proof, permit, at = check["price_ms"], check["permission_ms"], sale["at_ms"]
    if (proof is None or permit is None or at != check["earliest_credit_ms"]
            or at != max(proof, permit) or sale["net"] != account["net"]):
        return None
    return at, sale["before"], sale["after"], sale["fee"], proof, permit


def _credit_text(record):
    at, before, after, fee, proof, permit = record
    price = after - before + fee
    return (f"цена {price} подтверждена +{proof-case.D} мс · допуск +{permit-case.D} мс\n"
            f"Зачисление +{at-case.D} мс · свободно {before} → {after} · комиссия выхода {fee}")


def _copy_entry_paths(report):
    """Verified atomic entry paths, keyed by the recorded decision cut."""
    if not report:
        return {}
    batch = report.get("entry_round") or {}
    if batch.get("status") != "atomic_batch":
        return {}
    paths = {}
    for variant in batch.get("variants") or ():
        key = (tuple(tuple(k) for k in variant["known_denials"]),
               variant["after_tied_index"])
        require(key not in paths, "Repeated entry cut")
        paths[key] = variant
    return paths


def _copy_entry_value(settled):
    if settled is None:
        return "окончательный остаток, комиссии и чистый итог не подтверждены"
    net = settled["net"]
    value = "неизвестен" if net is None else f"{net:+d}" if net else "0"
    result = f"остаток {settled['cash']} · комиссии {settled['fees']} · чистый итог {value}"
    if not any(r["action"] == "enter" for r in settled["ledger"]):
        return result + " · покупок нет"
    if settled["open_keys"]:
        return result + " · открыты: " + ", ".join(k[1] for k in settled["open_keys"])
    return result + " · покупка и продажа"


def _copy_entry_differences(left, right):
    """Keep factual alternatives separate, including equal values and unknowns."""
    first, second = map(_copy_entry_paths, (left, right))
    tied = len(first) > 1 or len(second) > 1
    # A single late-denial path is also distinct from reconstructed cards.
    if not tied and not any(r and r.get("single_case") and case._reserve_lines(r)
                            for r in (left, right)):
        return ""
    lines = ["Варианты исполнения с резервом · отдельно от карточек задним числом."]
    if tied:
        lines += [_TIED_ENTRY, "Ни один из вариантов не подтверждён как единственный."]
    names = dict(case.NAMES, local="Енот с резервом")
    # Known exclusions carry meaning; the cut distinguishes otherwise similar paths.
    for i, key in enumerate(sorted(first.keys() | second.keys()), 1):
        denied, _ = key
        order = ("до решения известен запрет " + ", ".join(k[1] for k in denied)
                 if denied else "решение до подтверждения запрета")
        label = f"Порядок {i}" if tied else "Единственный вариант"
        lines.append(f"{label} · {order}")
        for side, group in (("Текущая", first), ("Вторая", second)):
            variant = group.get(key)
            if variant is None:
                lines.append(f"{side} · нет подтверждённого варианта с этим порядком")
                continue
            values = {role: account["settled"] for role, account in variant["accounts"].items()}
            for role in case.ROLES:
                lines.append(f"{side} · {names[role]} · {_copy_entry_value(values[role])}")
            local = values["local"]
            for role in ("A", "B"):
                peer = values[role]
                if local is None or peer is None or local["net"] is None or peer["net"] is None:
                    diff = "чистый итог неизвестен"
                else:
                    diff = f"{local['net'] - peer['net']:+d}"
                lines.append(f"{side} · Енот с резервом − {names[role]}: {diff}")
    return "\n".join(lines)


def _copy_differences(left, right):
    """Only compare verified cards of the same plan. Preserve both full identifiers."""
    if not left or not right or not left["single_case"] or not right["single_case"]:
        return _conditional_copy_differences(left, right)
    lines = []
    heading = "Различия в карточках"
    reserve = _retrospective(left) or _retrospective(right)
    names = _role_names(left)
    for role in case.ROLES:
        a, b = [report["single_case"]["values"][role] for report in (left, right)]
        first, second = _copy_value(a), _copy_value(b)
        label = _RETRO if role == "local" and reserve else names[role]
        if a["state"] == b["state"] == "closed" and a["key"] == b["key"]:
            x, y = _credit_for_copy(a, left), _credit_for_copy(b, right)
            if x is None or y is None:
                lines.append(f"{label} · недостаточно данных для сверки зачисления")
            elif x != y:
                lines.extend([f"{label} · {a['key'][1]} · продажа подтверждена",
                              f"Текущая · {_credit_text(x)}", f"Вторая · {_credit_text(y)}"])
                if x[0] != y[0] and x[1:3] == y[1:3] and x[2] > x[1]:
                    earlier = "В текущей" if x[0] < y[0] else "Во второй"
                    lines.append(f"{earlier} копии сумма {x[2]-x[1]} доступна на "
                                 f"{abs(x[0]-y[0])} мс раньше.")
        if a["state"] == b["state"] == "withheld" and a["key"] == b["key"]:
            x, y = (r.get("held_quotes", {}).get(role) for r in (left, right))
            if x and y and x != y:
                lines.extend([f"{label} · {a['key'][1]} · выход запрещён",
                              "Позиция открыта, продажи нет. Чистый итог неизвестен.",
                              f"Текущая · {_held_quote_text(x)}", f"Вторая · {_held_quote_text(y)}"])
        if first != second:
            heading = f"Просадка по шагам {case.PLAN.grid.step_ms/1000:g} с. Различия в карточках"
            lines.extend([label, f"Текущая · {first}", f"Вторая · {second}"])
    current, other = (r.get("unused_quotes", {}) for r in (left, right))
    differences = sorted(k for k in current.keys() & other.keys() if current[k] != other[k])
    if differences:
        if not lines:
            heading = "Показанные итоги и границы просадки карточек совпадают."
        lines.append("Различаются данные о цене без покупки. На итог счетов это не влияет.")
        for key in differences:
            lines.extend([f"Текущая · {current[key]}", f"Вторая · {other[key]}"])
    if not lines:
        return "Показанные итоги и границы просадки карточек совпадают. Записи исхода различаются."
    return "\n".join([heading, *lines])


def _matching_outcomes(left, right):
    """Explain the saved outcome pages separately from the replayed journal."""
    first, second = left["saved_outcome"], right["saved_outcome"]
    a, b = first["version"], second["version"]
    lines = ["Коды плана и исхода совпадают в обеих записях этого эпизода.",
             f"Текущая · выпуск {a}    Вторая · выпуск {b}"]
    changes = [ext.upper() for ext in ("html", "svg")
               if first["files"]["after." + ext] != second["files"]["after." + ext]]
    if not changes:
        lines.append("Сохранённые HTML и SVG исхода совпадают.")
    else:
        if len(changes) == 2:
            lines.append("Сохранённые HTML и SVG исхода различаются.")
        else:
            same = "SVG" if changes[0] == "HTML" else "HTML"
            lines.append(f"{changes[0]} исхода различается, {same} совпадает.")
        if left.get("verified_holds") and min(a, b) < 33 <= max(a, b):
            earlier = "В текущей" if a < b else "Во второй"
            lines.append(f"{earlier} папке на старой странице нет времени запрета. "
                         "Оно сохранено в журнале. Откройте эпизод в новой версии.")
    if len(_copy_entry_paths(left)) > 1 or len(_copy_entry_paths(right)) > 1:
        lines += [_TIED_ENTRY, "Совпадение кодов не подтверждает единственный порядок входа."]
    return "\n".join(lines)


def _compare_episode(current, other, name, *, displayed=None):
    """Compare one named episode. Neither profile establishes which version is authoritative."""
    try:
        _directory(current.home)
        _directory(other.home)
        if current.home.samefile(other.home):
            return "unchecked", "Выбрана та же папка. Нужна отдельная копия профиля."
        current_record = current.read(name)
        left = current_record[:2]
        if displayed is not None and displayed != left:
            return "unchecked", "Текущая запись изменилась. Откройте эпизод заново."
        if name not in other.names():
            return "absent", "Во второй папке эпизод с этим именем не найден."
        other_record = other.read(name)
        right = other_record[:2]
    except Exception:
        return "unchecked", "Сверка не пройдена. Проверьте обе записи и версию программы."
    if left[0] != right[0]:
        return "conflict", "Планы различаются. Сохраните обе копии, исходы не сравнивались."
    if left[1] is None or right[1] is None:
        return "pending", "План совпадает. Для сверки нужны два уже раскрытых исхода."
    if left[1] != right[1]:
        differences = _copy_differences(current_record[3], other_record[3]) if (
            len(current_record) == len(other_record) == 4) else "Нет карточек для сравнения."
        if len(current_record) == len(other_record) == 4:
            paths = _copy_entry_differences(current_record[3], other_record[3])
            if paths:
                differences += "\n" + paths
        return "conflict", ("Один план, разные исходы. Сохраните обе копии.\n"
                            f"{differences}\nТекущий исход · {left[1]}\nВо второй папке · {right[1]}")
    return "match", _matching_outcomes(current_record[3], other_record[3])


def _episode_status(store, name):
    """Summarize only a verified read. Never reveal, repair or trust a cached result."""
    try:
        _, result, before, report = store.read(name)
        if result is None and before and before.get("origin_problem"):
            raise PriceOriginRefused(name, before["origin_problem"])
        if result is None:
            return "plan", "План · исход скрыт"
        summary = report["single_case"]
        if not summary:
            if report.get("exit_reason"):
                reason = "Допуск выхода не подтверждён · " + report["exit_reason"]["summary"]
                facts = report.get("exit_facts")
                if facts and all(_branch_state(facts, r) == "missing_exit" for r in ("local", "A")):
                    symbols = sorted({facts["entries"][r]["key"][1] for r in ("local", "A")})
                    return "unknown", "Нет цены выхода · " + ", ".join(symbols) + " | " + reason
                held = [f'{case.NAMES[role]} / {buy["key"][1]}'
                        for role, (buy, _) in report.get("verified_holds", {}).items()]
                if held:
                    return "open", "Открыто · " + ", ".join(held) + " | " + reason
                return "unknown", reason
            return "unknown", "Неизвестно · исход не подтверждён"
        if report.get("entry_alternatives"):
            return "unknown", "Порядок входа неизвестен · карточки задним числом · несколько вариантов с резервом"
        reserve = case._reserve_lines(report)
        opened, missing, skipped = [], [], []
        for role in case.ROLES:
            account = summary["values"][role]
            state = account["state"]
            if state in ("withheld", "missing_exit"):
                target = opened if state == "withheld" else missing
                who = _RETRO if reserve and role == "local" else case.NAMES[role]
                target.append(f'{who} / {account["key"][1]}')
            else:
                require(state == "closed" or state in _NO_FILL, "Unexpected position state")
                if state in ("denied", "capital"):
                    skipped.append(f"{case.NAMES[role]} · {_NO_FILL[state]}")
        messages = []
        if opened:
            messages.append("Открыто · " + ", ".join(opened))
        if missing:
            messages.append("Неизвестно · " + ", ".join(missing))
        if messages:
            if reserve:
                messages.append("Енот с резервом без покупки")
            return ("open" if opened else "unknown"), " | ".join(messages + skipped)
        if skipped:
            closed = any(v["state"] == "closed" for v in summary["values"].values())
            label = "Закрыто" if closed else "Без входа"
            if reserve:
                label += " в пересчёте · Енот с резервом без покупки"
            return ("closed" if closed else "none"), " | ".join([label, *skipped])
        if all(summary["values"][r]["state"] == "pass" for r in case.ROLES):
            return "none", "Без входа"
        if report.get("unused_permission"):
            return "closed", "Закрыто · " + report["permission_notes"][0]
        if reserve:
            return "closed", "Закрыто в пересчёте · Енот с резервом без покупки"
        return "closed", "Закрыто · открытых позиций нет"
    except TapeConflict as exc:
        return "failed", f"Лента · конфликт цен {exc.symbol} №{exc.seq} · остаток возможен"
    except PriceOriginRefused as exc:
        return "none", f"{exc.symbol} №{exc.seq} · {exc.reason} Без входа"
    except LateListing as exc:
        return "none", exc.reason + " · без входа"
    except BudgetRefused as exc:
        return "none", f"{exc.reason} Всего {sum(exc.costs)}, на счёте {exc.start} · без входа"
    except PriorityRefused as exc:
        a, b = exc.scores
        return "none", f"В примере нужен OI A выше B · A {a}, B {b} · без входа"
    except MinuteUnresolved as exc:
        return "none", " | ".join(exc.lines) + " · план не создан · без входа"
    except SelectionRefused as exc:
        if exc.tied:
            return "none", f"Одинаковый оборот M1 у A и B · {exc.turnovers[case.A]} · без входа"
        return "none", f"Отбор M1 · кандидатов {len(exc.selected)} · состав вне примера · без входа"
    except (InputRefused, QuoteUnconfirmed, DecisionMissing, RoleFailure) as exc:
        return "none", " | ".join(exc.lines) + " · план не создан · без входа"
    except (QuoteMismatch, ExpiredIdea):
        return "none", "Попытка отклонена · без списания"
    except Exception as exc:
        # Isolate a failed record. No result or exception text from unverified data.
        reason = ("неполная запись" if isinstance(exc, IncompleteSave) else
                  "другая версия" if isinstance(exc, RegistrationMismatch) else "ошибка чтения")
        return "failed", f"Не проверено · {reason} · остаток возможен"


class Window:
    def __init__(self, root, store):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.store, self.active = tk, store, None
        self.shown_pin = None
        self.body = None
        self._scan = None
        self.has_episodes = False
        root.title("Енот v0.1 «Разведчик»  /  Учебный эпизод M1")
        root.geometry("1080x780")
        root.minsize(760, 490)
        root.configure(bg=PAPER)
        bar = tk.Frame(root, bg=NAVY, padx=14, pady=7)
        bar.pack(fill="x")
        self.label(bar,"ИМИТАЦИЯ  /  БЕЗ ТОРГОВЛИ",11,"#88edce",True).pack(side="right")
        self.label(bar,"Енот · M1",14,"white",True).pack(side="left")
        menu = tk.Frame(root, bg=PAPER, padx=14, pady=5)
        menu.pack(fill="x")
        actions = tk.Frame(menu, bg=PAPER)
        actions.pack(fill="x", pady=(0,4))

        def button(parent, title, action, color):
            widget = tk.Button(parent, text=title, command=action, bg=color, fg="white",
                               activebackground="#275670", activeforeground="white",
                               font=("Segoe UI",10,"bold"), relief="flat", padx=10, pady=4,
                               highlightthickness=3, highlightbackground=PAPER,
                               highlightcolor="#d87709", takefocus=True)
            def activate(_):
                widget.invoke()
                return "break"
            widget.bind("<Return>", activate)
            widget.bind("<KP_Enter>", activate)
            return widget

        self.new_button = button(actions, "Новый пример", self.new, NAVY)
        self.new_button.pack(side="left", padx=(0,8))
        self.show_button = button(actions, "Раскрыть", self.reveal, TEAL)
        self.show_button.pack(side="left")
        self.show_button.configure(state="disabled")
        self.overview_button = button(actions, "Сводка эпизодов", self.overview, NAVY)
        self.overview_button.pack(side="left", padx=(8,0))
        self.label(actions, "PgUp / PgDn", 10, MUTED).pack(side="right")
        # Keep the full open button. Only the selector expands or shrinks.
        ring = tk.Frame(menu, bg=PAPER, padx=3, pady=3)
        self.picker = ttk.Combobox(ring, state="readonly", width=1,
                                   takefocus=True, postcommand=self.refresh)
        self.picker.pack(fill="x")
        self.picker.bind("<FocusIn>", lambda _: ring.configure(bg="#d87709"), add="+")
        self.picker.bind("<FocusOut>", lambda _: ring.configure(bg=PAPER), add="+")
        self.picker.bind("<<ComboboxSelected>>", self.selected)
        self.open_button = button(menu, "Открыть прежний", self.open, NAVY)
        self.open_button.pack(side="right", padx=(8,0))
        ring.pack(side="left", fill="x", expand=True)
        self.canvas = tk.Canvas(root, bg=PAPER, highlightthickness=0)
        scroll = ttk.Scrollbar(root, command=self.canvas.yview)
        scroll.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.pack(fill="both", expand=True)
        self.body = tk.Frame(self.canvas, bg=PAPER, padx=18)
        item = self.canvas.create_window(0, 0, anchor="nw", window=self.body)
        self.canvas.bind("<Configure>",lambda evt: self.canvas.itemconfigure(item,width=evt.width))
        self.body.bind("<Configure>",lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        bind_navigation(root, self.canvas, self.picker)
        if self.refresh():
            self.prompt()
            self._start_overview()

    def overview(self):
        self.clear()
        if self.refresh():
            self.prompt()
            self._start_overview()

    def _start_overview(self):
        if not self._choices:
            return
        # Snapshot names only. Schedule one read per callback, with no worker
        # touching Tk or sharing the journal while a disclosure is in progress.
        token = self._scan = object()
        names = iter(self._choices)
        total = len(self._choices)
        counts = dict.fromkeys(("open", "unknown", "failed", "plan", "closed", "none"), 0)
        summary = self.label(self.body, "", 11, NAVY, True)
        summary.pack(fill="x", pady=4)
        self.label(self.body, "Учебные эпизоды, включая повторы. Открытый остаток имеет приоритет в счёте. "
                   "Для обновления нажмите «Сводка эпизодов». "
                   "Выберите строку для повторной проверки.", 10).pack(fill="x", pady=3)
        groups = {}
        for key in counts:
            groups[key] = self.tk.Frame(self.body, bg=PAPER)
            groups[key].pack(fill="x")

        def progress():
            left = total - sum(counts.values())
            summary.configure(text=(
                f"В очереди {left} · открыто {counts['open']} · неизвестно {counts['unknown']}"
                f" · не проверено {counts['failed']}\nПлан {counts['plan']} · закрыто {counts['closed']}"
                f" · без входа {counts['none']} · всего {total}"))
            if left:
                self.body.after(15, advance)

        def advance():
            if self._scan is not token:
                return
            name = next(names)
            kind, message = _episode_status(self.store, name)
            counts[kind] += 1

            def visit():
                if self._scan is token:
                    self.picker.set(name)
                    self.open()

            color = "#a63521" if kind in ("open", "failed") else NAVY
            row = self.tk.Button(groups[kind], text=f"{name}   ·   {message}", command=visit,
                                 anchor="w", justify="left", wraplength=600, takefocus=True,
                                 bg="white", fg=color, relief="flat", font=("Segoe UI", 10),
                                 highlightthickness=2, highlightcolor="#d87709")
            row.pack(fill="x", pady=2)
            def activate(_):
                visit()
                return "break"
            for key in ("<Return>", "<KP_Enter>"):
                row.bind(key, activate)
            progress()

        progress()

    def prompt(self):
        if not self.has_episodes:
            self.label(self.body,"Сохранённых примеров пока нет. Нажмите «Новый пример».",14).pack(pady=22)
        elif self.picker.get():
            self.label(self.body,"Нажмите «Открыть прежний» или создайте новый пример.",14).pack(pady=22)
        else:
            self.label(self.body,"Выберите эпизод в списке и нажмите «Открыть прежний».",14).pack(pady=18)
            self.label(self.body,"Список отсортирован по имени. Первый пример мог быть создан раньше других.").pack()

    def selected(self, event):
        self.clear()
        self.prompt()

    def label(self, parent, value, size=11, color=NAVY, bold=False):
        return self.tk.Label(parent, text=value, bg=parent.cget("bg"), fg=color, justify="left",
                             wraplength=650 if parent is self.body else 0,
                             anchor="w", font=("Segoe UI",size,"bold" if bold else "normal"))

    def clear(self):
        self._scan = None
        self.active = None
        self.shown_pin = None
        self.show_button.configure(state="disabled")
        for child in self.body.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)

    def error(self, index=False):
        self.clear()
        if index:
            self.label(self.body,"Не удалось прочитать список эпизодов.",14,"#a63521",True).pack(pady=20)
            self.label(self.body,"Проверьте доступ к папке Enot-M1-v01 и повторите открытие.").pack()
            return
        self.label(self.body,"Проверка не пройдена. Результат скрыт.",15,"#a63521",True).pack(pady=24)
        self.label(self.body,"Проверьте журнал, квитанции и версию программы.").pack()

    def refresh(self):
        try:
            choices = self.store.names()
            self._choices = tuple(choices)
            self.picker.configure(values=choices)
            self.has_episodes = bool(choices)
            # Time can repeat or go backwards. Never infer recency from a suffix.
            if len(choices) == 1 and not self.picker.get():
                self.picker.set(choices[0])
            return True
        except (OSError, ValueError):
            self.picker.configure(values=[])
            self.picker.set("")
            self.error(index=True)
            return False

    def new(self):
        self.load("new")

    def open(self):
        self.load("open")

    def reveal(self):
        self.load("reveal")

    def load(self, action):
        old = self.active
        shown = self.shown_pin if old else None
        self.clear()
        if not self.refresh():
            return
        try:
            name = self.picker.get()
            if action == "new":
                name = self.store.new()
                self.picker.set(name)
                if not self.refresh():
                    return
            elif action == "reveal":
                require(old and name == old and shown, "No matching displayed plan")
                saved = self.store.reveal(name, expected_pin=shown)
            if not name:
                self.prompt()
                return
            pin, result, before, report = self.store.read(name)
            if action == "reveal":
                require(pin == shown and result and result == saved, "Changed after save")
            self.draw(pin, result, before, report, name=name)
            self.active = name
            if not result and not before.get("origin_problem"):
                self.shown_pin = pin
                self.show_button.configure(state="normal")
        except StorageProbeFailed:
            self.clear()
            message = ("Новый пример не создан." if action == "new"
                       else "Раскрытие не начато. План сохранён.")
            self.label(self.body, message, 15, "#a63521", True).pack(pady=24)
            self.label(self.body, "Не удалось проверить запись. Проверьте длину пути "
                       "и доступ к папке Enot-M1-v01.").pack()
        except (LateListing, SelectionRefused, MinuteUnresolved, PriorityRefused, BudgetRefused, QuoteMismatch, ExpiredIdea,
                PriceOriginRefused, InputRefused, QuoteUnconfirmed, DecisionMissing, RoleFailure) as exc:
            self.clear()
            self.picker.set(exc.name)
            if action == "new" and not self.refresh():
                return
            if isinstance(exc, LateListing):
                self.label(self.body, "Сообщение пришло после срока допуска выхода.",
                           14, "#a63521", True).pack(pady=16)
                self.label(self.body, exc.reason).pack()
                self.label(self.body, "План не создан. Входа и списания нет.").pack()
            elif isinstance(exc, PriceOriginRefused):
                self.label(self.body, f"{exc.symbol} · сделка M1 №{exc.seq}", 14, "#a63521", True).pack(pady=16)
                self.label(self.body, exc.reason).pack()
                self.label(self.body, f"От конца M1 · сделка получена {exc.received-case.T:+d} мс · "
                           f"срез {exc.available-case.T:+d} мс").pack()
                self.label(self.body, "План не допущен. Входа и списания нет.").pack()
            elif isinstance(exc, BudgetRefused):
                first, second = exc.costs
                self.label(self.body, exc.reason, 14, "#a63521", True).pack(pady=16)
                self.label(self.body, f"С комиссией {exc.fee} за вход · A {first} + B {second} "
                           f"= {first+second}. На счёте {exc.start}.").pack()
                self.label(self.body, "В этом примере должно хватить на A, но не на обе покупки.").pack()
                self.label(self.body, "Срез и решения сохранены. Входа и списания нет.").pack()
            elif isinstance(exc, PriorityRefused):
                a, b = exc.scores
                self.label(self.body, "В учебном примере открытый интерес у A должен быть выше B.",
                           14, "#a63521", True).pack(pady=16)
                self.label(self.body, f"OI · A {a}, B {b}. Входа и списания нет.").pack()
                self.label(self.body, "Срез и решения сохранены. Раскрытие недоступно.").pack()
            elif isinstance(exc, MinuteUnresolved):
                self.label(self.body, "Отбор не завершён", 14, "#a63521", True).pack(pady=16)
                for line in exc.lines:
                    self.label(self.body, line).pack()
                self.label(self.body, f"Отбор через {case.M.at_ms-case.M.rule.end_ms} мс после конца M1. "
                           "План не создан. Входа и списания нет.").pack()
            elif isinstance(exc, SelectionRefused):
                reason = ("Оборот M1 у A и B одинаков. Единственного лидера нет."
                          if exc.tied else "Состав кандидатов вне учебного примера.")
                self.label(self.body, reason, 14, "#a63521", True).pack(pady=16)
                self.label(self.body, f"Порог оборота M1 от {case.M.rule.reject_below}. "
                           f"Прошли отбор: {', '.join(exc.selected) or 'никто'}.").pack()
                for symbol, turnover in exc.turnovers.items():
                    self.label(self.body, f"{symbol} · оборот {turnover}").pack()
                rule = ("Для сравнения нужен один лидер оборота." if exc.tied else
                        f"Пример рассчитан на {case.A} и {case.B}.")
                self.label(self.body, rule + " План не создан. Списания нет.").pack()
            elif isinstance(exc, (InputRefused, QuoteUnconfirmed, DecisionMissing, RoleFailure)):
                title = ("Нет ответа по обеим монетам" if isinstance(exc, RoleFailure)
                         else "Неполный ответ участника" if isinstance(exc, DecisionMissing)
                         else "Не хватает обязательных данных")
                self.label(self.body, title, 14, "#a63521", True).pack(pady=16)
                for line in exc.lines:
                    self.label(self.body, line).pack()
                self.label(self.body, "План не создан. Входа и списания нет.").pack()
            elif isinstance(exc, ExpiredIdea):
                self.label(self.body, "К моменту решения срок идеи истёк. Списания нет.",
                           14, "#a63521", True).pack(pady=20)
                for symbol, role, delta in exc.differences:
                    self.label(self.body, f"{symbol} · {case.NAMES[role]} · срок {delta} мс от решения").pack()
            else:
                self.label(self.body, "Котировка не совпала с планом. Списания нет.",
                           14, "#a63521", True).pack(pady=20)
                for symbol, price, quote in exc.differences:
                    self.label(self.body, f"{symbol} · план {price}, котировка {quote}").pack()
            self.label(self.body, "Попытка отклонена. Выберите другой пример или создайте новый.").pack()
        except TapeConflict as exc:
            self.clear()
            self.label(self.body, "Противоречие в ленте. Результаты всех вариантов скрыты.",
                       15, "#a63521", True).pack(pady=24)
            self.label(self.body, f"{exc.symbol} · сделка №{exc.seq} · событие +{exc.event-case.D} мс").pack()
            for got, price in exc.deliveries:
                self.label(self.body, f"Цена {price} · получено +{got-case.D} мс").pack()
            self.label(self.body, "Повторное раскрытие запрещено. Выберите другой пример.").pack()
        except IncompleteSave:
            self.clear()
            self.label(self.body,"Неполная запись. Результат скрыт.",15,"#a63521",True).pack(pady=24)
            self.label(self.body,"Выберите другой пример в списке или создайте новый.").pack()
        except RegistrationMismatch:
            self.clear()
            self.label(self.body,"Версия плана не совпадает. Результат скрыт.",15,"#a63521",True).pack(pady=24)
            self.label(self.body,"Откройте запись в той версии программы, где её создали, "
                       "или выберите другой пример.").pack()
        except PlanChanged:
            self.clear()
            self.label(self.body,"План изменился. Результат скрыт.",15,"#a63521",True).pack(pady=24)
            self.label(self.body,"Нажмите «Открыть прежний» и проверьте план.").pack()
        except Exception:
            if action != "new":
                self.error()
                return
            self.clear()
            self.picker.set("")
            self.label(self.body,"Создание не подтверждено. Результат скрыт.",15,"#a63521",True).pack(pady=24)
            self.label(self.body,"Выберите запись в списке и нажмите «Открыть прежний». "
                       "Повторное нажатие «Новый пример» создаст отдельную запись.").pack()

    def compare_copy(self, name, pin, result):
        from tkinter import filedialog
        if not result or self.active != name or self.picker.get() != name:
            return
        path = filedialog.askdirectory(title="Выберите папку второй локальной копии Enot-M1-v01",
                                       mustexist=True)
        if not path or self.active != name or self.picker.get() != name:
            return
        self.clear()
        if not Path(path).is_absolute() or path.startswith(("//", "\\\\")):
            status, message = "unchecked", "Выберите локальную папку с копией профиля."
        else:
            status, message = _compare_episode(self.store, Episodes(path), name,
                                               displayed=(pin, result))
        self.label(self.body, f"Сверка эпизода · {name}", 13, NAVY, True).pack(pady=12)
        self._wrapped(self.body, message, 11, TEAL if status == "match" else "#a63521", True, 6)
        self.label(self.body, "Проверяется только выбранный эпизод. Сверка не определяет, какая копия "
                   "исходная. Файлы не менялись. Вернуться к записи можно через «Открыть прежний».").pack()

    def _wrapped(self, parent, value, size=10, color=NAVY, bold=False, pady=0):
        widget = self.label(parent, value, size, color, bold)
        widget.pack(fill="x", pady=pady)
        # Use the width Tk actually allocated, including after resizes.
        def fit(event):
            width = max(1, event.width - 10)
            if widget.winfo_pixels(widget.cget("wraplength")) != width:
                widget.configure(wraplength=width)
        widget.bind("<Configure>", fit)


    def draw(self, pin, result, before, report, *, name):
        cards, notes, results = content(before, report)
        wrapped = self._wrapped

        def line(value, size=11, color=MUTED, bold=False):
            wrapped(self.body, value, size, color, bold, 2)
        def grid():
            frame = self.tk.Frame(self.body,bg=PAPER)
            frame.pack(fill="x",pady=8)
            panels = []
            for i in range(3):
                frame.columnconfigure(i, weight=1, uniform="card")
                p = self.tk.Frame(frame,bg="white",padx=12,pady=10)
                p.grid(row=0,column=i,sticky="nsew",padx=4)
                panels.append(p)
            return panels
        state = "Исход уже открыт" if result else "Исход скрыт"
        line(f"{name}    ·    {state}", 11, NAVY, True)
        names = _role_names(report, before)
        for role, balance in _open_balances(report).items():
            line(f"{names[role]} · {balance} {_NO_RETRY}", 11, "#a63521", True)
        if result:
            check = self.tk.Button(self.body, text="Сверить эпизод с другой копией",
                                   command=lambda: self.compare_copy(name, pin, result),
                                   takefocus=True, bg=NAVY, fg="white", highlightcolor="#d87709")
            check.pack(anchor="w", pady=4)
            def activate(_):
                check.invoke()
                return "break"
            for key in ("<Return>", "<KP_Enter>"):
                check.bind(key, activate)
        line("01    План до исхода" + ("     /     " + pin[:12] if result else ""),14,NAVY,True)
        line("«Новый пример» повторяет один учебный сюжет. Повторы не измеряют навык.", 10)
        line(_EXPIRY_NOTE, 10)
        end_age = before["row"]["decision_ms"] - before["row"]["m1_end_ms"]
        line(f"Цены на 0, 15, 30 и 45 секундах минуты. Конец M1 за {end_age} мс до решения. "
             "У каждого графика своя шкала.", 10)
        line("В карточках время указано в мс до решения. Возраст считается от события. "
             "Для цены среза и OI второе число показывает предельный возраст.", 10)
        from tkinter import font
        price_font = font.Font(root=self.canvas, family="Segoe UI", size=9)
        line_height = price_font.metrics("linespace")
        for panel,(symbol, turnover, prices, detail) in zip(grid(),cards,strict=True):
            wrapped(panel, f"{symbol}    ·    оборот {turnover}",11,NAVY,True)
            text_width = max(price_font.measure(str(p)) for p in prices)
            _, _, height = chart_geometry(180, line_height, text_width, len(prices))
            chart = self.tk.Canvas(panel,bg="white",height=height,width=180,highlightthickness=0)
            chart.pack(fill="x")
            def plot(evt, graph=chart, values=prices, widest=text_width):
                graph.delete("all")
                lo, hi = min(values), max(values)
                xs, baseline, _ = chart_geometry(evt.width, line_height, widest, len(values))
                coords = [(x,29-24*(v-lo)/max(1,hi-lo)) for x,v in zip(xs,values)]
                graph.create_line(*[n for point in coords for n in point],fill=TEAL,width=2)
                for (x,y),v in zip(coords,values):
                    graph.create_oval(x-3,y-3,x+3,y+3,fill=TEAL,outline="")
                    graph.create_text(x,baseline,text=str(v),fill=MUTED,font=price_font)
            chart.bind("<Configure>", plot)
            for value in detail:
                wrapped(panel,value)
        for note in notes:
            line(note,10)
        if result is not None and report["single_case"] is None:
            reason, known = case._unresolved(report)
            line("02    " + reason + "    ·    " + result[:12], 14, NAVY, True)
            if report.get("exit_reason"):
                for note in report["exit_reason"]["lines"]:
                    line(note, 10)
            if report.get("exit_facts"):
                for first, last in case._conditional_lines(report):
                    line(first)
                    line(last.replace("Нет цены выхода.", "Цена выхода не подтверждена."))
                line("Для одного инструмента допуск общий.")
                for note in _conditional_labels(report, names):
                    line(note, 10)
            line(known + " Без общего рейтинга.")
            for role, value in _protection(report).items():
                line(f"{names[role]} · {value}", 10, NAVY, True)
            return
        if not results:
            line("План сохранён. Нажмите «Раскрыть», чтобы увидеть исход.",12,TEAL,True)
            return
        line("02    Итог по журналу   /   после комиссий     ·     " + result[:12],14,NAVY,True)
        reserve = case._reserve_lines(report)
        if _retrospective(report):
            line("Карточки восстановлены с учётом позднего запрета. "
                 "Отдельно ниже показано, что было доступно в момент решения.", 10, NAVY, True)
        for panel,(role,title,detail,net) in zip(grid(),results,strict=True):
            wrapped(panel,role,11,NAVY,True)
            wrapped(panel,title,16,TEAL if net and net>0 else "#a63521" if net else NAVY,True)
            for value in detail:
                wrapped(panel,value)
        if report.get("position_notes"):
            line("Время от входа по журналу. Между сделками цены неизвестны. "
                 "Наблюдения выше цели или ниже отмены не запускают виртуальный выход.",10)
        line("Карточки и пары рассчитаны задним числом, без варианта с резервом."
             if report.get("entry_alternatives") else case._entry_note(report),10)
        line(_PAIRS if _retrospective(report) else "Разница чистых итогов по карточкам · без общего рейтинга",
             11, NAVY, True)
        for comparison in _comparison_lines(report, results):
            line(comparison, 10)
        for explanation in _pair_context(report, results, named=True):
            line(explanation, 10)
        if reserve:
            line(reserve[0], 12, NAVY, True)
            for detail in reserve[1:]:
                line(detail, 10)
            line("Резерв снят после запрета. В этом варианте покупок не было. "
                 "Пропущенная заявка B не повторялась.", 10)
        line("Оценка счёта восстановлена по журналу. Между шагами падение могло быть глубже. "
             "Один пример не доказывает прибыльность.",10)


def main():
    import tkinter as tk
    root = tk.Tk()
    Window(root, Episodes(Path.home() / "Enot-M1-v01"))
    root.mainloop()


if __name__ == "__main__":
    main()
