# HQ-RISK01-UNAFFECTED-PORTFOLIO · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №250](https://github.com/myenotshop/Crypto/pull/250) `4be2b3e6268b342c9abf188223f4a1ccbc7527f5` · код [836443685360ec8b117ced3b027fd6d6e53b53f4](https://github.com/myenotshop/Crypto/tree/836443685360ec8b117ced3b027fd6d6e53b53f4/tools/enot-eval) · [критерий до опыта 6df65934e7711a81dbc8ba8636e1158bb78578ce](https://github.com/myenotshop/Crypto/commit/6df65934e7711a81dbc8ba8636e1158bb78578ce)

Для Стаса — если неясно, можно ли продать монету, это мешает только тем, кто её купил. У остальных деньги и следующее решение можно посчитать точно. Сейчас отчёт отказывается считать сразу всем. Проверено на учебном примере, код не менялся.

## Ответ

- **Критерий подтвердился.** Во всех 372 случаях, где роль его проходит, у неё один остаток и одно решение.
- **`entry_round` отказывает лишним ролям.** В 213 из этих случаев отчёт дал `possible_sale_before_or_at_decision` и ни одного варианта.
- **Одинакового решения мало.** Владелец спорной монеты может войти в C в обоих случаях, но с остатком 4 или 53.
- **Причина неясности важна.** Пометка `unclear` касается одной монеты. Если нет покрывающей отметки, неясны все позиции, срок продажи которых уже наступил.

## Критерий для одной роли

D — следующее решение, Q — срок продажи позиции. Остаток перед D и решение в D подтверждены, если для **каждой собственной** зарезервированной позиции по сообщениям, полученным строго до D, верно одно из трёх:

1. Q > D;
2. запрет выхода доказан;
3. разрешение доказано, а цена получена раньше D либо к D не получена.

Результат каждой заявки, от которой возвращается резерв, тоже доказан раньше D. Позиция — это снимок и инструмент. Набор собирать по снимкам последовательно, из `decisions` этой роли в `entry_round`.

## Три состояния спорной позиции

A стоит 70 и продаётся по 80, B стоит 40 и продаётся по 50. Счёт 101, комиссия 1 на сторону. Выход B спорный, выход A разрешён. Время в мс от конца первой минуты.

| Время | Событие |
|---:|---|
| 1500 | решения по A и B |
| 61500 | Q, срок обеих продаж |
| 61550 | получены `unclear` по B и отметка. Она доказывает выход A, но не B |
| 61700 | получены обе цены |
| **120600** | **D, заявка C** |

| Роль | B | После первого снимка | Перед C: разрешение | Запрет | Неясно | Критерий |
|---|---|---:|---:|---:|---:|:-:|
| local | куплена | 60 | 109 | 60 | **60 или 109** | нет |
| A | пропущена, было 30 при нужных 41 | 30 | 109 | 109 | **109** | да |
| B | не запрошена | 30 | 109 | 109 | **109** | да |

При неясности `entry_round` отказал всем трём. При разрешении и запрете он дал ровно эти остатки. Перестановка портфелей между ролями результат не меняет.

## Минимальный случай: решение одно, остатки разные

Роль купила только B, затем просит C.

| C с комиссией | Выход B запрещён | Выход B разрешён | Решение |
|---:|---|---|---|
| 56 | 60, вход, остаётся **4** | 109, вход, остаётся **53** | совпало |
| 67 | 60, пропуск | 109, вход, остаётся 42 | разное |
| 110 | 60, пропуск | 109, пропуск | совпало |

Для единственной заявки решение владельца можно подтвердить отдельно: C не дороже нижнего остатка или дороже верхнего. Остаток при этом не подтверждён. Таких случаев 171. Для нескольких заявок в одном снимке это правило не проверялось: лишние деньги могут изменить состав покупок.

## Что следует из данных к моменту D

| Утверждение | Роль проходит критерий | Владелец спорной B |
|---|---|---|
| Свободно перед C | точно | не меньше 60 |
| Решение: заявка или пропуск | точно | только по правилу выше |
| Резерв C вместе с комиссией | точно, если есть заявка | сумма известна, если решение подтверждено |
| Покупка C состоялась, комиссия списана | **нет**, допуск входа доказан только в D+700 | нет |
| Итоговый счёт | **нет**, нужны выход и цена C | нет |

По полной записи задним числом итог роли, прошедшей критерий, одинаков при обоих ответах о B. Для ролей A и B при C=56 это 97 и комиссии 4. Проверено в 192 случаях. В остальных 21 цена B потеряна, и сравнить итог нельзя.

## Границы

| Случай | Результат |
|---|---|
| Нет отметки до срока доказательства | Спорны A и B. Не проходит ни одна из трёх ролей, хотя две из них B не держат. Роль без позиций проходит |
| B исключена из торгов, отметки нет | Наоборот: владелец B точно имеет 60, владельцы A не проходят |
| D = Q−1 мс | Проходят все, `entry_round` даёт варианты |
| Цена A ровно в D | Владельцы A не проходят: 30 или 109, хотя A не спорная |
| Цена A в D+1 | Проходят с остатком 30 |
| Цена B в D+1 | У владельца один остаток 60, но критерий его не пропускает. Он достаточный, не необходимый |
| Цена B потеряна | Роли A и B по-прежнему 109. У владельца 60 или неизвестная сумма |
| Доказательство пришло после D, но в срок | `entry_round` даёт 60 и 30: до доказательства выручку тратить нельзя. Это подтверждённые деньги, а не ответ, была ли продажа |

**Пропуск тоже надо доказывать.** Три снимка: B, затем A, затем C. Роль просила всё. Выход B неясен, поэтому перед A у неё 60 или 109: A либо пропущена, либо куплена. Сказать «A пропущена, её неясность не важна» нельзя. При неясных выходах обеих перед C возможны 38, 60 и 117.

**Не брать пропуск из `shared`.** Вход A отклонён с опозданием: в `entry_round` A сначала занимает деньги, B пропущена, затем резерв вернулся, перед C ровно 101. `shared` и `separate` считают A отклонённой с начала, покупают B и дают 60 или 109. Они помечены `retrospective`.

## Предлагаю

Решение за владельцем блока.

1. Отказывать отдельной роли, а не всему `entry_round`. Тройку целиком оставить неподтверждённой.
2. Проходящей роли показывать остаток и решение. Владельцу — «подтверждено не меньше 60», без общего итога.
3. Проверять каждую собственную позицию, не название спорной монеты.

Приёмка: таблица трёх состояний, случай без отметки, цепочка из трёх снимков и опоздавший отказ входа.

## Проверки и ограничения

- 243 полных прохода от регистрации до `compare`, с `seal_snapshot` сразу после экспорта. 729 случаев «роль в проходе». Два запуска дали одинаковый вывод.
- Отдельный расчёт читает исходные сообщения и функций учёта проекта не вызывает. В 693 случаях он сравнён с проектом, расхождений 0. Ещё 36 — потерянная цена B: ветка разрешения в проекте отказывает, полного сравнения нет.
- При отказе отчёта сравнение шло через `reservations` проекта на тех же данных: выход подставлялся разрешённым и запрещённым. Это опыт снаружи, не штатный режим.
- В первом запуске было 36 расхождений из-за моей сверки: доказательство, пришедшее после D, она считала неясностью навсегда. Сверка исправлена, критерий не менялся.
- Квитанции: время и номер доказательства в `planned_exits` и время цены сходятся с событиями таблицы.
- Прошли 87 штатных тестов в 12 модулях: `test_joint_cash`, `test_exit_eligibility`, `test_entry_reserve`, `test_listing_radar`, `test_snapshot_receipts`, `test_credit_clock`, `test_overlapping_rounds`, `test_entry_eligibility`, `test_reserve_equity`, `test_capital`, `test_joint_capacity`, `test_conditional_facts`. Полный набор не запускался.
- Критерий написан после чтения кода, не вслепую.
- Не проверялись: повторная покупка той же монеты, несколько заявок в последнем снимке, потерянная цена A, просадка, восстановление после перезапуска, связь цен одним сообщением.
- Только синтетика. Вывод об одной роли не переносится на тройку. Остаток подписки отсюда не виден, подтверждения расхода от 90% не было. Не сливать.

<details><summary>Скрипт · SHA-256 83678f3486aca958a081d6189ba41d48cacba5c5825c4051f08c43ddcba25599</summary>

Сохранить как `portfolio.py`. Запуск из `tools/enot-eval` указанной версии, рядом нужна `tools/brain02`: `python3 -I -B /путь/portfolio.py`. Python 3.13.18, около 20–30 секунд на 4 ядрах. `broad` — все допустимые остатки, `strict` — только подтверждённые деньги, `record` — правило проекта.

~~~python
"""One disputed exit, three portfolios: which role is certain at the next attempt. Synthetic only."""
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
WAIT, D1, Q1, D2 = 5000, 1500, 61500, 120600        # ms from the end of minute 1
COST, SELL = {A: 70, B: 40}, {A: 80, B: 50}
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
ev = lambda n, kind, u, at, got: change(n, kind, u, T+at, T+got)

def run(steps, wish, feed, quotes, want):
    """Whole path. Also asks the project's own reservations() for both answers to each open exit."""
    feed = sorted(feed, key=lambda r: r["got_ms"])                      # stable
    cost, sell = {**COST, C: want}, {**SELL, C: want-10}
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+steps[i-1][0], T+d-500, T+d, T+d+5000,
                         rep(RULE, end_ms=T+(d-500)//60000*60000)) for i, (d, _) in enumerate(steps))
    plan = lr.Plan("portfolio", SOURCE, U, ms, True, exit_wait_ms=WAIT)
    key = lr.pin(plan)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids, offers = {}, {}, [], []
        for i, (m, (_, offer)) in enumerate(zip(ms, steps)):
            names, prefix = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= m.at_ms])
            end, tape = m.rule.end_ms, []
            for s in names:
                tape += [trade(1+i, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s),
                         count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            assert tuple(pick["candidates"]) == offer
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar",
                        rejected=pick["rejected"], candidates=[dict(symbol=u, reason="volume", inputs=dict(
                            price=now(cost[u], m.at_ms), oi=now(900, m.at_ms))) for u in offer])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try: db.add(roster); db.add(snap); head = db.export(path)
            finally: db.close()
            heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefix, path, head)
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                              [dict(now(cost[u], m.at_ms), symbol=u) for u in offer], needs=["oi"])
            for role in ROLES:
                ans = {u: decision("now" if u in wish[role]+(C,) else "pass", m.decision_ms, cost[u]) for u in offer}
                trial.run(root/f"ideas-{i}", pin, role, lambda _: ans)
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids += [(m.snapshot, u, u) for u in offer]
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for m, (d, offer) in zip(ms, steps):
            got = {u: quotes.get(u, d+60200) for u in offer}
            fact = dict(snapshot=m.snapshot, through_ms=T+d+60000,
                        prices={u: None if got[u] is None else sell[u] for u in offer},
                        received_ms={u: None if g is None else T+g for u, g in got.items()})
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        branches, real = [], lr.entry.reservations
        def both(requests, sales, sessions, linked):
            open_ = [i for i, s in enumerate(sales) if s["status"] == "unproven"]
            for answer in product(("allowed", "denied"), repeat=len(open_)) if open_ else ():
                alt = [dict(s) for s in sales]
                for i, a in zip(open_, answer):
                    alt[i].update(status=a, permission_ms=alt[i]["at_ms"], permission_index=-1)
                branches.append((answer, real(requests, alt, sessions, linked)))
            return real(requests, sales, sessions, linked)
        lr.entry.reservations = both
        try: report = lr.compare(plan, key, src, scans, rc, done)
        finally: lr.entry.reservations = real
        return feed, report, branches

# ---------- independent side: raw messages only, no project accounting ----------
def state(msgs, u, t, bar):
    """open / barred / unknown for one listing at t, from the given messages."""
    es = {r["seq"]: r for r in msgs if r["kind"] != "mark"}
    if any(r["kind"] == "delist" and r["uid"] == u and r["effective_ms"] <= T+t for r in es.values()): return "barred"
    need = [r["last"] for r in msgs if r["kind"] == "mark" and r["through_ms"] >= T+t]
    if not need or not set(range(1, min(need)+1)) <= set(es): return "unknown"
    mine = {r["kind"] for r in es.values() if r["uid"] == u and r["effective_ms"] <= T+t}
    return "unknown" if "unclear" in mine else "barred" if bar in mine else "open"

def own(steps, wishes, feed, quotes, want):
    """All (free, action, amount, after) at the last attempt. Uses messages received before it only.
    broad: an exit not proven by then may have been either. strict: money needs a received proof.
    record: as broad, but a proof received later within its term means "no money yet" (project rule)."""
    cost, sell = {**COST, C: want}, {**SELL, C: want-10}
    keys = [(i, u) for i, (_, us) in enumerate(steps) for u in us]
    price = {k: quotes.get(k[1], steps[k[0]][0]+60200) for k in keys}
    late = {k for k in keys if state([r for r in feed if r["got_ms"] <= T+steps[k[0]][0]+60000+WAIT],
                                     k[1], steps[k[0]][0]+60000, "stop_exit") != "unknown"}
    out = dict(broad=set(), strict=set(), record=set()); certain = True
    for hyp in product((0, 1), repeat=len(keys)):
        hyp = dict(zip(keys, hyp)); held, unsure, skip = {}, False, False
        for i, (d, us) in enumerate(steps):
            seen = [r for r in feed if r["got_ms"] < T+d]; free = 101
            for (j, u), amount in held.items():
                dj = steps[j][0]; q = dj+60000; p = price[j, u]
                if state(seen, u, dj, "stop") == "barred": continue        # reserve returned
                free -= amount
                if q > d: continue
                st = state(seen, u, q, "stop_exit")
                unsure |= st == "unknown" or (st == "open" and p == d)
                skip |= st == "unknown" and (j, u) in late and hyp[j, u]
                if st == "barred" or (p is not None and p > d): continue
                if (st == "open" and p < d) or ((st == "unknown" or p == d) and hyp[j, u]):
                    free = None if p is None or free is None else free+sell[u]-1
                    if free is None: break
            rows = []
            for u in us:
                if u != C and u not in wishes: continue
                if free is None: rows.append(("?",)*4); continue
                buy = free >= cost[u]+1; f = free
                if buy: held[i, u] = cost[u]+1; free -= cost[u]+1
                rows.append((f, "reserve" if buy else "skip", f-free, free))
            if free is None and i < len(steps)-1: raise ValueError("unsupported")
        out["broad"].add(rows[-1])
        if not skip: out["record"].add(rows[-1])
        if not any(hyp.values()): out["strict"].add(rows[-1])
        certain &= not unsure
    return out, certain, held

def rows_c(e):
    if not e["variants"]: return e["status"]
    out = {r: set() for r in ROLES}
    for v in e["variants"]:
        for r in ROLES:
            x, = [x for x in v["accounts"][r]["decisions"] if x["key"][1] == C]
            out[r].add((x["free_before"], x["action"], x["amount"], x["free"]))
    return out

def settled(e):
    out = {r: set() for r in ROLES}
    for v in e["variants"] or ():
        for r in ROLES:
            s = v["accounts"][r]["settled"]
            out[r].add(s and (s["cash"], s["fees"], tuple(k[1] for k in s["open_keys"])))
    return out

def envelope(r):
    """(before, action) at C in the published retrospective scenarios."""
    out = {x: set() for x in ROLES}
    for w in r.get("conditional_envelope", [r]):
        for mode in ("shared", "separate"):
            for p in w[mode] or ():
                for role, a in zip(ROLES, p["accounts"]):
                    out[role] |= {(l["before"], l["action"]) for l in a["ledger"] if l["key"][1] == C and l["action"] != "exit"}
    return out

def base(d, n, extra):
    """Coverage of both snapshots and of the exit of C, plus the case messages."""
    return [mark(1000, 0, 1000), mark(D1, 0, D1+100)] + extra + [mark(d, n, d+700), mark(d+60000, n, d+60100)]

HOLD, SKIP, NONE, EMPTY = (B,), (A, B), (A,), ()
BOOKS = {"/".join(n for n, _ in b): dict(zip(ROLES, (w for _, w in b))) for b in (
    (("bought", HOLD), ("skipped", SKIP), ("not asked", NONE)),
    (("skipped", SKIP), ("not asked", NONE), ("bought", HOLD)),
    (("not asked", NONE), ("bought", HOLD), ("skipped", SKIP)),
    (("bought", HOLD), ("empty", EMPTY), ("bought", HOLD)))}
STEPS = lambda d: ((D1, (A, B)), (d, (C,)))
E = Q1+50

def cases():
    snap = lambda d: [mark(d-500, 0, d-500)] if d < Q1+600 else []
    P = {A: Q1+200, B: Q1+200}
    say = dict(allowed=(0, [mark(Q1, 0, E)]),
               barred=(1, [ev(1, "stop_exit", B, Q1-100, E), mark(Q1, 1, E)]),
               unclear=(1, [ev(1, "unclear", B, Q1-100, E), mark(Q1, 1, E)]),
               no_mark=(0, []),
               delist_no_mark=(1, [ev(1, "delist", B, Q1-100, E)]))
    for name, (n, x) in say.items():
        yield name, STEPS(D2), base(D2, n, x), P
    n, x = say["unclear"]
    for s in (-1, 0, 1): yield f"unclear, price B at D{s:+}", STEPS(D2), base(D2, n, x), {A: Q1+200, B: D2+s}
    yield "unclear, price B lost", STEPS(D2), base(D2, n, x), {A: Q1+200, B: None}
    for s in (-1, 0, 1): yield f"unclear, price A at D{s:+}", STEPS(D2), base(D2, n, x), {A: D2+s, B: Q1+200}
    for d in (Q1-1, Q1, Q1+1):                       # next attempt around the sale time
        yield f"unclear, D=Q{d-Q1:+}", STEPS(d), base(d, 1, snap(d)+[ev(1, "unclear", B, Q1-100, d+100)]), {A: Q1, B: Q1}
    # Proof still travelling at D, two different endings after it.
    d = Q1+1000
    for name, (n, x) in (("allowed", (0, [mark(Q1, 0, d+100)])), ("barred", (1, [ev(1, "stop_exit", B, Q1-100, d+50), mark(Q1, 1, d+100)]))):
        yield f"pending, later {name}", STEPS(d), base(d, n, snap(d)+x), P
    # Entry of A refused, reserve returned before D.
    yield "entry A refused late, unclear", STEPS(D2), [mark(1000, 0, 1000), ev(1, "stop", A, D1-100, D1+50), mark(D1, 1, D1+100),
        ev(2, "unclear", B, Q1-100, E), mark(Q1, 2, E), mark(D2, 2, D2+700), mark(D2+60000, 2, D2+60100)], P

def chain():
    """B in the first snapshot, A in the second, C in the third. Which exits are unclear or barred."""
    d2, d3 = D2, D2+121000; q2 = d2+60000
    st = ((D1, (B,)), (d2, (A,)), (d3, (C,)))
    for b, a in product(("allowed", "barred", "unclear"), repeat=2):
        kind = dict(barred="stop_exit", unclear="unclear"); f = [mark(1000, 0, 1000), mark(D1, 0, D1+100)]; n = 0
        if b != "allowed": n += 1; f.append(ev(n, kind[b], B, Q1-100, E))
        f += [mark(Q1, n, E), mark(d2, n, d2+100)]
        if a != "allowed": n += 1; f.append(ev(n, kind[a], A, q2-100, q2+50))
        f += [mark(q2, n, q2+50), mark(d3, n, d3+700), mark(d3+60000, n, d3+60100)]
        yield f"chain B {b}, A {a}", st, f, {}

def job(x):
    book, wish, (name, steps, feed, quotes), want = x
    try: feed, r, br = run(steps, wish, feed, quotes, want)
    except ValueError as e: return x, None, str(e), None, None, None
    mine = {role: own(steps, wish[role], feed, quotes, want) for role in ROLES}
    return (x, mine, rows_c(r["entry_round"]), [(a, rows_c(e), settled(e)) for a, e in br], envelope(r),
            dict(status=r["status"], final=settled(r["entry_round"]),
                 exits=[(s["uid"][0], s["status"], s["reason"], s["permission_ms"] and s["permission_ms"]-T, s["permission_index"]) for s in r["planned_exits"]]))

if __name__ == "__main__":
    jobs = [(b, w, c, k) for b, w in BOOKS.items() for c in cases() for k in (55, 66, 109)]
    CH = dict(zip(ROLES, ((B, A), (A,), ())))
    jobs += [("chain B+A/A only/empty", CH, c, k) for c in chain() for k in (25, 55, 66)]
    n = Counter(); bad = []
    with Pool(4) as pool:
        for x, mine, direct, br, env, info in pool.imap(job, jobs):
            book, wish, (name, *_), want = x; n["runs"] += 1
            show = book in (list(BOOKS)[0], list(BOOKS)[3], "chain B+A/A only/empty")
            if mine is None:
                n["raised"] += 1; print(book, "|", name, "| C", want+1, "| RAISED", direct); continue
            refuse = isinstance(direct, str)
            n["entry_round refused, all roles"] += refuse
            if show: print(book, "|", name, "| C", want+1, "|", info["status"], "| entry_round:", direct if refuse else "variants", "|", info["exits"])
            for role in ROLES:
                o, certain, held = mine[role]
                n["role cases"] += 1
                proj = set()
                if refuse:
                    for _, e, _ in br: proj |= e[role] if isinstance(e, dict) else {(e,)}
                else: proj = direct[role]
                target = o["record"]
                lost = any(len(p) == 1 or p[0] == "?" for p in proj | target)
                if not lost:
                    n["compared with project"] += 1
                    if proj != target: bad.append((book, name, want, role, proj, target))
                n["criterion yes"] += certain
                if certain and len(o["broad"]) != 1: bad.append(("CRITERION", book, name, want, role))
                n["criterion yes although report refused"] += certain and refuse
                n["criterion no, still one state"] += (not certain) and len(o["broad"]) == 1
                same = len({p[1] for p in o["broad"]}) == 1 and len(o["broad"]) > 1
                n["criterion no, same action, different balances"] += same
                if certain and refuse and not lost:
                    ends = set().union(*(s[role] for _, _, s in br)); n["certain: one final account in both answers"] += len(ends) == 1
                if show:
                    print(f"   {role:5} {'YES' if certain else 'no ':3} at C {sorted(o['broad'], key=str)}"
                          + ("" if o['strict'] == o['broad'] else f" strict {sorted(o['strict'])}")
                          + f" | retrospective {sorted(env[role])}"
                          + (f" | final {info['final'][role]}" if not refuse else f" | finals {[s[role] for _, _, s in br]}"))
    print(json.dumps(n, indent=1)); print("MISMATCHES", len(bad), *bad[:20], sep="\n")
~~~

</details>
