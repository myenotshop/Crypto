# HQ-RISK01-MULTIPLE-SALE-CREDITS · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №248](https://github.com/myenotshop/Crypto/pull/248) `db88cbb6e8b538a89c336a926703088f37b86931` · код [60d7b5493a861e2fd058446de2509b7488657d83](https://github.com/myenotshop/Crypto/tree/60d7b5493a861e2fd058446de2509b7488657d83/tools/enot-eval) · [критерий до опыта 4ee56a73c70a4a1f8b6310852ceaa67fa3e01696](https://github.com/myenotshop/Crypto/commit/4ee56a73c70a4a1f8b6310852ceaa67fa3e01696)

Для Стаса — когда две продажи приходят одновременно со следующей заявкой, каждый участник получает выручку только за то, что сам купил. Деньги, комиссии и решения сошлись с отдельным расчётом. Открыто одно: если обе цены пришли одним сообщением, отчёт показывает и невозможные варианты. Проверено на учебном примере.

## Ответ

- **При независимых ценах `entry_round` верен.** Множество совместных троек совпало с отдельным расчётом во всех 222 проходах, где он дал варианты. Лишних и потерянных троек нет.
- **При ценах одного сообщения он даёт лишнее.** Вместо двух троек показывает четыре. Причина: в данных о цене есть только `received_ms`, указать общее сообщение негде.
- **Общее подтверждение выхода учтено правильно:** либо обе продажи, либо ни одной.

## Минимальный пример

Два снимка. В первом A и B по 40, продажи по 50 и 45. Во втором C, нужно 67 вместе с комиссией. Счёт 101, комиссия 1 на сторону. local купил A и B, роль A только A, роль B только B. Время в мс от конца первой минуты.

| Время | Событие |
|---:|---|
| 1500 | покупки A и B |
| 61500 | срок обеих продаж |
| 61550 | выход разрешён для обеих |
| **61600** | **цена A, цена B и заявка C** |

Остаток перед C, ✓ вход, – пропуск:

| До C пришли | local | роль A | роль B | Независимые цены | Одно сообщение |
|---|---:|---:|---:|:-:|:-:|
| ничего | 19 – | 60 – | 60 – | да | да |
| только A | 68 ✓ | 109 ✓ | 60 – | да | **нет** |
| только B | 63 – | 60 – | 104 ✓ | да | **нет** |
| обе | 112 ✓ | 109 ✓ | 104 ✓ | да | да |

Допустимы 4 тройки, а не 16 сочетаний остатков по ролям. `entry_round` показывает все четыре строки в обоих случаях.

Итоговые деньги и комиссии в тех же строках:

| До C пришли | local | роль A | роль B |
|---|---|---|---|
| ничего | 112, 4 | 109, 2 | 104, 2 |
| только A | 100, 6 | 97, 4 | 104, 2 |
| только B | 112, 4 | 109, 2 | 92, 4 |
| обе | 100, 6 | 97, 4 | 92, 4 |

## Что допустимо при разных источниках

«Ничего», «A», «B», «обе» — строки таблицы выше. При независимых ценах `entry_round` совпал везде.

| Что приходит вместе с C | Независимые цены | Цены одним сообщением |
|---|---|---|
| Обе цены, выход уже разрешён | ничего, A, B, обе | ничего, обе |
| Одно разрешение на обе, цены уже есть | ничего, обе | то же |
| Одно разрешение и обе цены | ничего, A, B, обе | ничего, обе |
| Два разрешения по порядку A, B, цены уже есть | ничего, A, обе | то же |
| Два разрешения по порядку и обе цены | ничего, A, B, обе | ничего, A, обе |
| A разрешена раньше, разрешение B и обе цены | ничего, A, B, обе | ничего, A, обе |

Три последние строки возможны только при разных снимках: у одного снимка срок продажи общий.

## Контроли

**Сдвиг цены**, выход уже разрешён:

| Цена A | Цена B | Допустимо |
|---:|---:|---|
| −1 мс | 0 | A, обе |
| +1 мс | 0 | ничего, B |
| 0 | −1 мс | B, обе |
| 0 | +1 мс | ничего, A |
| −1 мс | +1 мс | A |
| +1 мс | −1 мс | B |

Обе цены или общее разрешение на 1 мс раньше дают «обе», на 1 мс позже — «ничего».

**Запрет выхода по B.** Выручка B не приходит никому. У local и роли B позиция остаётся открытой. У роли B 60 и одна комиссия, роль A не затронута. Допустимы только «ничего» и «A». Запрет по A симметричен. Если запрет и разрешение второй продажи доказаны одним сообщением в момент C, результат тот же.

**Неясный статус выхода B.** `entry_round` отказывает целиком, `possible_sale_before_or_at_decision`. Вариантов нет ни у кого, даже у роли A, которая B не покупала. Это осторожно, но не выборочно.

**Нехватка денег.** B стоит 65. local просит обе, получает только A. Роль A берёт B, роль B берёт A. Когда приходит продажа B, остаток local не меняется: 60. Выручка идёт за фактической покупкой, а не за желанием.

**Проверка самой проверки.** Две намеренные поломки в памяти на случае «обе цены вместе с C». Склейка цен дала ровно набор одного сообщения, начисление выручки роли без покупки дало расхождение. Сравнение обе заметило.

## Насколько это важно

- Лишние тройки при ценах одного сообщения были бы в 36 проходах из 222. В 28 из них появляется и невозможная тройка решений, например «local и A входят, B пропускает».
- `shared` расходится с расчётом в 18 проходах: при общем разрешении и при двух разрешениях по порядку, когда цены уже есть. Там он показывает 4 тройки вместо 2 или 3. `separate` расходится в 126. Оба помечены `retrospective`, опираться на них нельзя.

## Предлагаю

Код не менялся, решение за владельцем блока.

1. Добавить к цене необязательный номер сообщения. Цены с одним номером при равенстве времени принимать только вместе. Без номера оставить нынешний перебор.
2. Связывать **получение цен**, а не готовые зачисления. Если разрешения идут по порядку, тройка «A» остаётся возможной и при одном сообщении с ценами.
3. До этого считать варианты `entry_round` внешней границей. Вывод, верный во всех вариантах, верен и для одного сообщения. Утверждать, что каждый вариант достижим, можно только при независимых ценах.

Приёмка: шесть строк источников для обоих видов цен и таблица сдвигов.

## Проверки и ограничения

- 234 полных прохода от регистрации до `compare`: два расположения, два портфеля, цены C с комиссией 61, 67 и 108. В 222 есть варианты, 12 отказов относятся к неясному статусу. Два запуска дали одинаковый вывод.
- Сравнивались тройки целиком: остаток перед C, решение, итоговые деньги, комиссии, открытые позиции. Отдельный расчёт читает сообщения сам, функции проекта не вызывает.
- Штатные тесты: прошли 77 в десяти модулях, `test_joint_cash`, `test_overlapping_rounds`, `test_credit_clock`, `test_entry_reserve`, `test_exit_eligibility`, `test_listing_radar`, `test_entry_eligibility`, `test_reserve_equity`, `test_capital`, `test_joint_capacity`. Полный набор не запускался.
- Критерий написан после чтения кода и ответа №245, не вслепую. Ожидания подтвердились.
- «Одно сообщение с ценами» — предположение отдельного расчёта. Формат данных такого случая не описывает.
- `exit_wait_ms` = 65000. При коротком ожидании поздние разрешения были бы просрочены.
- Не проверялись: три и более продаж, возврат резерва в ту же миллисекунду, совпадение продаж с двумя разными заявками, восстановление после перезапуска, кривая капитала.
- Только синтетика. Частоту совпадений на рынке опыт не измеряет.
- Файлы проекта не менялись. Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 7408afc9e03454489fcc4da77193454135f4b5acd7e6259815b8e023b62db3c9</summary>

Сохранить как `sales.py`. Запуск из `tools/enot-eval` указанной версии, рядом нужна `tools/brain02`: `python3 -I -B /путь/sales.py`. Python 3.13.18, около 20 секунд на 4 ядрах. В выводе `two` — разные снимки, `one` — общий, `mixed` и `short` — портфели.

~~~python
"""Two sales reach the next attempt C, three roles hold different units. Synthetic only."""
import sys
from collections import Counter
from dataclasses import replace as rep
from itertools import product
from multiprocessing import Pool
from pathlib import Path
from tempfile import TemporaryDirectory
import json
sys.path.insert(0, ".")
import listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C = "AAA#1", "BBB#1", "CCC#1"
WAIT = 65000
# layout: decision times and the units offered at each, relative to T
LAY = dict(two=((1500, (A,)), (60700, (B,)), (121000, (C,))),
           one=((1500, (A, B)), (61600, (C,))))
# portfolio: price of B, sale of B, wishes per role
BOOK = dict(mixed=(40, 45, dict(local=(A, B), A=(A,), B=(B,))),
            short=(65, 70, dict(local=(A, B), A=(B,), B=(A,))))
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
due = lambda lay: {u: d+60000 for d, us in LAY[lay] for u in us}

def run(lay, book, special, quotes, want, stops=0):
    """Whole path: registration, scans, decisions, freeze, outcomes, comparison."""
    steps = LAY[lay]; d3 = steps[-1][0]
    feed = [mark(d-500, 0, d-500) for d, _ in steps[:-1]] + [mark(d, 0, d+100) for d, _ in steps[:-1]]
    feed += special + [mark(d3, stops, d3+700), mark(d3+60000, stops, d3+60100)]
    feed.sort(key=lambda r: r["got_ms"])                               # stable
    pb, sb, wish = BOOK[book]
    cost, sell = {A: 40, B: pb, C: want}, {A: 50, B: sb, C: want-10}
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+steps[i-1][0], T+d-500, T+d,
                         T+d+5000, rep(RULE, end_ms=T+d//60000*60000)) for i, (d, _) in enumerate(steps))
    plan = lr.Plan("sales", SOURCE, U, ms, True, exit_wait_ms=WAIT)
    key = lr.pin(plan)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, (m, (_, offer)) in enumerate(zip(ms, steps)):
            names, heads[m.snapshot] = lr.before(plan, key, m.snapshot,
                                                 [r for r in feed if r["got_ms"] <= m.at_ms])
            end, tape = m.rule.end_ms, []
            for s in names:
                tape += [trade(1+(end-T)//60000, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s),
                         count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            assert tuple(pick["candidates"]) == offer
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"],
                        source="synthetic-radar", rejected=pick["rejected"],
                        candidates=[dict(symbol=u, reason="volume", inputs=dict(
                            price=now(cost[u], m.at_ms), oi=now(900, m.at_ms))) for u in offer])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try:
                db.add(roster); db.add(snap); head = db.export(path)
            finally:
                db.close()
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms,
                              dict.fromkeys(ROLES, "test"),
                              [dict(now(cost[u], m.at_ms), symbol=u) for u in offer], needs=["oi"])
            for role in ROLES:
                ans = {u: decision("now" if u in wish[role]+(C,) else "pass", m.decision_ms, cost[u])
                       for u in offer}
                trial.run(root/f"ideas-{i}", pin, role, lambda _: ans)
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids += [(m.snapshot, u, u) for u in offer]
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for m, (d, offer) in zip(ms, steps):
            q = d+60000
            fact = dict(snapshot=m.snapshot, through_ms=T+q, prices={u: sell[u] for u in offer},
                        received_ms={u: T+quotes.get(u, q+200) for u in offer})
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        return feed, lr.compare(plan, key, src, scans, rc, done)

def own(lay, book, feed, quotes, want):
    """Independent ledger from raw messages. Returns {independent: triples, same: triples}."""
    d3 = LAY[lay][-1][0]; at = due(lay); pb, sb, wish = BOOK[book]
    cost, sell = {A: 40, B: pb, C: want}, {A: 50, B: sb, C: want-10}
    def exit_state(prefix, u):
        need = [r["last"] for r in prefix if r["kind"] == "mark" and r["through_ms"] >= T+at[u]]
        ev = {r["seq"]: r for r in prefix if r["kind"] != "mark"}
        if not need or not set(range(1, min(need)+1)) <= set(ev):
            return "unknown"
        barred = any(r["uid"] == u and r["effective_ms"] <= T+at[u] for r in ev.values())
        return "barred" if barred else "open"
    lo = sum(r["got_ms"] < T+d3 for r in feed); hi = sum(r["got_ms"] <= T+d3 for r in feed)
    seen = {u: sorted({quotes[u] < d3, quotes[u] <= d3}) for u in (A, B)}
    out = dict(independent=set(), same=set())
    for k, pa, pb_ in product(range(lo, hi+1), seen[A], seen[B]):
        paid = {u for u, p in ((A, pa), (B, pb_)) if p and exit_state(feed[:k], u) == "open"}
        triple = []
        for role in ROLES:
            cash, held, fees = 101, [], 0
            for u in (A, B):                                 # equal OI, so by name
                if u in wish[role] and cash >= cost[u]+1:
                    cash -= cost[u]+1; fees += 1; held.append(u)
            for u in [u for u in held if u in paid]:
                cash += sell[u]-1; fees += 1; held.remove(u)
            free = cash; buy = free >= want+1
            if buy:
                cash -= want+1; fees += 1; held.append(C)
            for u in list(held):                             # everything allowed settles later
                if u == C or exit_state(feed, u) == "open":
                    cash += sell[u]-1; fees += 1; held.remove(u)
            triple.append((free, "enter" if buy else "skip", cash, fees, tuple(held)))
        out["independent"].add(tuple(triple))
        if quotes[A] != quotes[B] or pa == pb_:
            out["same"].add(tuple(triple))
    return out

def causal(r):
    """Joint triples of entry_round, or the refusal text. Also checks who was credited."""
    e = r["entry_round"]
    if not e["variants"]:
        return e["status"], 0
    out = set()
    for v in e["variants"]:
        t = []
        for role in ROLES:
            a = v["accounts"][role]; s = a["settled"]
            x, = [d for d in a["decisions"] if d["key"][1] == C]
            bought = {d["key"] for d in a["decisions"] if d["action"] == "reserve"}
            assert {l["key"] for l in s["ledger"] if l["action"] == "exit"} <= bought
            assert sum(l["fee"] for l in s["ledger"]) == s["fees"]
            t.append((x["free_before"], "enter" if x["action"] == "reserve" else "skip",
                      s["cash"], s["fees"], tuple(k[1] for k in s["open_keys"])))
        out.add(tuple(t))
    return out, len(e["variants"])

def retro(r, mode):
    out = set()
    for p in r[mode] or ():
        t = []
        for a in p["accounts"]:
            x, = [l for l in a["ledger"] if l["key"][1] == C and l["action"] != "exit"]
            t.append((x["before"], x["action"]))
        out.add(tuple(t))
    return out

def cases(lay):
    d = LAY[lay][-1][0]; q = due(lay); last = max(q[A], q[B])
    e = last+50                                     # after both sales are due, before C
    ok = [mark(last, 0, e)]
    P = lambda a, b: {A: a, B: b}
    yield "prices tie", ok, P(d, d), 0
    yield "one proof, prices known", [mark(last, 0, d)], P(e, e+1), 0
    yield "one proof and prices tie", [mark(last, 0, d)], P(d, d), 0
    for s in (-1, 1):
        yield f"price A {s:+}", ok, P(d+s, d), 0
        yield f"price B {s:+}", ok, P(d, d+s), 0
        yield f"both prices {s:+}", ok, P(d+s, d+s), 0
        yield f"one proof {s:+}", [mark(last, 0, d+s)], P(e, e+1), 0
    yield "A -1, B +1", ok, P(d-1, d+1), 0
    yield "A +1, B -1", ok, P(d+1, d-1), 0
    for u in (A, B):
        bar = change(1, "stop_exit", u, T+q[u]-100, T+e)
        yield f"exit {u[0]} barred, prices tie", [bar, mark(last, 1, e)], P(d, d), 1
        yield f"exit {u[0]} barred, proof tie", [dict(bar, got_ms=T+d), mark(last, 1, d)], P(e, e+1), 1
    if lay == "two":
        two = [mark(q[A], 0, d), mark(q[B], 0, d)]
        yield "two proofs in order", two, P(e, e+1), 0
        yield "two proofs, prices tie", two, P(d, d), 0
        yield "proof A early, B tie, prices tie", [mark(q[A], 0, q[A]+50), mark(q[B], 0, d)], P(d, d), 0
    yield "exit B unclear", [change(1, "unclear", B, T+q[B]-100, T+e), mark(last, 1, e)], P(d, d), 1

def job(x):
    lay, book, (name, special, quotes, stops), want = x
    feed, r = run(lay, book, special, quotes, want, stops)
    got, n = causal(r)
    return lay, book, name, want+1, own(lay, book, feed, quotes, want), got, n, retro(r, "shared"), retro(r, "separate"), r["status"]

if __name__ == "__main__":
    jobs = [(l, b, c, w) for l in LAY for b in BOOK for c in cases(l) for w in (60, 66, 107)]
    brief = lambda s: sorted(tuple((x[0], x[1][0]) for x in t) for t in s)
    tally = Counter()
    with Pool(4) as pool:
        for lay, book, name, need, want, got, n, sh, se, st in pool.imap(job, jobs):
            tally["runs"] += 1
            head = f"{lay} {book} | {name} | C={need} | {st}"
            if isinstance(got, str):
                tally["refused"] += 1
                print(head, "| REFUSED", got); continue
            free = want["independent"]
            verdict = "equal" if got == free else f"DIFF extra {brief(got-free)} lost {brief(free-got)}"
            tally[verdict[:5].strip()] += 1
            tally["variants"] += n; tally["triples"] += len(free)
            marg = set(product(*({t[i] for t in free} for i in range(3))))
            tally["product of roles"] += len(marg)
            extra = got-want["same"]
            acts = lambda s: {tuple(x[1] for x in t) for t in s}
            if extra:
                tally["runs with triples impossible for one price message"] += 1
                tally["... of them with an impossible decision triple"] += bool(acts(got)-acts(want["same"]))
            flat = {tuple(x[:2] for x in t) for t in free}
            tally["shared differs"] += sh != flat; tally["separate differs"] += se != flat
            print(head, "|", verdict, brief(got), "| same message:", brief(want["same"]),
                  "| shared", len(sh), len(sh-flat), len(flat-sh), "separate", len(se), len(se-flat), len(flat-se))
            if (lay, name, need) == ("two", "prices tie", 67) or "barred" in name and need == 61 and lay == "two":
                print("   full", *sorted(got), sep="\n   ")
    print(json.dumps(tally, indent=1))
~~~

</details>
