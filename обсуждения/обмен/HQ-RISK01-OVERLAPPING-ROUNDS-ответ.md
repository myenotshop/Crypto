# HQ-RISK01-OVERLAPPING-ROUNDS · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №240](https://github.com/myenotshop/Crypto/pull/240) `e73dc565c2da7edbda358d5f185ec11f016b9aef` · код [8342448b22795193499e729ab5ef780f80666006](https://github.com/myenotshop/Crypto/tree/8342448b22795193499e729ab5ef780f80666006/tools/enot-eval) · [критерий до опыта e1de1b35475016e0aac26588a3e344d651c0f8a4](https://github.com/myenotshop/Crypto/commit/e1de1b35475016e0aac26588a3e344d651c0f8a4)

## Ответ

**Да, достижим, и с новой минутой.** Полный проход принимает второй снимок, пока резерв за вход первого ещё не разрешён. Повторять ту же минуту M1 не нужно.

При позднем отказе по первой покупке отчёт покупает второй инструмент на ещё не освобождённые деньги: итог 89 вместо 101. Статус при этом `complete`, а `entry_round` отвечает `multiple_snapshots` без вариантов.

## Минимальный пример

Счёт 101, вход 90, комиссия 1 на сторону. В каждом снимке один кандидат. Время в мс от конца первой минуты.

| Время | Событие |
|---:|---|
| 0 | Закрыта первая минута |
| 1000 | Первый снимок: A прошёл, B отсеян по объёму |
| **1500** | **D1, попытка A** |
| 60000 | Закрыта вторая минута |
| 60200 | Второй снимок: B прошёл, A отсеян |
| **60700** | **D2, попытка B** |
| **61000** | **G, получены запрет A и отметка полноты по D1** |
| 61499 | Последний допустимый срок доказательства по A |
| 61700 | Могла бы пройти первая продажа |

| A запрещён | Отчёт | Независимый расчёт |
|---|---|---|
| D1, A | отказ, комиссия 0 | отложен 91, 101 → 10 |
| **D2, B** | **покупка, 101 → 10, комиссия 1** | **пропуск, свободно 10** |
| G, A | не показано | возврат 91, 10 → 101, комиссия 0 |
| 120900, B | продажа по 80, 10 → 89, комиссия 1 | нет позиции |
| **Итог** | **89, комиссии 2** | **101, комиссии 0** |

Если A разрешён, в D2 обе стороны пропускают B, итог 109, комиссии 2.

## Граница по времени отказа

| G | Отчёт | Независимый расчёт |
|---|---|---|
| D2 − 1 | 89 | 89, совпало |
| D2, сначала отказ | 89 | 89, совпало |
| D2, сначала попытка B | 89 | **101** |
| D2 + 1 | 89 | **101** |

При равенстве времён отчёт даёт только один порядок и не помечает это.

## Точное ограничение

**Перекрытие возможно при D1 < D2 < G ≤ D1 + 59999.** Срок доказательства в коде строго меньше D1+60000.

| D2 − D1, мс | Результат при G = D1+59999 |
|---:|---|
| 59998 | Последнее строгое перекрытие, 89 против 101 |
| 59999 | Только равенство времён, порядок неизвестен |
| **60000** | **Перекрытия нет, 89 и 89. Ближайший контроль** |

Насколько близко может стоять новая минута, решают сроки свежести:

- **M1 до 5000 мс, цена до 2000 мс:** наименьшее расстояние между решениями 53000 мс. Ещё 1 мс к возрасту минуты или цены даёт отказ.
- **M1 до 60000 мс:** прошло и расстояние 1 мс, на стыке минут.

**Повтор той же минуты тоже принимается.** Решения через 1000 мс дали те же 89 против 101. Это второй снимок без новых данных M1. Требования к новизне минуты в коде нет, если лента совпадает.

## Контроль

| Случай | Результат |
|---|---|
| Счёт 182, A запрещён | B куплена в обоих расчётах, итог 170, комиссии 2. Но после D2 отчёт показывает свободными 91, а свободно 0 |
| Счёт 182, A разрешён | Совпало, 178, комиссии 4 |
| Три роли, общий и раздельный порядок | Одинаковые проводки во всех случаях |
| Доказательство пришло после срока | `unproven_entry`, две ветки: 109 и 89. Причинного итога 101 среди них нет |
| Срок равен D1+60000 | Отказ `Bad listing schedule` |
| Снимки в обратном порядке | Отказ, окна должны идти подряд |
| Второе окно открыто раньше D1 | Отказ, окна пересекаются |
| Пропущен номер сделки между минутами | Отказ `Missing trade between complete minutes` |
| Сделка первой минуты изменена во втором снимке | Отказ `Reused trade sequence` |

Все ожидания критерия подтвердились.

## Предлагаю

Код не менялся, решение за владельцем блока.

1. Вести один резерв на роль через все снимки. В каждом решении вычитать все покупки без полученного ответа.
2. Возвращать деньги только в момент получения отказа. Пропущенную B задним числом не покупать.
3. При равенстве G и D2 хранить оба порядка.
4. До этого при нескольких снимках и отказе с G ≥ D2 не показывать денежный итог как доступный в момент решения. Пометка «восстановлено позже» остаётся верной.
5. Отдельно решить, нужен ли запрет второго снимка на той же минуте.

Приёмка: четыре строки границы, расстояние 60000, счёт 182, доказательство после срока.

## Проверки и ограничения

- 23 прогона полного пути `before → freeze → release_next → compare` и 7 ожидаемых отказов. Два запуска дали одинаковый вывод.
- Независимый расчёт не использует функции проекта. Сравнивались свободная сумма до и после решения по B, итог и комиссии.
- Штатные тесты: прошли 69 в восьми модулях: `test_entry_reserve`, `test_reserve_equity`, `test_entry_eligibility`, `test_exit_eligibility`, `test_listing_radar`, `test_radar_window`, `test_m1_turnover`, `test_capital`. Полный набор не запускался.
- Критерий написан после чтения кода, не вслепую.
- Только синтетика. Частоту таких задержек на рынке опыт не измеряет. Цены сделок в ленте M1 условные и не связаны с ценой входа, как и в штатных примерах.
- Роли отвечают одинаково. Два снимка, по одной покупке. Три снимка, повторный вход в тот же инструмент и кривая капитала не проверялись.
- Доказательство по самой B приходит ещё позже, в 61400. Её собственный резерв здесь не разбирался, запрет B не проверялся.
- Начальная сумма 182 подменена в памяти. Файлы проекта не менялись.
- Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 6be4019736958830f7257b1cf9b41b08b49e1ab3aeb2ffefa5b361dcd0e7c9b6</summary>

Сохранить как `rounds.py`. Запуск из `tools/enot-eval` указанной версии, рядом нужна `tools/brain02`: `python3 -I -B /путь/rounds.py`. Python 3.13.18, около 10 секунд.

~~~python
"""Two registered snapshots before the first entry is resolved. Synthetic only."""
import sys
from dataclasses import replace as rep
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0, ".")
import linked, listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import A, B, SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

SELL = {A: 100, B: 80}
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)

def world(at1=1000, d1=1500, at2=60200, d2=60700, e2=60000, g=61000, deny=True, cash=101,
          due1=None, age=5000, seq2=2, alter=False, vol2=(80, 110), flip=False, open2=None):
    """All clocks are relative to T, the end of the first minute."""
    D = [T+d1, T+d2]; G = T+g; n = int(deny)
    ms = tuple(lr.Moment(s, o, T+a, d, u, rep(RULE, end_ms=T+e, max_age_ms=age))
               for s, o, a, d, u, e in (
        ("r0:snap", T-10000, at1, D[0], D[0]+59999 if due1 is None else T+due1, 0),
        ("r1:snap", D[0] if open2 is None else T+open2, at2, D[1], D[1]+5000, e2)))
    plan = lr.Plan("rounds", SOURCE, (A, B), ms[::-1] if flip else ms, True, exit_wait_ms=5000)
    key = lr.pin(plan)
    mark = lambda w, last, got: dict(kind="mark", source=SOURCE, through_ms=w, last=last, got_ms=got)
    feed = [mark(T+at1, 0, T+at1)] + ([change(1, "stop", A, D[0], G)] if deny else [])
    feed += [mark(D[0], n, G), mark(D[1], n, max(G, D[1]+700))]
    feed += [mark(d+60000, n, d+60100) for d in D]
    feed.sort(key=lambda r: r["got_ms"])
    same = e2 == 0
    vols = [(100, 100)]*2 if same else [(100, 80), vol2]
    with TemporaryDirectory() as tmp, patch.object(linked, "INITIAL", cash):
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, m in enumerate(ms):
            names, heads[m.snapshot] = lr.before(plan, key, m.snapshot,
                                                 [r for r in feed if r["got_ms"] <= m.at_ms])
            tape = []
            for s, v in zip((A, B), vols[i]):
                end = m.rule.end_ms
                tape += [trade(1 if same or not i else seq2, end-1, 1, v, end, rule=m.rule, symbol=s),
                         dict(count(1, rule=m.rule, symbol=s), got_ms=end)]
                if i and alter:                      # boundary witness of minute 1, changed
                    tape.append(trade(1, T-1, 1, 7, T, rule=m.rule, symbol=s))
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"],
                        source="synthetic-radar", rejected=pick["rejected"],
                        candidates=[dict(symbol=s, reason="volume", inputs=dict(
                            price=now(90, m.at_ms), oi=now(900, m.at_ms))) for s in pick["candidates"]])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try:
                db.add(roster); db.add(snap); head = db.export(path)
            finally:
                db.close()
            quotes = [dict(now(90, m.at_ms), symbol=s) for s in pick["candidates"]]
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, D[i],
                              dict.fromkeys(ROLES, "test"), quotes, needs=["oi"])
            for role in ROLES:
                trial.run(root/f"ideas-{i}", pin, role, lambda _: {
                    s: decision("now" if s == (A, B)[i] else "pass", D[i], 90) for s in pick["candidates"]})
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids += [(m.snapshot, s, f"{i}{s}") for s in pick["candidates"]]
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc = lr.freeze(plan, key, src, scans, ids)
        done = []
        for m in ms:
            q = m.decision_ms+60000
            own = [s for sid, s, _ in ids if sid == m.snapshot]
            fact = dict(snapshot=m.snapshot, through_ms=q, prices={s: SELL[s] for s in own},
                        received_ms=dict.fromkeys(own, q+200))
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        return lr.compare(plan, key, src, scans, rc, done)

def books(r):
    """Postings of the report. All roles and both orders must agree."""
    out = []
    for w in r.get("conditional_envelope") or [r]:
        got = {(tuple((x["at_ms"]-T, x["action"], x["key"][1][5], x["before"], x["after"], x["fee"])
                      for x in a["ledger"]), a["cash"], a["fees"])
               for mode in ("shared", "separate") for v in w[mode] for a in v["accounts"]}
        assert len(got) == 1, got
        out.append(got.pop())
    return out

def causal(deny, d1, d2, g, cash, answer_first):
    """No project code. Money for A stays reserved until its answer arrives."""
    todo = [(d1, 1, "try", "A"), (d2, 1, "try", "B"), (g, 0 if answer_first else 2, "answer", "A"),
            (d1+60200, 0, "sell", "A"), (d2+60200, 0, "sell", "B")]
    free, reserved, fees, held, log = cash, 0, 0, set(), []
    for t, _, what, s in sorted(todo):
        was = free
        if what == "try":
            if free < 91:
                log.append((t, "skip", s, was, free, 0)); continue
            free -= 91
            if s == "A":
                reserved = 91
                log.append((t, "reserve", s, was, free, 0))
            else:
                held.add(s); fees += 1; log.append((t, "enter", s, was, free, 1))
        elif what == "answer":
            if deny:
                free += reserved; log.append((t, "release", s, was, free, 0))
            else:
                held.add(s); fees += 1; log.append((t, "confirm", s, was, free, 1))
            reserved = 0
        elif s in held:
            free += {"A": 100, "B": 80}[s]-1; fees += 1
            log.append((t, "exit", s, was, free, 1))
    return tuple(log), free, fees

def at(row, d2):
    """B's posting at the second decision, whichever engine produced it."""
    return next(x for x in row[0] if x[0] == d2 and x[2] == "B" and x[1] in ("skip", "enter"))

def show(title, **kw):
    a = dict(d1=1500, d2=60700, g=61000, deny=True, cash=101); a.update({k: v for k, v in kw.items() if k in a})
    r = world(**kw)
    print(f"\n{title} | {r['status']} | entry_round={r['entry_round']['status']} | "
          f"proofs={[x['proof_ms'] and x['proof_ms']-T for x in r['attempts']]} "
          f"minutes={[(c['selection']['rule']['end_ms']-T) for c in r['coverage']]}")
    for b in books(r):
        print("  report", b)
    for first in ([True, False] if a["g"] == a["d2"] else [True]):
        c = causal(a["deny"], a["d1"], a["d2"], a["g"], a["cash"], first)
        print("  causal", c, "SAME" if any((at(b, a["d2"]), *b[1:]) == (at(c, a["d2"]), *c[1:])
                                             for b in books(r)) else "DIFFERENT")

def refuse(title, **kw):
    try:
        world(**kw)
    except ValueError as e:
        print("refused:", title, "|", e)
    else:
        print("ACCEPTED:", title)

if __name__ == "__main__":
    for deny in (False, True):
        for g in (60699, 60700, 60701, 61000):
            show(f"deny={deny} G=D2{g-60700:+d}", deny=deny, g=g)
        show(f"cash 182 deny={deny}", deny=deny, cash=182)
        for gap in (59998, 59999, 60000):
            show(f"D2=D1+{gap} G=D1+59999 deny={deny}", deny=deny, at2=1000+gap, d2=1500+gap, g=61499)
        show(f"same minute deny={deny}", deny=deny, e2=0, at2=2000, d2=2500, g=3000)
        show(f"fresh limits, closest new minute deny={deny}", deny=deny, at1=5000, d1=7000, at2=60000, d2=60000, g=60001)
        show(f"age 60000, 1 ms apart deny={deny}", deny=deny, age=60000, at1=59998, d1=59999, at2=60000, d2=60000, g=60001)
    show("proof after its deadline", due1=60900, g=61000)
    refuse("due D1+60000", due1=61500)
    refuse("snapshots reversed", flip=True)
    refuse("second window opens before D1", open2=1499)
    refuse("missing trade between minutes", seq2=3)
    refuse("minute 1 trade changed later", alter=True)
    refuse("closest new minute, one ms later", at1=5001, d1=7000, at2=60000, d2=60000, g=60001)
    refuse("price one ms older", at1=5000, d1=7001, at2=60000, d2=60000, g=60001)
~~~

</details>

Код проекта, main и настройки не менялись. Не сливать.
