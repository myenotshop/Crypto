"""Join a local FocusM1 export to one explicitly selected card. Read only."""
import argparse
import json
from pathlib import Path
from journal import load, need, num, stamp, pos
from review import confirmed_price

SOURCE = "binance-usdm-focus-m1"
STATUSES = {"partial", "early", "cancelled", "unknown", "confirmed", "closeOnly"}


def frame_before(tick, cutoff):
    # Never infer a human view from the timing of a browser callback.
    if tick.get("frame") is None:
        return None
    origin, start, frame = (tick.get(k) for k in ("origin", "received", "frame"))
    if not all(num(x) and x >= 0 for x in (origin, start, frame)):
        return None
    if abs(origin + start - tick["local"]) > 3 or frame < start:
        return None
    at = max(origin + frame, tick["local"] + (frame - start))
    return at if at < cutoff else None


def inspect(rows, export, card_id, minute):
    need(isinstance(export, dict) and type(export.get("v")) is int and export["v"] == 1, "Неизвестная версия")
    events = export.get("events")
    need(isinstance(events, list) and len(events) <= 500, "Нужна одна выгрузка М1")
    need(stamp(minute) and minute % 60000 == 0, "Нужна граница М1")
    index = {r["id"]: r for r in rows}
    need(len(index) == len(rows), "Повтор идентификатора журнала")
    card = index.get(card_id)
    need(card and card["kind"] == "card", "Нет карточки")
    snap = index.get(card["snapshot"])
    need(snap and snap["kind"] == "snapshot" and snap["source"] == SOURCE and
         snap["session"] == card["session"] and snap["mode"] == card["mode"] and
         snap["at_ms"] <= card["at_ms"] and
         any(c["symbol"] == card["symbol"] for c in snap["candidates"]), "Не совпали источник, сеанс или пара")
    cutoff = card["at_ms"]
    need(minute <= cutoff < minute + 120000, "Допустимы минута решения и предыдущая минута")
    revoked = any(r["kind"] == "recheck" and r["card"] == card_id and
                  r["input"] == "confirmation" and r["verdict"] == "gap" for r in rows)
    result = dict(card=card_id, symbol=card["symbol"], market=SOURCE, minute=minute,
                  mode=card["mode"], decision_ms=cutoff, action=card["action"],
                  viewed_by_user=None, confirmation_at_decision=confirmed_price(card)["state"],
                  confirmation_revoked_later=revoked, limited=True, timeline=[])
    last = None
    seen, origins = {}, set()
    pending, partial = 0, False
    for event in events:
        need(isinstance(event, dict), "Повреждено событие")
        if event.get("symbol") != card["symbol"] or event.get("bar") != minute:
            continue
        tick = event.get("tick")
        need(isinstance(tick, dict) and stamp(tick.get("local")), "Нет времени приёма")
        local = tick["local"]
        # Equality at millisecond precision does not prove order.
        if local >= cutoff:
            continue
        status, direction = event.get("status"), event.get("dir")
        need(event.get("interval") == "1m" and status in STATUSES and type(direction) is int and
             direction in (-1, 0, 1), "Повреждена разметка М1")
        exchange = tick.get("exchange")
        if status not in ("partial", "unknown"):
            need(direction and pos(tick.get("price")), "Нет цены или направления")
        if status != "unknown" or exchange is not None:
            need(stamp(exchange), "Нет времени события")
            if exchange >= cutoff:
                continue
            if status != "unknown":
                need(minute <= exchange <= minute + 70000, "Метка вне минуты")
            if status in ("closeOnly", "confirmed"):
                need(exchange >= minute+59999, "Преждевременное закрытие")
        key = local, exchange, status, direction
        if key in seen:
            need(seen[key] == tick.get("price"), "Две цены у одного события")
            continue
        seen[key] = tick.get("price")
        need(last is None or local >= last, "Нарушен порядок получения")
        last = local
        if num(tick.get("origin")):
            origins.add(tick["origin"])
            need(len(origins) == 1, "Разные сеансы вкладки")
        if status in ("unknown", "partial"):
            partial = True
            pending = 0
        elif status == "early":
            pending = direction
        elif status in ("confirmed", "cancelled"):
            if pending != direction:
                partial = True
            pending = 0
        else:
            pending = 0
        result["timeline"].append(dict(status=status, direction=direction, received_ms=local,
                                      exchange_ms=exchange, frame_estimate_ms=frame_before(tick, cutoff)))
    result["coverage"] = "empty" if not seen else "partial" if partial else "observed_only"
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("journal")
    p.add_argument("events")
    p.add_argument("card_id")
    p.add_argument("minute", type=int)
    p.add_argument("--head", required=True)
    a = p.parse_args()
    answer = inspect(load(a.journal, a.head), json.loads(Path(a.events).read_text(encoding="utf-8")),
                     a.card_id, a.minute)
    print(json.dumps(answer, ensure_ascii=False, indent=2, allow_nan=False))
