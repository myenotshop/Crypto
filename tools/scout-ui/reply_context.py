"""Read the local role's actual packet from its retained early case1 copy.

Explicit facts and originally supplied words only. Do not infer which input
motivated the participant. No lookup in another episode or a later snapshot.
"""
import json

import first_reply as first

app, case, require = first.app, first.case, first.require


def _clock(times, limit):
    event, available, verified = times
    require(all(type(t) is int for t in (event, available, verified, limit))
            and event <= available <= verified <= limit, "Unconfirmed chronology")
    return verified


def _words(value):
    require(type(value) is str and value.isprintable(), "Unsafe wording")
    return json.dumps(value, ensure_ascii=False)


def _describe(name, packet, cards):
    at, decision = packet["at_ms"], packet["decision_ms"]
    require(type(at) is int and type(decision) is int and at <= decision == case.D,
            "Wrong decision boundary")
    lines = ["ИМИТАЦИЯ · M1 · первая роль · case1", f"Эпизод {name}",
             f"Снимок {at} мс · решение {decision} мс. Время учебного примера.",
             "Данные на входе. Какие из них повлияли на ответ, неизвестно."]
    require(len(cards) == 2, "Wrong candidate count")
    for symbol, item, card in zip((case.A, case.B), packet["candidates"], cards, strict=True):
        row = card["row"]
        require(row["symbol"] == item["symbol"] == symbol and row["actor"] == "local"
                and item["at"] == at and row["at_ms"] == decision
                and item["confirmation_state"] == "ok" and item["gap"] is None,
                "Different decision")
        values = item["inputs"]
        for key in ("price", "oi"):
            _clock(values[key]["times"], at)
            require(type(values[key]["value"]) is int, "Bad input")
        tick = item["confirmation"]
        require(app.as_bytes(tick) == app.as_bytes(row["confirmation"])
                and tick["symbol"] == symbol and type(tick["value"]) is int, "Different quote")
        verified = _clock([tick[k] for k in ("event_ms", "available_ms", "verified_ms")], decision)
        lines.append(f'{symbol} · цена на снимке {values["price"]["value"]} · OI {values["oi"]["value"]}'
                     f' · котировка {tick["value"]} проверена за {decision - verified} мс до решения')
        reason = _words(row["reason"])
        if card["status"] == "pass":
            lines.append(f"Записан отказ · {reason}")
            continue
        require(card["status"] == "idea" and row["entry"] == "now"
                and row["side"] in ("long", "short") and type(row["expires_ms"]) is int
                and row["expires_ms"] > decision, "Unsupported entry")
        side = "лонг" if row["side"] == "long" else "шорт"
        lines.append(f'Идея на момент решения · {side} · {reason} · срок {row["expires_ms"]} мс')
        for field, label in (("trigger", "Вход"), ("cancel", "Отмена"), ("target", "Цель")):
            detail = row[field]
            require(type(detail["level"]) is int, "No exact level")
            note = _words(detail["text"])
            lines.append(f'{label} {detail["level"]}' + (f" · {note}" if note != reason else ""))
    return "\n".join(lines)


def describe(archive, name, trusted):
    files, cards = first._check(archive, name, True)
    require(first._digest(name, files) == trusted, "Wrong early digest")
    trial = archive / "sessions" / name / "plan" / "journal" / "trial"
    plan = case.trial._plan(trial, files["trial/plan.json"])
    text = _describe(name, case.trial._role_input(plan["input"]), cards)
    require(first._snapshot(archive, name, True) == files, "Archive changed")
    return files, text
