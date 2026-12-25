"""Join a local FocusM1 export to one explicitly selected card. Read only."""
import argparse
import json
from pathlib import Path
from journal import load, need, num, stamp, pos
from review import confirmed_price, LATE_MS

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


def binding_source(binding, symbol, mode):
    """Capture this label at selection, never infer a binding from a later export."""
    from uuid import UUID
    need(isinstance(binding,dict) and binding.get("source")==SOURCE and
         binding.get("mode")==mode and mode in ("fixture","replay","shadow") and
         binding.get("symbol")==symbol, "Источник, пара или режим не совпали")
    tab=binding.get("tab")
    need(isinstance(tab,str) and str(UUID(tab))==tab and UUID(tab).version==4, "Нет ID вкладки")
    stream, start=binding.get("stream"),binding.get("through")
    need(stamp(stream) and type(start) is int and 0<=start<2**53, "Нет номера потока")
    return f"{SOURCE}/v2/{mode}/{tab}/{stream}/{start}/{symbol}"


def select_v2(export, snap, card, minute):
    """Validate transport continuity separately from the price timeline."""
    parts=snap["source"].split("/")
    need(len(parts)==7, "В срезе нет предварительной привязки")
    symbol=card["symbol"]
    binding=dict(source=export.get("source"),mode=export.get("mode"),tab=export.get("tab"),
                 stream=int(parts[4]),through=int(parts[5]),symbol=symbol)
    need(binding_source(binding,symbol,card["mode"])==snap["source"],"Чужая вкладка или поток")
    through=export.get("through")
    need(type(through) is int and binding["through"]<=through<2**53,"Экспорт старее выбора")
    chosen, unique, streams=[], {}, {}
    last_seq=last_stream=0
    origin=received=None
    gap=hidden=False
    seen_local=None
    for e in export["events"]:
        need(isinstance(e,dict) and all(e.get(k)==binding[k] for k in ("source","mode","tab")),
             "Смешаны источники или вкладки")
        seq, stream=e.get("seq"),e.get("stream")
        need(stamp(seq) and seq<=through and stamp(stream),"Нет номера события")
        if seq in unique:
            need(unique[seq]==e,"Разные данные одного события")
            continue
        unique[seq]=e
        need(seq>last_seq and stream>=last_stream,"Нарушена последовательность")
        if seq>last_seq+1 and seq>binding["through"]+1 and (seen_local is None or seen_local<card["at_ms"]):
            gap=True
        last_seq,last_stream=seq,stream
        need(streams.setdefault(stream,e.get("symbol"))==e.get("symbol"),"Смена пары внутри потока")
        tick=e.get("tick")
        need(isinstance(tick,dict) and num(tick.get("origin")) and num(tick.get("received")) and
             tick["received"]>=0 and stamp(tick.get("local")) and
             abs(tick["origin"]+tick["received"]-tick["local"])<=3, "Не согласованы часы")
        need(origin is None or (origin==tick["origin"] and received<=tick["received"]),
             "Смена отсчёта времени внутри вкладки")
        origin,received,seen_local=tick["origin"],tick["received"],tick["local"]
        need(stream<=binding["stream"] if seq<=binding["through"] else stream>=binding["stream"],
             "Номер потока противоречит точке выбора")
        if stream==binding["stream"]:
            need(e["symbol"]==symbol, "Поток другой пары")
            need(stamp(e.get("bar")) and e["bar"]%60000==0,"Повреждена минута события")
            if seq>binding["through"]:
                chosen.append(e)
            elif e["bar"]==minute and tick["local"]<card["at_ms"]:
                hidden=True  # Привязка снята позже начала потока, часть минуты скрыта.
    need(last_seq==through, "Отсутствует конец экспорта")
    return chosen,gap,hidden


def inspect(rows, export, card_id, minute):
    need(isinstance(export, dict) and type(export.get("v")) is int and export["v"] in (1, 2), "Неизвестная версия")
    events = export.get("events")
    need(isinstance(events, list) and len(events) <= 500, "Нужна одна выгрузка М1")
    need(stamp(minute) and minute % 60000 == 0, "Нужна граница М1")
    index = {r["id"]: r for r in rows}
    need(len(index) == len(rows), "Повтор идентификатора журнала")
    card = index.get(card_id)
    need(card and card["kind"] == "card", "Нет карточки")
    snap = index.get(card["snapshot"])
    need(snap and snap["kind"] == "snapshot" and isinstance(snap["source"],str) and
         snap["session"] == card["session"] and snap["mode"] == card["mode"] and
         snap["at_ms"] <= card["at_ms"] and
         any(c["symbol"] == card["symbol"] for c in snap["candidates"]), "Не совпали источник, сеанс или пара")
    lost=hidden=False
    if export["v"]==2:
        events,lost,hidden=select_v2(export,snap,card,minute)
    else:
        need(snap["source"]==SOURCE,"Нельзя понизить версию привязки")
    cutoff = card["at_ms"]
    need(minute <= cutoff < minute + 120000, "Допустимы минута решения и предыдущая минута")
    revoked = any(r["kind"] == "recheck" and r["card"] == card_id and
                  r["input"] == "confirmation" and r["verdict"] == "gap" for r in rows)
    result = dict(card=card_id, symbol=card["symbol"], market=SOURCE, minute=minute,
                  mode=card["mode"], decision_ms=cutoff, action=card["action"],
                  bound_session=export["v"]==2, sequence_gap=lost, external_demand=None,
                  viewed_by_user=None, confirmation_at_decision=confirmed_price(card)["state"],
                  confirmation_revoked_later=revoked, limited=True, timeline=[],
                  recorded_late=card["_recorded_ms"]-cutoff > LATE_MS, minute_disputed_later=False,
                  order_uncertain=False)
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
        status, direction = event.get("status"), event.get("dir")
        exchange = tick.get("exchange")
        # Equality at millisecond precision does not prove order.
        if local >= cutoff:
            if local==cutoff:
                result["order_uncertain"]=True
                partial=True
            if local>cutoff and status == "unknown" and stamp(exchange) and exchange >= minute+60000:
                result["minute_disputed_later"] = True
            continue
        need(isinstance(status, str) and event.get("interval") == "1m" and status in STATUSES and type(direction) is int and
             direction in (-1, 0, 1), "Повреждена разметка М1")
        if status == "unknown" and not (stamp(exchange) and exchange < cutoff):
            exchange = None  # Разрыв доказан местным приёмом, метка биржи для него не нужна.
        if status not in ("partial", "unknown"):
            need(direction and pos(tick.get("price")), "Нет цены или направления")
        if status != "unknown" or exchange is not None:
            need(stamp(exchange), "Нет времени события")
            if exchange >= cutoff:
                partial = True  # Получено до решения, но метки противоречат. Молча не терять.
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
            if pending:
                partial = True
            pending = direction
        elif status in ("confirmed", "cancelled"):
            if pending != direction:
                partial = True
            pending = 0
        else:
            if pending:
                partial = True
            pending = 0
        result["timeline"].append(dict(status=status, direction=direction, received_ms=local,
                                      exchange_ms=exchange, frame_estimate_ms=frame_before(tick, cutoff)))
    result["coverage"] = "partial" if partial else "empty" if not seen else "observed_only"
    if lost or hidden:
        result["coverage"]="partial"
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
