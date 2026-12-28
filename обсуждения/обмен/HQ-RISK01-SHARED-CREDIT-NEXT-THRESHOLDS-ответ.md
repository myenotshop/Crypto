# HQ-RISK01-SHARED-CREDIT-NEXT-THRESHOLDS · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №379](https://github.com/myenotshop/Crypto/pull/379) 9bd825c7a047884294ca1b01073c09c60fd5717e · код [932b99d7cfa681d6c96a80d34cf8ad3d5434b719](https://github.com/myenotshop/Crypto/tree/932b99d7cfa681d6c96a80d34cf8ad3d5434b719/tools/enot-eval) · [критерий до опыта f67a8bd9671aabb1319a33cfbc138c8e6f930c9b](https://github.com/myenotshop/Crypto/commit/f67a8bd9671aabb1319a33cfbc138c8e6f930c9b)

Для Стаса — у каждого участника своя цена продажи общей монеты, с которой ему хватает на следующую покупку. Между этими ценами покупает только один, и прежняя разница денег ломается. Ниже обеих и выше обеих она сохраняется. Если деньги подтвердились уже после решения, даже высокая цена не помогает. Данные учебные, код проекта не менялся.

## Правило

Комиссия 1 за операцию. S — общая монета, P — цена её продажи. N — новая заявка, n — её цена, R — цена её продажи. **b** — деньги роли перед N без выручки S.

- **Порог роли: P\* = n + 2 − b.** Покупает при P от P\* и выше.
- **Расстояние между порогами** равно разнице b, обозначим её d. Раньше покупает тот, у кого b больше.
- **Если b ≥ n+1,** порог не выше 1: покупка состоится при любой цене S.

| Цена S | Кто покупает N | Разница свободных денег сразу | После продажи N |
|---|---|---:|---:|
| ниже обоих порогов | никто | d | d |
| между порогами | только один | d − (n+1) | d + (R − n − 2) |
| от верхнего порога | оба | d | d |

## Таблица порогов

Счёт 101. S стоит 40, X 20, Y 30. X и Y проданы по 20 вовремя. N стоит 80, с комиссией 81, продана по 85. До N: local 58, A 48, B 87, d = 10.

| P | local (S, X), порог 24 | A (S, Y), порог 34 | B (X, Y), контроль | local − A сразу | После продажи N | Комиссии local / A |
|---:|---|---|---|---:|---:|---:|
| 23 | 80, пропуск | 70, пропуск | 87 → 6 | +10 | +10 | 4 / 4 |
| **24** | 81 → 0 | 71, пропуск | 87 → 6 | **−71** | +13 | 6 / 4 |
| 25 | 82 → 1 | 72, пропуск | 87 → 6 | −71 | +13 | 6 / 4 |
| 33 | 90 → 9 | 80, пропуск | 87 → 6 | −71 | +13 | 6 / 4 |
| **34** | 91 → 10 | 81 → 0 | 87 → 6 | +10 | +10 | 6 / 6 |
| 35 | 92 → 11 | 82 → 1 | 87 → 6 | +10 | +10 | 6 / 6 |

Каждая строка — отдельный полный прогон. −71 не убыток: деньги local лежат в N. Если N продана по 70, между порогами итог −2, прежнее преимущество переходит к A. Прежняя разница +10 исход не предсказывает.

Ручная сверка при P = 24: local 101 − 41 − 21 + 19 + 23 = 81, N стоит 81, остаток 0. У A 101 − 41 − 31 + 19 + 23 = 71, не хватает 10.

## Запись без цены

Штатный журнал общих счетов не выдаёт, статус `possible_sale_before_or_at_decision`. У local и A он останавливается перед N с нижней границей 58 и 48, B точна. Вывод «оба пропустят» отсюда делать нельзя.

**Где проект осторожнее, чем нужно.** Если нижней границы уже хватает на N, решение известно и без цены, неизвестен только остаток. Сейчас такая роль тоже останавливается: 25 из 104 остановок. Пример: N за 47 при b 58 и 48 купят обе роли при любой цене S. Это не ошибка. Можно добавить подпись «покупка обеспечена, остаток неизвестен», не выдавая её за проводку. Вывод верен для одной следующей заявки.

## Когда приходит подтверждение

Решение D2, P = 34 (обеим хватает ровно):

| Что и когда пришло | Решение по N |
|---|---|
| Цена S на 1 мс раньше | все три покупают |
| Цена S ровно в D2 | два варианта: все три или только B |
| Цена S на 1 мс позже | только B, при P = 200 тоже |
| Общее подтверждение продаж ровно в D2 | два варианта: все три или никто |
| Общее подтверждение на 1 мс позже | никто, включая B |

В опыте одна отметка разрешает продажи S, X и Y, поэтому её задержка держит и деньги B.

**Пути ролей смешивать нельзя.** При цене ровно в D2 local и A либо обе покупают, либо обе пропускают. Если взять вариант local из одного пути, а A из другого, появится ложное «купила только одна».

**Порядок порогов зависит от пути.** Цены S и X обе пришли ровно в D2 разными сообщениями, P = 34. Есть путь, где S учтена, а X нет: у local 72, пропуск, у A 81, покупает. Меньший порог уже не у local. Одно общее сообщение на S и X этот путь убирает: остаётся два из четырёх. Сравнивать b можно только внутри одного пути.

## Проверка

- **444 полных прогона,** 53 названных и 391 из 40 случайных портфелей. В 398 с ценой сверены 572 совместных пути: покупки, пропуски, остатки до и после, конец миллисекунды, итоговый счёт, комиссии. Расхождений с отдельным целочисленным расчётом нет.
- **46 записей без цены:** нижние границы, остановки и точные роли совпали.
- **Пороги:** 513 проверок. Пары ролей с общей S: 164 купили обе, 43 никто, 132 только одна. Среди этих 132 знак разницы после продажи N сменился в 58. Случаи построены у порогов, это не частоты рынка.
- **Одинаковое время:** в 102 прогонах несколько путей. Смешивание ролей добавляло несуществующие решения в 72.
- **Повтор:** все 444 отчёта восстановлены из файлов новыми процессами через `verify_report`. Два полных запуска дали одинаковый вывод.
- **Штатные тесты:** 65 в девяти профильных модулях прошли. Полный набор не запускала.

**Против зачисления задним числом,** 64 прогона с опозданием:

| Подмена | Что произошло |
|---|---|
| Отдельный расчёт платит заранее | в 63 даёт другое решение по N, чем журнал |
| Копия кода намеренно изменена, чтобы платить заранее | в 63 отказ `Reservation opening cash changed` |
| Отчёт с ранней ценой выдан за поздний | отказ |
| Отчёт с ценой выдан за запись без цены | отказ |
| Время цены изменено в сохранённом файле | отказ |

В одном оставшемся прогоне P = 1: выручка после комиссии равна нулю, ранняя оплата ничего не меняет.

**Без порога:** продажа S запрещена — цена 200 решение не меняет. Во входе S отказано — вернулся резерв 41, цена не важна. B хотела S, но денег не хватило — порога у неё нет.

## Предсказание

Все семь пунктов подтвердились. Пункт 2 нужно читать внутри одного пути: я не оговорила, что b у роли меняется вместе с порядком сообщений.

## Ограничения

- Два M1, одна новая заявка на всех, одна единица, комиссия 1, общая цена и общее исполнение. При нескольких новых заявках одного порога может не хватить: выбор зависит от очереди.
- Правило порога использует известные продажи X и Y. Если неизвестны и они, порог сам становится диапазоном, это не запускала.
- Просадка и стоимость открытых монет не рассматривались. Рынок не оценивался.
- Критерий написан после чтения кода, не вслепую. По ходу исправляла только свой скрипт: чтение ответа роли, затем вспомогательный расчёт b, который начислял выручку монете с запрещённой продажей. Критерий не менялся.
- Расход подписки из запуска не виден, признаков 90% не было. Не сливать.

## Как повторить

Python 3.13.18, весь каталог `tools` из 932b99d7, каталог результатов новый. Около минуты на четырёх ядрах.

`env -i PATH=$PATH python3 -I -B next.py <tools/enot-eval> <каталог>`

SHA-256: next.py `3b88197a46b928b40bf458c5776376183184597f01c8e1f771f085661d1c52da`, вывод `68dc77cde9e66d6ce61ff51bd729790f2a1f73881ae4f584ebc26396da5fbe4e`. Тесты: `python3 -B -m unittest test_role_cash test_credit_clock test_cash_checkpoints test_entry_reserve test_price_messages test_quote_tie test_recorded_reserves test_reserve_audit test_exit_clock`.

<details><summary>next.py</summary>

```python
"""HQ-RISK01-SHARED-CREDIT-NEXT-THRESHOLDS. python3 -I -B next.py <tools/enot-eval> <empty dir>. Synthetic only."""
import sys, json, random, subprocess
from collections import Counter
from dataclasses import replace
from itertools import product
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

D1, D2, H, WAIT = 1500, 61600, 60000, 65000; Q1 = D1+H
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
uid = lambda s: s+"#1"

def case(coins, wish, n, p, ps=D2-10, permit=Q1+50, quote=None, tag=None, event=None):
    """coins {name: (cost, sale)} in priority order, S first or not; n = (cost, sale) of N; p = sale price of S or None;
    ps = receipt of that price; permit = receipt of the mark that proves every first sale; event {name: stop|stop_exit}"""
    coins = {k: (v[0], p if k == "S" else v[1]) for k, v in coins.items()}
    return dict(coins=coins, wish=wish, n=n, permit=permit, quote={**{k: Q1+20 for k in coins}, "S": ps, **(quote or {})}, tag=tag or {}, event=event or {})

# ---------- shipped route ----------
def plan_of(c):
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+D1, T+d-500, T+d, T+d+(59999 if not i else 5000),
                         replace(RULE, end_ms=T+(d-500)//60000*60000)) for i, d in enumerate((D1, D2)))
    return lr.Plan("next", SOURCE, tuple(sorted(map(uid, [*c["coins"], "N"]))), ms, True, exit_wait_ms=WAIT)

def feed_of(c):
    out = [mark(D1-500, 0, D1-500)]; k = 0
    for kind, at, got in (("stop", D1, D1+50), ("stop_exit", Q1-100, Q1+10)):
        for u in sorted(c["event"]):
            if c["event"][u] == kind: k += 1; out.append(change(k, kind, uid(u), T+at, T+got))
        if kind == "stop": out += [mark(D1, k, D1+100)]
    n1 = sum(v == "stop" for v in c["event"].values())
    out += [mark(D2-500, n1, D2-500), mark(Q1, k, c["permit"]), mark(D2, k, D2+100), mark(D2+H, k, D2+H+50)]
    return sorted(out, key=lambda r: r["got_ms"])

def play(job):
    name, c = job; root = Path(sys.argv[2])/name; root.mkdir(parents=True)
    plan, feed = plan_of(c), feed_of(c); key = lr.pin(plan); scans, heads, ids, done = {}, {}, [], []
    groups = [c["coins"], {"N": c["n"]}]
    for i, (m, grp) in enumerate(zip(plan.moments, groups)):
        at, end = m.at_ms, m.rule.end_ms; offer = tuple(sorted(map(uid, grp))); cost = {uid(k): v[0] for k, v in grp.items()}
        names, prefix = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= at]); tape = []
        for s in names:
            tape += [trade(1+i, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s), count(1, rule=m.rule, symbol=s)]
        pick = volume_scan.select(m.rule, m.snapshot, at, names, tape); assert tuple(sorted(pick["candidates"])) == offer
        base = dict(session=f"r{i}", mode="fixture", at_ms=at); oi = {uid(k): 900-10*j for j, k in enumerate(grp)}
        roster = dict(base, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
        snap = dict(base, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar", rejected=pick["rejected"],
                    candidates=[dict(symbol=u, reason="volume", inputs=dict(price=now(cost[u], at), oi=now(oi[u], at))) for u in offer])
        snap = volume_scan.attach(root/f"m1-{i}", snap, pick); path = root/f"scan-{i}"
        db = trial.j.Journal(":memory:", clock=lambda: at)
        try: db.add(roster); db.add(snap); head = db.export(path)
        finally: db.close()
        heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefix, path, head)
        pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                          [dict(now(cost[u], at), symbol=u) for u in offer], needs=["oi"])
        for r in ROLES:
            ans = {}
            for u in offer:
                want = i or u[:-2] in c["wish"][r]; a = decision("now" if want else "pass", m.decision_ms, cost[u])
                if want: a["cancel"]["level"] = max(1, cost[u]-20)
                ans[u] = a
            trial.run(root/f"ideas-{i}", pin, r, lambda _: ans)
        scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}"); ids += [(m.snapshot, u, u) for u in offer]
    raw = as_bytes(feed); trial.persist(root/"feed", raw); src = lr.Evidence(root/"feed", trial.digest(raw), heads)
    rc = lr.freeze(plan, key, src, scans, ids)
    for m, grp, d in zip(plan.moments, groups, (D1, D2)):
        got = {k: (None if v[1] is None else (c["quote"][k] if d == D1 else D2+H+20)) for k, v in grp.items()}
        fact = dict(snapshot=m.snapshot, through_ms=T+d+H, prices={uid(k): v[1] for k, v in grp.items()},
                    received_ms={uid(k): None if g is None else T+g for k, g in got.items()})
        if d == D1 and c["tag"]: fact["price_message_ids"] = {uid(k): v for k, v in c["tag"].items()}
        done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
    r = lr.compare(plan, key, src, scans, rc, done); (root/"report.json").write_bytes(as_bytes(r))
    (root/"payload.json").write_text(json.dumps([c, key, src.head, heads, [(s.head, s.ref[1]) for s in scans.values()], rc, done]))
    return name, r["entry_round"]

def restore(root, report=None):
    c, key, fh, heads, refs, rc, done = json.loads((root/"payload.json").read_text())
    scans = {f"r{i}:snap": radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p), root/f"m1-{i}") for i, (h, p) in enumerate(refs)}
    lr.verify_report(plan_of(c), key, lr.Evidence(root/"feed", fh, heads), scans, rc, done, report or (root/"report.json").read_bytes())

# ---------- own integers: no project accounting ----------
def first(c, role):
    free, got, miss = 101, [], []
    for k, (cost, _) in c["coins"].items():
        if k in c["wish"][role]: (got if cost+1 <= free else miss).append(k); free -= (cost+1)*(cost+1 <= free)
    return got, miss

def orders(c, backdate=False):
    """sets of first-snapshot sale credits visible before N, common to all roles"""
    live = [k for k, v in c["coins"].items() if k not in c["event"] and v[1] is not None]
    if backdate: return [set(live)]
    if c["permit"] > D2: return [set()]
    tied = [k for k in live if c["quote"][k] == D2]; early = {k for k in live if c["quote"][k] < D2}
    groups = {}
    for k in tied: groups.setdefault(c["tag"].get(k, (k,)), set()).add(k)
    out = [set()] if c["permit"] == D2 else []
    for bits in product((0, 1), repeat=len(groups)): out.append(early.union(*[g for g, b in zip(groups.values(), bits) if b]))
    return out

def account(c, role, seen):
    """(first buys, skips, free before N, buys N, free after, free at end of ms, final cash, fees)"""
    got, miss = first(c, role); coins, ev = c["coins"], c["event"]
    out = {k for k in got if ev.get(k) == "stop"}; kept = [k for k in got if k not in out]
    b = 101-sum(coins[k][0]+1 for k in kept)+sum(coins[k][1]-1 for k in kept if k in seen)
    buy = c["n"][0]+1 <= b; after = b-(c["n"][0]+1)*buy
    sold = [k for k in kept if k not in ev and coins[k][1] is not None]
    late = [k for k in sold if k not in seen]; ends = [k for k in late if max(c["quote"][k], c["permit"]) <= D2]
    final = after+sum(coins[k][1]-1 for k in late)+(c["n"][1]-1)*buy
    return tuple(got), tuple(miss), b, buy, after, after+sum(coins[k][1]-1 for k in ends), final, len(kept)+len(sold)+2*buy
def model(c, backdate=False): return {tuple(account(c, r, s) for r in ROLES) for s in orders(c, backdate)}

def engine(paths, settled=True):
    out = set()
    for v in paths:
        row = []
        for r in ROLES:
            a = v["accounts"][r]; ds = a["decisions"]; f = [d for d in ds if d["key"][0] == "r0:snap"]; n = ds[-1]; assert n["key"][1] == "N#1"
            pt = a["cash_checkpoints"][1]; assert pt["free_before"] == n["free_before"] and pt["free_after_group"] == n["free"]
            s = a["settled"]
            row.append((tuple(d["key"][1][:-2] for d in f if d["action"] == "reserve"), tuple(d["key"][1][:-2] for d in f if d["action"] == "skip"),
                        n["free_before"], n["action"] == "reserve", n["free"], pt["free_end_ms"])+((s["cash"], s["fees"]) if settled else ()))
        out.add(tuple(row))
    return out

def base(c, role):
    """spendable at D2 without S, when all other credits are in time"""
    return account(dict(c, coins={**c["coins"], "S": (c["coins"]["S"][0], None)}), role, {k for k in c["coins"] if k != "S" and k not in c["event"]})[2]
def threshold(c, role): return c["n"][0]+2-base(c, role) if "S" in first(c, role)[0] else None

# ---------- cases ----------
MAIN = dict(S=(40, 0), X=(20, 20), Y=(30, 20)); WISH = dict(local=("S", "X"), A=("S", "Y"), B=("X", "Y"))
def named():
    m = lambda p, n=(80, 85), **k: case(MAIN, WISH, n, p, **k)
    for p in (1, 23, 24, 25, 33, 34, 35, 200): yield f"main-{p}", m(p)
    for p in (23, 24, 33, 34): yield f"loss-{p}", m(p, (80, 70))
    yield "blank", m(None)
    for p in (24, 34, 200):
        for w, t in (("m1", D2-1), ("0", D2), ("p1", D2+1)):
            yield f"price{w}-{p}", m(p, ps=t); yield f"permit{w}-{p}", m(p, permit=t)
    for p in (24, 34, 44):                                        # X tied with S: separate messages or one
        yield f"two-{p}", m(p, ps=D2, quote=dict(X=D2)); yield f"one-{p}", m(p, ps=D2, quote=dict(X=D2), tag=dict(S="q", X="q"))
    for n in (47, 48, 57, 58):                                    # floor alone is enough: A up to 47, local up to 57
        yield f"floor-{n}", m(1, (n, n)); yield f"floor-blank-{n}", m(None, (n, n))
    for p in (24, 200): yield f"held-{p}", m(p, event=dict(S="stop_exit"))
    yield "refused-200", m(200, event=dict(S="stop"))
    skip = dict(X=(20, 20), Y=(30, 20), S=(60, 0))                # B wants S too, but has 49 left
    for p in (None, 1, 34, 44, 200): yield f"skip-{p}", case(skip, dict(WISH, B=("X", "Y", "S")), (80, 85), p)

def sweep(size=40):
    rnd = random.Random(379); k = 0
    while k < size:
        names = ["S", "X", "Y"]; rnd.shuffle(names); r = list(ROLES); rnd.shuffle(r)
        coins = {u: (rnd.randint(5, 60), rnd.randint(1, 70)) for u in names}
        wish = {r[0]: ("S", "X"), r[1]: ("S", "Y"), r[2]: rnd.choice((("X", "Y"), ("S", "X", "Y"), ("X",)))}
        ev = {rnd.choice("XY"): "stop_exit"} if rnd.random() < .25 else {}
        c = case(coins, wish, (rnd.randint(20, 120), rnd.randint(1, 150)), 1, event=ev)
        if any("S" not in first(c, x)[0] for x in r[:2]) or base(c, r[0]) == base(c, r[1]): continue
        ts = sorted({threshold(c, x) for x in ROLES}-{None}); ps = sorted({t+d for t in ts for d in (-1, 0, 1) if t+d >= 1})
        if not ps: continue
        for p in ps: yield f"s{k}-on-{p}", case(coins, wish, c["n"], p, event=ev)
        for p in ps[1::3]: yield f"s{k}-tie-{p}", case(coins, wish, c["n"], p, ps=D2, event=ev, quote=dict(X=rnd.choice((D2, Q1+20))))
        yield f"s{k}-late-{ps[-1]}", case(coins, wish, c["n"], ps[-1], ps=D2+1, event=ev)
        yield f"s{k}-permit-{ps[-1]}", case(coins, wish, c["n"], ps[-1], permit=rnd.choice((D2, D2+1)), event=ev)
        yield f"s{k}-blank", case(coins, wish, c["n"], None, event=ev); k += 1

def laws(c, n):
    """thresholds and differences, on-time S only"""
    acc = {r: account(c, r, orders(c)[0]) for r in ROLES}; p = c["coins"]["S"][1]; cost, sale = c["n"]
    own = [r for r in ROLES if "S" in acc[r][0]]
    for r in own: assert acc[r][3] == (p >= threshold(c, r)); n["threshold checks"] += 1
    for i, x in enumerate(own):
        for y in own[i+1:]:
            if base(c, x) < base(c, y): x, y = y, x
            d = base(c, x)-base(c, y); assert threshold(c, y)-threshold(c, x) == d
            only = acc[x][3] != acc[y][3]; assert not only or acc[x][3]
            assert acc[x][4]-acc[y][4] == d-(cost+1)*only and acc[x][6]-acc[y][6] == d+(sale-cost-2)*only
            n["pairs, "+("one buys" if only else "both" if acc[x][3] else "none")] += 1
            if only: n["one buys: sign after N sold: "+("kept" if d+sale-cost-2 > 0 else "zero" if d+sale-cost-2 == 0 else "reversed")] += 1

def show(paths): return " | ".join("; ".join(f"{r} {a[2]}{'->' if a[3] else ' skip '}{a[4]} end {a[5]} final {a[6]} fee {a[7]}" for r, a in zip(ROLES, p)) for p in sorted(paths))

if __name__ == "__main__" and "--restore" in sys.argv:
    part = int(sys.argv[-1]); mine = sorted(Path(sys.argv[2]).glob("*/payload.json"))[part::4]
    for p in mine: restore(p.parent)
    print(len(mine))
elif __name__ == "__main__":
    jobs = list(named())+list(sweep()); cs = dict(jobs); assert len(cs) == len(jobs)
    with Pool(4) as pool: res = dict(pool.imap(play, jobs, chunksize=4))
    n, bad = Counter(), []
    for name, c in jobs:
        e = res[name]; own = model(c); n["runs"] += 1; blank = c["coins"]["S"][1] is None and "S" not in c["event"]
        if blank:
            assert e["variants"] is None and e["status"] == "possible_sale_before_or_at_decision", (name, e["status"]); n["blank"] += 1
            if engine(e["recorded_reservations"]["paths"], False) != {tuple(a[:6] for a in p) for p in own}: bad.append(name)
            for r in ROLES:
                q = e["reservation_prefixes"][r]; b = base(c, r)
                if "S" in first(c, r)[0]:
                    assert q["status"] == "unresolved_credit" and q["blocked_before"]["free_floor"] == b and q["blocked_before"]["unresolved"] == [("r0:snap", "S#1")]
                    n["blank: S owner stopped"] += 1; n["blank: S owner stopped, N certain from the floor"] += b >= c["n"][0]+1
                else:
                    last = q["decisions"][-1]; assert q["status"] == "complete" and (last["free_before"], last["action"] == "reserve") == (b, b >= c["n"][0]+1); n["blank: role without S exact"] += 1
            continue
        eng = engine(e["variants"]); n["paths"] += len(eng)
        if eng != own: bad.append(name)
        if "S" not in c["event"] and c["permit"] < D2 and max(c["quote"].values()) < D2: laws(c, n)
        late = c["permit"] > D2 or c["quote"]["S"] > D2
        if late: n["late"] += 1; n["late: backdated model differs from journal"] += model(c, True) != eng; n["late: backdated model gives another N decision"] += {tuple(a[3] for a in p) for p in model(c, True)} != {tuple(a[3] for a in p) for p in eng}
        if len(eng) > 1:
            dec = {tuple(a[3] for a in p) for p in eng}; free = set(tuple(a[2:5] for a in p) for p in eng)
            mixed = set(product(*[{p[i][2:5] for p in eng} for i in range(3)])); n["tied, several paths"] += 1; n["tied: mixing roles adds states"] += mixed != free
            n["tied: mixing roles adds decisions"] += set(product(*[{d[i] for d in dec} for i in range(3)])) != dec
    print("mismatch", len(bad), bad[:5])
    for k, v in sorted(n.items()): print("  ", k, v)
    for name, _ in named():
        c = cs[name]; print(name, "P*", [threshold(c, r) for r in ROLES], "blank " if c["coins"]["S"][1] is None else "", show(model(c)))
    # negative controls against backdating
    root = Path(sys.argv[2])
    def refuse(label, f):
        try: f(); print(label, "MISSED")
        except ValueError as x: print(label, "->", x)
    refuse("report of the on-time run offered for the late run", lambda: restore(root/"pricep1-200", (root/"pricem1-200"/"report.json").read_bytes()))
    refuse("report of the priced run offered for the blank record", lambda: restore(root/"blank", (root/"main-34"/"report.json").read_bytes()))
    real = lr.entry._rounds
    def early(plans, keys, req, cuts, credits, *a): return real(plans, keys, req, cuts, {k: replace(x, available_ms=min(x.available_ms, T+D2-1)) for k, x in credits.items()}, *a)
    lr.entry._rounds = early; hit = Counter(); late = [x for x in jobs if x[1]["coins"]["S"][1] is not None and (x[1]["permit"] > D2 or x[1]["quote"]["S"] > D2)]
    for name, c in late:
        try: restore(root/name); hit["same report"] += 1; assert model(c, True) == model(c)
        except ValueError as x: hit[str(x)] += 1
    print("engine patched to pay late credits early:", len(late), dict(hit)); lr.entry._rounds = real
    f = root/"pricep1-200"/"ideas-0"/"outcome.json"; raw = f.read_bytes(); t = str(T+D2+1).encode(); assert t in raw
    f.write_bytes(raw.replace(t, str(T+D2-1).encode())); refuse("receipt time edited in the saved outcome", lambda: restore(root/"pricep1-200")); f.write_bytes(raw)
    ps = [subprocess.Popen([sys.executable, "-I", "-B", *sys.argv[:3], "--restore", str(i)], stdout=subprocess.PIPE, text=True) for i in range(4)]
    print("restored", sum(int(p.communicate()[0] or 0) for p in ps), [p.returncode for p in ps])
```

</details>
