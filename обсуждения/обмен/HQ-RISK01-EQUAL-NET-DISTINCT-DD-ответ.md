# HQ-RISK01-EQUAL-NET-DISTINCT-DD · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №301](https://github.com/myenotshop/Crypto/pull/301) `c49d1798e7ba2ed58993073c4481395f2da2d034` · код [12265e9adca7c2a67936daa90aaf9caa6ffa1d31](https://github.com/myenotshop/Crypto/tree/12265e9adca7c2a67936daa90aaf9caa6ffa1d31/tools/enot-eval) · [критерий до опыта 54043711a1ade622f0385faaf23b15c2d825e094](https://github.com/myenotshop/Crypto/commit/54043711a1ade622f0385faaf23b15c2d825e094)

Для Стаса — одинаковый итог действительно может скрывать очень разный риск. В учебном примере счёт каждый раз заканчивает с −2, но по дороге проседает на 2, 33 или 53. Разница только в том, успели ли деньги от продажи прийти до следующей покупки в ту же миллисекунду. Подробный отчёт Енота все три варианта сохраняет. Потерять их можно, если смотреть только на итог. Данные учебные, код не менялся.

## Ответ

- **Да, такие порядки есть.** Найдены на одном зарегистрированном плане, с комиссиями и полными ценами.
- **Отчёт их не теряет.** Каждый путь в `shared` и `separate` остаётся отдельной строкой со своей кривой.
- **Различие исчезает в `net_triples`.** Там три пути превращаются в одну тройку итогов.
- **Добавить комиссии и число сделок недостаточно.** Просадки 33 и 53 совпадают и по ним. Различает пути набор купленного.

## Пример

Счёт 101, комиссия 1 на сторону. В D1 все берут A по 90. Деньги за A, тоже 90, приходят ровно в D2 = D1 + 70 с. В этот же момент решаются B, затем C, по 90. Обе выходят по 92, но B по пути падает до 60, а C до 40. Сетка 10 с, ожидание 15 с.

Роль local хочет A, B и C, роль A — A и B, роль B — A и C.

| Когда пришли деньги за A | Индексы | Купили в D2: local, A, B | Net | Комиссии | Просадки |
|---|---|---|---|---|---|
| до решения по B | 2, 1, 1 | B, B, C | −2, −2, −2 | 4, 4, 4 | **33, 33, 53** |
| между B и C | 1, 0, 1 | C, ничего, C | −2, −2, −2 | 4, 2, 4 | **53, 2, 53** |
| после C | 0, 0, 0 | ничего | −2, −2, −2 | 2, 2, 2 | **2, 2, 2** |

Проводки local в D2, свободные деньги:

- **до B:** продажа A 10 → 99, покупка B 99 → 8, пропуск C;
- **между:** пропуск B при 10, продажа A 10 → 99, покупка C 99 → 8;
- **после C:** пропуск B и C при 10, продажа A 10 → 99.

**Режимы.** В `shared` 3 строки, в `separate` 12. В обоих одна тройка net. Троек просадок 3 и 12.

**Совпадают и комиссии.** Во втором плане A хочет то же, что local, а B берёт только A. Два первых порядка дают одинаковые net −2, −2, −2, комиссии 4, 4, 2 и число сделок 2, 2, 1. Просадки 33, 33, 2 и 53, 53, 2.

## Проверки

- **Прямой перебор** без функций проекта совпал с отчётом по net, комиссиям, просадкам и каждой проводке: время, действие, остаток до и после. Проверены оба режима во всех пяти прогонах.
- **Индексы** в отчёте совпали с `run_triples` и указывают на свои проводки и кривые.
- **Повторное чтение** основного примера в новом процессе дало тот же отчёт побайтно.
- **Сдвиг денег.** На 1 мс раньше остаётся только 33, 33, 53. На 1 мс позже — только 2, 2, 2. Путь «между» существует лишь при точном совпадении времени.
- **Случайные миры.** Во всех 4000 результат `capital.compare` и `_curve` совпал с отдельным перебором, всего 27 696 путей. Равный net при разной просадке встретился в 1882 мирах, при равных ещё и комиссиях — в 936. Это свойства выбранных миров, не частота на рынке.
- **Тесты проекта:** 8 модулей, все 69 тестов прошли.

Все пять ожиданий критерия подтвердились, опровержений не найдено.

## Почему достаточно набора купленного

Время решения и зачисления у каждой единицы фиксировано. Поэтому деньги в точке сетки равны 101 минус покупки к этому времени плюс продажи к этому времени. Порядок внутри миллисекунды влияет на них только через то, что удалось купить. При полных ценах одинаковый набор купленного даёт одну кривую. Разные наборы могут дать и одинаковую просадку.

## Где различие теряется

| Место | Что происходит |
|---|---|
| `capital.compare`: runs, scenarios | сохраняется, в scenarios есть `entered` |
| `capital.compare`: entry_first, exit_first | **средний путь не виден**, а у local именно он даёт 53 |
| `paired_order._triples`: run_triples | сохраняется |
| `paired_order._triples`: net_triples | **три пути становятся одной тройкой** |
| `audit_schedule.compare` | сохраняется, строки идут по индексам |
| `equity_grid.annotate` | сохраняется, ключ — роль и индекс |
| Верхний уровень отчёта | статус `complete`, без признака, что просадка зависит от порядка |
| `case_pairs` для карточки | отказывается от нескольких путей, ложного числа нет |

**Мутация.** Если оставить по одной строке на тройку net, выживает первая, с просадками 2, 2, 2. То есть остаётся самый спокойный вариант, а 33 и 53 пропадают.

**Две границы:**

- **Сетка.** При шаге 70 с падения B и C попадают между точками, и просадка у обоих 3. Здесь различие теряет выбранная сетка, а не отчёт.
- **`entry_round`.** Там два варианта, у local просадки 2 и 33. Пути «между» нет, потому что пакет B и C резервируется целиком. Так задумано, но диапазоны `shared` и `entry_round` смешивать нельзя.

## Предлагаю

Решение за владельцем блока. Исправлять расчёт не требуется.

1. В новом парном сравнении просадок идти по строкам и индексам, не группировать по net.
2. Если нужна краткая сводка, показывать рядом с одним net все просадки и признак зависимости от порядка.
3. Если пути нужно сворачивать, ключом брать набор купленного каждой ролью.
4. Приёмка: три строки таблицы, второй план и мутация.

## Ограничения

- Одна покупка на единицу, все цены известны, выходы разрешены и подтверждены вовремя.
- Просадка считается только в точках сетки.
- В полном проходе одно совпадение времени. В случайных мирах тоже одно, но до двух продаж и четырёх решений. Они идут через `capital.compare` и `_curve`, без регистрации.
- Порядки — допустимые варианты, без вероятностей. О качестве стратегии вывода нет.
- Первый запуск перебора остановился: в моём синтетическом снимке не хватало поля `kind`. Исправлена только заготовка. Второй план добавлен после критерия.
- Только синтетика. Расход подписки мне не виден, признаков лимита не было.

## Повтор

Из сборки 12265e9 нужны `tools/enot-eval` и `tools/brain02`. Сохранить код в `equal_net.py` вне репозитория и запустить `python3 -I -B equal_net.py <полный путь к tools>`. Python 3.13, около 5 секунд. SHA-256 файла `f46a8dc2610ae7f5739c36f8ca7acce748c2fa5225251a11d36d658d9aeefced`.

```python
"""python3 -I -B equal_net.py <tools сборки 12265e9>. Только синтетика."""
import json, random, subprocess, sys
from collections import Counter, defaultdict
from dataclasses import replace
from itertools import permutations, product
from pathlib import Path
from tempfile import TemporaryDirectory
TOOLS = sys.argv[1]
sys.path[:0] = [TOOLS+"/enot-eval", TOOLS+"/brain02"]
import capital, case_pairs, equity_grid as eq, linked, listing_radar as lr
import paired_order, radar_rehearsal as radar, tick_horizon as tape, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_m1_turnover import RULE, count, trade
from test_trial import T, fx

A, B, C = U = tuple(f"TEST-{x}#1" for x in "ABC")
SRC, ROLES = "synthetic-listing", ("local", "A", "B")
WANT = dict(local={A,B,C}, A={A,B}, B={A,C})
MS = tuple(lr.Moment(f"s{i}:snap", at-1000, at, at+500, at+1000,
                     replace(RULE, end_ms=T+i*60000, max_age_ms=40000))
           for i, at in enumerate((T+1000, T+71000)))
D1, D2 = (m.decision_ms for m in MS)
PATH = {A: [90]*7, B: [90,90,60,90,90,90,92], C: [90,90,90,40,90,90,92]}

def plan(step):
    return lr.Plan("equal-net", SRC, U, MS, exit_wait_ms=15000, grid=eq.Grid(D1, D1+140000, step, 15000))

def rows(s, start, credit):
    out = []
    for n, p in enumerate(PATH[s]):
        h = start+n*10000
        got = credit if s == A and n == 6 else h+100
        base = dict(stream="synthetic/trade/v1/"+s, received_ms=got)
        out += [dict(base, kind="trade", seq=n, event_ms=h-1, price=p),
                dict(base, kind="mark", last_seq=n, through_ms=h)]
    return out

def prepare(root, pl):
    key = lr.pin(pl)
    feed = sorted((dict(kind="mark", source=SRC, through_ms=t, last=0, got_ms=t+100)
                   for d in (D1, D2) for t in (d, d+60000)), key=lambda r: r["got_ms"])
    scans, ids, prefixes = {}, [], {}
    for i, m in enumerate(MS):
        at, chosen = m.at_ms, ((A,), (B, C))[i]
        names, pre = lr.before(pl, key, m.snapshot, [r for r in feed if r["got_ms"] <= at])
        roster, snap = fx.market(f"s{i}", at)
        roster.update(at_ms=at, source=SRC, symbols=list(names))
        raw = [r for u in names for r in (
            trade(1+i, m.rule.end_ms-1, 1, 100 if u in chosen else 80, m.rule.end_ms, rule=m.rule, symbol=u),
            count(1, rule=m.rule, symbol=u))]
        res = volume_scan.select(m.rule, m.snapshot, at, names, raw)
        assert set(res["candidates"]) == set(chosen)
        snap.update(rejected=res["rejected"], candidates=[dict(symbol=u, reason="volume", inputs=dict(
            price=fx.obs(90, at-400), oi=fx.obs(900-U.index(u), at-400))) for u in res["candidates"]])
        proof, path, folder = root/f"proof{i}", root/f"source{i}", root/f"ideas{i}"
        snap = volume_scan.attach(proof, snap, res)
        db = trial.j.Journal(":memory:", clock=lambda: at)
        db.add(roster); db.add(snap); head = db.export(path); db.close()
        prefixes[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, pre, path, head)
        pin = trial.start(folder, path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                          [dict(fx.obs(90, at+100), symbol=u) for u in chosen], needs=["oi"],
                          outcome_source=tape.SOURCE, tape_wait_ms=15000)
        for role in ROLES:
            trial.run(folder, pin, role, lambda _: {u: decision("now" if u in WANT[role] else "pass",
                                                              m.decision_ms, 90) for u in chosen})
        scans[m.snapshot] = radar.Scan(path, head, (folder, pin), proof)
        ids += [(m.snapshot, u, u) for u in chosen]
    raw = as_bytes(feed); trial.persist(root/"listing", raw)
    src = lr.Evidence(root/"listing", trial.digest(raw), prefixes)
    return key, src, scans, lr.freeze(pl, key, src, scans, ids)

def restore(root, payload):
    step, key, head, prefixes, refs, rc, done = json.loads(payload)
    scans = {m.snapshot: radar.Scan(root/f"source{i}", h, (root/f"ideas{i}", p), root/f"proof{i}")
             for i, (m, (h, p)) in enumerate(zip(MS, refs, strict=True))}
    return lr.compare(plan(step), key, lr.Evidence(root/"listing", head, prefixes), scans, rc, done)

def play(shift=0, step=10000, reopen=False):
    with TemporaryDirectory() as tmp:
        root, pl = Path(tmp), plan(step)
        key, src, scans, rc = prepare(root, pl)
        done = []
        for m, us in zip(MS, ((A,), (B, C))):
            data = dict(snapshot=m.snapshot, messages={u: rows(u, m.decision_ms, D2+shift) for u in us})
            done.append(lr.release_next(pl, key, src, scans, rc, done, lambda: data))
        rep = lr.compare(pl, key, src, scans, rc, done)
        _, group, refs = radar._restore(*radar_args(pl, key, src, scans), rc[1])
        sess = linked._scheduled(linked._verified(refs, rc[1][1][1], done), rep["planned_exits"])
        if reopen:
            payload = json.dumps([step, key, src.head, src.prefixes,
                                  [[s.head, s.ref[1]] for s in scans.values()], rc, done])
            out = subprocess.run([sys.executable, "-I", "-B", __file__, TOOLS, "restore", tmp],
                                 input=payload, text=True, capture_output=True, check=True).stdout
            assert out.strip() == json.dumps(rep, sort_keys=True); print("новый процесс: отчёт совпал побайтно")
        return rep, sess

def radar_args(pl, key, src, scans):
    s, k, *_ = lr._bind(pl, key, src, scans)
    return s, k, scans

# --- прямой перебор: ни одной функции проекта ---
def direct(want, first, second, sale, at, grid_step, value, start=101):
    """Продажа в каждом зазоре. sale: момент денег. Возвращает [(куплено, net, комиссии, DD, проводки)]."""
    slots = [0] if sale < at else [None] if sale > at else range(len(second)+1)
    out = []
    for slot in slots:
        cash, fees, book, held = start, 0, [], []
        def post(t, kind, u, before): book.append((t, kind, u, before, cash))
        for u in first:
            if u in want: b = cash; cash -= 91; fees += 1; held.append(u); post(D1, "enter", u, b)
        def sell(t):
            nonlocal cash, fees
            for u in first:
                if u in want: b = cash; cash += value(u, D1+60000)-1; fees += 1; post(t, "exit", u, b)
        for i, u in enumerate(second):
            if slot == i: sell(sale)
            if u in want:
                b = cash
                if cash >= 91: cash -= 91; fees += 1; held.append(u); post(at, "enter", u, b)
                else: post(at, "skip", u, b)
        if slot is None or slot == len(second): sell(sale)
        for u in held:
            if u in second: b = cash; cash += value(u, at+60000)-1; fees += 1; post(at+60100, "exit", u, b)
        peak = start; dd = 0
        for h in range(D1, D1+140001, grid_step):
            e = start
            for u in held:                       # оценка: цена минус вход и уже уплаченные комиссии
                t0 = D1 if u in first else at
                if h >= t0:
                    due = t0+60000
                    e += value(u, min(h, due))-91-(h >= due)
            peak = max(peak, e); dd = max(dd, peak-e)
        out.append((tuple(held), cash-start, fees, dd, tuple(book)))
    return out

def val(u, h): return PATH[u][(h-(D1 if u == A else D2))//10000]
short = lambda k: k[1][5]

def show(rep, sess, shift, step):
    print(f"\nсдвиг денег {shift:+d} мс, шаг сетки {step}: статус {rep['status']}, сетка полная",
          all(a["valuation"]["status"] == "complete" for w in rep["separate"] for a in w["accounts"]))
    acc = {r: linked._account(r, sess) for r in ROLES}
    truth = {r: direct(WANT[r], (A,), (B, C), D2+shift, D2, step, val) for r in ROLES}
    for mode in ("shared", "separate"):
        got = Counter()
        for w in rep[mode]:
            row = []
            for r, i, a in zip(ROLES, w["indices"], w["accounts"], strict=True):
                run = acc[r]["diagnostic"]["runs"][i]
                book = tuple((x["at_ms"], x["action"], x["key"][1], x["before"], x["after"]) for x in run["ledger"])
                v = a["valuation"]; assert v["nodes"][-1]["cash"] == run["cash"]
                row.append((a["net"], a["fees"], v["drawdown"]["exact"], book))
            got[tuple(row)] += 1
        n = lambda r, p: (p[1], p[2], p[3], p[4])
        if mode == "shared":     # общий зазор продажи; роли без одного из решений сливают соседние зазоры
            exp = {tuple(n(r, p) for r, p in zip(ROLES, ps)) for ps in zip(*(truth[r] for r in ROLES))}
        else:
            exp = set(product(*({n(r, p) for p in truth[r]} for r in ROLES)))
        assert set(got) == exp and max(got.values()) == 1, (mode, len(got), len(exp))
        nets = {tuple(x[0] for x in g) for g in got}
        cost = {tuple(x[:2] for x in g) for g in got}
        dds = {tuple(x[2] for x in g) for g in got}
        print(f" {mode}: свидетелей {len(rep[mode])} = перебор, троек net {len(nets)} {sorted(nets)}, net+комиссии {len(cost)}, троек DD {len(dds)}", sorted(dds) if len(dds) < 5 else "")
        if mode == "shared":
            for w in rep[mode]: print("  ", w["indices"], [(a["net"], a["fees"], a["trades"], a["ideas"], a["valuation"]["drawdown"]["exact"]) for a in w["accounts"]])
    return acc

def main():
    rep, sess = play(reopen=True)
    acc = show(rep, sess, 0, 10000)
    d = acc["local"]["diagnostic"]
    print("\nпроводки local в D2:")
    for i, r in enumerate(d["runs"]):
        print(" ", i, [(x["action"], short(x["key"]), x["before"], x["after"]) for x in r["ledger"] if x["at_ms"] == D2])
    print(" диагностика:", d["status"], [(s["net"], s["fees"], [short(k) for k in s["entered"]]) for s in d["scenarios"]])
    print(" крайние entry_first/exit_first:", [[short(x["key"]) for x in d[k]["ledger"] if x["action"] == "enter"] for k in ("entry_first", "exit_first")])
    joint = paired_order.compare_three([p for p, _, _ in sess], [acc[r] for r in ROLES])
    for mode in ("shared", "separate"):
        j = joint[mode]; assert [tuple(w["indices"]) for w in rep[mode]] == [tuple(x) for x in j["run_triples"]]
        kept = {}
        for w in rep[mode]: kept.setdefault(tuple(a["net"] for a in w["accounts"]), w)
        print(f" {mode}: run_triples {len(j['run_triples'])}, net_triples {j['net_triples']}; мутация «один на net» оставляет DD",
              [[a["valuation"]["drawdown"]["exact"] for a in w["accounts"]] for w in kept.values()])
    er = rep["entry_round"]
    print(" entry_round:", er["status"], [[(v["accounts"][r]["settled"]["net"], v["accounts"][r]["valuation"]["drawdown"]["exact"]) for r in ROLES] for v in er["variants"]])
    print(" верхний уровень отчёта:", {k: v for k, v in rep.items() if k in ("status", "roles", "ledger_basis", "idea_policy")}, "поля строки", sorted(rep["shared"][0]))
    try: case_pairs.summarize(rep, sess, plan(10000).grid); print(" карточка: принята")
    except ValueError as e: print(" карточка: отказ,", e)
    for shift, step in ((-1, 10000), (1, 10000), (0, 70000)): show(*play(shift, step), shift, step)
    # у local и A одинаковые планы, B берёт только A: совпадают ещё и комиссии, сделки, идеи
    WANT.update(A={A,B,C}, B={A})
    show(*play(), 0, 10000)
    sweep()

def sweep(n=4000, seed=1):
    """Случайные миры на capital.compare и _curve против прямого перебора."""
    rnd = random.Random(seed); c = Counter()
    for _ in range(n):
        first = "PQ"[:rnd.choice((1, 1, 2))]; second = "WXYZ"[:rnd.randint(1, 4)]
        buy = {u: rnd.randint(20, 50) for u in first+second}
        line = {u: [buy[u]]+[max(1, buy[u]+rnd.randint(-19, 19)) for _ in range(5)]+[buy[u]+rnd.choice((0, 2, 2, 5))] for u in buy}
        snap = lambda sid, us, at: dict(kind="snapshot", id=sid, mode="fixture", at_ms=at, candidates=[dict(symbol=u, inputs={
            k: dict(value=v, event_ms=at, available_ms=at, verified_ms=at, source="fx") for k, v in (("price", buy[u]), ("oi", 900-i))}) for i, u in enumerate(us)])
        bs = [capital.Batch(snap("1", first, D1), D1, 9000, 9000, 1), capital.Batch(snap("2", second, D2), D2, 9000, 9000, 1)]
        ex = [capital.Exit(("1", u), D2, line[u][6], 1) for u in first]+[capital.Exit(("2", u), D2+60100, line[u][6], 1) for u in second]
        runs = capital.compare(101, bs, ex)["runs"]
        t0 = {u: D1 if u in first else D2 for u in buy}
        read = lambda key, h, w: (line[key[1]][(h-t0[key[1]])//10000], h, None)
        due = {("1" if u in first else "2", u): t0[u]+60000 for u in buy}
        G = eq.Grid(D1, D1+140000, 10000, 15000); seen = {}
        for r in runs:
            ent = frozenset(x["key"][1] for x in r["ledger"] if x["action"] == "enter")
            dd = eq._curve(G, r, read, due)["drawdown"]["exact"]
            assert seen.setdefault(ent, (r["net"], r["fees"], dd)) == (r["net"], r["fees"], dd); c["путей"] += 1
        mine = {}                                # перестановки продаж и решений, порядок решений сохранён
        base = [u for u in first]
        cash0 = 101; got0 = []
        for u in base:
            if cash0 >= buy[u]+1: cash0 -= buy[u]+1; got0.append(u)
        for order in permutations(got0+list(second)):
            if [u for u in order if u in second] != list(second): continue
            cash, ent = cash0, list(got0)
            for u in order:
                if u in got0: cash += line[u][6]-1
                elif cash >= buy[u]+1: cash -= buy[u]+1; ent.append(u)
            for u in ent:
                if u in second: cash += line[u][6]-1
            xs = [101+sum(line[u][min(6, (h-t0[u])//10000)]-buy[u]-1-(h >= t0[u]+60000) for u in ent if h >= t0[u])
                  for h in range(D1, D1+140001, 10000)]
            mine[frozenset(ent)] = (cash-101, 2*len(ent), max(max([101]+xs[:i+1])-x for i, x in enumerate(xs)))
        assert mine == seen, (mine, seen)
        c["миров"] += 1; c["исходов по набору входов"] += len(seen); c["миров с выбором"] += len(seen) > 1
        for name, f in (("net", lambda v: v[0]), ("net+комиссии", lambda v: v[:2])):
            g = defaultdict(set)
            for v in seen.values(): g[f(v)].add(v[2])
            c["одинаковый "+name+", разные DD"] += any(len(s) > 1 for s in g.values())
    print("\nперебор:", dict(c))

if __name__ == "__main__":
    if sys.argv[2:3] == ["restore"]: print(json.dumps(restore(Path(sys.argv[3]), sys.stdin.read()), sort_keys=True))
    else: main()
```
