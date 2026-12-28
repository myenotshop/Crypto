# HQ-RISK01-EQUAL-CASH-NEXT-DECISION · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №361](https://github.com/myenotshop/Crypto/pull/361) `04047288def82d4d2cea8069cead2f1ebb1d4032` · код [f9f31071a9ae85742e7d9b9279aa9d8e39359bdd](https://github.com/myenotshop/Crypto/tree/f9f31071a9ae85742e7d9b9279aa9d8e39359bdd/tools/enot-eval) · [критерий до опыта 8eff49dce0849d649423033816b08ce79643f109](https://github.com/myenotshop/Crypto/commit/8eff49dce0849d649423033816b08ce79643f109)

Для Стаса — нет, объединять два варианта только по одинаковой свободной сумме сразу после второй покупки нельзя. В одном варианте деньги от первой продажи уже потрачены, в другом ещё придут, и третья покупка в одном проходит, а в другом нет. Проверено на учебных примерах, код проекта не менялся.

## Ответ

D1, D2, D3 — три решения. Свободная сумма измеряется в двух точках: **сразу после второй группы** и **в конец миллисекунды D2**, когда учтены все зачисления и возвраты этого времени.

| Что совпало у двух путей | Можно ли считать их одним для третьего резерва |
|---|---|
| Сумма сразу после второй группы | Нет |
| Сумма на конец миллисекунды D2, первая группа прошла одинаково | Да, доказательство ниже |
| То же, но пути разошлись уже в первой группе | Нет |
| Сумма на конец миллисекунды и все оставшиеся права, у трёх ролей вместе | Да, при любой истории |

Оставшиеся права — резервы, по которым после D2 ещё придёт отказ с возвратом или выручка от продажи.

## Минимальный пример

Счёт 101, комиссия 1 за операцию. A куплен за 60 и продан за 60, зачисление 59 приходит ровно в D2. B стоит 58, с комиссией 59. Все три роли просят всё, их суммы одинаковы.

| | Зачисление A видно до B | Не видно до B |
|---|---:|---:|
| Перед B | 99 | 40 |
| Решение по B | резерв 59 | не хватает |
| **Сразу после группы** | **40** | **40** |
| Конец той же миллисекунды | 40 | 99 |
| Осталось после D2 | выручка B | ничего |
| Перед C, пока B не продан | 40 | 99 |

Решение по C расходится при её стоимости с комиссией от 41 до 99. При 40 обе покупают, при 100 обе отказываются. Пороги 39–42 и 98–100 проверены полным проходом.

**Одинаковая сумма не всегда означает расхождение.** Тот же пример, C за 70:

| Что случилось с B до D3 | Перед C, B куплен | Перед C, B не куплен |
|---|---:|---:|
| Продан за 60, зачислено 59 | 99 | 99 |
| Продан за 40, зачислено 39 | 79 | 99 |
| Во входе отказано, вернулось 59 | 99 | 99 |
| Отказ пришёл после D3 | 40 | 99 |

В первой строке для третьего резерва пути равны, но комиссий заплачено 6 и 4. Историю каждого пути в журнале нужно сохранить.

## Почему равенства на конец миллисекунды достаточно

Первая группа прошла одинаково, очередь второй группы одна. Возьмём первую заявку, которую один путь купил, а другой пропустил. До неё потрачено поровну. У пропустившего осталось меньше её стоимости, значит, и дальше он потратит меньше. Поэтому при разных покупках общие траты всегда разные. Зачисления и возвраты к концу миллисекунды у обоих одни и те же, значит, различаются и остатки.

Отсюда обратное: **равный остаток означает одинаковые оставшиеся права** и одинаковое третье решение при том же порядке сообщений на D3. Резерв, отказ по которому пришёл в самой D2, в траты не входит.

## Где это условие перестаёт работать

Пути могут разойтись уже в D1, если отказ во входе пришёл ровно в эту миллисекунду. Первая группа — Z за 30, затем A за 99 с продажей за 50. По Z пришёл отказ. Вторая группа — B за 50, продажа за 52.

| | Отказ по Z прочитан до группы | После группы |
|---|---:|---:|
| Куплено в первой группе | A | ничего, резерв Z вернулся |
| Конец миллисекунды D2 | 50 | 50 |
| Осталось после D2 | ничего | выручка B, 51 |
| Перед C после продажи B | 50 | 101 |

Расхождение при стоимости C от 51 до 101. Если D3 раньше продажи B, перед C у обоих 50, но итоговый счёт потом разный.

## Что хранить

1. **Для объединения:** сумму на конец миллисекунды D2 и список оставшихся прав. По каждому — инструмент и снимок, сумма, время и место сообщения в ленте. Если зачисление или отказ придёт ровно в D3, перебрать оба порядка.
2. **Если известна только сумма сразу после группы,** добавить к ней зачисления и возвраты, которые в той же миллисекунде ещё не учтены.
3. **Сравнивать три роли вместе.** Пример: local не покупал A, у него 42 в обоих порядках. У ролей A и B при этом 40 или 99. Объединение по local теряет один из вариантов.
4. **Точный признак только для третьего резерва:** при каждом порядке на D3 совпадает остаток D2 плюс всё, что вернётся к этому решению. Для итогового счёта, комиссий и просадки этого мало.

Сейчас `entry_round` пути не объединяет, поэтому ошибки в проекте здесь нет. Правило нужно, если восстановление журнала начнёт их сворачивать.

## Проверка

- **110 полных проходов** от регистрации до `compare`, 380 путей: 30 названных случаев и 80 случайных. Решения, остатки до и после групп, итоговый счёт трёх ролей совпали с отдельным расчётом во всех.
- **Конец миллисекунды** в четырёх проходах сверен со штатной сеткой оценки, поле `free`. Совпал.
- **Доказательство** проверено целочисленным перебором 6174 очередей до трёх заявок, с отказами и без. Разных покупок при равных тратах нет.
- **Повтор.** Все 110 отчётов восстановлены из файлов новыми процессами через `verify_report`. Два полных запуска дали одинаковый вывод. Подмена суммы в отчёте отклонена.
- **Штатные тесты:** 73 в девяти модулях прошли. Полный набор не запускала.

**Отрицательный контроль: что теряется при объединении, из 110 случаев**

| Ключ объединения | Потерян или изменён третий шаг |
|---|---:|
| Сумма сразу после группы | 51 |
| Сумма на конец миллисекунды | 5, все с расхождением в D1 |
| Конец миллисекунды и оставшиеся права, три роли | 0 |
| То же только по local | 1 |

Случаи отобраны так, чтобы совпадения встречались, это не частоты рынка.

**Намеренные поломки** на сокращённом наборе. Забыть комиссию в расчёте — замечено во всех 45 проходах. Убрать из проекта путь без зачисления — в 43 из 46, в трёх остальных путь всего один. Не учесть в расчёте сообщения самой D2 — во всех четырёх проходах с сеткой; без сетки эта величина не сверяется.

## Поправки к предсказанию

- Пункт 1 неполон: я писала, что остатки на конец миллисекунды всегда отличаются на зачисление A. Если отказ по B пришёл в самой D2, совпадают обе суммы, и объединять можно.
- Остальные пункты подтвердились. В пункте 4 «одинаковые резервы» следует читать как «одинаковые оставшиеся после D2».

## Ограничения

- Одна единица на заявку, фиксированные цены и комиссия, до двух заявок в первой группе и трёх во второй. Для первой группы не более одного отказа.
- Разрешения и сроки доказаны вовремя. Недоказанная выручка, пропуски сообщений и неясный выход не проверялись.
- Доказательство требует, чтобы внутри группы деньги не поступали, как сейчас в коде.
- Ещё 21 случайный случай проект отклонил по своему пределу числа путей, в 110 они не входят.
- Случай с расхождением в D1 редкий: на 30 000 случайных наборов нашёлся один сверх построенных вручную.
- По ходу исправляла только свой скрипт: срок отказа в первой группе, сверку пустой очереди и отбор случаев. Критерий не менялся.
- Критерий написан после чтения кода, не вслепую. Расход подписки из запуска не виден, признаков 90% не было. Не сливать.

## Как повторить

Python 3.13.18, `tools` из f9f31071 целиком, каталог результатов новый, около 30 секунд на четырёх ядрах, до 200 МБ на диске.

`env -i PATH=$PATH python3 -I -B equal.py <tools/enot-eval> <каталог>`

Поломки: третьим параметром `fee`, `drop` или `end`. SHA-256: equal.py `3ddc2428c9f627708a8a79b118b5bf859174877826398b1c20e409cd165b0ee1`, вывод `ac3e459978eecc992334b1d760a590e195951eb5d62cef140130e820cd5e15a7`. В выводе P — сумма сразу после группы, E — на конец миллисекунды, EH — E и оставшиеся права.

<details><summary>equal.py</summary>

```python
"""HQ-RISK01-EQUAL-CASH-NEXT-DECISION. python3 -I -B equal.py <tools/enot-eval> <empty dir> [fault]. Synthetic only."""
import sys, json, random, subprocess
from collections import Counter
from dataclasses import replace
from itertools import combinations, product
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import equity_grid as eq, listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

FAULT = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else None
D1, D2, H = 1500, 61600, 60000
EARLY, LATE = 120600, 121700            # third decision before / after the second group may sell
WAIT = 65000
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
uid = lambda s: s+"#1"

def case(groups, d3=EARLY, deny=None, quote=None, permit=None, wish=None, grid=False):
    """groups: three lists of (name, price, sale) in priority order.
    deny {name: receipt}, quote {name: price receipt}, permit: receipt of the mark covering the first sales."""
    return dict(groups=groups, d3=d3, deny=deny or {}, quote=quote or {}, permit=permit, wish=wish or {}, grid=grid)

def clocks(c):
    """receipt of every message that matters; raw schedule only"""
    ds = (D1, D2, c["d3"]); g = {n: i for i, grp in enumerate(c["groups"]) for n, _, _ in grp}
    quote = {n: c["quote"].get(n, D2 if i == 0 else ds[i]+H+200) for n, i in g.items()}
    allow = [c["permit"] or D1+H+50, D2+H+50, ds[2]+H+50]
    return ds, g, quote, allow

def feed_of(c):
    ds, g, _, allow = clocks(c); out = []
    order = sorted(c["deny"], key=lambda n: (g[n], c["deny"][n], n))
    upto = lambda w: sum(ds[g[n]] <= w for n in order)
    for i, d in enumerate(ds):
        out.append(mark(d-500, upto(d-500), d-500))
        mine = [n for n in order if g[n] == i]
        for n in mine: out.append(change(order.index(n)+1, "stop", uid(n), T+d, T+c["deny"][n]))
        out.append(mark(d, upto(d), max([c["deny"][n] for n in mine], default=d+100)))
        out.append(mark(d+H, upto(d+H), allow[i]))
    return sorted(out, key=lambda r: r["got_ms"])               # stable

def plan_of(c):
    ds = clocks(c)[0]; names = tuple(sorted(uid(n) for grp in c["groups"] for n, _, _ in grp))
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+ds[i-1], T+d-500, T+d, T+d+(59999 if i < 2 else 5000),
                         replace(RULE, end_ms=T+(d-500)//60000*60000)) for i, d in enumerate(ds))
    grid = eq.Grid(T+D1, T+ds[2]+H+300, 100, 0) if c["grid"] else None
    return lr.Plan("equal", SOURCE, names, ms, True, exit_wait_ms=WAIT, grid=grid)

def wants(c, role, n): return role not in c["wish"] or n in c["wish"][role]

def answer(intent, at, price):
    a = decision(intent, at, price)
    if intent == "now": a["cancel"]["level"] = max(1, price-20)
    return a

def play(job):
    name, c = job
    root = Path(sys.argv[2])/name; root.mkdir(parents=True)
    plan, feed = plan_of(c), feed_of(c); key = lr.pin(plan); scans, heads, ids, done = {}, {}, [], []
    _, _, quote, _ = clocks(c)
    for i, (m, grp) in enumerate(zip(plan.moments, c["groups"])):
        at, end = m.at_ms, m.rule.end_ms; offer = tuple(sorted(uid(n) for n, _, _ in grp))
        cost = {uid(n): p for n, p, _ in grp}; oi = {uid(n): 900-10*k for k, (n, _, _) in enumerate(grp)}
        names, prefix = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= at]); tape = []
        for s in names:
            tape += [trade(1+i, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s), count(1, rule=m.rule, symbol=s)]
        pick = volume_scan.select(m.rule, m.snapshot, at, names, tape)
        assert tuple(sorted(pick["candidates"])) == offer
        base = dict(session=f"r{i}", mode="fixture", at_ms=at)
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
            ans = {u: answer("now" if wants(c, r, u[:-2]) else "pass", m.decision_ms, cost[u]) for u in offer}
            trial.run(root/f"ideas-{i}", pin, r, lambda _: ans)
        scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
        ids += [(m.snapshot, u, u) for u in offer]
    raw = as_bytes(feed); trial.persist(root/"feed", raw); src = lr.Evidence(root/"feed", trial.digest(raw), heads)
    try: rc = lr.freeze(plan, key, src, scans, ids)
    except ValueError as e:                                # the project's own limit on tied sales, checked before outcomes
        assert "triple_limit_possible" in str(e); return name, None
    for m, grp in zip(plan.moments, c["groups"]):
        fact = dict(snapshot=m.snapshot, through_ms=m.decision_ms+H, prices={uid(n): s for n, _, s in grp},
                    received_ms={uid(n): T+quote[n] for n, _, _ in grp})
        done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
    r = lr.compare(plan, key, src, scans, rc, done)
    (root/"report.json").write_bytes(as_bytes(r))
    (root/"payload.json").write_text(json.dumps([c, key, src.head, heads, [(s.head, s.ref[1]) for s in scans.values()], rc, done]))
    e = r["entry_round"]; assert e["variants"], (name, e["status"])
    return name, [slim(v, c) for v in e["variants"]]

def slim(v, c):
    """engine path -> choice at D3, per role: buys per group, before/after group 2, before group 3, final cash"""
    ds, g, _, _ = clocks(c); accs = []
    for role in ROLES:
        a = v["accounts"][role]; rows = [[d for d in a["decisions"] if g[d["key"][1][:-2]] == i] for i in range(3)]
        buys = tuple(tuple(d["key"][1][:-2] for d in x if d["action"] == "reserve") for x in rows)
        node = {n["at_ms"]: n["free"] for n in a["valuation"]["nodes"]}.get(T+D2) if c["grid"] else None
        accs.append((buys, rows[1][0]["free_before"] if rows[1] else None, rows[1][-1]["free"] if rows[1] else None,
                     rows[2][0]["free_before"] if rows[2] else None, a["settled"]["cash"], node))
    cut = v["cuts"][2]
    return (cut["after_tied_index"], tuple(k[1] for k in cut["tied_credits_before"])), tuple(accs)

def restore(root, tamper=False):
    c, key, fh, heads, refs, rc, done = json.loads((root/"payload.json").read_text())
    scans = {f"r{i}:snap": radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p), root/f"m1-{i}") for i, (h, p) in enumerate(refs)}
    saved = (root/"report.json").read_bytes()
    if tamper: assert b'"free_before":' in saved; saved = saved.replace(b'"free_before":', b'"free_before":1', 1)
    lr.verify_report(plan_of(c), key, lr.Evidence(root/"feed", fh, heads), scans, rc, done, saved)

# ---------- own model: receipts and integers, no project accounting ----------
def model(c):
    """[(choice id at D3, per role (buys, before2, after2, end2, before3, final, back3))] for every order"""
    ds, g, quote, allow = clocks(c); fee = 0 if FAULT == "fee" else 1
    cost = {n: p+fee for grp in c["groups"] for n, p, _ in grp}; back = {n: s-fee for grp in c["groups"] for n, _, s in grp}
    def orders(d, i):
        """which messages stamped d are read before the decision at d"""
        # refusals of group j <= i become provable with that group's covering mark
        proof = {n: max(c["deny"][m] for m in c["deny"] if g[m] == g[n]) for n in c["deny"]}
        sale = [n for n in g if n not in c["deny"] and g[n] < i]
        ref = {proof[n] for n in proof if g[n] <= i}; per = {allow[g[n]] for n in sale}
        # at one stamp: the feed keeps group order; a cut is a number of groups read
        steps = sorted({("r", g[n]) for n in proof if g[n] <= i and proof[n] == d} | {("p", g[n]) for n in sale if allow[g[n]] == d},
                       key=lambda s: next(k for k, r in enumerate(FEED) if r["kind"] == "mark" and r["got_ms"] == T+d and
                                          r["through_ms"] >= T+ds[s[1]]+(H if s[0] == "p" else 0)))
        tied = [n for n in sale if quote[n] == d]
        for k in range(len(steps)+1):
            read = set(steps[:k])
            for bits in product((0, 1), repeat=len(tied)):
                seen = {n for n, b in zip(tied, bits) if b}
                gone = {n for n in proof if g[n] <= i and (proof[n] < d or ("r", g[n]) in read)}
                paid = {n for n in sale if (allow[g[n]] < d or ("p", g[n]) in read) and (quote[n] < d or n in seen)}
                yield gone, paid
        return
    FEED = feed_of(c); out = set()
    proof = {n: max(c["deny"][m] for m in c["deny"] if g[m] == g[n]) for n in c["deny"]}
    due = {n: max(quote[n], allow[g[n]]) for n in g if n not in c["deny"]}
    for path in product(*(list(orders(d, i)) for i, d in enumerate(ds))):
        accs = []
        for role in ROLES:
            held, rows = [], []
            for i, (gone, paid) in enumerate(path):
                free = 101-sum(cost[n] for n in held if n not in gone)+sum(back[n] for n in held if n in paid)
                got, before = [], free
                for n, _, _ in c["groups"][i]:
                    if wants(c, role, n) and n not in gone and cost[n] <= free: free -= cost[n]; got.append(n)
                live = any(wants(c, role, n) and n not in gone for n, _, _ in c["groups"][i])
                held += got; rows.append((tuple(got), before, free, live))
            two = rows[0][0]+rows[1][0]
            late = 0 if FAULT != "end" else 1
            end2 = 101-sum(cost[n] for n in two if proof.get(n, 9e9) > D2-late)+sum(back[n] for n in two if due.get(n, 9e9) <= D2-late)
            gone, paid = path[2]
            back3 = sum(cost[n] for n in two if n in gone and proof[n] > D2)+sum(back[n] for n in two if n in paid and due[n] > D2)
            final = 101+sum(back[n]-cost[n] for n in held if n not in proof)
            accs.append((tuple(r[0] for r in rows), rows[1][1], rows[1][2], end2, rows[2][1], final, back3, tuple(r[3] for r in rows)))
        out.add(((tuple(sorted(path[2][0])), tuple(sorted(path[2][1]))), tuple(accs)))
    return out

def brief(c, paths):
    """a project row without live requests has no balances: nobody asked, or the refusal was read first"""
    out = set()
    for _, accs in paths:
        row = []
        for role, a in zip(ROLES, accs):
            asked = a[7]
            row.append((a[0], a[1] if asked[1] else None, a[2] if asked[1] else None, a[4] if asked[2] else None, a[5]))
        out.add(tuple(row))
    return out

def study(c, paths, n):
    """all pairs of paths with the same choice at D3"""
    paths = sorted(paths, key=repr)
    for (ca, x), (cb, y) in combinations(paths, 2):
        if ca != cb: continue
        for a, b in zip(x, y):
            if a == b: continue
            common = a[0][0] == b[0][0]; tag = "common start" if common else "split at D1"
            n[tag, "pairs"] += 1; same2 = held_after(c, a) == held_after(c, b); same3 = a[4] == b[4]; dec3 = a[0][2] == b[0][2]
            if a[2] == b[2]:
                n[tag, "P equal"] += 1; n[tag, "P equal, other rights left"] += not same2
                n[tag, "P equal, third free differs"] += not same3; n[tag, "P equal, third decision differs"] += not dec3
                if common: n[tag, "P equal, E equal"] += a[3] == b[3]
            if a[3] == b[3]:
                n[tag, "E equal"] += 1; n[tag, "E equal, other rights left"] += not same2
                n[tag, "E equal, third free differs"] += not same3; n[tag, "E equal, third decision differs"] += not dec3
            assert (a[3]+a[6] == b[3]+b[6]) == same3          # exact rule
            if same3: n[tag, "third free equal"] += 1; n[tag, "third free equal, final cash differs"] += a[5] != b[5]
    # what a journal rebuilt from merged paths would lose
    full = {(p[0], tuple((a[4], a[0][2]) for a in p[1])) for p in paths}
    keys = dict(P=lambda a: a[2], E=lambda a: a[3], EH=lambda a: (a[3], held_after(c, a)))
    for k, f in keys.items():
        for who, idx in (("all roles", (0, 1, 2)), ("local only", (0,))):
            seen, kept = {}, set()
            for ch, accs in paths:                          # sorted, so the choice is stable
                # one representative second-step state per key, then every D3 choice
                z = tuple(f(accs[i]) for i in idx); rep = tuple((a[0][0], a[0][1], a[1]) for a in accs)
                if seen.setdefault(z, rep) == rep: kept.add((ch, tuple((a[4], a[0][2]) for a in accs)))
            n["merge", k, who, "cases with a lost or changed third step"] += kept != full
    n["cases"] += 1

def held_after(c, a):
    ds, g, quote, allow = clocks(c); two = a[0][0]+a[0][1]
    proof = {n: max(c["deny"][m] for m in c["deny"] if g[m] == g[n]) for n in c["deny"]}
    return tuple(n for n in two if (proof[n] if n in proof else max(quote[n], allow[g[n]])) > D2)

# ---------- cases ----------
A, B, C = ("A", 60, 60), ("B", 58, 58), lambda k: ("C", k-1, k)
def named():
    for k in (39, 40, 41, 42, 98, 99, 100): yield f"min-{k}", case([[A], [B], [C(k)]], grid=k in (41, 99))
    yield "permission-tie", case([[A], [B], [C(70)]], quote={"A": D2-5}, permit=D2)
    yield "price-early", case([[A], [B], [C(70)]], quote={"A": D2-1})
    yield "price-late", case([[A], [B], [C(70)]], quote={"A": D2+1})
    for s in (40, 59, 60, 61, 80): yield f"sold-{s}", case([[A], [("B", 58, s)], [C(70)]], LATE, quote={"B": LATE-1})
    yield "sold-tie", case([[A], [("B", 58, 60)], [C(70)]], LATE, quote={"B": LATE})
    for w, t in (("D2", D2), ("before", EARLY-1), ("tie", EARLY), ("after", EARLY+1)): yield f"refuse-{w}", case([[A], [B], [C(70)]], deny={"B": t})
    yield "two-rights", case([[("A", 30, 30), ("X", 30, 30)], [("B", 28, 28)], [C(70)]], grid=True)
    yield "group", case([[A], [("B", 58, 58), ("Y", 10, 12), ("Z", 9, 9)], [C(70)]])
    yield "roles", case([[A], [B], [C(70)]], wish=dict(A=("A", "C"), B=("B", "C")))
    yield "roles-local", case([[A], [B], [C(70)]], wish=dict(local=("B", "C")))
    yield "d1-early", case([[("Z", 30, 30), ("A", 99, 50)], [("B", 50, 52)], [C(45)]], EARLY, deny={"Z": D1})
    for k in (50, 51, 52, 101, 102): yield f"d1-{k}", case([[("Z", 30, 30), ("A", 99, 50)], [("B", 50, 52)], [C(k)]], LATE, deny={"Z": D1}, quote={"B": LATE-1}, grid=k == 51)

def sweep(size):
    rnd = random.Random(361); out = {"plain": [], "hit": [], "split": []}; tries = 0
    while min(map(len, out.values())) < size and tries < (3000 if FAULT else 30000):
        tries += 1; names = iter("ABCDEFGHI"); groups = []
        for _, m in zip(range(3), (rnd.randint(1, 2), rnd.randint(1, 3), rnd.randint(1, 2))):
            groups.append([(next(names), (p := rnd.randint(5, 80)), max(1, p+rnd.randint(-15, 15))) for _ in range(m)])
        d3 = rnd.choice((EARLY, LATE)); deny, quote = {}, {}
        for n, _, _ in groups[1]:
            quote[n] = rnd.choice((LATE-1, LATE, LATE+1))
            if rnd.random() < .2: deny[n] = rnd.choice((D2, D2+200, EARLY-1, EARLY))
        if rnd.random() < .5: deny[groups[0][0][0]] = rnd.choice((D1, D1+100))
        if len(groups[0]) == 1: deny.pop(groups[0][0][0], None)
        same = [n for n in deny if n in [x[0] for x in groups[1]]]
        for n in same: deny[n] = deny[same[0]]
        for n, _, _ in groups[0]: quote[n] = rnd.choice((D2, D2, D2-1))
        c = case(groups, d3, deny, quote, rnd.choice((None, D2)))
        ps = model(c)
        kind = "plain"
        for (ca, (a, *_)), (cb, (b, *_)) in combinations(sorted(ps), 2):
            if ca != cb: continue                          # compare under one order at D3
            if a[0][0] == b[0][0] and a[2] == b[2] and a[0][1] != b[0][1]: kind = "hit"
            if a[0][0] != b[0][0] and a[3] == b[3] and a[4] != b[4]: kind = "split"; break
        if len(out[kind]) < size: out[kind].append(c)
    print("sweep drawn", tries)
    for k, cs in out.items():
        for i, c in enumerate(cs): yield f"{k}-{i}", c

def theory(top=9, cap=20):
    """integers only: same queue, any two budgets, any refused subset read in time or not"""
    n = Counter()
    def go(free, costs, skip):
        got = []
        for i, x in enumerate(costs):
            if i not in skip and x <= free: free -= x; got.append(i)
        return got
    for m in (1, 2, 3):
        for costs in product(range(1, top+1), repeat=m):
            for ref in (r for k in range(m+1) for r in combinations(range(m), k)):
                runs = {(f, late): go(f, costs, () if late else ref) for f in range(cap+1) for late in ((0, 1) if ref else (0,))}
                real = {k: tuple(i for i in v if i not in ref) for k, v in runs.items()}
                by = {}
                for k, v in real.items(): by.setdefault(sum(costs[i] for i in v), set()).add(v)
                n["queues"] += 1; n["equal spend, different purchases"] += sum(len(s) > 1 for s in by.values()); n["spend classes"] += len(by)
    return dict(n)

if __name__ == "__main__" and "--restore" in sys.argv:
    part = int(sys.argv[-1]); mine = sorted(Path(sys.argv[2]).glob("*/payload.json"))[part::4]
    for p in mine: restore(p.parent)
    print(len(mine))
elif __name__ == "__main__":
    if FAULT == "drop":                                    # engine forgets the path without the tied credit
        real = lr.entry._choices
        lr.entry._choices = lambda *a: [[o[-1]] for o in real(*a)]
    jobs = list(named())+list(sweep(10 if FAULT else 50)); cs = dict(jobs)
    with Pool(1 if FAULT else 4) as pool: res = dict(pool.imap(play, jobs))
    over = [k for k, v in res.items() if v is None]; jobs = [j for j in jobs if j[0] not in over]; bad, parts = [], {}
    print("over the project's path limit", len(over), Counter(k.split("-")[0] for k in over)); res = {k: v for k, v in res.items() if v}
    for name, c in jobs:
        own = model(c); eng = {tuple(a[:5] for a in accs) for _, accs in res[name]}
        if brief(c, own) != eng: bad.append(name)
        if c["grid"]:                                      # the engine's own end-of-millisecond balance
            ends = {tuple((a[0][0], a[0][1], a[3]) for a in p) for _, p in own}
            if ends != {tuple((a[0][0], a[0][1], a[5]) for a in p) for _, p in res[name]}: bad.append(name+":grid")
        if FAULT: continue
        k = name.split("-")[0]; study(c, own, parts.setdefault(k if k in ("plain", "hit", "split") else "named", Counter()))
    print("runs", len(jobs), "paths", sum(map(len, res.values())), "mismatch", len(bad), bad[:4])
    if FAULT: print("fault", FAULT, "noticed in", len(bad)); sys.exit()
    for name in dict(named()):
        print(name, sorted({(p[0][0], p[0][1:5], "back", p[0][6], "final", p[0][5]) for _, p in model(cs[name])}, key=repr))
    for k in ("roles", "roles-local"): print(k, sorted({tuple(a[1:5] for a in p) for _, p in model(cs[k])}))
    for k, v in parts.items(): print("==", k); [print("  ", x, y) for x, y in sorted(v.items(), key=repr)]
    print("theory", theory())
    ps = [subprocess.Popen([sys.executable, "-I", "-B", *sys.argv[:3], "--restore", str(i)], stdout=subprocess.PIPE, text=True) for i in range(4)]
    print("restored", sum(int(p.communicate()[0]) for p in ps), [p.returncode for p in ps])
    try: restore(Path(sys.argv[2])/"min-41", True); print("tamper MISSED")
    except ValueError as e: print("tamper:", e)
```

</details>
