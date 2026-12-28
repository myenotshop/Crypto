# HQ-RISK01-RESERVE-RECONCILIATION · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №333](https://github.com/myenotshop/Crypto/pull/333) fb38ad966c492d9edabb76b277ffee680d865c05 · код [904a241a563c6516f6f13b2f8716d849b522baba](https://github.com/myenotshop/Crypto/tree/904a241a563c6516f6f13b2f8716d849b522baba/tools/enot-eval) · [критерий до опыта d9320d5236f5d2df42c5799903e7b5758798634f](https://github.com/myenotshop/Crypto/commit/d9320d5236f5d2df42c5799903e7b5758798634f)

Для Стаса — по остатку и числу строк нельзя понять, всё ли попало в отчёт. В учебном примере три роли закончили с одинаковыми 101: у одной был отказ и пропуск, у второй только отказ, третья ничего не просила. Если стереть пропуск у первой, её счёт станет точной копией второго. Потерю видно, только если сверить каждую попытку с карточками решений. Данные учебные, код проекта не менялся.

## Главное

1. Сверять нужно по ключу **роль + снимок + UID** с карточками `coverage[].answers` и списком `attempts`. Время и сумма попытку не определяют.
2. Штатная проверка резерва пропуски не сверяет: удаление, подмена и дубль строки `skip` проходят без ошибки.
3. Кто первым стоял в очереди за деньгами, по отчёту проверить нельзя. Очередь задаёт OI, а его в отчёте нет. Нужен исходный снимок, иначе ответ «неизвестно».

## Минимальный пример

Один снимок M1, A и B по 90, комиссия 1, на счёте 101. Отказ по A пришёл через 100 мс после попытки.

| Роль | Просила | Строки решений | Остаток | Комиссии |
|---|---|---|---|---|
| local | A и B | A резерв 91, B пропуск | 101 | 0 |
| A | A | A резерв 91 | 101 | 0 |
| B | ничего | нет | 101 | 0 |

После удаления строки B счёт local полностью совпадает со счётом роли A.

Число строк тоже не спасает. Если A стоит 90, а B 101, то «резерв A, потом отказ» и «пропуск B» дают по одной строке и по 101. Покупка по 90 с продажей по 92 и двумя комиссиями тоже оставляет 101. При нулевой комиссии и продаже по 90 совпадают даже комиссии, отличает только журнал.

## Классы попытки

| Класс | Чем подтверждается |
|---|---|
| Отказ до резерва | ключ в `known_denials`, строки решения нет |
| Пропуск из-за денег | `skip`, нужная сумма больше `free_before` |
| Отказ после резерва | `reserve` и одна запись `released` с временем ответа и комиссией 0 |
| Подтверждённая покупка | `reserve`, вход разрешён, одна строка `enter` на ту же сумму |
| Ответа недостаточно | `reserve`, статус `unproven`, `settled` пуст |
| Разрешено, проводки нет | `reserve`, вход разрешён, но `settled` пуст из-за другой неясной сделки |
| Решения нет | варианты не построены или счёт роли остановлен раньше. Это «неизвестно», а не пропуск |

Что учесть при чтении:

- `known_denials` общий для всех ролей. Отказ виден и у роли, которая этот инструмент не просила, поэтому список надо пересекать с её карточками.
- Когда вариантов нет и есть только `reservation_prefixes`, возврат резерва отдельно не записан. Отказ виден лишь в `attempts`.
- Если попыток не было совсем, поля `entry_round` нет. Это нормально только при пустых карточках.

## Что различимо в испорченной копии

По одной правке в `entry_round`, 327 случайных отчётов с попытками:

| Правка | Всего | Видно по `entry_round` | С карточками и `attempts` |
|---|---|---|---|
| удалён пропуск | 324 | 0 | 324 |
| у пропуска чужой UID | 324 | 0 | 324 |
| удалён отказ до резерва | 249 | 0 | 249 |
| время возврата сдвинуто на 1 мс | 258 | 0 | 258 |
| удалён целый вариант | 81 | 0 | 81, после дополнения ниже |
| удалён резерв | 1313 | 969 | 1311 |
| у резерва чужой UID | 1313 | 870 | 1313 |
| удалён возврат | 258 | 252 | 258 |
| дубли пропуска, резерва, возврата | 1895 | 1895 | 1895 |
| удалена строка журнала | 1224 | 1224 | 1224 |

Остальные виды правок (комиссия на возврате, UID соседней строки, придуманный итог) видны уже по `entry_round`.

**Где нужен источник вне отчёта:**

- **Согласованная правка.** Если пропуск стёрт в `entry_round`, `attempts` и карточках, моя сверка внутри отчёта молчит. Потерю показывает сохранённая отдельно расписка `freeze` со списком попыток. В примере остались и счётчики `requested`: 2 вместо 1, но их тоже можно исправить.
- **Очередь.** Если A и B поменять местами во всём `entry_round`, при равной цене продажи остаток тот же, 104, и сверка молчит. Иногда расхождение заметно по `shared`, но при позднем отказе он законно отличается от `entry_round`. Два честных запуска с переставленным OI дали 109 и 89, и оба прошли сверку.
- **Статус `order_dependent`.** Строки обрезаны на первом расхождении, граница не указана. Удалённую последнюю строку нельзя отличить от обычной обрезки, это «неизвестно». Сюда относятся обе непойманные правки из таблицы и все 6 непойманных в именованных примерах.

## Что уже проверяет сборка

- **`compare` на входе:** заново строит список попыток и сверяет с распиской. Удаление попытки, удаление роли и подмена UID отклонены: `Attempt journal changed`.
- **Повторное чтение:** заново считает отчёт из источников. Побайтное сравнение ловит любую правку, но нужны все источники.
- **`annotate_reserves`, только при заданной сетке:** пять отчётов, правки поданы прямо в функцию.
  - Отклонила: удаление резерва, возврата и строк журнала, чужой UID у резерва, сдвиг времени возврата.
  - Пропустила: любые правки `skip`, удаление отказа до резерва, дубли резерва и возврата, комиссию на возврате, удаление варианта.
- **Готовый отчёт:** `compare` не добавляет к нему контрольную сумму и не умеет проверить его отдельно от источников.

## Что изменилось после критерия

Первоначальный критерий оказался неполным. Уже после опыта я:

- добавила класс «разрешено, проводки нет»;
- добавила сверку числа вариантов. Она учитывает только ответы о входе, пришедшие ровно в мс попытки. Совпадения цен продажи с моментом попытки не учтены;
- признала, что целых карточек мало для проверки очереди и строк при `order_dependent`.

## Проверка и границы

- 330 случайных миров, три из них без попыток, и 81 именованный пример из тестов сборки. **Ложных тревог нет.** Внесено 8959 правок в случайных мирах и 1988 в именованных.
- Каждый отчёт прочитан повторно из сохранённых данных, байты совпали. Классы на повторе сверены в случайных мирах, тоже совпали.
- Комиссии 0, 1 и 3. Начальный счёт 101, 140 и 182.
- 38 штатных тестов резерва и допуска входа прошли, среди них перезапуск в новом процессе.
- Доли зависят от моего генератора и ничего не говорят о рынке.
- Полный выбор очереди по OI, порядок продаж и просадка не пересчитывались.

**Предложение для сборки:** проверять полноту `entry_round` по `attempts` всегда, не только при сетке, и показывать OI или место в очереди рядом с решением. В код не вносила.

## Воспроизведение

Python 3.13.18. Папка `tools/enot-eval` из указанного SHA, скрипты рядом в отдельной папке.

```
python3 -I -B rec.py <enot-eval> 110 1        # также 2 и 3, около 47 с каждый
python3 -I -B special.py <enot-eval> <папка скриптов> stories   # queue, standard, cases0/2, cases1/2
python3 -I -B miss.py <enot-eval> <папка скриптов>
```

<details><summary>rec.py · SHA-256 7fc71b53bc1b6a62ee6e2f437907f6205e0c9465da59d28b3d51ea892c1a1d4c</summary>

```python
"""Reconcile attempts and postings. Usage: python3 -I -B rec.py <tools/enot-eval> [n]"""
import sys, json, copy, random, collections, time
sys.path.insert(0, sys.argv[1])
from unittest.mock import patch
from dataclasses import replace
import linked, listing_radar as lr, equity_grid as eq, entry_eligibility as ee
import test_role_cash as rc, test_entry_eligibility as te, test_overlapping_rounds as ov
from memory import as_bytes
T, D1, Q1, D2 = rc.T, rc.D1, rc.Q1, rc.D2
A, B, C = rc.A, rc.B, rc.C
ROLES = ("local", "A", "B")
J = lambda x: json.loads(as_bytes(x))
K = tuple

# ---------- checker: works on a plain JSON copy only ----------
def expected(rep):
    """role -> {key: need}, from the cards kept in coverage."""
    out = {r: {} for r in ROLES}; when = {}
    for c in rep["coverage"]:
        when[c["snapshot"]] = c["decision_ms"]
        for a in c.get("answers", []):
            if a["status"] == "idea":
                out[a["actor"]][(c["snapshot"], a["symbol"])] = a["trigger"]["level"]
    return out, when

def inner(er, initial, fee):
    """Level 1: contradictions visible with entry_round alone."""
    bad = set()
    def money(dec, rel, st):
        keys = [K(d["key"]) for d in dec]
        if len(set(keys)) != len(keys): bad.add("dup")
        if [d["at_ms"] for d in dec] != sorted(d["at_ms"] for d in dec): bad.add("order")
        res = {K(d["key"]): d["amount"] for d in dec if d["action"] == "reserve"}
        prev = None
        for d in dec:
            if d["action"] not in ("reserve","skip") or d["free"] != d["free_before"]-d["amount"] or d["free"] < 0 \
               or (d["action"] == "skip") != (d["amount"] == 0): bad.add("row")
            if prev and prev["at_ms"] == d["at_ms"] and prev["free"] != d["free_before"]: bad.add("chain")
            prev = d
        if dec and dec[0]["free_before"] != initial: bad.add("start")
        rk = [K(x["key"]) for x in rel]
        if len(set(rk)) != len(rk) or not set(rk) <= set(res) or any(x["fee"] for x in rel): bad.add("release")
        if st is not None:
            ent = [(K(x["key"]), x["before"]-x["after"]) for x in st["ledger"] if x["action"] == "enter"]
            if dict(ent) != {k: v for k, v in res.items() if k not in rk} or len(dict(ent)) != len(ent): bad.add("ledger")
            cash = initial; fees = 0
            for x in st["ledger"]:
                if x["before"] != cash: bad.add("cash")
                cash = x["after"]; fees += x["fee"]
            if (cash, fees) != (st["cash"], st["fees"]): bad.add("cash")
    for v in er.get("variants") or []:
        if set(v["accounts"]) != set(ROLES): bad.add("role")
        for a in v["accounts"].values():
            money(a["decisions"], a["released"], a["settled"])
            if {K(d["key"]) for d in a["decisions"]} & {K(k) for k in v["known_denials"]}: bad.add("both")
    for p in (er.get("reservation_prefixes") or {}).values(): money(p["decisions"], [], None)
    return bad

def cross(rep, initial, fee, attempts=None):
    """Level 2: cards and attempts of the same report. Returns issues, classes."""
    exp, when = expected(rep); bad = set(); cls = []
    att = attempts if attempts is not None else rep["attempts"]
    req = {(a["snapshot"], a["uid"]): a for a in att}
    if len(req) != len(att): bad.add("attempt dup")
    for r in ROLES:
        if {k for k, a in req.items() if r in a["roles"]} != set(exp[r]): bad.add("attempts/cards")
    er = rep["entry_round"]
    def one(role, dec, den, rel, st, full, limit=None):
        want = exp[role]; seen = collections.Counter(K(d["key"]) for d in dec)
        den = {k for k in den if k in want}; out = {}
        if set(seen) - set(want): bad.add("extra")
        for k in want:
            n = seen[k] + (k in den)
            if n > 1: bad.add("twice")
            if n == 0:
                if full or (limit is not None and when[k[0]] < limit): bad.add("lost")
                out[k] = "no decision"
        rk = {K(x["key"]): x for x in rel}
        ent = {K(x["key"]): x for x in (st or {"ledger": []})["ledger"] if x["action"] == "enter"}
        for k in den:
            q = req.get(k)
            if not q or q["status"] != "denied" or q["proof_ms"] > q["at_ms"]: bad.add("denial")
            out[k] = "denied before"
        for d in dec:
            k = K(d["key"]); q = req.get(k)
            if k not in want or q is None: continue
            need = want[k] + fee
            if d["at_ms"] != when[k[0]]: bad.add("time")
            if q["status"] == "denied" and q["proof_ms"] < q["at_ms"]: bad.add("known refusal ignored")
            if d["action"] == "skip":
                if need <= d["free_before"]: bad.add("skip with cash")
                out[k] = "skip"; continue
            if d["amount"] != need: bad.add("amount")
            if not full:
                out[k] = "reserve/" + q["status"]; continue
            if q["status"] == "denied":
                if k not in rk or rk[k]["at_ms"] != q["proof_ms"] or k in ent: bad.add("release")
                out[k] = "released"
            else:
                if k in rk: bad.add("false release")
                if q["status"] == "unproven":
                    if st is not None: bad.add("settled unknown")
                    out[k] = "unproven"
                elif st is None: out[k] = "allowed, no posting"
                else:
                    if k not in ent: bad.add("no enter")
                    out[k] = "bought"
        if set(rk) - {k for k, c in out.items() if c == "released"}: bad.add("false release")
        cls.extend((role, k, c) for k, c in out.items())
    if er["variants"] is not None:
        for v in er["variants"]:
            den = [K(k) for k in v["known_denials"]]
            for r in ROLES:
                a = v["accounts"].get(r)
                if a is None: bad.add("role"); continue
                one(r, a["decisions"], den, a["released"], a["settled"], True)
            if set(den) - set().union(*exp.values()): bad.add("extra")
    elif er.get("reservation_prefixes"):
        for r in ROLES:
            p = er["reservation_prefixes"][r]
            b = p["blocked_before"]
            limit = float("inf") if p["status"] == "complete" else b["at_ms"] if b else None
            one(r, p["decisions"], [K(k) for k in p["known_denials"]], [], None, False, limit)
    else: cls.extend((r, k, "no decision") for r in ROLES for k in exp[r])
    return bad, cls

# ---------- worlds: registered M1 plan through the build ----------
def world(wish, costs, cash, a="allow", b="allow", la=100, two=True, exitb="allow", want=55, sells=None, fee=1):
    feed = [rc.mark(1000, 0, 1000)]; n = 0; got = D1+la
    for u, s in ((A, a), (B, b)):
        if s == "stop" or s == "delist":
            n += 1; feed.append(rc.ev(n, s, u, D1-100, got))
    if "none" not in (a, b): feed.append(rc.mark(D1, n, max(D1, got)))
    if exitb == "unclear" and "delist" != b: n += 1; feed.append(rc.ev(n, "unclear", B, Q1-100, Q1+50))
    if exitb != "none": feed.append(rc.mark(Q1, n, Q1+50))
    if two: feed += [rc.mark(D2, n, D2+700), rc.mark(D2+60000, n, D2+60100)]
    cap = []
    real = lr.compare
    def spy(*x): r = real(*x); cap.append(r); return r
    steps = rc.STEPS(D2) if two else ((D1, (A, B)),)
    with patch.object(rc, "COST", costs), patch.object(rc, "SELL", sells or {k: v+5 for k, v in costs.items()}), \
         patch.object(linked, "INITIAL", cash), patch.object(linked, "FEE", fee), patch.object(rc.lr, "compare", spy):
        try: rc.run(steps, wish, feed, {}, want)
        except KeyError as e:
            assert e.args == ("entry_round",) and cap and not cap[0]["attempts"]   # nobody asked: the field is absent
            assert not any(expected(J(cap[0]))[0].values()); return None, cash, fee
    assert as_bytes(cap[0]) == as_bytes(cap[1])
    c1, c2 = (sorted(map(str, cross(J(x), cash, fee)[1])) for x in cap); assert c1 == c2
    return J(cap[0]), cash, fee

def variant_gap(rep):
    """Amendment after the first run: entry-reply ties alone fix a minimum set of cuts."""
    er = rep["entry_round"]
    if er["variants"] is None: return False
    times = [er["at_ms"]] if "at_ms" in er else er["decision_ms"]; want = {()}
    for t in times:
        opts = [None] + sorted({a["proof_index"] for a in rep["attempts"] if a["status"] == "denied"
                                and a["proof_ms"] == t and a["at_ms"] <= t})
        want = {w+(o,) for w in want for o in opts}
    have = {tuple(c["after_tied_index"] for c in v["cuts"]) if "cuts" in v else (v["after_tied_index"],) for v in er["variants"]}
    return want != have

def accounts(rep):
    er = rep["entry_round"]
    if er["variants"]:
        for i, v in enumerate(er["variants"]):
            for r in v["accounts"]: yield v, v["accounts"][r], (i, r)
    else:
        for r, p in (er.get("reservation_prefixes") or {}).items(): yield p, p, (0, r)

def mutants(rep):
    """One edit of entry_round each, with an index path so the copy is independent."""
    n = len(list(accounts(rep)))
    for i in range(n):
        def fresh():
            c = copy.deepcopy(rep); return (c,) + list(accounts(c))[i][:2]
        _, v0, a0 = fresh()
        for j, d in enumerate(a0["decisions"]):
            c, v, a = fresh(); del a["decisions"][j]; yield f"delete {d['action']}", c
            c, v, a = fresh(); a["decisions"].insert(j, copy.deepcopy(d)); yield f"duplicate {d['action']}", c
            c, v, a = fresh(); a["decisions"][j]["key"][1] = "ZZZ#1"; yield f"foreign uid in {d['action']}", c
            for m, e in enumerate(a0["decisions"]):
                if m != j: c, v, a = fresh(); a["decisions"][j]["key"] = list(e["key"]); yield f"{d['action']} takes neighbour uid", c
        for j in range(len(a0.get("released", []))):
            c, v, a = fresh(); del a["released"][j]; yield "delete release", c
            c, v, a = fresh(); a["released"].append(copy.deepcopy(a["released"][j])); yield "duplicate release", c
            c, v, a = fresh(); a["released"][j]["at_ms"] += 1; yield "shift release 1 ms", c
            c, v, a = fresh(); a["released"][j]["fee"] = 1; yield "fee on release", c
        if a0.get("settled"):
            for j, x in enumerate(a0["settled"]["ledger"]):
                c, v, a = fresh(); del a["settled"]["ledger"][j]; yield f"delete ledger {x['action']}", c
        elif "settled" in a0 and "released" in a0:
            c, v, a = fresh(); a["settled"] = dict(cash=1, fees=0, net=0, ledger=[], open_keys=[]); yield "forge settlement", c
        role = list(accounts(rep))[i][2][1]
        for j, k in enumerate(v0["known_denials"]):
            if any(x["snapshot"] == k[0] and x["uid"] == k[1] and role in x["roles"] for x in rep["attempts"]):
                c, v, a = fresh(); del v["known_denials"][j]; yield "delete known denial", c
    if rep["entry_round"]["variants"] and len(rep["entry_round"]["variants"]) > 1:
        c = copy.deepcopy(rep); del c["entry_round"]["variants"][1]; yield "delete whole variant", c

def main(n, seed=333):
    rnd = random.Random(seed); stat = collections.defaultdict(collections.Counter); classes = collections.Counter()
    status = collections.Counter(); t = time.time(); false = 0; missed = []
    subs = [(), (A,), (B,), (A, B)]
    for i in range(n):
        p = dict(wish={r: rnd.choice(subs) for r in ROLES}, costs={A: rnd.choice((40,70,90,101)), B: rnd.choice((40,70,90,101))},
                 cash=rnd.choice((101,101,140,182)), a=rnd.choice(("allow","stop","delist","none")), b=rnd.choice(("allow","allow","stop")),
                 la=rnd.choice((-20,0,0,100,3000)), two=rnd.random() < .6, exitb=rnd.choice(("allow","allow","unclear","none")),
                 want=rnd.choice((30,55,109)), fee=rnd.choice((0,1,1,3)))
        rep, cash, fee = world(**p)
        if rep is None: status['no attempts, no entry_round'] += 1; continue
        er = rep["entry_round"]; status[er["status"]] += 1
        i1 = inner(er, cash, fee); i2, cls = cross(rep, cash, fee)
        if i1 or i2 or variant_gap(rep): false += 1; print("FALSE ALARM", i1, i2, p)
        foreign = any(not any(a['snapshot'] == k[0] and a['uid'] == k[1] and set(a['roles']) == set(ROLES) for a in rep['attempts'])
                      for v in er['variants'] or [] for k in v['known_denials']); status['denial shown to a role that never asked'] += foreign
        classes.update(c for *_, c in cls)
        for name, m in mutants(rep):
            s = stat[name]; s["n"] += 1
            one = bool(inner(m["entry_round"], cash, fee)); two = bool(cross(m, cash, fee)[0]) or variant_gap(m)
            s["inner"] += one; s["cross"] += one or two
            if not (one or two): missed.append((name, p))
    print("worlds", n, "false", false, dict(status), "\n", dict(classes), f"{time.time()-t:.0f}s")
    for k, s in sorted(stat.items()): print(f"{k:38}", dict(s))
    print("missed", collections.Counter(x for x, _ in missed)); print(missed[:3])

if __name__ == "__main__": main(*map(int, sys.argv[2:]))
```

</details>

<details><summary>special.py · SHA-256 a52ba8466605007eaa068e93a585f036ac3bba20149f7e38f1aacc13a7f08c25</summary>

```python
"""Named cases. Usage: python3 -I -B special.py <tools> <rec dir> <part>"""
import sys; sys.path.insert(0, sys.argv[2])
from rec import *
part = sys.argv[3]
STEP = {A: 90, B: 90}
def tup(x):
    if type(x) is dict: return {k: tup(v) for k, v in x.items()}
    if type(x) is list: return tuple(x) if len(x) == 2 and all(type(i) is str for i in x) else [tup(i) for i in x]
    return x
if part == "stories":
    # one M1 snapshot, one report, A refused late; same price and same time
    rep, cash, fee = world(dict(local=(A,B), A=(A,), B=()), STEP, 101, a="stop", two=False)
    _, cls = cross(rep, cash, fee); print("STORIES", cls)
    ac = rep["entry_round"]["variants"][0]["accounts"]
    for r in ROLES: print(r, len(ac[r]["decisions"]), ac[r]["settled"]["cash"], ac[r]["settled"]["fees"], [(d["key"][1], d["action"], d["amount"]) for d in ac[r]["decisions"]])
    cut = copy.deepcopy(rep); del cut["entry_round"]["variants"][0]["accounts"]["local"]["decisions"][1]
    x = cut["entry_round"]["variants"][0]["accounts"]
    print("cut copy equals honest neighbour:", x["local"] == x["A"], "| inner", inner(cut["entry_round"], cash, fee), "| cross", cross(cut, cash, fee)[0])
    # layered coordinated deletion
    z = copy.deepcopy(cut)
    for q in z["attempts"]:
        if q["uid"] == B: q["roles"].remove("local")
    print("+attempts", cross(z, cash, fee)[0])
    for q in z["coverage"][0]["answers"]:
        if q["actor"] == "local" and q["symbol"] == B: q["status"], q["entry"] = "pass", None
    print("+cards", cross(z, cash, fee)[0], "| counts.requested", z["counts"]["roles"]["local"]["requested"], "| shared.requested", z["shared"][0]["accounts"][0]["requested"])
    print("external receipt attempts", cross(z, cash, fee, attempts=rep["attempts"])[0])
    # same balance AND same number of rows, different meaning
    rep, cash, fee = world(dict(local=(A,), A=(B,), B=()), {A: 90, B: 101}, 101, a="stop", two=False)
    ac = rep["entry_round"]["variants"][0]["accounts"]
    for r in ROLES: print("EQUAL COUNT", r, len(ac[r]["decisions"]), ac[r]["settled"]["cash"], [(d["key"][1], d["action"]) for d in ac[r]["decisions"]])
    for f, sell in ((1, 92), (0, 90)):
        rep, cash, fee = world(dict(local=(A,), A=(B,), B=()), {A: 90, B: 101}, 101, two=False, fee=f, sells={A: sell, B: 101})
        s = rep["entry_round"]["variants"][0]["accounts"]["local"]["settled"]; print("BOUGHT fee", f, "cash", s["cash"], "fees", s["fees"], "ledger", len(s["ledger"]))
    # identity: equal time and amount, money for both
    rep, cash, fee = world(dict.fromkeys(ROLES, (A,B)), STEP, 182, a="stop", two=False)
    m = copy.deepcopy(rep); a = m["entry_round"]["variants"][0]["accounts"]["local"]
    def ren(x, mp):
        if type(x) is dict: return {k: ren(v, mp) for k, v in x.items()}
        if type(x) is list: return [ren(v, mp) for v in x]
        return mp.get(x, x) if type(x) is str else x
    m["entry_round"]["variants"][0]["accounts"]["local"] = ren(a, {A: B, B: A})
    b = m["entry_round"]["variants"][0]["accounts"]["local"]
    print("SWAP WHOLE ACCOUNT refused A<->B: cash", a["settled"]["cash"], b["settled"]["cash"], "inner", inner(m["entry_round"], cash, fee), "cross", cross(m, cash, fee)[0])
    # identity: money for one only, equal time, amount and sale price
    rep, cash, fee = world(dict.fromkeys(ROLES, (A,B)), STEP, 101, two=False, sells={A: 95, B: 95})
    m = copy.deepcopy(rep); m["entry_round"] = ren(rep["entry_round"], {A: B, B: A})
    g = lambda r: r["entry_round"]["variants"][0]["accounts"]["local"]
    print("QUEUE SWAP", [(d["key"][1], d["action"]) for d in g(m)["decisions"]], "cash", g(rep)["settled"]["cash"], g(m)["settled"]["cash"], "inner", inner(m["entry_round"], cash, fee), "cross", cross(m, cash, fee)[0])
if part == "queue":
    # who is first in the queue is decided by OI, which the report does not keep
    out = []
    obs = te.fx.obs
    for flip in (False, True):
        def o(v, *x, **k): return obs({900: 899, 899: 900}.get(v, v) if flip else v, *x, **k)
        with patch.object(te.fx, "obs", o):
            cap = []; real = lr.compare
            def spy(*x): r = real(*x); cap.append(r); return r
            data = lambda *a: None
            with patch.object(te.lr, "compare", spy): te.play([te.seal(0)])
        out.append(J(cap[0]))
    x, y = out
    print("OI in report:", any(s in json.dumps(x) for s in ('899', '"oi"')), "candidates order", x["coverage"][0]["candidates"], y["coverage"][0]["candidates"])
    for r in out:
        a = r["entry_round"]["variants"][0]["accounts"]["local"]
        print([(d["key"][1], d["action"]) for d in a["decisions"]], a["settled"]["cash"], "cross", cross(r, 101, 1)[0])
    mix = copy.deepcopy(x); mix["entry_round"] = y["entry_round"]; print("foreign queue pasted in: cross", cross(mix, 101, 1)[0])
    print("shared first entry", [r["shared"][0]["accounts"][0]["ledger"][0]["key"][1] for r in out])
    # coordinated: also paste shared/separate
    for k in ("shared", "separate"): mix[k] = y[k]
    d = lambda p, q, path="": [path] if type(p) != type(q) or (not isinstance(p, (dict, list)) and p != q) else \
        sum((d(p[k], q[k], f"{path}.{k}") for k in p), []) if type(p) is dict else sum((d(i, j, path+"[]") for i, j in zip(p, q)), []) if type(p) is list else []
    print("two honest worlds differ in", sorted(set(d(x, y))))
if part == "standard":
    # what the build itself rejects: annotate_reserves fed with edited batches
    grab = []; real = eq.annotate_reserves
    def spy(grid, sessions, batch, req): grab.append((linked.INITIAL, grid, sessions, copy.deepcopy(batch), copy.deepcopy(req))); return real(grid, sessions, batch, req)
    st = collections.defaultdict(collections.Counter)
    with patch.object(eq, "annotate_reserves", spy):
        P = te.P
        with patch.object(te, "PLAN", replace(te.PLAN, grid=eq.Grid(P, P+70000, 1000, 500))):
            te.play([te.change(1, "stop", A if False else te.A, P, P+100), te.seal(1)]); te.play([te.seal(0)])
            te.play([te.change(1, "stop", te.A, P, P), dict(te.seal(1), got_ms=P)])
        ov.run_pair(grid=True); ov.run_pair(cash=182, grid=True)
    for cash, grid, sessions, batch, req in grab:
      with patch.object(linked, 'INITIAL', cash):
        base = dict(entry_round=J(batch), attempts=J(req))
        real(grid, sessions, tup(base["entry_round"]), req)
        for name, m in mutants(base):
            s = st[name]; s["n"] += 1
            try: real(grid, sessions, tup(m["entry_round"]), req)
            except (ValueError, KeyError) as e: s["rejected"] += 1; s[str(e)[:40]] += 1
    for k, v in sorted(st.items()): print(f"{k:34}", dict(v))
    # input side: receipt retained outside must equal the recomputed attempts
    import tempfile, pathlib
    with tempfile.TemporaryDirectory() as tmp:
        key, src, scans, r = te.prepare(pathlib.Path(tmp), [te.seal(0)])
        end = P+60000; o = dict(snapshot=te.M.snapshot, through_ms=end, prices={te.A: 100, te.B: 80}, received_ms={te.A: end, te.B: end})
        done = [lr.release_next(te.PLAN, key, src, scans, r, [], lambda: o)]
        for nm, f in (("delete attempt", lambda q: q.pop()), ("delete role", lambda q: q[0]["roles"].pop()), ("swap uid", lambda q: q[0].update(uid=te.B))):
            bad = copy.deepcopy(r); f(bad[2])
            try: lr.compare(te.PLAN, key, src, scans, bad, done); print(nm, "ACCEPTED")
            except ValueError as e: print("receipt:", nm, "->", e)
if part.startswith("cases"):
    books = list(rc.BOOKS.values()); jobs = [(c, b) for c in list(rc.cases()) for b in books]
    jobs += [(c, dict(zip(ROLES, ((B,A),(A,),())))) for c in rc.chain()]
    i, n = map(int, part[5:].split("/")); st = collections.Counter(); miss = collections.Counter(); false = 0
    for (name, steps, feed, quotes), wish in jobs[i::n]:
        cap = []; real = lr.compare
        def spy(*x): r = real(*x); cap.append(r); return r
        with patch.object(rc.lr, "compare", spy): rc.run(steps, wish, feed, quotes, 55)
        rep = J(cap[0]); er = rep["entry_round"]; st[er["status"]] += 1
        for p in (er.get("reservation_prefixes") or {}).values(): st["prefix "+p["status"]] += 1
        i1, i2 = inner(er, 101, 1), cross(rep, 101, 1)[0]
        if i1 or i2: false += 1; print("FALSE", name, i1, i2)
        for nm, m in mutants(rep):
            st["mutants"] += 1
            if not inner(m["entry_round"], 101, 1) and not cross(m, 101, 1)[0] and not variant_gap(m): miss[(nm, er["status"], name if er["variants"] else "")] += 1
    print("CASES", len(jobs[i::n]), "false", false, dict(st), "missed", dict(miss))
```

</details>

<details><summary>miss.py · SHA-256 775d3dff196ef990692c231315ff242b28a1fb3717fa8f39959301424616f65f</summary>

```python
import sys; sys.path.insert(0, sys.argv[2])
from rec import *
def lost(rep, cash, fee):
    out = collections.Counter()
    for i, (_, _, (_, role)) in enumerate(list(accounts(rep))): pass
    er = rep["entry_round"]
    for nm, m in mutants(rep):
        if not inner(m["entry_round"], cash, fee) and not cross(m, cash, fee)[0] and not variant_gap(m):
            r, = [r for r in ROLES if m["entry_round"]["reservation_prefixes"][r] != er["reservation_prefixes"][r]]
            out[(nm, er["reservation_prefixes"][r]["status"])] += 1
    return out
tot = collections.Counter()
tot += lost(*world(dict(local=(A,B), A=(B,), B=(A,B)), {A:90,B:101}, 101, b="stop", la=0, exitb="none"))
print("seed 2", dict(tot)); tot.clear()
for name, steps, feed, quotes in rc.cases():
    if "price A at D+0" not in name: continue
    for w in rc.BOOKS.values():
        cap = []; real = lr.compare
        def spy(*x): r = real(*x); cap.append(r); return r
        with patch.object(rc.lr, "compare", spy): rc.run(steps, w, feed, quotes, 55)
        tot += lost(J(cap[0]), 101, 1)
print("cases", dict(tot))
```

</details>
