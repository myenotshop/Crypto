# HQ-RISK01-MIXED-EXIT-ONE-SNAPSHOT · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №367](https://github.com/myenotshop/Crypto/pull/367) 7aad66fac522b2590657df634e8956aea870ece2 · код [a38cf3eecc5711e23a9f222220f9a1509fd6651b](https://github.com/myenotshop/Crypto/tree/a38cf3eecc5711e23a9f222220f9a1509fd6651b/tools/enot-eval) · [критерий до опыта 2b657689072efc6d71803b8fa127649554e37e02](https://github.com/myenotshop/Crypto/commit/2b657689072efc6d71803b8fa127649554e37e02)

Для Стаса — сейчас в таком случае отчёт не строится совсем, даже для участников, которых пропажа цены не касается. Показать можно многое: какие монеты куплены, сколько денег точно свободно, какая монета осталась на руках. Нельзя показывать итог того, кто купил обе, и общий рейтинг. Данные учебные, код проекта не менялся.

## Пример

Счёт 101, комиссия 1 за операцию. A куплена за 40, B за 50. A продавать запрещено, хотя цена 60 известна. B продавать разрешено, но цена не пришла.

| Заявки роли | Свободно | Комиссии | A | B | Итог |
|---|---:|---:|---|---|---|
| A и B | не меньше 9 | 2 или 3 | открыта | неизвестно | неизвестен |
| только A | 60 | 1 | открыта | — | не закрыт |
| только B | не меньше 50 | 1 или 2 | — | неизвестно | неизвестен |
| нет заявок | 101 | 0 | — | — | 0 |

Сверка: 101 − 41 − 51 = 9, 101 − 41 = 60, 101 − 51 = 50. Девять и пятьдесят — нижние границы: B могла быть продана по 1, и комиссия съела бы выручку. Верхней границы нет.

**Контроли**
- **Цена B 70 пришла:** у купившего обе свободно 9 + 69 = 78, комиссии 3, A открыта. У роли с одной B 119, комиссии 2, итог +18.
- **B за 70 не поместилась** (71 больше остатка 60): пропавшая цена B этой роли не касается. Свободно 60, комиссия 1, A открыта.

## Что происходит в коде

1. **`listing_radar` отказывает всем сразу.** `compare` останавливается с `Missing unrelated exit price` в `linked._account`. Условие: одна роль купила обе монеты, и хотя бы в одной ветви продажа одной запрещена, а у другой, разрешённой, нет цены. Недоказанного допуска достаточно, потому что ветвь с запретом тоже считается. Это 15 из 36 сочетаний в каждом наборе с двумя покупками.
2. **Резерв теряется вместе с отчётом.** Он считается после места отказа, хотя от цены не зависит: 41 и 51 списаны, осталось 9.
3. **Известная продажа пропадает и без отказа.** Если A продана по 60, а у B нет цены, штатный частичный счёт заканчивается на 9. Доказано не меньше 68, комиссии 3 или 4.
4. **`case_pairs` не принимает две покупки у одной роли,** даже когда все цены есть: `Expected at most one executed position per role`. Роль B в нём обязана отказаться от всех заявок, иначе `Wrong leader or refusal`. Если у каждой роли не больше одной покупки, запрет A и пропажа цены B показаны верно и раздельно.

## Минимальный контракт

Для каждой роли, по монетам:

| Допуск продажи | Цена есть | Цены нет |
|---|---|---|
| доказан | продана, выручка минус комиссия | неизвестно, продана ли |
| запрещён | открыта, цену не зачислять | открыта, пропажа цены не важна |
| не доказан | две ветви: открыта или продана | неизвестно, продана ли |

- **Показывать всегда при доказанных входах:** купленные монеты и списания, пропуски из-за нехватки денег, состояние каждой монеты, нижнюю границу свободных денег, границы комиссий.
- **Точную сумму** показывать, только когда границы совпали.
- **Итог** показывать, только когда все купленные монеты проданы или покупок не было.
- **Ветви недоказанного допуска общие для всех ролей.** При неизвестном допуске A у роли с одной A свободно 60 или 119, промежуточных значений нет. Нельзя сочетать 60 у одной роли с проданной A у другой.
- **Отказ обязателен:** не доказан допуск входа, порядок сообщений меняет резерв, изменён любой исходный файл. Общий рейтинг не строится, пока хотя бы один итог неизвестен.

## Проверка

- **Перебор.** Три состояния допуска и наличие цены для A и B, 36 сочетаний, пять наборов: 180 случаев. Ещё два контроля с входом B: запрещён и не доказан.
- **Верность.** В 181 случае каждое поле сверено с отдельной моделью, перебирающей все совместимые исходы, цены от 1 до 200. Показанное верно во всех исходах, конечные границы достигаются, неизвестное действительно меняется. При недоказанном входе контракт отказал, как и должен.
- **Совпадение со штатным отчётом.** 147 счетов там, где он даёт суммы.
- **Намеренные ошибки.** Пойманы все шесть, среди них продажа запрещённой A по известной цене 60, показ 9 как точной суммы, итог из свободных денег.
- **Повтор.** 182 случая восстановлены из файлов новыми процессами с тем же результатом, включая сами отказы. Правка каждого из шести файлов отклонена. Повторно раскрыть исход нельзя.
- **Предсказания.** Все пять подтвердились. Предсказание 4 проверено на двух наборах, где роль B отказывается от заявок; в третьем `case_pairs` останавливается раньше, на составе ролей.

## Что можно сделать

1. **Убрать отказ.** В `linked._account` использовать для одного снимка ту же ветвь, что уже действует для нескольких после f767d12. Проверила в копии: все 46 отказов стали отчётами, 12 `incomplete` и 34 `unproven_exit`. Остальные 136 отчётов совпали побайтно. Все точные суммы, известные контракту, есть в `entry_round`. Штатные тесты в копии: 533 из 534. Оставшийся падает и без правки, в облаке нет `tkinter`.
2. **Добавить поля контракта** рядом с резервом. Одна правка из пункта 1 не показывает 68 и состояние каждой монеты.
3. **`case_pairs` пока не расширять.** Его формат рассчитан на одну покупку; для двух нужен отдельный показ по монетам.

## Ограничения

- Один снимок, две монеты, одна пара цен покупки в основном примере, одна единица, комиссия 1. Рынок не оценивался.
- Нижняя граница верна, только если цена продажи не меньше комиссии. Так устроена учебная модель.
- Свободные деньги восстановлены задним числом. Разрешение тратить их в следующем решении отсюда не следует.
- Просадка в контракт не включена и для двух открытых монет не проверялась.
- Правка из пункта 1 — проверка в копии, не готовое изменение. На исходном коде запускала шесть профильных модулей, 41 тест, все прошли; полный набор только на копии.
- Код прочитан до записи критерия, поэтому предсказания отказов не слепые.
- Расход подписки из запуска не виден, признаков 90% не было.

## Как повторить

Python 3.13.18, весь каталог `tools` из a38cf3ee, каталог результатов пустой, меньше минуты на четырёх ядрах.

`env -i PATH=$PATH python3 -I -B mixed.py <tools/enot-eval> <каталог>`

Два полных запуска дали одинаковый вывод. SHA-256: mixed.py `07ef8a1d72ce37c350d0bc602d2e8deb3834cac60080893147d5fa021963c3dc`, вывод `7cf8db39b4bf34d896fc42a53ac43d1e60f3f0823f93940acdfe8c98b38b6321`.

<details><summary>mixed.py</summary>

```python
"""HQ-RISK01-MIXED-EXIT-ONE-SNAPSHOT. python3 -I -B mixed.py <tools/enot-eval> <empty dir>"""
import copy, json, subprocess, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from itertools import product
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import case_pairs, entry_eligibility as entry, equity_grid as eq, linked, listing_radar as lr
import radar_rehearsal as radar, tick_horizon as tape, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import ROLES, T, fx

A, B, C = U = ("AAA#1", "BBB#1", "CCC#1")
D, SID = T+1500, "one:snap"; Q = D+60000
M = lr.Moment(SID, T, T+1000, D, D+500, replace(RULE, end_ms=T, reject_below=150))
PLAN = lr.Plan("mixed", SOURCE, U, (M,), exit_wait_ms=1000, grid=eq.Grid(D, Q+10000, 10000, 5000))
SELL = {A: 60, B: 70}
SETS = dict(each=((A, B), (A,), (B,)), leadA=((A, B), (A,), ()), leadB=((A, B), (B,), ()), single=((A,), (B,), ()))
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=w, last=n, got_ms=got)

# ---------- fixture through the shipped route ----------
def build(root, wish, lead, cost, perm, priced, admit="allow"):
    """perm: uid -> allow/deny/unproven for the sale. admit: state of the entry into B."""
    root.mkdir(parents=True); key = lr.pin(PLAN); names, prefix = lr.before(PLAN, key, SID, [])
    minute = {A: (39, 38, 41, cost[A]), B: (52, 50, 51, cost[B]), C: (24, 25, 25, 24)}
    minute[lead] = (90, 90)+minute[lead][2:]
    msgs = []
    for u in names:
        for i, p in enumerate(minute[u]):
            at = T-60000+i*15000; msgs.append(trade(i+1, at, p, 1, at+30, rule=M.rule, symbol=u))
        msgs.append(count(4, rule=M.rule, symbol=u))
    pick = volume_scan.select(M.rule, SID, M.at_ms, names, sorted(msgs, key=lambda r: r["got_ms"]))
    assert pick["candidates"] == [A, B]
    roster, snap = fx.market("one", M.at_ms); roster.update(at_ms=M.at_ms, source=SOURCE, symbols=list(names))
    snap.update(rejected=pick["rejected"], candidates=[dict(symbol=u, reason="M1", inputs=dict(
        price=fx.obs(cost[u], T+100), oi=fx.obs({A: 900, B: 700}[u], T+100))) for u in (A, B)])
    snap = volume_scan.attach(root/"minute", snap, pick)
    db = trial.j.Journal(":memory:", clock=lambda: M.at_ms)
    try: db.add(roster); db.add(snap); head = db.export(root/"source")
    finally: db.close()
    prefix = lr.seal_snapshot(root, key, SID, prefix, root/"source", head)
    pin = trial.start(root/"trial", root/"source", head, SID, D, dict.fromkeys(ROLES, "x"),
                      [dict(fx.obs(cost[u], T+1100), symbol=u) for u in (A, B)], needs=["oi"],
                      outcome_source=tape.SOURCE, tape_wait_ms=5000)
    for r, want in zip(ROLES, wish):
        ans = {u: decision("now" if u in want else "pass", D, cost[u]) for u in (A, B)}
        trial.run(root/"trial", pin, r, lambda _: ans)
    feed, n = [], 0
    if admit != "allow":
        n = 1; feed.append(change(1, dict(deny="stop", unproven="unclear")[admit], B, D, D+50))
    feed.append(mark(D, n, D+100))
    for u in (A, B):
        if perm[u] != "allow":
            n += 1; feed.append(change(n, dict(deny="stop_exit", unproven="unclear")[perm[u]], u, D+30000, D+30100))
    feed.append(mark(Q, n, Q+100))
    raw = as_bytes(feed); trial.persist(root/"feed", raw)
    ev = lr.Evidence(root/"feed", trial.digest(raw), {SID: prefix})
    scans = {SID: radar.Scan(root/"source", head, (root/"trial", pin), root/"minute")}
    rc = lr.freeze(PLAN, key, ev, scans, [(SID, u, u) for u in (A, B)])
    def world():
        out = {}
        for u in (A, B):
            out[u] = []; stream = "synthetic/trade/v1/"+u
            for i in range(7):
                if i == 6 and not priced[u]: break        # neither the last trade nor its mark
                h = D+10000*i; p = cost[u] if i < 6 else SELL[u]
                out[u] += [dict(kind="trade", stream=stream, seq=i, event_ms=h-1, received_ms=h, price=p),
                           dict(kind="mark", stream=stream, through_ms=h, received_ms=h+500, last_seq=i)]
        return dict(snapshot=SID, messages=out)
    done = [lr.release_next(PLAN, key, ev, scans, rc, [], world)]
    (root/"pins.json").write_text(json.dumps([key, ev.head, prefix, head, pin, rc, done]))

def load(root):
    key, fh, prefix, head, pin, rc, done = json.loads((root/"pins.json").read_text())
    return (PLAN, key, lr.Evidence(root/"feed", fh, {SID: prefix}),
            {SID: radar.Scan(root/"source", head, (root/"trial", pin), root/"minute")}, rc, done)

def attempt(f):
    try: return f(), None
    except ValueError as e: return None, str(e)

# ---------- proposed contract, only from the verified inputs ----------
def contract(args):
    plan, key, ev, scans, rc, done = args
    schedule, k, digest, _, req, sales = lr._bind(*args[:4]); lr._validate(plan, rc, digest, req, sales)
    sessions = linked._verified([scans[SID].ref], rc[1][1][1], done)
    batch = entry.reservations(req, sales, linked._scheduled(sessions, sales), linked)
    if any(r["status"] == "unproven" for r in req): return dict(status="entry_unproven", roles=None)
    prices = sessions[0][1]["future"]["prices"]; can = {r["uid"]: r["status"] for r in sales}
    out = {}
    for role in ROLES:
        books = [v["accounts"][role]["decisions"] for v in batch["variants"]]
        if any(b != books[0] for b in books): return dict(status="entry_order", roles=None)
        gone = {r["uid"] for r in req if r["status"] == "denied"}      # reserved, then released without a fee
        rows = books[0]; bought = [(d["key"][1], d["amount"]) for d in rows if d["action"] == "reserve" and d["key"][1] not in gone]
        lo = hi = linked.INITIAL-sum(a for _, a in bought); fees = [len(bought)*linked.FEE]*2; units = {}
        for u, _ in bought:
            p, state = prices[u], can[u]
            credit = None if p is None else p-linked.FEE
            units[u] = ("held" if state == "denied" else "sale_allowed_no_price" if state == "allowed" and p is None else
                        "closed" if state == "allowed" else "permission_unknown_no_price" if p is None else "permission_unknown")
            if units[u] == "held": continue
            if units[u] == "closed": lo += credit; fees[0] += linked.FEE
            fees[1] += linked.FEE; hi = None if hi is None or credit is None else hi+credit
        settled = all(s == "closed" for s in units.values())
        out[role] = dict(bought=bought, skipped=[d["key"][1] for d in rows if d["action"] == "skip"], units=units,
                         free=[lo, hi], fees=fees, net=lo-linked.INITIAL if settled else None)
    return dict(status="settled" if all(v["net"] is not None for v in out.values()) else "partial", roles=out)

# ---------- own truth: every outcome compatible with the evidence, from the fixture only ----------
TOP = 200
def worlds(cost, perm, priced, admit="allow"):
    def fates(u):
        got = [("sold", SELL[u])] if priced[u] else [("open", 0)]+[("sold", p) for p in range(1, TOP+1)]
        return dict(allow=got, deny=[("open", 0)], unproven=[("open", 0)]+got)[perm[u]]
    return [dict(zip((A, B), f)) for f in product(fates(A), fates(B))]
def account(want, cost, fate, admit):
    free, fees, own, skip = 101, 0, [], []
    for u in (A, B):                                       # OI order
        if u not in want or (u == B and admit == "deny"): continue
        if cost[u]+1 > free: skip.append(u); continue
        free -= cost[u]+1; fees += 1; own.append(u)
    for u in own:
        if fate[u][0] == "sold": free += fate[u][1]-1; fees += 1
    opened = [u for u in own if fate[u][0] == "open"]
    return free, fees, opened, own, skip, None if opened else free-101
def judge(view, wish, cost, perm, priced, admit):
    """every field true in all worlds, every bound reached, every unknown really varies"""
    ws = worlds(cost, perm, priced)
    for role, want in zip(ROLES, wish):
        v = view[role]; rows = [account(want, cost, w, admit) for w in ws]
        free = [r[0] for r in rows]; fees = [r[1] for r in rows]; nets = {r[5] for r in rows}
        assert [u for u, _ in v["bought"]] == rows[0][3] and v["skipped"] == rows[0][4]
        assert all(a == cost[u]+1 for u, a in v["bought"])
        assert v["free"][0] == min(free) and v["fees"] == [min(fees), max(fees)], (v, min(free))
        assert v["free"][1] == max(free) if v["free"][1] is not None else max(free) >= TOP
        assert v["net"] == (nets.pop() if len(nets) == 1 else None)
        for u, s in v["units"].items():
            seen = {u in r[2] for r in rows}
            assert seen == ({True} if s == "held" else {False} if s == "closed" else {True, False}), (u, s, seen)

# ---------- shipped answers ----------
def shipped(args):
    rep, err = attempt(lambda: lr.compare(*args))
    if err: return None, err, None, err
    lr.verify_report(*args, as_bytes(rep))
    sessions = linked._scheduled(linked._verified([args[3][SID].ref], args[4][1][1][1], args[5]), rep["planned_exits"])
    pair, perr = attempt(lambda: (case_pairs.summarize(rep, sessions, PLAN.grid), case_pairs.conditional_facts(rep, sessions)))
    return rep, None, pair, perr
def agree(rep, view):
    """where the shipped report gives settled or open accounts, the sums must match"""
    n = 0
    for w in rep["shared"] or ():
        for role, a in zip(rep["roles"], w["accounts"], strict=True):
            v = view[role]; n += 1
            assert [a["cash"]]*2 == v["free"] and [a["fees"]]*2 == v["fees"] and a["net"] == v["net"]
            assert [k[1] for k in a.get("open_keys", [])] == [u for u, s in v["units"].items() if s == "held"]
    return n

def replay(root):
    args = load(root); rep, err = attempt(lambda: lr.compare(*args))
    return as_bytes([contract(args), err, rep and trial.digest(as_bytes(rep))])

PERM = ("allow", "deny", "unproven")
def cases():
    for (name, wish), pa, pb, qa, qb in product(SETS.items(), PERM, PERM, (True, False), (True, False)):
        lead = wish[1][0]
        yield f"{name}-{pa}-{pb}-{qa:d}{qb:d}", (wish, lead, {A: 40, B: 50}, {A: pa, B: pb}, {A: qa, B: qb}, "allow")
        if name == "leadA":
            yield f"skipB-{pa}-{pb}-{qa:d}{qb:d}", (wish, lead, {A: 40, B: 70}, {A: pa, B: pb}, {A: qa, B: qb}, "allow")
    for admit in ("deny", "unproven"):
        yield f"entryB-{admit}", (SETS["each"], A, {A: 40, B: 50}, {A: "deny", B: "allow"}, {A: True, B: False}, admit)

def one(item):
    name, spec = item; wish, lead, cost, perm, priced, admit = spec
    root = Path(sys.argv[2])/name; build(root, *spec); args = load(root)
    view = contract(args); rep, err, pair, perr = shipped(args); sums = 0
    if admit != "unproven":
        judge(view["roles"], wish, cost, perm, priced, admit)
        if rep: sums = agree(rep, view["roles"])
    # prediction 1, from the fixture only
    bad = False
    for want in wish:
        own = account(want, cost, {A: ("open", 0), B: ("open", 0)}, admit)[3]
        for x, y in ((A, B), (B, A)):
            bad |= x in own and y in own and perm[x] != "allow" and perm[y] != "deny" and not priced[y]
    assert bool(err) == bad and err in (None, "Missing unrelated exit price"), (name, err, bad)
    (root/"result").write_bytes(replay(root))
    tags = ["cells", "radar: "+(err or rep["status"])]
    if not err: tags.append("pairs: "+(perr or ("values" if pair[0] else "facts" if pair[1] else "nothing")))
    hidden = sum(v["net"] is not None for v in view["roles"].values()) if err and view["roles"] else None
    return name.split("-")[0], tags, sums, hidden
def again(root):
    assert replay(root) == (root/"result").read_bytes(), root

def probe(root):
    """in memory only: use the existing multi-snapshot branch for one snapshot as well"""
    src = Path(linked.__file__).read_text(); assert src.count("if len(sessions) > 1:\n                # Never") == 1
    exec(compile(src.replace("if len(sessions) > 1:\n                # Never", "if True:\n                # Never"), linked.__file__, "exec"), linked.__dict__)
    args = load(root); _, err, old = json.loads((root/"result").read_bytes()); rep = lr.compare(*args); lr.verify_report(*args, as_bytes(rep))
    view = contract(args)["roles"]; spec = dict(cases())[root.name]
    if not err: assert trial.digest(as_bytes(rep)) == old; return "unchanged"
    if view:
        for v in rep["entry_round"]["variants"]:
            for r in ROLES: assert [(d["key"][1], d["amount"]) for d in v["accounts"][r]["decisions"] if d["action"] == "reserve"] == [tuple(x) for x in view[r]["bought"]]
    exact = [(r, v["free"][0]) for r, v in (view or {}).items() if v["free"][0] == v["free"][1]]
    got = {r: rep["entry_round"]["variants"][0]["accounts"][r]["settled"] for r in ROLES}
    kept = all(got[r] and got[r]["cash"] == c for r, c in exact)
    return f"was refused, now {rep['status']}, exact roles kept in entry_round: {kept}"

if __name__ == "__main__" and "--replay" in sys.argv:
    roots = sorted(p.parent for p in Path(sys.argv[2]).glob("*/pins.json"))
    if "--probe" in sys.argv:
        with ProcessPoolExecutor(4) as pool: print(dict(sorted(Counter(pool.map(probe, roots, chunksize=4)).items())))
        sys.exit()
    with ProcessPoolExecutor(4) as pool: print(len(list(pool.map(again, roots, chunksize=4))))
elif __name__ == "__main__":
    out = Path(sys.argv[2]); out.mkdir(exist_ok=True); stats, sums, lost = {}, 0, Counter()
    with ProcessPoolExecutor(4) as pool:
        for group, tags, n, hidden in pool.map(one, cases(), chunksize=4):
            stats.setdefault(group, Counter()).update(tags); sums += n
            if hidden is not None: lost[hidden] += 1
    for k, v in stats.items(): print(k, dict(sorted(v.items())))
    print("account sums equal to the shipped report:", sums)
    print("settled roles hidden by a refusal -> cases:", dict(sorted(lost.items(), key=str)))
    def show(name):
        args = load(out/name); rep, err, pair, perr = shipped(args); print("\n#", name, "| radar:", err or rep["status"], "| pairs:", perr)
        view = contract(args); print("  contract", view["status"])
        for r, v in (view["roles"] or {}).items(): print("  ", r, v["bought"], "skip", v["skipped"], v["units"], "free", v["free"], "fees", v["fees"], "net", v["net"])
        if rep:
            for r in ROLES:
                a = [x["accounts"][r] for x in rep["entry_round"]["variants"] or ()]
                print("   reserve", r, [([(d["key"][1], d["action"], d["amount"], d["free"]) for d in x["decisions"]], None if x["settled"] is None else x["settled"]["cash"]) for x in a])
        if pair and pair[0]:
            for r, v in pair[0]["values"].items(): print("   pairs", r, v["state"], "net", v["net"], "fees", v["fees"], "dd", v["valuation"]["drawdown"])
            print("   deltas", pair[0]["pairs"])
        if pair and pair[1]: print("   branches", {str(sorted(k[1] for k in b)): {r: (x["state"], x["minimum"], x["cash"]) for r, x in v.items()} for b, v in pair[1]["branches"].items()})
    for n in ("each-deny-allow-10", "each-deny-allow-11", "each-allow-allow-10", "each-unproven-allow-10", "each-deny-unproven-10", "each-deny-deny-10",
              "leadA-deny-allow-10", "leadA-allow-allow-11", "skipB-deny-allow-10", "single-deny-allow-10", "single-unproven-allow-10", "entryB-deny", "entryB-unproven"): show(n)
    # known sale of A when B has no price: what the shipped partial account keeps
    args = load(out/"each-allow-allow-10"); ses = linked._scheduled(linked._verified([args[3][SID].ref], args[4][1][1][1], args[5]), lr._bind(*args[:4])[5])
    acc = linked._account("local", ses); print("\nshipped partial local:", [(r["action"], r["key"][1], r["after"]) for r in acc["partial"]["sure"]], "bounded", acc["partial"]["bounded"])
    # controls: a cancelled sale price must not leak, tampering must be refused, no outcome rewrite
    bad = copy.deepcopy(contract(load(out/"each-deny-allow-10"))["roles"])
    w = dict(cases())["each-deny-allow-10"]
    for label, edit in (("held A sold at the known 60", lambda b: b["local"].update(free=[68, None])), ("free 9 shown as exact", lambda b: b["local"].update(free=[9, 9])),
                        ("B shown as open", lambda b: b["local"]["units"].update({B: "held"})), ("role B fees 1 exact", lambda b: b["B"].update(fees=[1, 1])),
                        ("net 0 for role A", lambda b: b["A"].update(net=0)), ("net from free cash", lambda b: b["B"].update(net=-51))):
        x = copy.deepcopy(bad); edit(x)
        try: judge(x, w[0], w[2], w[3], w[4], "allow"); print("NOT CAUGHT", label)
        except AssertionError: print("caught:", label)
    root = out/"each-deny-allow-10"
    for f in ("feed", "minute", "source", "trial/local.json", "trial/outcome.json", "trial/brain.jsonl"):
        p = root/f; raw = p.read_bytes(); p.write_bytes(raw+b" "); print("tamper", f, "->", attempt(lambda: contract(load(root)))[1]); p.write_bytes(raw)
    args = load(root); print("second release ->", attempt(lambda: lr.release_next(*args[:5], args[5], lambda: 1/0))[1])
    res = subprocess.run([sys.executable, "-I", "-B", __file__, *sys.argv[1:3], "--replay"], capture_output=True, text=True); print("replayed in a new process:", res.stdout.strip(), res.stderr[-300:])
    res = subprocess.run([sys.executable, "-I", "-B", __file__, *sys.argv[1:3], "--replay", "--probe"], capture_output=True, text=True); print("probe:", res.stdout.strip(), res.stderr[-600:])
```

</details>
