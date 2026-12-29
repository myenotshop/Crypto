"""Read a stationary synthetic case1 input refusal. Never run a participant."""
import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B gap_history.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import refusal_history as history

app, case, require = history.app, history.case, history.require
KINDS = {app.INPUT_REFUSAL: app.InputRefused, app.QUOTE_GAP: app.QuoteUnconfirmed}
HEADER = "ИМИТАЦИЯ · M1 · проверка исходных данных"


def _call_state(trial, pin, role, body, eligible):
    marker = trial / (role + ".started")
    failure, interrupted = body["failure"], body["interrupted"]
    require(type(interrupted) is bool and type(body["began_ns"]) is int
            and (not interrupted or failure == "unavailable"), "Invalid call record")
    if not eligible:
        require(not marker.exists() and not interrupted and failure in (None, "unavailable")
                and body["response_json"] == app.as_bytes({}).decode(), "Unexpected call")
        return None
    if failure == "unavailable" and not interrupted:
        require(not marker.exists(), "Unexpected prior call")
        return "роль недоступна, вызова не было"
    raw = marker.read_bytes()
    started = json.loads(raw)["began_ns"]
    require(type(started) is int and raw == app.as_bytes(dict(pin=pin, role=role, began_ns=started))
            and (interrupted or started == body["began_ns"]), "Unconfirmed start")
    if interrupted:
        return "есть отметка начала, неизвестно, состоялся ли вызов"
    return {None: "вызов подтверждён", "timeout": "время ответа истекло",
            "error": "вызов завершился ошибкой",
            "invalid": "ответ не удалось записать в формате JSON"}[failure]


def _calls(trial, pin, candidates, cards):
    # trial.run calls a callback once for the entire packet if ANY row is usable.
    # case_screen may prepare answers even for rows that cannot have a decision.
    eligible = {x["symbol"] for x in candidates if not x["gap"]}
    lines = []
    for role in case.ROLES:
        body = json.loads((trial / (role + ".json")).read_bytes())["body"]
        state = _call_state(trial, pin, role, body, eligible)
        label = history.LABELS[role]
        if state:
            lines.append(f"Роль {label} · {state}")
        for card in cards:
            row, status = card["row"], card["status"]
            if row["actor"] != role:
                continue
            symbol = row["symbol"]
            if symbol not in eligible:
                require(status == "insufficient", "Unexpected decision")
            elif body["failure"] is not None:
                require(status == body["failure"] and row["action"] == "unknown",
                        "Inconsistent failure")
            elif status == "pass":
                lines.append(f"{symbol} · роль {label} · явный отказ (pass)")
            elif status == "invalid":
                response = json.loads(body["response_json"])
                require(isinstance(response, dict) and response.get(symbol) is None,
                        "Unclassified reply")
                detail = "пустое значение" if symbol in response else "нет ключа"
                lines.append(f"{symbol} · роль {label} · нет решения ({detail})")
            else:
                require(status in {"idea", "wait"}, "Unexpected response")
    return lines or ["Оба инструмента без пригодных данных. Вызовов ролей не было."]


def _input_lines(name, plan, problems):
    # The sealed audit source may contain later observations. A missing
    # observation and a delivery after the snapshot must look identical.
    at = plan["input"]["at_ms"]
    source = {c["symbol"]: c["inputs"] for c in plan["source"][1]["candidates"]}
    for problem in problems:
        symbol, field, reason, _, _ = problem
        if reason not in {"missing", "unavailable"}:
            yield from app.InputRefused(name, [problem]).lines
            continue
        tick = source[symbol].get(field)
        label = {"oi": "OI", "price": "Цена среза"}[field]
        detail = "нет наблюдения к срезу"
        if tick and tick["available_ms"] is not None and tick["available_ms"] <= at:
            verified = tick["verified_ms"]
            require(verified is None or verified > at, "Unexpected unavailable input")
            detail = "получено, но не подтверждено к срезу"
        yield f"{symbol} · {label} · {detail}"


def _capture(journal, plan):
    # case1 registers an empty listing prefix at the snapshot. Do not infer
    # that prefix from later permissions or merely trust a matching filename.
    registration = case.lr.pin(case.PLAN)
    names, prefix = case.lr.before(case.PLAN, registration, case.SID, [])
    roster = plan["source"][0]
    require(roster["kind"] == "roster" and roster["at_ms"] == case.M.at_ms
            and roster["source"] == case.SOURCE and roster["symbols"] == list(names),
            "Wrong roster")
    seal = case.lr._seal(registration, case.SID, prefix, journal / "source", plan["head"])
    capture = app.digest(app.as_bytes([registration, case.SID])) + ".capture"
    require((journal / capture).read_bytes() == app.as_bytes(dict(prefix=prefix, seal=seal)),
            "Wrong snapshot capture")


def _read(root, name, prior):
    require(root.is_absolute() and not str(root).startswith(("//", chr(92) * 2)), "Local path")
    store = app.Episodes(root)
    layout = history._layout(store, name, kinds=KINDS)
    stage, anchors, kind, missing = layout
    require(kind and not missing, "No complete receipt")
    raw = (anchors / kind).read_bytes()
    fingerprint = app.digest(raw)
    require(prior is None or prior == fingerprint, "Receipt changed")
    stamp = app.inventory(stage)
    try:
        store.read(name)
    except KINDS[kind] as exc:
        native = exc.differences
    else:
        raise ValueError("Expected a refused episode")

    journal = stage / "journal"
    trial = journal / "trial"
    pin = app.digest((trial / "plan.json").read_bytes())
    plan = case.trial._plan(trial, pin)
    require(plan["versions"] == dict.fromkeys(case.ROLES, "case1"), "Unknown roles")
    cards = case.trial._read(trial, pin, plan)
    candidates = plan["input"]["candidates"]
    require([x["symbol"] for x in candidates] == [case.A, case.B]
            and len(cards) == 2 * len(case.ROLES), "Incomplete attempt")
    # The native receipt prioritizes missing inputs. Independently replay
    # confirmation evidence also for the OTHER symbol on this same inventory.
    _capture(journal, plan)
    inputs = app._input_problems(journal, plan, cards)
    quotes = app._quote_gaps(journal, plan, cards)
    primary = inputs if inputs else quotes
    require(primary and kind == (app.INPUT_REFUSAL if inputs else app.QUOTE_GAP)
            and native == primary and raw == app.as_bytes([kind, name, stamp, primary]),
            "Disagreement with native receipt")
    lines = [HEADER, f"Эпизод {name} · общий план не создан"]
    if inputs:
        lines.extend(["Обязательные данные на срезе", *_input_lines(name, plan, inputs)])
    if quotes:
        lines.extend(["Подтверждение цены к решению", *app.QuoteUnconfirmed(name, quotes).lines])
    lines.append("По указанным выше инструментам решения нет. Это не отказ участника.")
    lines.extend(_calls(trial, pin, candidates, cards))
    require(history._layout(store, name, kinds=KINDS) == layout
            and app.inventory(stage) == stamp and (anchors / kind).read_bytes() == raw,
            "Attempt changed")
    lines.append("SHA256 квитанции " + fingerprint)
    return "\n".join(lines)


def inspect(root, name, prior=None):
    try:
        return 0, _read(Path(root), name, prior)
    except Exception:
        return 2, HEADER + "\nПричина и вызовы не подтверждены."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("--prior")
    args = parser.parse_args()
    code, text = inspect(args.root, args.episode, args.prior)
    print(text)
    raise SystemExit(code)
