"""Восстановление мысли до исхода и адресная проверка записи. Это не торговый сигнал.

python review.py ЭКСПОРТ.jsonl [--head ХЕШ] [--json]
"""
import argparse
import json
import sys
from datetime import datetime, timezone

from journal import load

LATE_MS = 5000  # запись позже решения более чем на 5 с не доказывает, что решали вживую
TEXT = {
    "price_missing": "цены нет", "price_stale": "цена устарела", "price_from_future": "цена из будущего",
    "no_side": "не указана сторона", "no_numbers": "нет числа в условии, отмене или цели", "no_expiry": "нет срока",
    "expired": "срок уже прошёл", "levels_order": "отмена, условие и цель стоят не по порядку",
    "target_passed": "цель уже пройдена", "cancel_passed": "отмена уже пройдена",
    "after_reveal": "записано после открытия продолжения", "recorded_late": "внесено задним числом",
    "confirmation_target_passed": "при решении цель уже пройдена", "confirmation_cancel_passed": "при решении отмена уже пройдена",
    "confirmation_revoked": "в цене решения позднее обнаружен разрыв",
    "revoked_at_decision": "отзыв известен к моменту решения",
    "data_revoked": "позже в данных нашли разрыв",
}


def visible_candidates(snapshot):
    """Скрываем поздние значения только в выдаче. Журнал хранит исходные записи."""
    def visible(x):
        if x["available_ms"] is not None and x["available_ms"] > snapshot["at_ms"]:
            return dict(source=x["source"], value=None, event_ms=None, available_ms=None, verified_ms=None)
        if x["verified_ms"] is not None and x["verified_ms"] > snapshot["at_ms"]:
            return dict(x, verified_ms=None)
        return dict(x)
    return [dict(c, inputs={k: visible(x) for k, x in c["inputs"].items()})
            for c in snapshot["candidates"]]


def confirmed_price(card):
    q=card.get('confirmation')
    if q is None:
        return dict(state='missing' if 'confirmation' in card else 'legacy')
    age=card['at_ms']-q['event_ms']
    state='stale' if age>card['limits']['price'] else 'unverified' if q['verified_ms'] is None else 'ok'
    return dict(q,state=state,age_ms=age)


def card_view(card, rows):
    """Исходная мысль и отдельно всё, что появилось позже."""
    snap = next(r for r in rows if r["id"] == card["snapshot"])
    cand = next(c for c in snap["candidates"] if c["symbol"] == card["symbol"])
    at, block, warn = card["at_ms"], [], []
    seen = {}
    for name in dict.fromkeys(["price", *card["needs"], *cand["inputs"]]):
        x = cand["inputs"].get(name)
        limit = card["limits"].get(name)
        if x is None or x["value"] is None:
            state, age = "missing", None
        else:
            # Возраст считаем от события у источника и на момент решения, а не среза.
            age = at - x["event_ms"]
            if x["available_ms"] > at:
                state = "from_future"
            elif x["available_ms"] > snap["at_ms"]:
                state = "after_snapshot"
            else:
                state = "stale" if limit and age > limit else "ok" if limit else "no_limit"
            if x["verified_ms"] is None or x["verified_ms"] > at:
                warn.append(name + "_completeness_unverified")
        seen[name] = dict(state=state, age_ms=age, limit_ms=limit, **(x or {}))
        if state in ("missing", "stale", "from_future", "after_snapshot"):
            (block if name == "price" or name in card["needs"] else warn).append(name + "_" + state)

    lv = {f: card[f]["level"] for f in ("trigger", "cancel", "target")}
    if card["action"] == "idea":
        sign = {"long": 1, "short": -1}.get(card["side"])
        if not sign:
            block.append("no_side")
        if None in lv.values():
            block.append("no_numbers")
        if card["expires_ms"] is None:
            block.append("no_expiry")
        elif card["expires_ms"] <= at:
            block.append("expired")
        if sign and None not in lv.values():
            if not sign * lv["cancel"] < sign * lv["trigger"] < sign * lv["target"]:
                block.append("levels_order")
            elif seen["price"]["state"] == "ok":
                p = sign * seen["price"]["value"]
                if p >= sign * lv["target"]:
                    block.append("target_passed")
                if p <= sign * lv["cancel"]:
                    block.append("cancel_passed")
    if any(r["kind"] == "reveal" and r["snapshot"] == card["snapshot"] and r["_seq"] < card["_seq"] for r in rows):
        block.append("after_reveal")
    if card["_recorded_ms"] - at > LATE_MS:
        block.append("recorded_late")
    if card["_recorded_ms"] < at:
        warn.append("clock_behind")

    mine = [r for r in rows if r.get("card") == card["id"]]
    revoked = [r["input"] for r in mine if r["kind"] == "recheck" and r["verdict"] == "gap"]
    # Only replay projections have this explicit marker. An ordinary later
    # review, even within the same clock tick, must not rewrite the past.
    known = {r["input"] for r in mine if r["kind"] == "recheck" and r["verdict"] == "gap"
             and r["id"] == card["id"]+":gap:"+r["input"]
             and r["evidence_ref"].startswith("trial-at-D:")
             and r["at_ms"] == r["_recorded_ms"] == at}
    for name in known.intersection(seen):
        seen[name]["state"] = "revoked"
    if known.intersection({"price", "confirmation", *card["needs"]}):
        block.append("revoked_at_decision")
    now_block = block + (["data_revoked"] if any(
        n not in known and (n == "price" or n in card["needs"]) for n in revoked) else [])
    attempts = [attempt_view(r, rows) for r in mine if r["kind"] == "attempt"]
    quote = confirmed_price(card)
    if "confirmation" in revoked:
        quote["state"] = "revoked"
        if "confirmation" not in known:
            warn.append("confirmation_revoked")
    if quote["state"] == "ok" and card["action"] == "idea" and card["side"] and None not in lv.values():
        p, z = quote["value"], 1 if card["side"] == "long" else -1
        if z * p >= z * lv["target"]:
            warn.append("confirmation_target_passed")
        if z * p <= z * lv["cancel"]:
            warn.append("confirmation_cancel_passed")
    later = []
    if [a["n"] for a in attempts] != list(range(1, len(attempts) + 1)):
        later.append("attempt_gap")
    if attempts and card.get("entry") == "wait":
        later.append("attempt_while_waiting")
    if attempts and (card["action"] != "idea" or block):
        later.append("attempt_without_valid_idea")
    return dict(
        id=card["id"], session=card["session"], mode=card["mode"], symbol=card["symbol"], actor=card["actor"],
        confirmation=quote,
        original=dict(action=card["action"], entry=card.get("entry"), style=card["style"], side=card["side"], trigger=card["trigger"],
                      cancel=card["cancel"], target=card["target"], expires_ms=card["expires_ms"], reason=card["reason"],
                      at_ms=at, recorded_ms=card["_recorded_ms"], clock=card["_clock"], versions=card["versions"],
                      picked_because=cand["reason"], needs=card["needs"], inputs=seen),
        usable_then=not block, usable_now=not now_block, blocked=now_block, warnings=sorted(set(warn)),
        changes=[{k: r[k] for k in ("at_ms", "attempt", "field", "value", "reason")} for r in mine if r["kind"] == "change"],
        rechecks=[{k: r[k] for k in ("at_ms", "input", "verdict", "evidence_ref")} for r in mine if r["kind"] == "recheck"],
        attempts=attempts, flags=later,
        model=[{k: r[k] for k in ("model_ref", "through_ms", "result")} for r in mine if r["kind"] == "model"])


def attempt_view(a, rows):
    """Факты только из записей-свидетельств. Чего нет, то неизвестно, а не равно плану."""
    flags, facts, stops, fees = [], [], [], []
    stop, left, covered = a["stop"], 0.0, True
    entered = lost = False
    for r in rows:
        if r.get("attempt") != a["id"]:
            continue
        if r["kind"] == "change":
            wider = (r["value"] < stop) if a["stop"] < a["entry"] else (r["value"] > stop)
            flags += ["risk_widened"] if wider else []
            stop, covered = r["value"], left == 0
        elif r["kind"] == "protection":
            stops.append({k: r[k] for k in ("at_ms", "stop", "qty", "evidence_ref")})
            bad = []
            if r["stop"] is None or r["qty"] is None:
                bad.append("protection_unknown")
            else:
                if abs(r["stop"] - stop) > 1e-9:
                    bad.append("protection_price_mismatch")
                if lost or abs(r["qty"] - left) > 1e-9:
                    bad.append("protection_qty_mismatch")
            flags += bad
            covered = not bad
        elif r["kind"] == "fact":
            facts.append({k: r[k] for k in ("at_ms", "event", "qty", "price", "fee", "manual", "reason", "evidence_ref")})
            if r["event"] == "unconfirmed":
                lost = True
            if r["event"].startswith("fill"):
                if left > 0 and not covered:  # закрытие позиции не отменяет пропущенный стоп
                    flags.append("protection_unconfirmed")
                entered = True
                if r["qty"] is None or r["price"] is None:
                    lost = True
                else:
                    left += r["qty"] if r["event"] == "fill_in" else -r["qty"]
                    if left < -1e-9:
                        lost = True
                    left = 0.0 if abs(left) < 1e-9 else left
                fees.append(r["fee"])
                covered = left == 0 and not lost
            if r["manual"] and r["reason"] is None:
                flags.append("manual_without_reason")
    if lost:
        flags.append("position_unknown")
    if entered and not covered:
        flags.append("protection_unconfirmed")
    if None in fees:
        flags.append("fee_unknown")
    return dict(id=a["id"], n=a["n"], reason=a["reason"], at_ms=a["at_ms"],
                planned={k: a[k] for k in ("entry", "stop", "qty")}, current_stop=stop,
                execution="unknown" if lost or not facts else "recorded" if entered else "no_fill",
                remaining=None if lost or not facts else left, facts=facts, protection=stops, flags=sorted(set(flags)))


def progress(rows):
    """Единица учёта — одна монета в одном срезе. Старые решения видны без выдуманного времени начала."""
    started, decided = {}, set()
    for r in rows:
        if r["kind"] in ("begin", "card"):
            key = (r["snapshot"], r["symbol"])
            if r["kind"] == "begin":
                started.setdefault(key, r["at_ms"])
            else:
                decided.add(key)
    pending = [dict(snapshot=s, symbol=n, at_ms=t) for (s, n), t in started.items()
               if (s, n) not in decided]
    return dict(total=len(decided) + len(pending), decided=len(decided), pending=pending,
                without_begin=len(decided - started.keys()))


def review(rows):
    flags, cards = [], [card_view(r, rows) for r in rows if r["kind"] == "card"]
    snaps = [r for r in rows if r["kind"] == "snapshot"]
    if not any(r["kind"] == "roster" for r in rows):
        flags.append(dict(flag="no_roster", where="журнал"))
    for ros in (r for r in rows if r["kind"] == "roster"):
        own = [s for s in snaps if s["roster"] == ros["id"]]
        if not own:
            flags.append(dict(flag="no_snapshot", where=ros["id"]))
        for s in own:
            names = {c["symbol"] for c in s["candidates"]}
            known = names | set(s["rejected"])
            decided = {r["symbol"] for r in rows if r["kind"] == "card" and r["snapshot"] == s["id"]}
            for flag, lost in (("candidate_lost", set(ros["symbols"]) - known), ("not_in_roster", known - set(ros["symbols"])),
                               ("no_decision", names - decided)):
                flags += [dict(flag=flag, where=f"{s['id']}/{x}") for x in sorted(lost)]
    for c in cards:
        flags += [dict(flag=f, where=c["id"]) for f in c["blocked"] + c["flags"]]
        flags += [dict(flag=f, where=a["id"]) for a in c["attempts"] for f in a["flags"]]
    return dict(cards=cards, flags=flags, events=len(rows), progress=progress(rows))


def clock_text(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%d.%m.%Y %H:%M:%S") + f".{ms % 1000:03d} UTC"


def explain(f):
    if f in TEXT:
        return TEXT[f]
    for end, text in (("_missing", "нет данных"), ("_stale", "данные устарели"), ("_from_future", "данные из будущего"),
                      ("_after_snapshot", "данные поступили после среза"),
                      ("_completeness_unverified", "полнота данных на тот момент не проверена")):
        if f.endswith(end):
            return f"{f[:-len(end)]}: {text}"
    return f


def show(res):
    out = []
    if "progress" in res:
        p = res["progress"]
        out.append(f"Решение записано для {p['decided']} из {p['total']} карточек. Без отметки начала — {p['without_begin']}.")
        for x in p["pending"]:
            out.append(f"Начато без решения · {x['symbol']} · {clock_text(x['at_ms'])} · {x['snapshot']}")
    for c in res["cards"]:
        o = c["original"]
        name = {"idea": "ИДЕЯ", "pass": "ПРОПУСК", "unknown": "НЕ ЗНАЮ"}[o["action"]]
        out += ["", f"=== {c['symbol']} · {name} · {c['id']} · {c['mode']}", "ИСХОДНАЯ МЫСЛЬ",
                f"  решено {clock_text(o['at_ms'])}, записано через {o['recorded_ms'] - o['at_ms']} мс, часы {o['clock']}",
                f"  попала в список: {o['picked_because']}", f"  причина: {o['reason']}"]
        q=c["confirmation"]
        labels={"legacy":"старая запись без отдельной цены", "missing":"неизвестна", "ok":"актуальна",
                "stale":"устарела","unverified":"полнота не проверена", "revoked":"подтверждение отозвано"}
        shown=(str(q["value"])+" · "+q["source"]+" · "+str(q["age_ms"])+" мс · ") if "value" in q else ""
        out.append("  цена при решении · "+shown+labels[q["state"]])
        if o["action"] == "idea":
            intent = {"now": "допуск сейчас при выполнении проверок", "wait": "наблюдение, вход запрещён"}
            out.append("  намерение · " + intent.get(o.get("entry"), "не указано, допуска нет"))
            out.append(f"  сторона {o['side'] or 'НЕ УКАЗАНА'}, стиль {o['style']}")
            for f, label in (("trigger", "условие"), ("cancel", "отмена"), ("target", "цель")):
                out.append(f"  {label}: {o[f]['text'] or '—'} [{o[f]['level'] if o[f]['level'] is not None else 'без числа'}]")
            out.append("  срок: " + (clock_text(o["expires_ms"]) if o["expires_ms"] else "НЕ УКАЗАН"))
        for n, x in o["inputs"].items():
            out.append(f"  {n}: " + ("НЕТ ДАННЫХ" if x["state"] == "missing" else
                       f"{x['value']} · {x['state']} · возраст {x['age_ms']} мс · доступна {clock_text(x['available_ms'])}"))
        out.append(f"  версия: код {o['versions']['app']}, правила {o['versions']['rules']}")
        out.append("  годится для сравнения: " + ("да" if c["usable_now"] else "НЕТ — " + "; ".join(map(explain, c["blocked"]))))
        if c["warnings"]:
            out.append("  оговорки: " + "; ".join(map(explain, c["warnings"])))
        if c["changes"] or c["rechecks"]:
            out.append("ИЗМЕНЕНО ПОЗЖЕ")
            out += [f"  {clock_text(x['at_ms'])} {x['field']} → {x['value']}: {x['reason']}" for x in c["changes"]]
            out += [f"  {clock_text(x['at_ms'])} проверка {x['input']}: {x['verdict']}" for x in c["rechecks"]]
        for a in c["attempts"]:
            out.append(f"ПОПЫТКА {a['n']} · {a['reason']} · план {a['planned']}")
            for x in a["facts"]:
                hand = " · ВРУЧНУЮ: " + (x["reason"] or "без причины") if x["manual"] else ""
                out.append(f"  факт {x['event']} объём {x['qty']} цена {x['price']} [{x['evidence_ref']}]{hand}")
            out += [f"  защита: стоп {x['stop']} объём {x['qty']}" for x in a["protection"]]
            out.append("  остаток: " + ("НЕИЗВЕСТЕН" if a["remaining"] is None else str(a["remaining"])))
            if a["flags"]:
                out.append("  замечания: " + ", ".join(a["flags"]))
        out += [f"МОДЕЛЬ, НЕ ФАКТ · {m['model_ref']}: {m['result']}" for m in c["model"]]
    out += ["", "ПРОВЕРКА ЗАПИСИ"] + ([f"  {f['flag']} · {f['where']}" for f in res["flags"]] or ["  замечаний нет"])
    return "\n".join(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--head")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        res = review(load(a.path, a.head))
    except (ValueError, KeyError, OSError) as e:
        raise SystemExit(f"Восстановление остановлено: {e}")
    print(json.dumps(res, ensure_ascii=False, indent=1) if a.json else show(res))
