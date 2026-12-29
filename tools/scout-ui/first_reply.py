"""UI01. A single-writer fixture checkpoint before the other participants.

run_first is called INSTEAD of trial.run for the first synthetic participant.
Pass the returned digest to an independent store before continuing. No
backfill API. Only an interrupted snapshot ending exactly here is readable.
The digest does not authenticate the writer or rule out rollback.
"""
import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B first_reply.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import plan_history as ph
from refusal_history import app, case, require, _regular, _names


def _snapshot(root, name, answered):
    require(root.is_absolute() and not str(root).startswith(("//", "\\\\")), "Local path")
    store = app.Episodes(root)
    folder, anchors = store.paths(name)
    stage = folder / "plan"
    journal = stage / "journal"
    trial = journal / "trial"
    for directory in (root, store.sessions, store.receipts):
        app._directory(directory)
    require(_names(folder) == {"plan"} and not _names(anchors)
            and store._claim(name) is None and _names(stage) == {"journal"}, "Other stage")
    registration = case.lr.pin(case.PLAN)
    capture = app.digest(app.as_bytes([registration, case.SID])) + ".capture"
    require(_names(journal) == {"source", "minute", capture, "trial"}, "Wrong prefix")
    files = {"plan.json"}
    if answered:
        files.update(("local.started", "local.json", "local.receipt"))
    require(_names(trial) == files, "Wrong participant boundary")
    paths = [journal / x for x in ("source", "minute", capture)] + [trial / x for x in files]
    for path in paths:
        _regular(path)
    return {str(p.relative_to(journal).as_posix()): app.digest(p.read_bytes()) for p in paths}


def _verified(root, name, answered):
    return _evidence(root, name, answered)[:3]


def _evidence(root, name, answered):
    before = _snapshot(root, name, answered)
    journal = root / "sessions" / name / "plan" / "journal"
    trial = journal / "trial"
    pin = before["trial/plan.json"]
    plan = case.trial._plan(trial, pin)
    require(plan["versions"] == dict.fromkeys(case.ROLES, "case1")
            and [x["symbol"] for x in plan["input"]["candidates"]] == [case.A, case.B]
            and all(not x["gap"] for x in plan["input"]["candidates"]), "Unexpected input")
    _, _, provenance = ph._scope_details(journal, plan, first_reply=True)
    cards = case.trial._read(trial, pin, plan)
    require(not app._quote_gaps(journal, plan, cards), "Unconfirmed inputs")
    if answered:
        body = json.loads((trial / "local.json").read_bytes())["body"]
        require(body["failure"] is None and body["interrupted"] is False
                and type(body["began_ns"]) is int and (trial / "local.started").read_bytes()
                == app.as_bytes(dict(pin=pin, role="local", began_ns=body["began_ns"])),
                "Unconfirmed call")
        require(len(cards) == 2 and all(c["row"]["actor"] == "local"
                and c["status"] in ("idea", "pass") for c in cards), "Incomplete answers")
    require(_snapshot(root, name, answered) == before, "Unstable inputs")
    return before, cards, case.trial._role_input(plan["input"]), provenance


def _check(root, name, answered):
    return _verified(root, name, answered)[:2]


def _price_note(item, row):
    """Describe only the three prices, not capacity, permissions or execution."""
    require(item["symbol"] == row["symbol"] and item["confirmation_state"] == "ok"
            and item["confirmation"] == row["confirmation"], "Different quote")
    price = item["inputs"]["price"]["value"]
    quote = item["confirmation"]["value"]
    require(all(type(x) is int and x > 0 for x in (price, quote)), "Bad price")
    if row["action"] == "pass":
        if price == quote:
            return ""
        return f"срез {price} · котировка {quote} · связь с отказом неизвестна"
    level = row["trigger"]["level"]
    require(type(level) is int and level > 0, "Bad level")
    result = "цены совпали" if price == level == quote else "цены расходятся"
    require(row["entry"] == "now" and row["side"] in ("long", "short")
            and type(row["expires_ms"]) is int and row["expires_ms"] > row["at_ms"],
            "Unverified intent")
    side = "лонг" if row["side"] == "long" else "шорт вне правил исполнения case1"
    return (f"{result} · срез {price} · уровень {level} · котировка {quote}"
            f' · {side} · до истечения {row["expires_ms"] - row["at_ms"]} мс на момент решения')


def _digest(name, files):
    return app.digest(app.as_bytes(["first-reply-v1", name, sorted(files.items())]))


def _snapshot_started(trial, before):
    # trial.run publishes the call marker before delivering participant bytes.
    return (_names(trial) == {"plan.json", "local.started"}
            and all(app.digest((trial.parent / path).read_bytes()) == stamp
                    for path, stamp in before.items()))


def run_first(root, name, pin, callback):
    """One attempt. Never retry the call or issue a token for existing results."""
    root = Path(root)
    before, _ = _check(root, name, False)
    require(before["trial/plan.json"] == pin, "Wrong trial")
    trial = root / "sessions" / name / "plan" / "journal" / "trial"
    plan = case.trial._plan(trial, pin)
    expected = plan["input_sha256"]

    def deliver(raw):
        require(app.digest(raw) == expected and _snapshot_started(trial, before),
                "Unexpected participant input")
        return callback(raw)

    case.trial.run(trial, pin, "local", deliver)
    after, _ = _check(root, name, True)
    require(before.items() <= after.items(), "Inputs changed during callback")
    return _digest(name, after)


def _archive_note(packet, provenance):
    # Keep derived facts outside both the participant packet and its answer.
    require(provenance and packet["decision_ms"] == case.D, "Missing M1 evidence")
    limit = packet["limits"]["price"]
    before, origins, counts = provenance
    lines = ["Вне пакета роли · время сделки по архиву case1.",
             "Для сравнения указаны возраст и предел записи цены из пакета. "
             "К сделке этот предел не применяем."]
    timing = []
    for item, origin in zip(packet["candidates"], origins, strict=True):
        price = item["inputs"]["price"]
        event, available, verified = price["times"]
        require(item["symbol"] == origin.symbol and price["value"] == origin.price
                and available == origin.available and event <= available <= verified <= packet["at_ms"],
                "Different snapshot clock")
        lines.append(f"{origin.symbol} · запись цены {case.D-event}/{limit} мс")
        points = before["minutes"][origin.symbol]
        if len(points) > 1 and points[-2][0] == points[-1][0]:
            timing.append(f"{origin.symbol} · одинаковое время у сделок №{points[-2][1]} и №{origin.seq}. "
                          f"Последняя по порядку ленты — №{origin.seq}.")
        if counts[origin.symbol] > 1:
            timing.append(f"{origin.symbol} · доставок сделки №{origin.seq} в срезе {counts[origin.symbol]}. "
                          "Учтена одна сделка, время получения взято по первой доставке.")
        if origin.received > event:
            timing.append(f"{origin.symbol} · сделка получена на {origin.received-event} мс позже метки записи, "
                          f"до доступности записи оставалось {available-origin.received} мс.")
    return "\n".join([*lines, *app._origin_lines(before, origins), *timing])


def inspect(root, name, trusted):
    try:
        files, cards, packet, provenance = _evidence(Path(root), name, True)
        require(_digest(name, files) == trusted, "No prior evidence")
        lines = ["ИМИТАЦИЯ · M1 · первая роль · case1", f"Эпизод {name}",
                 "Только ответ Енота. Общий план, исполнение и причина обрыва неизвестны."]
        lines.append("Ответ — не разрешение на вход.")
        for item, card in zip(packet["candidates"], cards, strict=True):
            row = card["row"]
            action = "отказ" if card["status"] == "pass" else "идея входа"
            require(row["reason"].isprintable(), "Unsafe reason")
            lines.append(f'{row["symbol"]} · {action} · ' + json.dumps(row["reason"], ensure_ascii=False))
            if note := _price_note(item, row):
                lines.append(note)
        lines.append(_archive_note(packet, provenance))
        require(_snapshot(Path(root), name, True) == files, "Changed early evidence")
        return 0, "\n".join(lines)
    except Exception:
        return 2, "ИМИТАЦИЯ · Первый ответ не подтверждён. Мотив неизвестен."


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("digest")
    args = parser.parse_args()
    code, text = inspect(args.root, args.episode, args.digest)
    print(text)
    raise SystemExit(code)
