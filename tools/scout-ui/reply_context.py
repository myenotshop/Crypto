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
            and 0 < event <= available <= verified <= limit, "Unconfirmed chronology")
    return verified


def _age(times, cutoff, decision, limit):
    # Availability ends at cutoff, but age runs until the decision.
    verified = _clock(times, cutoff)
    require(type(limit) is int and 0 < limit < 2**63, "Invalid age limit")
    age = decision - times[0]
    require(0 <= age <= limit, "Stale at decision")
    return age, verified


def _words(value):
    require(type(value) is str and value.isprintable(), "Unsafe wording")
    return json.dumps(value, ensure_ascii=False)


def _describe(name, packet, cards):
    at, decision = packet["at_ms"], packet["decision_ms"]
    require(type(at) is int and type(decision) is int and at <= decision == case.D,
            "Wrong decision boundary")
    lines = ["ИМИТАЦИЯ · M1 · первая роль · case1", f"Эпизод {name}",
             f"Снимок {at} мс · решение {decision} мс. Время учебного примера.",
             "Данные на входе. Какие из них повлияли на ответ, неизвестно.",
             "Ответ — не разрешение на вход."]
    require(len(cards) == 2, "Wrong candidate count")
    for symbol, item, card in zip((case.A, case.B), packet["candidates"], cards, strict=True):
        row = card["row"]
        require(row["symbol"] == item["symbol"] == symbol and row["actor"] == "local"
                and item["at"] == at and row["at_ms"] == decision
                and item["confirmation_state"] == "ok" and item["gap"] is None,
                "Different decision")
        limits = packet["limits"]
        require(set(limits) == {"price", "oi"} and packet["needs"] == ["oi"]
                and row["needs"] == packet["needs"]
                and app.as_bytes(limits) == app.as_bytes(row["limits"]), "Different age policy")
        values = item["inputs"]
        ages = {}
        for key in ("price", "oi"):
            ages[key], _ = _age(values[key]["times"], at, decision, limits[key])
            require(type(values[key]["value"]) is int, "Bad input")
        tick = item["confirmation"]
        require(app.as_bytes(tick) == app.as_bytes(row["confirmation"])
                and tick["symbol"] == symbol and type(tick["value"]) is int, "Different quote")
        times = [tick[k] for k in ("event_ms", "available_ms", "verified_ms")]
        quote_age, verified = _age(times, decision, decision, limits["price"])
        lines.append(f'{symbol} · цена на снимке {values["price"]["value"]} · OI {values["oi"]["value"]}'
                     f' · котировка {tick["value"]} проверена за {decision - verified} мс до решения')
        lines.append(f'Возраст к решению и предел, мс · запись цены {ages["price"]}/{limits["price"]}'
                     f' · OI {ages["oi"]}/{limits["oi"]} · котировка {quote_age}/{limits["price"]}')
        reason = _words(row["reason"])
        if card["status"] == "pass":
            lines.append(f"Записан отказ · {reason}")
            if note := first._price_note(item, row):
                lines.append(note)
            continue
        require(card["status"] == "idea" and row["entry"] == "now"
                and row["side"] in ("long", "short") and type(row["expires_ms"]) is int
                and row["expires_ms"] > decision, "Unsupported entry")
        side = "лонг" if row["side"] == "long" else "шорт"
        lines.append(f'Идея на момент решения · {side} · {reason} · срок {row["expires_ms"]} мс')
        lines.append(first._price_note(item, row))
        for field, label in (("trigger", "Вход"), ("cancel", "Отмена"), ("target", "Цель")):
            detail = row[field]
            require(type(detail["level"]) is int, "No exact level")
            note = _words(detail["text"])
            lines.append(f'{label} {detail["level"]}' + (f" · {note}" if note != reason else ""))
    return "\n".join(lines)


def describe(archive, name, trusted):
    files, cards, packet, provenance = first._evidence(archive, name, True)
    require(first._digest(name, files) == trusted, "Wrong early digest")
    text = _describe(name, packet, cards) + "\n" + first._archive_note(packet, provenance)
    require(first._snapshot(archive, name, True) == files, "Archive changed")
    return files, text
