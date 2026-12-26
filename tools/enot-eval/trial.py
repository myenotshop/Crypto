"""One offline BRAIN decision, one writer. No network, providers or execution.

Only a verified journal export can seed the trial. Participant callables are
trusted test doubles. They receive identical bytes, never the raw BRAIN rows.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "brain02"))
import journal as j
import costs
import memory
import panel
from review import card_view, confirmed_price
from memory import as_bytes
from panel import packet, _finite
from costs import require
import m1_horizon
import tick_horizon

FIELDS = ("price", "oi")
MASKED_SOURCE = "replay-quote"
EMPTY = dict(side=None, expires_ms=None, **{k:dict(text="", level=None)
             for k in ("trigger", "cancel", "target")})
ERRORS = dict(timeout="Время ответа истекло", unavailable="Участник недоступен",
              error="Ошибка участника", invalid="Некорректная карточка")


def digest(raw):
    return sha256(raw).hexdigest()


def persist(path, raw):
    """Publish a complete file once. A crash before linking exposes no partial answer."""
    with TemporaryDirectory(dir=path.parent) as tmp:
        staging = Path(tmp)/"complete"
        with staging.open("xb") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        try:
            os.link(staging, path)
        except FileExistsError:
            require(path.read_bytes() == raw, "Cannot replace a sealed file")


def quote_key(q):
    return tuple(q[k] for k in ("symbol","event_ms","available_ms","source","value"))


def plain(row):
    return {k:v for k,v in row.items() if not k.startswith("_")}


def _engine_files():
    # Bind the actual local modules, not an unrelated file of the same name.
    root = Path(__file__).resolve().parent
    paths = []
    for module in (panel, sys.modules[__name__], m1_horizon, tick_horizon, memory, costs):
        path = Path(module.__file__).resolve()
        require(path.parent == root, "Unexpected engine module location")
        paths.append(digest(path.read_bytes().replace(b"\r\n", b"\n")))
    return [j.app_version(), *paths]


_IMPORTED_ENGINE = tuple(_engine_files())


def _engine():
    # A long-lived writer must not attest to newer files with stale imports.
    current = _engine_files()
    require(tuple(current) == _IMPORTED_ENGINE, "Version changed since import")
    return current


def _journal_quote(plan, card):
    """Recover the sole accepted observation, keeping role bytes anonymous."""
    proof = plan.get("quote_evidence", {}).get(card["symbol"])
    options = proof["alternatives"] if proof else []
    require(len(options) == 1 and not options[0]["refs"], "Need unique quote evidence")
    quote = options[0]["quote"]
    require(quote and quote["symbol"] == card["symbol"]
            and (quote["event_ms"], quote["available_ms"]) ==
                (proof["event_ms"], proof["available_ms"])
            and as_bytes(dict(quote, source=MASKED_SOURCE)) == as_bytes(card["confirmation"]),
            "Quote evidence mismatch")
    return quote


def _prior_quote(parent, prior_plans):
    """An old trial card embeds its plan digest. Never execute the prior engine."""
    quote = parent["confirmation"]
    pin = parent["id"].split("-", 1)[0]
    if quote["source"] != MASKED_SOURCE:
        return quote
    if prior_plans is None or pin not in prior_plans:
        # None cannot collide with an actual source, including the literal alias.
        return dict(quote, source=None)
    raw = prior_plans[pin]
    require(type(raw) is bytes and digest(raw) == pin, "Changed prior plan")
    plan = json.loads(raw)
    inp = plan["input"]
    actor = parent["actor"]
    require(parent["at_ms"] == inp["decision_ms"] and actor in plan["versions"]
            and plan["source"][1]["id"] == parent["snapshot"]
            and any(parent["id"] == f"{pin}-{actor}-{i}" and x["symbol"] == parent["symbol"]
                    and as_bytes(x["confirmation"]) == as_bytes(quote)
                    for i, x in enumerate(inp["candidates"])), "Prior card mismatch")
    return _journal_quote(plan, parent)


def _source(export, head, key, d, *, prior_plans=None, recovered=None):
    require(j.word(head) and j.stamp(d), "Need source head and decision clock")
    rows = j.load(export, head)
    by_id = {r["id"]:r for r in rows}
    require(len(by_id) == len(rows), "Duplicate source ID")
    require(key in by_id, "Missing snapshot")
    snap = by_id[key]
    require(snap["kind"] == "snapshot" and snap["mode"] in ("fixture", "replay")
            and snap["at_ms"] <= d and snap["candidates"], "Invalid replay")
    roster = by_id[snap["roster"]]
    require(roster["_seq"] < snap["_seq"] and all(r["at_ms"] <= r["_recorded_ms"] <= d
            for r in (roster, snap)), "Late source")
    # Replay BRAIN's own schema and parent checks. Its roster may be incomplete.
    source = [plain(r) for r in (roster, snap)]
    db = j.Journal(":memory:", clock=lambda:d)
    try:
        for r in source:
            db.add(r)
    finally:
        db.close()
    symbols = [x["symbol"] for x in snap["candidates"]]
    require(set(roster["symbols"]) == set(symbols) | set(snap["rejected"]), "Roster mismatch")
    revoked = {s:{} for s in symbols}
    current = {c["symbol"]: c["inputs"] for c in snap["candidates"]}
    for r in rows:
        if (r["kind"] != "recheck" or r["verdict"] != "gap"
                or max(r["at_ms"], r["_recorded_ms"]) > d):
            continue
        parent = by_id[r["card"]]
        symbol, field = parent["symbol"], r["input"]
        if symbol not in current or field not in (*FIELDS, "confirmation") or parent["mode"] != snap["mode"]:
            continue
        require(parent["kind"] == "card" and parent["_seq"] < r["_seq"]
                and parent["at_ms"] <= r["at_ms"] and parent["_recorded_ms"] <= d,
                "Invalid recheck parent")
        # A recheck follows the observation across snapshots in this export.
        # Verification time is evidence about a tick, not part of its identity.
        if field == "confirmation":
            original = _prior_quote(parent, prior_plans)
            if (recovered is not None and parent["confirmation"]["source"] == MASKED_SOURCE
                    and original["source"] is not None):
                recovered[r["id"]] = dict(card=parent["id"], quote=original)
            key_for_gap = quote_key(original)
        else:
            origin = by_id[parent["snapshot"]]
            require(origin["kind"] == "snapshot" and origin["mode"] == parent["mode"]
                    and origin["_seq"] < parent["_seq"] and origin["_recorded_ms"] <= d
                    and origin["at_ms"] <= parent["at_ms"], "Invalid recheck snapshot")
            old = next(c["inputs"] for c in origin["candidates"] if c["symbol"] == symbol)
            now = current[symbol].get(field)
            if now is None or quote_key(dict(now, symbol=symbol)) != quote_key(dict(old[field], symbol=symbol)):
                continue
            key_for_gap = field
        revoked[symbol].setdefault(key_for_gap, []).append(r["id"])
    return source, revoked


ORDER_GAP = "confirmation_order_unknown"


def _latest_quote(row, quotes, revoked):
    """No arrival-order contract. Keep a multiset of the last observable updates."""
    latest, options = None, {}
    for tick in quotes:
        if not isinstance(tick, dict) or tick.get("symbol") != row["symbol"]:
            continue
        event, received = tick.get("event_ms"), tick.get("available_ms")
        if not (j.stamp(event) and j.stamp(received) and event <= received <= row["at_ms"]):
            continue
        key = event, received
        if latest is not None and key < latest:
            continue
        if key != latest:
            latest, options = key, {}
        # Project as of D before comparing. Invalid updates count as breaks.
        # Compare encoded bytes: equal Python numbers may encode differently.
        try:
            quote = j.with_confirmation(row, [tick])["confirmation"]
            encoded = as_bytes(quote)
        except (OverflowError, UnicodeEncodeError):
            quote, encoded = None, as_bytes(None)
        if encoded not in options:
            refs = revoked.get(quote_key(quote), []) if quote else []
            options[encoded] = dict(quote=quote, refs=refs, count=0)
        options[encoded]["count"] += 1
    if not options:
        return None, None
    choices = [options[k] for k in sorted(options)]
    evidence = dict(event_ms=latest[0], available_ms=latest[1], alternatives=choices)
    return choices[0]["quote"] if len(choices) == 1 else None, evidence


def _role_input(payload):
    """Keep disputed symbols in the attempt ledger, outside the role request."""
    return dict(payload, candidates=[c for c in payload["candidates"]
                                     if c["confirmation_state"] != ORDER_GAP])


def _project(snap, d, limits, quotes, revoked, needs, *, evidence=None):
    out, audit = [], {}
    for candidate in snap["candidates"]:
        s = candidate["symbol"]
        x = json.loads(packet(snap, s, FIELDS, limits=limits, decision_ms=d))
        row = dict(kind="card", symbol=s, at_ms=d, limits=limits)
        quote, proof = _latest_quote(row, quotes, revoked[s])
        if evidence is not None:
            evidence[s] = proof
        q = dict(row, confirmation=quote)
        state = (ORDER_GAP if proof and len(proof["alternatives"]) > 1
                 else confirmed_price(q)["state"])
        # Keep the original evidence out of the bytes delivered to participants.
        audit[s] = {}
        for field in sorted(revoked[s].keys() & set(FIELDS)):
            audit[s][field] = dict(refs=revoked[s][field])
            x["inputs"][field] = None
        # A legacy masked gap may refer to this exact tick from any source.
        # Never guess X or Y. A different time, value or symbol is unrelated.
        if quote and quote_key(quote) not in revoked[s]:
            require(quote_key(dict(quote, source=None)) not in revoked[s],
                    "Masked recheck needs original plan evidence")
        if q["confirmation"] and quote_key(q["confirmation"]) in revoked[s]:
            quote = q["confirmation"]
            audit[s]["confirmation"] = dict(refs=revoked[s][quote_key(quote)], quote=quote)
            state = "revoked"
        # Only the last observed quote is eligible. No fallback to a stale price.
        x["confirmation"] = q["confirmation"] if state == "ok" else None
        if x["confirmation"]:
            x["confirmation"] = dict(x["confirmation"], source=MASKED_SOURCE)
        x["confirmation_state"] = state
        x["gap"] = ("Не установлен порядок подтверждений цены" if state == ORDER_GAP else
                    "Исходная цена отозвана" if "price" in revoked[s] else
                    "Нет пригодной цены среза" if x["inputs"]["price"] is None else
                    "Нет обязательного OI" if "oi" in needs and x["inputs"]["oi"] is None else
                    "Нет подтверждения цены на момент решения" if state != "ok" else None)
        out.append(x)
    return dict(at_ms=snap["at_ms"], decision_ms=d, limits=limits, needs=list(needs), candidates=out), audit


def start(folder, export, head, snapshot_id, decision_ms, versions, quotes, style="scalp", *, needs=(),
          outcome_source="supplied", tape_wait_ms=None, prior_plans=None):
    """Versions declare all roles. Optional prior_plans maps old pins to plan.json bytes."""
    require(isinstance(versions, dict) and {"local"} <= versions.keys() <= {"local","A","B"}
            and all(map(j.word, versions.values())), "Bad participant list")
    require(style in j.LIMITS, "Bad style")
    needs = tuple(needs)
    require(needs in ((), ("oi",)), "Unsupported required field")
    recovered = {}
    source, revoked = _source(export, head, snapshot_id, decision_ms,
                              prior_plans=prior_plans, recovered=recovered)
    require(outcome_source in ("supplied", m1_horizon.SOURCE, tick_horizon.SOURCE), "Unknown outcome source")
    if outcome_source == m1_horizon.SOURCE:
        require(source[1]["mode"] == "fixture", "Synthetic M1 only")
        m1_horizon.preflight(decision_ms)
    evidence = {}
    # A reader may reuse one dictionary for all ticks. Capture scalar fields
    # as each record is yielded, before the reader fills its buffer again.
    received = tuple(dict(q) for q in quotes if isinstance(q, dict))
    payload, audit = _project(source[1], decision_ms, j.LIMITS[style], received, revoked, needs,
                              evidence=evidence)
    plan = dict(outcome_source=outcome_source, source=source, audit=audit, head=head, versions=versions, style=style, engine=_engine(),
                input=payload, quote_evidence=evidence,
                input_sha256=digest(as_bytes(_role_input(payload))))
    if recovered:
        plan["recovered_confirmations"] = recovered
    if outcome_source == tick_horizon.SOURCE:
        require(source[1]["mode"] == "fixture", "Synthetic tape only")
        plan["tape"] = tick_horizon.contract(decision_ms, tape_wait_ms, payload["candidates"])
    else:
        require(tape_wait_ms is None, "Unexpected tape wait")
    raw = as_bytes(plan)
    folder.mkdir(parents=True, exist_ok=False)
    persist(folder/"plan.json", raw)
    return digest(raw)


def _plan(folder, pin):
    raw = (folder/"plan.json").read_bytes()
    require(digest(raw) == pin, "Changed trial")
    plan = json.loads(raw)
    require(plan["engine"] == _engine(), "Version changed")
    require(plan["input_sha256"] == digest(as_bytes(_role_input(plan["input"]))),
            "Role input changed")
    return plan


def _path(folder, role):
    return folder / (role+".json")


def _read(folder, pin, plan):
    rows = []
    actors = ["local"] + sorted(set(plan["versions"])-{"local"})
    for role in actors:
        p = _path(folder, role)
        receipt = folder / (role+".receipt")
        require(p.exists() == receipt.exists(), "Incomplete participant record")
        if not p.exists():
            continue
        raw = p.read_bytes()
        require(receipt.read_bytes() == digest(raw).encode(), "Changed participant record")
        bundle = json.loads(raw)
        obj = bundle["body"]
        require(digest(as_bytes(obj)) == bundle["sha256"] and obj["pin"] == pin
                and obj["actor"] == role and obj["version"] == plan["versions"][role]
                and obj["input_sha256"] == plan["input_sha256"], "Answer changed")
        expected = plan["input"]["candidates"]
        require(len(obj["cards"]) == len(expected) and (role == "local" or rows),
                "Missing participant")
        failure = obj["failure"]
        encoded = obj["response_json"]
        require(failure is None or failure in ERRORS, "Invalid failure")
        require((encoded is not None) == (failure != "invalid"), "Missing raw answer")
        response = json.loads(encoded) if encoded is not None else {}
        require(not failure or response == {}, "Conflicting answer")
        for i, (x, item) in enumerate(zip(expected, obj["cards"])):
            canonical = _card(plan, pin, role, i, x, response, failure)
            require(as_bytes(item) == as_bytes(canonical), "Answer and card disagree")
            j.check(item["row"])
            rows.append(item)
    return rows


def progress(folder, pin):
    plan = _plan(folder, pin)
    items = _read(folder, pin, plan)
    total = len(plan["versions"])*len(plan["input"]["candidates"])
    sealed = (folder/"seal.json").exists()
    if sealed:
        _verify_seal(folder, pin, items)
    return dict(done=len(items), total=total, revealed=sealed)


def _card(plan, pin, role, i, x, response, failure):
    snap = plan["source"][1]
    d = plan["input"]["decision_ms"]
    row = dict(kind="card", id=f"{pin}-{role}-{i}", mode=snap["mode"], session=snap["session"],
               snapshot=snap["id"], symbol=x["symbol"], at_ms=d, actor=role, style=plan["style"],
               versions=dict(app=plan["engine"][0], rules=plan["versions"][role]),
               needs=plan["input"]["needs"], limits=plan["input"]["limits"], confirmation=x["confirmation"])

    def unknown(status, reason):
        return dict(status=status, row=dict(row, action="unknown", reason=reason, **EMPTY))

    if x["gap"]:
        return unknown("insufficient", x["gap"])
    if failure:
        return unknown(failure, ERRORS[failure])
    try:
        ans = response[x["symbol"]]
        action = ans["action"]
        expected = {"action","reason"} | (set(EMPTY) if action == "idea" else set())
        if action == "idea" and "entry" in ans:
            expected.add("entry")
        require(set(ans) == expected, "Choice schema")
        card = dict(row, **{**EMPTY, **ans})
        j.check(card)
        # The projected quote is independent of the price in the original snapshot.
        if action == "idea":
            require(all(j.word(card[f]["text"]) for f in ("trigger","cancel","target")), "Empty plan")
            view = card_view(dict(card, _recorded_ms=d, _clock="injected", _seq=3), [snap])
            require(view["usable_then"] and not any(w.startswith("confirmation_")
                    for w in view["warnings"]), "Invalid or expired plan")
        as_bytes(card)
        # Missing intent on an otherwise valid legacy idea is not a deliberate wait.
        status = action
        if action == "idea":
            status = {"now": "idea", "wait": "wait", None: "unspecified"}[card.get("entry")]
        return dict(status=status, row=card)
    except (KeyError, ValueError, OverflowError, TypeError, RecursionError):
        return unknown("invalid", ERRORS["invalid"])


def run(folder, pin, role, callback):
    """One role at a time. Save all candidates together, including explicit gaps."""
    plan = _plan(folder, pin)
    require(role in plan["versions"] and not (folder/"seal.json").exists()
            and not (folder/"brain.jsonl").exists(), "Disabled or closed")
    items = _read(folder, pin, plan)
    require(not _path(folder, role).exists() and (role == "local" or items), "Wrong order or duplicate")
    x = plan["input"]
    response, failure = {}, None
    began_ns = time.time_ns()
    intent = folder / (role+".started")
    interrupted = intent.exists()
    if callback is None:
        failure = "unavailable"
    elif any(not c["gap"] for c in x["candidates"]):
        require(not interrupted, "Prior call unfinished, record unavailable")
        persist(intent, as_bytes(dict(pin=pin, role=role, began_ns=began_ns)))
        try:
            response = callback(as_bytes(_role_input(x)))
        except TimeoutError:
            failure = "timeout"
        except Exception:
            failure = "error"
    ended_ns = time.time_ns()
    try:
        encoded = as_bytes(response).decode()
        response = json.loads(encoded)
    except (TypeError, ValueError, OverflowError, RecursionError):
        encoded, response, failure = None, {}, "invalid"
    cards = [_card(plan, pin, role, i, c, response, failure) for i,c in enumerate(x["candidates"])]
    body = dict(pin=pin, actor=role, version=plan["versions"][role], input_sha256=plan["input_sha256"],
                cards=cards, began_ns=began_ns, ended_ns=ended_ns, interrupted=interrupted,
                response_json=encoded, failure=failure)
    raw = as_bytes(dict(body=body, sha256=digest(as_bytes(body))))
    persist(_path(folder, role), raw)
    persist(folder/(role+".receipt"), digest(raw).encode())
    return progress(folder, pin)


def _journal_rows(plan, pin, items):
    # The source rechecks refer to different card IDs. Rebind each gap to
    # every affected actor, preserving the source IDs and pinned export head.
    snap = plan["source"][1]
    d = plan["input"]["decision_ms"]
    rows = list(plan["source"])
    for item in items:
        card = item["row"]
        audit = plan["audit"][card["symbol"]]
        if "confirmation" in audit:
            # Retain the rejected quote for BRAIN audit only, never in release().
            card = dict(card, confirmation=audit["confirmation"]["quote"])
        elif card["confirmation"] is not None:
            # Only the private BRAIN journal needs the source for future rechecks.
            card = dict(card, confirmation=_journal_quote(plan, card))
        rows.append(card)
        for field, info in sorted(audit.items()):
            evidence = as_bytes(dict(head=plan["head"], ids=info["refs"])).decode().strip()
            rows.append(dict(kind="recheck", id=card["id"]+":gap:"+field,
                             session=snap["session"], mode=snap["mode"], at_ms=d,
                             card=card["id"], input=field, verdict="gap",
                             evidence_ref="trial-at-D:"+evidence))
    rows.append(dict(kind="reveal", id=pin+"-reveal", session=snap["session"],
                     mode=snap["mode"], at_ms=d, snapshot=snap["id"]))
    return rows


def _verify_seal(folder, pin, items):
    seal = json.loads((folder/"seal.json").read_bytes())
    require(seal["pin"] == pin and seal["cards"] == digest(as_bytes(items)), "Seal mismatch")
    log = j.load(folder/"brain.jsonl", seal["head"])
    require([plain(r) for r in log] == _journal_rows(_plan(folder, pin), pin, items),
            "Replay mismatch")
    return seal["head"]


def _seal(folder, pin, plan, items):
    if (folder/"seal.json").exists():
        return _verify_seal(folder, pin, items)
    snap = plan["source"][1]
    d = plan["input"]["decision_ms"]
    db = j.Journal(":memory:", clock=lambda:d)
    try:
        for row in _journal_rows(plan, pin, items):
            require(db.add(row), "Duplicate row")
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"export"
            head = db.export(out)
            persist(folder/"brain.jsonl", out.read_bytes())
    finally:
        db.close()
    persist(folder/"seal.json", as_bytes(dict(pin=pin, cards=digest(as_bytes(items)), head=head)))
    return _verify_seal(folder, pin, items)


def release(folder, pin, loader, *, expected_head=None, expected_receipt=None):
    """Standalone trial. Keep receipt outside the folder before resuming."""
    require(not (folder/"cohort.json").exists(), "Use linked.release_next for a cohort")
    return _release(folder, pin, loader, None, expected_receipt, expected_head)


def _release(folder, pin, loader, cohort, expected_receipt, expected_head=None, *, horizon_ms=None, message_times=None):
    """Single writer. Never turn an unacknowledged read into a new observation."""
    plan = _plan(folder, pin)
    items = _read(folder, pin, plan)
    expected = {(role,c["symbol"]) for role in plan["versions"] for c in plan["input"]["candidates"]}
    require(len(items) == len(expected) and expected == {(x["row"]["actor"],x["row"]["symbol"])
            for x in items}, "Incomplete trial")
    path = folder/"outcome.json"
    marker = folder/"outcome.started"
    if expected_receipt is not None:
        require(path.is_file() and marker.is_file() and (folder/"seal.json").is_file(),
                "Missing acknowledged outcome")
        head = _verify_seal(folder, pin, items)
    else:
        require(not marker.exists() and not path.exists(), "Unacknowledged outcome or missing receipt")
        require(callable(loader), "Missing outcome reader")
        head = _seal(folder, pin, plan, items)
    require(expected_head is None or expected_head == head, "Unexpected head")
    binding = dict(pin=pin, head=head, cohort=cohort)
    if expected_receipt is not None:
        require(marker.read_bytes() == as_bytes(binding), "Outcome marker changed")
        raw = path.read_bytes()
        require(expected_receipt == dict(head=head, outcome_sha256=digest(raw)),
                "External outcome receipt mismatch")
        saved = json.loads(raw)
        evidence = saved["future"]
        require(saved == dict(binding, future=evidence, sha256=digest(as_bytes(evidence))),
                "Outcome changed")
    else:
        # A crash, invalid value or loader failure leaves a terminal marker.
        # There is no safe retry without evidence of the first observation.
        persist(marker, as_bytes(binding))
        evidence = loader()
    future = evidence
    reasons = {}
    adapter = {m1_horizon.SOURCE: m1_horizon, tick_horizon.SOURCE: tick_horizon}.get(plan["outcome_source"])
    if adapter is not None:
        # Persist the exact JSON evidence, including any ambiguous rows.
        # Interpret the same representation on first release and recovery.
        evidence = json.loads(as_bytes(evidence))
        future, reasons = adapter.resolve(plan, evidence)
    _validate_outcome(future, plan, horizon_ms, message_times)
    if expected_receipt is None:
        raw = as_bytes(dict(binding, future=evidence, sha256=digest(as_bytes(evidence))))
        persist(path, raw)
    result = dict(head=head, receipt=dict(head=head, outcome_sha256=digest(raw)),
                cards=[dict(x["row"], status=x["status"]) for x in items], future=future, exit_reasons=reasons)
    if cohort is not None and adapter is tick_horizon:
        # Use the very bytes verified above. Do not reopen a mutable path.
        result["tape_messages"] = evidence["messages"]
    return result


def _validate_outcome(future, plan, horizon_ms, message_times=None):
    """Validate the same receipt on first read and restore, before any accounting."""
    decision = plan["input"]["decision_ms"]
    symbols = {c["symbol"] for c in plan["input"]["candidates"]}
    fields = {"snapshot", "through_ms", "prices", "received_ms"}
    require(isinstance(future, dict) and set(future) in (fields, fields | {"price_message_ids"})
            and future["snapshot"] == plan["source"][1]["id"], "Wrong outcome")
    end = future["through_ms"]
    require(j.stamp(end) and end > decision
            and (horizon_ms is None or end == decision + horizon_ms), "Wrong horizon")
    prices, times = future["prices"], future["received_ms"]
    require(isinstance(prices, dict) and isinstance(times, dict)
            and set(prices) == set(times) == symbols, "Outcome symbols changed")
    for symbol, price in prices.items():
        when = times[symbol]
        if price is None:
            require(when is None, "Receipt without an exit price")
        else:
            require(_finite(price) and price > 0, "Invalid exit price")
            require(j.stamp(when) and when >= end, "Unknown or early receipt time")

    # Fixture identifiers are scoped to this cohort. They refer to the
    # delivery of a price, not to the permission or the sale credit.
    if "price_message_ids" in future:
        ids = future["price_message_ids"]
        require(type(ids) is dict and ids and ids.keys() <= symbols,
                "Wrong price message membership")
        seen = {} if message_times is None else message_times
        for symbol, message in ids.items():
            require(type(message) is str and message.isprintable() and message.strip() == message
                    and message and prices[symbol] is not None, "Invalid price message")
            when = times[symbol]
            require(seen.setdefault(message, when) == when, "Conflicting price message time")
