# HQ-RISK01-NONMONOTONE-BATCH · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №252](https://github.com/myenotshop/Crypto/pull/252) `25a19b9cdce597668e0c96ef3eb13dbce8f176fc` · код [8a8c16275445083e645eb0264c01fcf1f99dbf32](https://github.com/myenotshop/Crypto/tree/8a8c16275445083e645eb0264c01fcf1f99dbf32/tools/enot-eval) · [критерий до опыта c42524a01ba6ed7fae174b19ff01517b00b636f9](https://github.com/myenotshop/Crypto/commit/c42524a01ba6ed7fae174b19ff01517b00b636f9)

Для Стаса — самого малого и самого большого остатка мало, чтобы судить о второй заявке. При обоих она может пройти, а при среднем нет, потому что деньги забрала первая. Надёжно сравнивать решения по всем заявкам от первой до нужной. Проверено на учебном примере, код не менялся.

## Ответ

- **Решение только по второй заявке на краях ничего не доказывает.** Оно может совпасть на обоих краях и отличаться при достижимом среднем остатке.
- **Достаточный критерий:** при наименьшем и наибольшем остатке совпадает весь список решений от первой заявки до проверяемой. Тогда он такой же при любом остатке между ними.
- **Если заявки идут от дешёвой к дорогой,** хватает решения самой проверяемой заявки.
- **Одно сообщение с обеими ценами** убирает средние остатки, только если разрешения на выход не разделяют продажи.
- `entry_round` верен: множества троек совпали с моим подсчётом во всех 378 проходах. Ошибочным был бы вывод по двум краям, а не сам отчёт.

## Минимальный пример

Счёт 101, комиссия 1 на сторону. local купил A и B по 40, продажи по 50 и 45. Затем в одном снимке C за 61 и D за 11 вместе с комиссией. Первой идёт C. Время в мс от конца первой минуты: покупки в 1500, срок продаж 61500, разрешение обеих получено в 61550. **Обе цены и заявки приходят в 61600.**

| До заявок пришли | Остаток | C | D | Осталось |
|---|---:|:-:|:-:|---:|
| ничего | 19 | нет | **да** | 8 |
| только B | 63 | да | **нет** | 2 |
| только A | 68 | да | **нет** | 7 |
| обе | 112 | да | **да** | 40 |

На краях D проходит, в середине нет. Список на краях разный, «нет, да» и «да, да», поэтому критерий вывод не подтверждает.

**Обратный случай.** C за 101, D за 21. D: нет, **да, да**, нет. На краях D пропущена, в середине куплена.

**Контроль: первой идёт D, цены те же.**

| Остаток | D за 11 | C за 61 |
|---:|:-:|:-:|
| 19 | да | нет |
| 63 | да | нет |
| 68 | да | нет |
| 112 | да | да |

Теперь D проходит всегда, а C меняет решение один раз. Ложного совпадения нет.

**Комиссия сдвигает границу.** При остатке 68 после C остаётся 7. D по цене 6 проходит, по цене 7 нет: с комиссией нужно 8. Если забыть комиссию C и D, цена 7 ошибочно проходит.

## Почему критерий верен

Пусть на краях список решений одинаков. Первая заявка куплена при меньшем остатке, значит, и при среднем. Пропущена при большем, значит, и при среднем. Дальше вычитается одна и та же сумма, порядок остатков сохраняется, и рассуждение повторяется для следующей заявки.

Для двух заявок с ценами c1 и c2 вместе с комиссией вторая проходит при остатке от c2 до c1−1 и снова от c1+c2. Разрыв есть только при c2 < c1. Если заявки идут по возрастанию цены, покупается начало списка, и каждое решение меняется не больше одного раза.

Предыдущего решения вместо всего списка мало. Для трёх заявок есть случаи, где на краях совпали вторая и третья, а внутри третья отличается.

## Достижимость и общее сообщение

Средние остатки требуют двух продаж у одной роли. У ролей A и B, купивших по одной монете, остатков не больше двух.

| Что приходит вместе с заявками | Цены раздельно | Цены одним сообщением |
|---|---|---|
| Обе цены, разрешение получено раньше | 19, 63, 68, 112 | **19, 112** |
| Два разрешения по порядку A, B и обе цены | 19, 63, 68, 112 | **19, 68, 112** |

Если обе цены получены раньше, а вместе с заявками приходят только разрешения:

| Разрешения | Остатки |
|---|---|
| Одно на обе продажи | 19, 112 |
| Два по порядку A, B | 19, 68, 112 |

- В строке «19, 112» сравнение краёв полно: других остатков нет. Одинаковое решение D тогда доказано, хотя список разный.
- Без номера сообщения средние остатки исключать нельзя.
- **При неясном выходе A и B по отдельности** возможны все четыре остатка даже при ценах одним сообщением. `entry_round` в этом случае отказывает.

**Квитанции минимального примера.** `credit_checks`: цены A и B в 61600, разрешения в 61550, индекс 2. В `entry_round` четыре варианта, `tied_credits_before`: пусто, B, A, A и B. С общим номером в `price_messages` остаются первый и последний. При двух разрешениях их индексы 4 и 5, время обоих 121000. Вариант 68 получается после индекса 4 и до индекса 5.

## Предлагаю

Решение за владельцем блока.

1. Если варианты есть, проверять решение по всем достижимым остаткам. Это точнее критерия.
2. Если отчёт отказал и известны только границы, применять критерий списка. Не прошёл — писать «не подтверждено», а не «меняется».
3. Не подтверждать этим остаток после заявок: он разный даже при одинаковых решениях.

Приёмка: минимальный пример, обратный случай, перестановка приоритета, D по 6 и 7, пара «19, 112» и «19, 68, 112» при ценах одним сообщением.

## Проверки и ограничения

- 378 полных прохода от регистрации до `compare`, `seal_snapshot` сразу после экспорта: девять источников, 18 пар цен в обоих приоритетах и шесть троек. Сравнивались остаток до, решения и остаток после у трёх ролей вместе. Отдельный расчёт читает сообщения сам, функций учёта проекта не вызывает.
- В проходах 1296 проверок «роль и заявка после первой». Решение только этой заявки ошибочно подтвердило бы постоянство в 118, критерий списка ни разу.
- Критерий осторожен. При широком разбросе 19–112 он подтвердил 8 проверок из 144, ещё в 53 решение было постоянным, но не подтверждено. Когда цена A пришла раньше и разброс меньше, подтверждено 62 из 144.
- Отдельный перебор целых остатков, без проекта: 714 705 отрезков для двух и трёх заявок. Список на краях совпал в 240 122, нарушений внутри 0. По одной последней заявке ошибок 107 627, при порядке от дешёвой к дорогой 0. Это доли по сетке, не частоты рынка.
- 42 прохода с неясным выходом отчёт отклонил. Там сравнение шло через `reservations` проекта с подстановкой разрешения и запрета. Это опыт снаружи, не штатный режим.
- Намеренные поломки на 18 проходах: оставить в проекте только края — замечено 18, забыть комиссию в сверке — 18, поменять порядок — 17. Оставшийся случай с двумя равными ценами от порядка не зависит.
- Первый запуск остановился: вспомогательная функция тестов ставит отмену на 20 ниже цены, для дешёвых монет это не цена. В скрипте уровень ограничен единицей снизу. Критерий не менялся.
- Два запуска дали одинаковый вывод. Прошли 86 штатных тестов в 12 модулях: `test_price_messages`, `test_listing_radar`, `test_joint_cash`, `test_credit_clock`, `test_entry_reserve`, `test_entry_eligibility`, `test_exit_eligibility`, `test_capital`, `test_joint_capacity`, `test_snapshot_receipts`, `test_overlapping_rounds`, `test_conditional_facts`. Полный набор не запускался.
- Критерий написан после чтения кода, не вслепую.
- Границы — это наименьший и наибольший остаток **перед последним снимком** при уже известных прежних резервах. Если спорная продажа могла повлиять на заявки более раннего снимка, «ничего не пришло» и «пришло всё» могут не быть краями. Такая цепочка не проверялась.
- Не проверялись: возврат резерва по отказу входа в ту же миллисекунду, покупка больше одной единицы, потерянная цена, восстановление после перезапуска.
- Только синтетика. Остаток подписки отсюда не виден, подтверждения расхода от 90% не было. Файлы проекта не менялись. Не сливать.

<details><summary>Скрипт · SHA-256 9378c2656fa59a1ef9cd044c9b9f58cfed681e1f793c06e0d64ec572b70b4236</summary>

Сохранить как `batch.py`. Запуск из `tools/enot-eval` указанной версии, рядом нужна `tools/brain02`: `python3 -I -B /путь/batch.py`. Поломки: добавить `ends`, `fee` или `order`. Python 3.13.18, около 25 секунд на 4 ядрах. В выводе суммы заявок указаны с комиссией, кортеж — остаток до, решения, остаток после.

~~~python
"""Several attempts of one role in the last M1 snapshot, two earlier sales. Synthetic only."""
import sys, json
from collections import Counter
from dataclasses import replace as rep
from itertools import product
from multiprocessing import Pool
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, ".")
import listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C, D, E = "AAA#1", "BBB#1", "CCC#1", "DDD#1", "EEE#1"
WAIT = 65000
LAY = dict(one=((1500, (A, B)), (61600, ())), two=((1500, (A,)), (60700, (B,)), (121000, ())))
WISH = dict(local=(A, B), A=(A,), B=(B,))                 # everyone asks for the whole last batch
COST0, SELL0 = {A: 40, B: 40}, {A: 50, B: 45}
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)

def plan_of(intent, at, price):
    """The test helper puts cancel at price-20, which is not a price for cheap units."""
    ans = decision(intent, at, price)
    if intent == "now": ans["cancel"]["level"] = max(1, price-20)
    return ans

def run(lay, special, n, quotes, batch, ids_by_uid):
    """batch: ((uid, price), ...) in priority order. OI falls with priority. Whole path."""
    last = tuple(sorted(u for u, _ in batch))
    steps = LAY[lay][:-1]+((LAY[lay][-1][0], last),); dz = steps[-1][0]
    feed = [mark(d-500, 0, d-500) for d, _ in steps[:-1]] + [mark(d, 0, d+100) for d, _ in steps[:-1]]
    feed += special + [mark(dz, n, dz+700), mark(dz+60000, n, dz+60100)]
    feed.sort(key=lambda r: r["got_ms"])                                  # stable
    cost, sell = {**COST0, **dict(batch)}, {**SELL0, **{u: p+5 for u, p in batch}}
    oi = {A: 900, B: 800, **{u: 700-100*i for i, (u, _) in enumerate(batch)}}
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+steps[i-1][0], T+d-500, T+d, T+d+5000,
                         rep(RULE, end_ms=T+(d-500)//60000*60000)) for i, (d, _) in enumerate(steps))
    plan = lr.Plan("batch", SOURCE, U, ms, True, exit_wait_ms=WAIT)
    key = lr.pin(plan)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, (m, (_, offer)) in enumerate(zip(ms, steps)):
            names, prefix = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= m.at_ms])
            end, tape = m.rule.end_ms, []
            for s in names:
                tape += [trade(1+i, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s),
                         count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            assert tuple(sorted(pick["candidates"])) == offer
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar",
                        rejected=pick["rejected"], candidates=[dict(symbol=u, reason="volume", inputs=dict(
                            price=now(cost[u], m.at_ms), oi=now(oi[u], m.at_ms))) for u in offer])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try: db.add(roster); db.add(snap); head = db.export(path)
            finally: db.close()
            heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefix, path, head)
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                              [dict(now(cost[u], m.at_ms), symbol=u) for u in offer], needs=["oi"])
            for role in ROLES:
                ans = {u: plan_of("now" if u in WISH[role]+last else "pass", m.decision_ms, cost[u]) for u in offer}
                trial.run(root/f"ideas-{i}", pin, role, lambda _: ans)
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids += [(m.snapshot, u, u) for u in offer]
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for m, (d, offer) in zip(ms, steps):
            fact = dict(snapshot=m.snapshot, through_ms=T+d+60000, prices={u: sell[u] for u in offer},
                        received_ms={u: T+quotes.get(u, d+60200) for u in offer})
            tags = {u: ids_by_uid[u] for u in offer if u in ids_by_uid}
            if tags: fact["price_message_ids"] = tags
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        # Refused reports only: ask the project's reservations() for each answer to the open exits.
        branches, real = [], lr.entry.reservations
        def split(requests, sales, sessions, linked):
            open_ = [i for i, s in enumerate(sales) if s["status"] == "unproven"]
            for answer in product(("allowed", "denied"), repeat=len(open_)) if open_ else ():
                alt = [dict(s) for s in sales]
                for i, a in zip(open_, answer):
                    alt[i].update(status=a, permission_ms=alt[i]["at_ms"], permission_index=-1)
                branches.append(real(requests, alt, sessions, linked))
            return real(requests, sales, sessions, linked)
        lr.entry.reservations = split
        try: report = lr.compare(plan, key, src, scans, rc, done)
        finally: lr.entry.reservations = real
        return feed, report, branches

# ---------- independent side: raw messages and integers, no project accounting ----------
def greedy(free, costs):
    out = []
    for c in costs:
        out.append(free >= c)
        if free >= c: free -= c
    return tuple(out), free

def sold_sets(lay, feed, quotes, tags):
    """Every set of sales visible just before the last decision."""
    dz = LAY[lay][-1][0]; due = {u: d+60000 for d, us in LAY[lay] for u in us}
    old = [r for r in feed if r["got_ms"] < T+dz]; tie = [r for r in feed if r["got_ms"] == T+dz]
    def allowed(u, rows):
        seqs = {r["seq"] for r in rows if "seq" in r}
        ok = any(r["kind"] == "mark" and r["through_ms"] >= T+due[u] and set(range(1, r["last"]+1)) <= seqs for r in rows)
        return {False, True} if ok and any(r["kind"] == "unclear" and r["uid"] == u for r in rows) else {ok}
    msgs = sorted({str(tags.get(u, u)) for u in due if quotes[u] == dz}); out = set()
    for cut in range(len(tie)+1):
        for bits in product((0, 1), repeat=len(msgs)):
            seen = {m for m, b in zip(msgs, bits) if b}
            priced = [u for u in due if quotes[u] < dz or (quotes[u] == dz and str(tags.get(u, u)) in seen)]
            for combo in product(*(sorted(allowed(u, old+tie[:cut])) for u in priced)):
                out.add(frozenset(u for u, a in zip(priced, combo) if a))
    return out

def mine(sets, batch):
    out = set()
    for s in sets:
        row = []
        for role in ROLES:
            free = 101-sum(COST0[u]+1 for u in WISH[role])+sum(SELL0[u]-1 for u in WISH[role] if u in s)
            acts, after = greedy(free, [p+1 for _, p in batch])
            row.append((free, acts, after))
        out.add(tuple(row))
    return out

def theirs(e, batch):
    out = set()
    for v in e["variants"] or ():
        row = []
        for role in ROLES:
            rows = v["accounts"][role]["decisions"][-len(batch):]
            assert [x["key"][1] for x in rows] == [u for u, _ in batch]   # priority order
            row.append((rows[0]["free_before"], tuple(x["action"] == "reserve" for x in rows), rows[-1]["free"]))
        out.add(tuple(row))
    return out

def sources():
    """name -> layout, messages, count, price times, price tags"""
    z = LAY["one"][-1][0]; q = 61500; early = [mark(q, 0, 61550)]; t = {A: z, B: z}
    one = {A: "basket", B: "basket"}
    yield "independent", "one", early, 0, t, {}
    yield "same message", "one", early, 0, t, one
    yield "A earlier", "one", early, 0, {A: z-1, B: z}, {}
    yield "B later", "one", early, 0, {A: z, B: z+1}, {}
    y = LAY["two"][-1][0]; t2 = {A: y, B: y}; seq = [mark(61500, 0, y), mark(120700, 0, y)]
    yield "one permission, prices known", "two", [mark(120700, 0, y)], 0, {A: y-9, B: y-9}, {}
    yield "two permissions, prices known", "two", seq, 0, {A: y-9, B: y-9}, {}
    yield "two permissions, same message", "two", seq, 0, t2, one
    yield "two permissions, independent", "two", seq, 0, t2, {}
    un = [change(1, "unclear", A, T+q-100, T+61550), change(2, "unclear", B, T+q-100, T+61550), mark(q, 2, 61550)]
    yield "both unclear, same message", "one", un, 2, {A: z-1, B: z-1}, one

PAIRS = [(60, 10), (60, 6), (60, 7), (100, 20), (10, 60), (20, 100), (66, 18), (67, 18), (62, 18), (61, 5), (30, 30), (50, 40), (18, 43), (90, 62), (90, 63), (110, 18), (92, 18), (93, 18)]
TRIPLES = [(60, 10, 5), (100, 20, 10), (10, 60, 5), (50, 30, 12), (30, 50, 12), (100, 62, 10)]

def job(x):
    (name, lay, special, n, quotes, tags), batch = x
    feed, r, br = run(lay, special, n, quotes, batch, tags)
    e = r["entry_round"]
    got = theirs(e, batch) if e["variants"] else set().union(*(theirs(b, batch) for b in br))
    return name, batch, mine(sold_sets(lay, feed, quotes, tags), batch), got, e["status"], r["credit_checks"][:2], r["price_messages"]["members"], e["variants"]

def theory(top=26, cap=60):
    """All integer intervals, 2 and 3 attempts."""
    n = Counter()
    for k in (2, 3):
        for costs in product(range(2, top if k == 2 else 13), repeat=k):
            hi = sum(costs)+2; d = [greedy(f, costs)[0] for f in range(hi+1)]
            asc = all(a <= b for a, b in zip(costs, costs[1:]))
            for lo in range(hi+1):
                seen = set(); 
                for h in range(lo, hi+1):
                    seen.add(d[h]); n[k, "intervals"] += 1
                    const = len({v[-1] for v in seen}) == 1
                    if d[lo] == d[h]: n[k, "list equal"] += 1; n[k, "list equal, inside differs"] += len(seen) > 1
                    elif const: n[k, "list differs, last attempt still constant"] += 1
                    if d[lo][-1] == d[h][-1] and not const:
                        n[k, "last equal at ends, inside differs"] += 1; n[k, "... with ascending costs"] += asc
                        if k == 3: n[k, "... also previous attempt equal"] += d[lo][1] == d[h][1]
    return n

if __name__ == "__main__":
    src = list(sources()); names = (C, D, E)
    jobs = [(s, tuple(zip(o, p))) for s in src for p in PAIRS for o in ((C, D), (D, C))]
    jobs += [(s, tuple(zip(names, p))) for s in src for p in TRIPLES]
    if sys.argv[1:]:                                   # deliberate faults, in memory only
        kind = sys.argv[1]; src = [x for x in src if x[0] == "independent"]
        if kind == "ends":
            real = lr.entry._choices
            lr.entry._choices = lambda *a: [[o[0], o[-1]] if len(o) > 1 else o for o in real(*a)]
        old = mine
        if kind == "fee": mine = lambda s, b: old(s, tuple((u, p-1) for u, p in b))
        if kind == "order": mine = lambda s, b: old(s, b[::-1])
        jobs = [(s, tuple(zip((C, D), p))) for s in src for p in PAIRS]
        with Pool(2) as pool: res = [r[2] == r[3] for r in pool.imap(job, jobs)]
        print(kind, "runs", len(res), "noticed", res.count(False)); sys.exit()
    n = Counter(); per = {}
    show = {((C, 60), (D, 10)), ((D, 10), (C, 60)), ((C, 100), (D, 20)), ((D, 20), (C, 100)), ((C, 60), (D, 10), (E, 5)), ((C, 60), (D, 6)), ((C, 60), (D, 7))}
    with Pool(4) as pool:
        for name, batch, own, got, status, credit, members, variants in pool.imap(job, jobs):
            n["runs"] += 1; n["equal"] += own == got; n["refused by report"] += variants is None
            p = per.setdefault(name, Counter()); p["runs"] += 1
            if own != got: print("DIFF", name, batch, own, got)
            for i, role in enumerate(ROLES):
                st = sorted({t[i][:2] for t in got}); lo, hi = st[0], st[-1]
                n["role cases"] += 1; n["role cases, more than 2 balances"] += len(st) > 2
                for k in range(1, len(batch)):
                    ends_last = lo[1][k] == hi[1][k]; ends_list = lo[1][:k+1] == hi[1][:k+1]
                    const = len({s[1][k] for s in st}) == 1; clist = len({s[1][:k+1] for s in st}) == 1
                    p["checks"] += 1; p["wrong: only this attempt"] += ends_last and not const
                    p["wrong: list"] += ends_list and not clist; p["list confirms"] += ends_list
                    p["list refuses, constant anyway"] += (not ends_list) and const
                    up = all(a[1] <= b[1] for a, b in zip(batch, batch[1:]))
                    p["wrong, ascending"] += ends_last and not const and up
                    if role != "local": p["wrong, one-sale roles"] += ends_last and not const
            if batch in show and (name != "B later"):
                print(name, "|", [(u[0], c+1) for u, c in batch], "|", status, "| local", sorted({t[0] for t in got}))
            if name in ("independent", "same message", "two permissions, same message") and batch == ((C, 60), (D, 10)):
                print("  receipts", [(c["uid"][0], c["price_ms"]-T, c["permission_ms"]-T, c["permission_index"]) for c in credit], [(m["uid"][0], m["message_id"]) for m in members])
                for v in variants: print("  ", [(c["at_ms"]-T, c["after_tied_index"], [k[1][0] for k in c["tied_credits_before"]]) for c in v["cuts"]][-1], v["accounts"]["local"]["decisions"][-2]["free_before"],
                    v["accounts"]["local"]["settled"] and (v["accounts"]["local"]["settled"]["cash"], v["accounts"]["local"]["settled"]["fees"]))
    print(json.dumps(n, indent=1)); [print(k, dict(v)) for k, v in per.items()]
    for k, v in theory().items(): print(k, v)
~~~

</details>
