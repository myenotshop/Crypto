# HQ-RISK01-SHARED-UNPRICED-CASH-DELTA · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №373](https://github.com/myenotshop/Crypto/pull/373) eac5a59ae8a10ee6d4ce81ad8c1c698d861c377e · код [f47c292a381b4fb3e875d60b0a91a9a47bee8a83](https://github.com/myenotshop/Crypto/tree/f47c292a381b4fb3e875d60b0a91a9a47bee8a83/tools/enot-eval) · [критерий до опыта 5185259fea1658171ac50b4eac19eaf9dde29fbe](https://github.com/myenotshop/Crypto/commit/5185259fea1658171ac50b4eac19eaf9dde29fbe)

Для Стаса — если оба участника купили одну и ту же монету, а цена её продажи пропала, разницу их свободных денег иногда всё равно можно назвать точно. Для этого должна быть известна судьба всех остальных монет, которые купил только один из них. Это разница денег на счету, а не прибыли, и победителя по ней выбирать нельзя. Данные учебные, код проекта не менялся.

## Критерий

Общая единица — та, которую купили оба, с одним планом, снимком и UID. Она сокращается при любой цене и любом допуске продажи.

**Разность свободных денег точна тогда и только тогда, когда у каждой единицы, купленной только одним из двоих, возможен ровно один вклад:**

| Судьба единицы с ценой покупки c | Вклад |
|---|---|
| вход запрещён, резерв возвращён | 0 |
| куплена, продажа запрещена | −(c+1), цена не нужна |
| куплена, продажа разрешена, цена P | P−c−2 |
| цены нет или допуск не доказан | несколько значений, точной разности нет |

- **Купленное брать из журнала резервов, не из намерений.** Пропущенная из-за денег монета общей не является.
- **Комиссии** проверять отдельно тем же правилом.
- **Разность прибыли** точна, только если у обоих закрыты все покупки. Если закрыты все различающиеся, а продажа общей не запрещена, допустима оговорка «если общая продана, разность прибыли такая же».
- **Рейтинга** эта разность не даёт: для него нужны итоги всех троих.

## Пример

Счёт 101, комиссия 1. A стоит 40, B и C по 50. A продана по 60, B и C разрешены к продаже, но цен нет.

| Роль | Купила | Свободно | Комиссии |
|---|---|---:|---:|
| local | A, B | не меньше 101−41−51+59 = 68 | 3–4 |
| A | A, C | не меньше 68 | 3–4 |
| B | B | не меньше 101−51 = 50 | 1–2 |

- **local − B = +18 точно**, комиссий больше на 2. B общая, остаётся A: 60−40−2.
- **A − B неизвестна.** Границы те же, 68 и 50, но C и B разные. В проверенных исходах от −181 до +217. Это отрицательный контроль: одних раздельных границ недостаточно.

| Что меняем | local − B, деньги | Прибыль |
|---|---:|---|
| A запрещена, цены B нет | −41 точно | неизвестна: это цена удержанной A с комиссией, не убыток |
| допуск A не доказан | −41 или +18 | неизвестна |
| допуск или вход B не доказан, цены нет | +18 точно | +18, только если B продана |
| продажа B запрещена | +18 точно | итогов нет, B открыта у обоих |
| цена B 70 пришла | 137−119 = +18 | +18 |
| B стоит 70, local пропустил её (71 больше 60) | неизвестна | неизвестна |
| то же, цена B 70 пришла | 119−99 = +20 | +20 |

**Крайний случай:** допуск A не доказан, её цена 1. Комиссия съедает выручку, поэтому деньги отличаются ровно на −41, но разность комиссий неизвестна.

## Что общее в модели, а что предположение

**В коде общее:** на снимок и UID одна цена, один допуск, одно время зачисления, одна цена покупки, одна единица, комиссия 1. Поэтому сокращение здесь строгое.

**О реальном исполнении это пришлось бы доказать отдельно:** обе заявки исполнены на вход и выход, в одинаковом объёме, по одинаковой цене и с одинаковой комиссией. Если local продаст B по 69, а B по 70, разность станет 17. Одной записи о рыночной цене недостаточно.

**Одинаковое название не доказывает общность.** Сравнила local одного прогона с B другого, цены B нет в обоих:

| Второй прогон | Ключ план + снимок + UID | Снимок + UID | Только UID |
|---|---|---|---|
| тот же | 18 | 18 | 18 |
| другой источник | нет ответа | ложные 18 | ложные 18 |
| другой момент | нет ответа | ложные 18 | ложные 18 |
| другой момент и имя снимка | нет ответа | нет ответа | ложные 18 |

При ценах B 70 и 200 у двух источников настоящая разность −112. Имя потока `synthetic/trade/v1/<UID>` во всех прогонах одинаковое и источник не различает. `price_message_ids` тоже не подходит: проверка исхода принимает один номер для двух монет с ценами 60 и 70, он описывает доставку.

## Проверка

- **Объём:** 892 неполных случая, 2676 пар. Три набора покупок, все сочетания допусков продажи и наличия цен, отдельно запрет и неизвестность входа.
- **Правда из штатного кода:** 275 полностью известных случаев посчитаны `listing_radar.compare`. Каждый неполный сверен со всеми совместимыми. В 1078 парах точная разность не менялась ни разу, в остальных 1598 действительно менялась. Комиссии и безусловная прибыль тоже совпали.
- **Польза:** в 334 парах разность точна, хотя хотя бы один из счетов не определён.
- **Штатный отчёт** ни в одной из 334 не дал общих счетов: 153 отказа `Missing unrelated exit price`, 135 `unproven_exit`, 46 `incomplete`. `case_pairs` не показал разность ни разу: 181 отказ по составу ролей, 153 без отчёта.
- **Ложные упрощения пойманы:** вычитание нижних границ — 1598 пар, пропавшая цена как удержание — 1000, разность денег как прибыль — 961, неизвестный допуск как запрет — 556, общность по намерению — 215.
- **Предсказания** подтвердились все пять. Изменённый файл допусков отклонён.

## Что можно сделать

1. После устранения общего отказа считать разность из разбора по монетам, не из границ счетов. Ключ — план, снимок, UID.
2. Подпись: «свободных денег больше на 18, итог неизвестен». Рядом показывать удержанные монеты. Без слов «лучше» и «прибыль».
3. Условие `_differences` в `case_pairs` верно, но покрывает только одну одинаковую покупку. Расширять его не нужно, лучше отдельный расчёт.

## Ограничения

- Один M1, до двух покупок у роли, одна единица, комиссия 1. Рынок не оценивался.
- Пропавшая цена проверена на значениях 1, 200 и одном промежуточном. Для остальных цен вывод следует из формулы.
- Условие необходимо, если исходы разных монет независимы. Если допуски связаны одним пропуском в журнале, часть сочетаний может быть невозможна, и правило окажется излишне осторожным.
- Разность относится к концу одного решения. Общая неизвестная выручка может позволить следующую покупку одному и не хватить другому, тогда +18 дальше не переносится. Этого я не запускала.
- Стоимость открытых монет и просадка не рассматривались.
- Код и №372 прочитаны до критерия, предсказания не слепые.
- Прошли шесть профильных модулей тестов, полный набор не запускала. Расход подписки из запуска не виден, признаков 90% не было.

## Как повторить

Python 3.13.18, весь каталог `tools` из f47c292a, каталог результатов пустой, около 40 секунд на четырёх ядрах. Два полных запуска дали одинаковый вывод.

`env -i PATH=$PATH python3 -I -B delta.py <tools/enot-eval> <каталог>`

SHA-256: delta.py `73cf896f522210214f90c7bd962e087423629ae310856d690a577d187939cf1d`, вывод `d2948bf39cbc85b1182d118a8f6757bde4063f47a3e59a1d48ff89d000ed67e4`.

<details><summary>delta.py</summary>

```python
"""HQ-RISK01-SHARED-UNPRICED-CASH-DELTA. python3 -I -B delta.py <tools/enot-eval> <empty dir>"""
import json, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from itertools import combinations, product
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import case_pairs, entry_eligibility as entry, equity_grid as eq, linked, listing_radar as lr
import radar_rehearsal as radar, tick_horizon as tape, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE
from test_m1_turnover import RULE, count, trade
from test_trial import ROLES, T, fx

A, B, C = U = ("AAA#1", "BBB#1", "CCC#1"); Z = "ZZZ#1"
SELL = {A: 60, B: 70, C: 55}; PAIRS = list(combinations(ROLES, 2))
COST = dict(main={A: 40, B: 50, C: 50}, skip={A: 40, B: 70, C: 50}); COST["twin"] = COST["main"]
WISH = dict(main=((A, B), (A, C), (B,)), twin=((A, B), (A, B), (B,))); WISH["skip"] = WISH["main"]

# ---------- fixture through the shipped route ----------
def build(root, kind, units, t=T, source=SOURCE, sid="one:snap"):
    """units: uid -> (entry, sale, price or None)"""
    cost, wish, d = COST[kind], WISH[kind], t+1500; q = d+60000
    m = lr.Moment(sid, t, t+1000, d, d+500, replace(RULE, end_ms=t, reject_below=150))
    plan = lr.Plan("delta", source, U+(Z,), (m,), exit_wait_ms=1000, grid=eq.Grid(d, q+10000, 10000, 5000))
    root.mkdir(parents=True); key = lr.pin(plan); names, prefix = lr.before(plan, key, sid, []); msgs = []
    for u in names:
        c = cost.get(u, 24)
        for i, p in enumerate((24, 25, 25, 24) if u == Z else (c, 60+90*(u == A), 60, c)):
            msgs.append(trade(i+1, t-60000+i*15000, p, 1, t-59970+i*15000, rule=m.rule, symbol=u))
        msgs.append(count(4, rule=m.rule, symbol=u))
    pick = volume_scan.select(m.rule, sid, m.at_ms, names, sorted(msgs, key=lambda r: r["got_ms"]))
    assert pick["candidates"] == list(U), pick["candidates"]
    roster, snap = fx.market(sid.split(":")[0], m.at_ms); roster.update(at_ms=m.at_ms, source=source, symbols=list(names))
    snap.update(rejected=pick["rejected"], candidates=[dict(symbol=u, reason="M1", inputs=dict(
        price=fx.obs(cost[u], t+100), oi=fx.obs({A: 900, B: 700, C: 500}[u], t+100))) for u in U])
    snap = volume_scan.attach(root/"minute", snap, pick)
    db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
    try: db.add(roster); db.add(snap); head = db.export(root/"source")
    finally: db.close()
    prefix = lr.seal_snapshot(root, key, sid, prefix, root/"source", head)
    pin = trial.start(root/"trial", root/"source", head, sid, d, dict.fromkeys(ROLES, "x"),
                      [dict(fx.obs(cost[u], t+1100), symbol=u) for u in U], needs=["oi"],
                      outcome_source=tape.SOURCE, tape_wait_ms=5000)
    for r, want in zip(ROLES, wish):
        ans = {u: decision("now" if u in want else "pass", d, cost[u]) for u in U}
        trial.run(root/"trial", pin, r, lambda _: ans)
    feed = []; n = 0
    def say(what, u, at, got): feed.append(dict(seq=n, kind=what, uid=u, effective_ms=at, got_ms=got, source=source))
    def mark(w): feed.append(dict(kind="mark", source=source, through_ms=w, last=n, got_ms=w+100))
    for u in U:
        if units[u][0] != "allow": n += 1; say(dict(deny="stop", unproven="unclear")[units[u][0]], u, d, d+50)
    mark(d)
    for u in U:
        if units[u][0] == "allow" and units[u][1] != "allow":
            n += 1; say(dict(deny="stop_exit", unproven="unclear")[units[u][1]], u, d+30000, d+30100)
    mark(q); raw = as_bytes(feed); trial.persist(root/"feed", raw)
    ev = lr.Evidence(root/"feed", trial.digest(raw), {sid: prefix})
    scans = {sid: radar.Scan(root/"source", head, (root/"trial", pin), root/"minute")}
    rc = lr.freeze(plan, key, ev, scans, [(sid, u, u) for u in U])
    def world():
        out = {}
        for u in U:
            out[u] = []; stream = "synthetic/trade/v1/"+u
            for i in range(7):
                h = d+10000*i; p = cost[u] if i < 6 else units[u][2]
                if p is None: break
                out[u] += [dict(kind="trade", stream=stream, seq=i, event_ms=h-1, received_ms=h, price=p),
                           dict(kind="mark", stream=stream, through_ms=h, received_ms=h+500, last_seq=i)]
        return dict(snapshot=sid, messages=out)
    done = [lr.release_next(plan, key, ev, scans, rc, [], world)]
    return plan, key, ev, scans, rc, done

# ---------- the criterion, from verified inputs only ----------
def books(args):
    """role -> {identity: (amount, possible cash effects, possible fees, state)}, None = every price >= 1"""
    plan, key, ev, scans, rc, done = args; sid = plan.moments[0].snapshot
    _, _, digest, _, req, sales = lr._bind(*args[:4]); lr._validate(plan, rc, digest, req, sales)
    ses = linked._verified([scans[sid].ref], rc[1][1][1], done)
    batch = entry.reservations(req, sales, linked._scheduled(ses, sales), linked)
    into = {r["uid"]: r["status"] for r in req}; out = {r["uid"]: r["status"] for r in sales}
    price = ses[0][1]["future"]["prices"]; res = {}
    for role in ROLES:
        rows = [v["accounts"][role]["decisions"] for v in batch["variants"]]; assert all(r == rows[0] for r in rows)
        res[role] = {}
        for r in rows[0]:
            u, amount = r["key"][1], r["amount"]
            if r["action"] != "reserve" or into[u] == "denied": continue
            cash, fees, state = set(), set(), set()
            if into[u] == "unproven": cash.add(0); fees.add(0); state.add("refused")
            if out[u] != "allowed" or price[u] is None: cash.add(-amount); fees.add(1); state.add("held")
            if out[u] != "denied":
                cash.add(None if price[u] is None else price[u]-1-amount); fees.add(2); state.add("closed")
            res[role][(key, sid, u)] = amount, cash, fees, state
    return res
def difference(x, y):
    """exact differences or None. x, y: books of two accounts, possibly from different plans"""
    odd = [(1, x[k]) for k in x.keys()-y.keys()]+[(-1, y[k]) for k in y.keys()-x.keys()]
    both = [x[k] for k in x.keys() & y.keys()]
    one = lambda i: sum(s*next(iter(v[i])) for s, v in odd) if all(len(v[i]) == 1 and None not in v[i] for _, v in odd) else None
    cash = one(1); every = [v for _, v in odd]+both
    closed = all(v[3] == {"closed"} for v in every)
    given = all(v[3] == {"closed"} for _, v in odd) and all("closed" in v[3] for v in both)
    return dict(cash=cash, fees=one(2), net=cash if closed else None, net_if_shared_sold=cash if given else None)
def bounds(x):
    lo = 101+sum(min(-v[0] if c is None else c for c in v[1]) for v in x.values())
    hi = None if any(None in v[1] for v in x.values()) else 101+sum(map(max, (v[1] for v in x.values())))
    return lo, hi, sum(min(v[2]) for v in x.values()), sum(max(v[2]) for v in x.values())

# ---------- shipped answers ----------
def attempt(f):
    try: return f(), None
    except ValueError as e: return None, str(e)
def settled(args):
    rep = lr.compare(*args); v, = rep["entry_round"]["variants"]
    res = {r: [v["accounts"][r]["settled"][k] for k in ("cash", "fees", "net")] for r in ROLES}
    if rep["shared"] and not any(a["status"] == "denied" for a in rep["attempts"]):
        w, = rep["shared"]
        assert [[a[k] for k in ("cash", "fees", "net")] for a in w["accounts"]] == list(res.values())
    return res
def label(units): return "_".join("-".join(map(str, units[u])) for u in U)
HELD, GONE = ("allow", "deny"), ("deny", "allow")
def full(u): return [HELD+(SELL[u],), GONE+(SELL[u],)]+[("allow", "allow", p) for p in (SELL[u], 1, 200)]
def fates(unit, u):
    """complete units compatible with an incomplete one"""
    a, s, p = unit; got = []
    if a != "allow": got.append(GONE+(SELL[u],))
    if a == "deny": return got
    if s != "allow" or p is None or a == "unproven": got.append(HELD+(SELL[u],))
    if s != "deny": got += [("allow", "allow", x) for x in ((SELL[u], 1, 200) if p is None else (p,))]
    return got
def library(kind):
    return [dict(zip(U, x)) for x in product(*[full(u) if any(u in w for w in WISH[kind]) else [("allow", "allow", SELL[u])] for u in U])]
def evidence(kind):
    used = [u for u in U if any(u in w for w in WISH[kind])]; seen = {}
    def add(c): c = {**{u: ("allow", "allow", SELL[u]) for u in U}, **c}; seen[label(c)] = c
    for x in product(*[product(("allow",), ("allow", "deny", "unproven"), (SELL[u], None)) for u in used]): add(dict(zip(used, x)))
    for u, e, p in product(used, ("deny", "unproven"), (0, 1)):          # entry controls
        for x in product(*[product(("allow",), ("allow", "deny"), (SELL[v], None)) for v in used if v != u]):
            add({u: (e, "allow", SELL[u] if p else None), **dict(zip([v for v in used if v != u], x))})
    for u in used: add({u: ("allow", "unproven", 1)})                    # credit equals the fee
    return list(seen.values())
def lib_job(job): kind, i, units = job; return kind, label(units), settled(build(Path(sys.argv[2])/"lib"/kind/str(i), kind, units))
def ev_job(job):
    kind, i, units = job; args = build(Path(sys.argv[2])/"ev"/kind/str(i), kind, units); b = books(args)
    rep, err = attempt(lambda: lr.compare(*args)); shown, pair = None, None
    if rep:
        ses = linked._scheduled(linked._verified([args[3]["one:snap"].ref], args[4][1][1][1], args[5]), rep["planned_exits"])
        got, pair = attempt(lambda: case_pairs.summarize(rep, ses, args[0].grid)); shown = bool(got and got["pairs"])
    return kind, units, b, err or rep["status"], bool(rep and rep["shared"]), pair, shown

def wrong(name, b, x, y, units, kind):
    """plausible but false shortcuts; returns a claimed exact cash difference or None"""
    if name == "difference of lower bounds": return bounds(b[x])[0]-bounds(b[y])[0]
    if name == "shared by intent, skip ignored":
        w = dict(zip(ROLES, WISH[kind])); odd = set(w[x]) ^ set(w[y])
        ks = {r: {k: v for k, v in b[r].items() if k[2] in odd} for r in (x, y)}; return difference(ks[x], ks[y])["cash"]
    if name == "unproven treated as denied":
        f = lambda r: {k: (v[0], {-v[0]} if units[k[2]][1] == "unproven" else v[1])+v[2:] for k, v in b[r].items()}; return difference(f(x), f(y))["cash"]
    if name == "missing price treated as held":
        f = lambda r: {k: (v[0], {-v[0]} if None in v[1] else v[1])+v[2:] for k, v in b[r].items()}; return difference(f(x), f(y))["cash"]

if __name__ == "__main__":
    out = Path(sys.argv[2]); kinds = ("main", "skip", "twin"); lib = {}; stat = Counter(); bad = Counter(); ship = Counter(); show = {}
    libs = [(k, i, u) for k in kinds for i, u in enumerate(library(k))]; evs = [(k, i, u) for k in kinds for i, u in enumerate(evidence(k))]
    with ProcessPoolExecutor(4) as pool:
        for k, l, r in pool.map(lib_job, libs, chunksize=4): lib[k, l] = r
        for kind, units, b, status, ranked, perr, shown in pool.map(ev_job, evs, chunksize=4):
            worlds = [lib[kind, label(dict(zip(U, x)))] for x in product(*[fates(units[u], u) for u in U])]
            for r in ROLES:
                lo, hi, f0, f1 = bounds(b[r]); cash = [w[r][0] for w in worlds]; fee = [w[r][1] for w in worlds]
                assert lo == min(cash) and (hi is None or hi == max(cash)) and (f0, f1) == (min(fee), max(fee)), (kind, units, r)
            for x, y in PAIRS:
                d = difference(b[x], b[y]); stat["pairs", kind] += 1
                for i, f in enumerate(("cash", "fees")):
                    vals = {w[x][i]-w[y][i] for w in worlds}
                    assert vals == {d[f]} if d[f] is not None else len(vals) > 1, (kind, units, x, y, f, d, vals)
                nets = {None if None in (w[x][2], w[y][2]) else w[x][2]-w[y][2] for w in worlds}
                assert (nets == {d["net"]}) if d["net"] is not None else (None in nets or len(nets) > 1), (kind, units, x, y, nets)
                if d["net_if_shared_sold"] is not None: assert nets-{None} == {d["net_if_shared_sold"]}, (kind, units, nets)
                else: assert len(nets-{None}) != 1 or any(units[u][0] == "unproven" or units[u][1] == "unproven" for u in U), (kind, units, x, y, nets)
                hidden = d["cash"] is not None and any(None in v[1] or len(v[1]) > 1 for r in (x, y) for v in b[r].values())
                stat["exact cash", kind] += d["cash"] is not None; stat["exact cash, both or one account open-ended", kind] += hidden
                stat["exact cash, net unknown", kind] += d["cash"] is not None and d["net"] is None
                stat["exact cash, fees not", kind] += d["cash"] is not None and d["fees"] is None
                if hidden: ship["report "+status+", joint accounts "+str(ranked)] += 1
                if hidden: ship["case_pairs: "+str(perr or ("no report" if shown is None else shown))] += 1
                for n in ("difference of lower bounds", "shared by intent, skip ignored", "unproven treated as denied", "missing price treated as held"):
                    v = wrong(n, b, x, y, units, kind)
                    bad[n] += v is not None and {w[x][0]-w[y][0] for w in worlds} != {v}
                bad["cash difference shown as net"] += d["cash"] is not None and nets != {d["cash"]}
            show[kind, label(units)] = {r: bounds(b[r]) for r in ROLES}, {x+"-"+y: difference(b[x], b[y]) for x, y in PAIRS}, status, \
                {x+"-"+y: sorted({w[x][0]-w[y][0] for w in worlds}) for x, y in PAIRS}
    print("complete cases", len(libs), "incomplete cases", len(evs))
    for k, v in sorted(stat.items()): print(k, v)
    print("exact but hidden differences, shipped answer:"); [print("  ", v, k) for k, v in sorted(ship.items())]
    print("false shortcuts caught:"); [print("  ", v, k) for k, v in bad.items()]
    ok = lambda u, p=0: ("allow", "allow", p or SELL[u]); no = ("allow", "allow", None)
    for name, kind, un in (("B,C unpriced", "main", {A: ok(A), B: no, C: no}), ("A denied, B,C unpriced", "main", {A: HELD+(60,), B: no, C: no}),
                           ("A unproven, B unpriced", "main", {A: ("allow", "unproven", 60), B: no, C: ok(C)}),
                           ("B unproven and unpriced", "main", {A: ok(A), B: ("allow", "unproven", None), C: ok(C)}),
                           ("B sale denied", "main", {A: ok(A), B: HELD+(70,), C: ok(C)}),
                           ("B recovered", "main", {A: ok(A), B: ok(B), C: ok(C)}), ("B entry unproven", "main", {A: ok(A), B: ("unproven", "allow", None), C: ok(C)}),
                           ("skip, B unpriced", "skip", {A: ok(A), B: no, C: ok(C)}), ("skip, B recovered", "skip", {A: ok(A), B: ok(B), C: ok(C)}),
                           ("A unproven at price 1", "main", {A: ("allow", "unproven", 1), B: ok(B), C: ok(C)})):
        b, d, s, t = show[kind, label(un)]; print("\n#", name, "| shipped:", s)
        for r in ROLES: print("  ", r, "free", b[r][:2], "fees", b[r][2:])
        for p in d: print("  ", p, d[p], "seen", t[p])
    # identity: same names, another feed source / another moment / another snapshot id
    base = build(out/"id"/"base", "main", {A: ok(A), B: no, C: no}); print("\n# identity")
    week = 7*86400000
    for name, kw in (("same source and moment", {}), ("other source", dict(source="other-fixture")), ("other moment", dict(t=T+week)),
                     ("other moment and snapshot", dict(t=T+week, sid="two:snap")), ("other source, moment and snapshot", dict(t=T+week, sid="two:snap", source="other-fixture"))):
        other = build(out/"id"/name.replace(" ", "-"), "main", {A: ok(A), B: no, C: no}, **kw); x, y = books(base)["local"], books(other)["B"]
        short = lambda b, n: {k[-n:]: v for k, v in b.items()}
        streams = [trial._plan(*r[3][r[0].moments[0].snapshot].ref)["tape"]["streams"][B] for r in (base, other)]
        refs = [r[3][r[0].moments[0].snapshot].ref for r in (base, other)]
        _, e = attempt(lambda: list(linked._inputs(refs)))
        print("  ", name, "| full key", difference(x, y)["cash"], "| snapshot+uid", difference(short(x, 2), short(y, 2))["cash"], "| uid", difference(short(x, 1), short(y, 1))["cash"],
              "| same stream label", streams[0] == streams[1], "| linked._inputs:", e or "accepted")
    late = build(out/"id"/"base70", "main", {A: ok(A), B: ok(B), C: no}); far = build(out/"id"/"far200", "main", {A: ok(A), B: ok(B, 200), C: no}, source="other-fixture")
    print("   recovered prices 70 and 200 at two sources:", difference(books(late)["local"], books(far)["B"])["cash"])
    # one message id does not mean one price
    p = trial._plan(*late[3]["one:snap"].ref); h = p["input"]["decision_ms"]+60000
    f = dict(snapshot="one:snap", through_ms=h, prices={A: 60, B: 70, C: 55}, received_ms=dict.fromkeys(U, h), price_message_ids={A: "m", B: "m"})
    print("   one message id, prices 60 and 70:", attempt(lambda: trial._validate_outcome(f, p, 60000))[1] or "accepted")
    late[2].path.write_bytes(late[2].path.read_bytes()+b" "); print("   changed feed:", attempt(lambda: books(late))[1])
```

</details>
