# HQ-RISK01-UNPROVEN-EXIT-INVARIANTS · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №232](https://github.com/myenotshop/Crypto/pull/232) `ddf7b79f627e00d85fa012eb916f3dbcfd942655` · код [692dd52470d6ee3763cf653715bc30f9fdd7437a](https://github.com/myenotshop/Crypto/tree/692dd52470d6ee3763cf653715bc30f9fdd7437a/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/d6dbd98cd06920d05c650c3e5336e2f9e106f13c) `d6dbd98cd06920d05c650c3e5336e2f9e106f13c`

## Ответ

**Входы, пропуск из-за денег и комиссия за вход известны точно, даже когда допуск выхода не подтверждён.** После возможной продажи точное состояние неизвестно, но остаются доказанные границы. Сейчас экран показывает только факты полного отказа, а доказанные входы двух других ролей теряет.

**Брать общие факты только из вариантов с совместной записью нельзя.** При пропуске цены это даёт ложное «A точно открыта».

`conditional_envelope` составлен верно: четыре варианта, лишних и пропущенных нет.

## Что неизменно

Q — плановый выход, D + 60 с. Старт 101, комиссия 1 за сторону.

| Роль | До первой возможной продажи, точно | После неё, при любом варианте |
|---|---|---|
| Енот | Куплена A за 60, комиссия 1, свободно 40. B пропущена, не хватило денег | Свободно не меньше 40, комиссии 1 или 2. Открыта A или нет, неизвестно |
| Лидер оборота | Куплена B за 70, комиссия 1, свободно 30 | Свободно не меньше 30, комиссии 1 или 2. Открыта B или нет, неизвестно |
| Полный отказ | 101, проводок нет | 101, комиссий 0, позиций нет |

**Первая возможная продажа** — Q+500 мс, если цена записана. Если цены нет, то сам Q: недостающие сделка и отметка могли прийти уже тогда. Нижняя граница денег верна, потому что цена не меньше 1, а комиссия равна 1.

**При известной цене** состояний у торговавшей роли ровно два. Деньги, комиссии и позицию надо показывать вместе, не отдельными списками:

| Лента | Енот | Лидер |
|---|---|---|
| demo | 107, комиссии 2, закрыта **или** 40, комиссии 1, открыта A | 94, 2, закрыта **или** 30, 1, открыта B |
| reverse | 92, 2, закрыта **или** 40, 1, открыта A | 111, 2, закрыта **или** 30, 1, открыта B |

## Контрпример

Штатно: `prepare --permission unconfirmed`, затем `reveal --world gap`. Потеряны последняя сделка A и её отметка.

| Запрещён выход | Совместная запись | Енот |
|---|---|---|
| ничего | **нет** | A продана, цена неизвестна |
| B | **нет** | A продана, цена неизвестна |
| A | есть | 40, открыта A |
| A и B | есть | 40, открыта A |

Обе имеющиеся записи говорят «A открыта». Но журнал допускает и разрешённую продажу. Я вернула потерянную сделку по цене 60 с получением в Q+500. Варианты без запрета A получили запись: 99 свободно, комиссии 2, позиции нет.

| Лента | Вариантов с совместной записью | Что ложно выглядит точным |
|---|---:|---|
| demo, reverse, mid-gap, mid-gap-b | 4 из 4 | ничего |
| gap | 2 из 4 | A открыта у Енота |
| gap-b | 2 из 4 | B открыта у лидера |
| gap-both | 1 из 4 | открыты обе |

Второй роли пропуск не мешает: при `gap` у лидера по-прежнему два состояния, 94 или 30.

## Первичные события

- **Допуск входа доказан.** Единственная запись штатного журнала: отметка до D включительно, изменений 0, получена в D+100. Оба входа разрешены.
- **Допуск выхода не доказан.** Отметки, покрывающей Q, нет. Срок её получения Q+1000. Обе причины `no_mark`.
- **Проводки входа** стоят на D и опираются только на решения, цену входа и доказанный допуск. От будущего они не зависят.

## Границы

Всё в таблице — тестовая подача до фиксации, штатной команды для этого нет.

| Подача | Результат |
|---|---|
| **Не доказан и допуск входа** (отметка только до D−1) | 9 вариантов. У Енота четыре разных набора входов, таблица неизменного **неверна**. Статус и экран по-прежнему называют только выход |
| Исключение A из торгов до Q, без отметки | 2 варианта. A точно открыта: исключение окончательное |
| Запрет выхода A до Q, без отметки | 4 варианта. Запрет ещё могли снять |
| Неясное изменение A, отметка есть | 2 варианта. У лидера всё точно, 94 |
| Обе роли держат B (выбор Енота изменён в памяти) | 2 общих состояния: проданы обе или открыты обе. Сочетания «одна продана, другая нет» не существует |

Допуск — свойство инструмента, а не роли. Поэтому нельзя независимо сочетать состояния ролей, если инструмент общий.

Отметка вправе прийти в Q+1000, после зачисления денег в Q+500. До её получения продажа остаётся неподтверждённой, проводка признаётся задним числом. Отметка в Q+1001 отклоняется как `Outside registered capture`.

## Предложение для UI01

Код не менялся, решение за владельцем блока.

1. Сначала проверить `attempts`: все входы должны быть `allowed` или `denied`. Одного статуса `unproven_exit` недостаточно. Если хоть один вход `unproven`, проводки входа не показывать.
2. Брать проводки входа из учёта каждой роли, а не из пересечения `shared`. Вариант с `shared = None` учитывать как допустимый с неизвестным итогом.
3. Текст для Енота: «Куплена A за 60, комиссия 1. После входа свободно 40. Продажа не подтверждена: сейчас свободно от 40, итог неизвестен».
4. Не писать «A открыта», если это не доказано во всех вариантах, включая варианты без записи.

Приёмка: `gap` не даёт «A открыта», исключение A даёт, недоказанный вход скрывает проводки.

## Проверки и ограничения

- 1255 дополнений журнала сверены с моим отдельным правилом допуска. Получились все четыре сочетания запретов и только они.
- 16 полных журналов, записанных до фиксации, совпали с соответствующими вариантами неподтверждённого случая.
- 36 завершений потерянной ленты: цены 1, 2, 60, 500, получение в Q, Q+500 и Q+5000.
- 648 сверок проводок по ролям и вариантам с независимым счётом, расхождений 0. Сюда входят варианты без совместной записи.
- 53 штатных теста по девяти затронутым модулям прошли. Полный набор не запускала. Исходники копии не изменились.
- Критерий написан после чтения кода, не вслепую. Все его пункты подтвердились.
- Только синтетика: одно решение, одна единица, отдельные счета. При нескольких решениях неизвестная продажа меняет деньги для следующих входов, и вывод о неизменных входах не переносится.
- Просадки не оценивались. Остаток лимита отсюда не виден, подтверждения расхода от 90% не было. PR не сливать.

<details><summary>Скрипт · SHA-256 f84920151f50f5a28ac60b81da724fca1498af3bdd423b968d79013750e1b874</summary>

Сохранить как `inv.py`. Нужны `tools/enot-eval` и `tools/brain02` с 692dd524, Python 3.13.18. Около 17 секунд.

```sh
python3 -I -B inv.py <копия>/tools/enot-eval
```

~~~python
"""Which posting facts survive every admissible exit permission. Synthetic only."""
import json, sys, tempfile
from itertools import product
from pathlib import Path
sys.path[:0] = [sys.argv[1], sys.argv[1]+"/../brain02"]
import case_screen as c, linked, listing_radar as lr, exit_eligibility as ex
A, B, C, D, Q, SID = c.A, c.B, c.C, c.D, c.Q, c.SID
ROLES = ("local", "A", "B")
real_bytes, real_world, real_policy = c.as_bytes, c._world, c._policy
SUBSETS = [frozenset(s for s, y in zip((A, B), m) if y) for m in product((0, 1), repeat=2)]
short = lambda s: "".join(sorted(x[5] for x in s)) or "-"

# ---------- independent side: primary files only, no project accounting ----------
def price(tape, s):
    ok = [m for m in tape[s] if m["received_ms"] <= Q+5000]
    last = [m for m in ok if m["kind"] == "mark" and m["through_ms"] == Q]
    t = [m for m in ok if last and m["kind"] == "trade" and m["seq"] == last[0]["last_seq"]]
    return (t[0]["price"], max(t[0]["received_ms"], last[0]["received_ms"])) \
        if t and Q-2000 <= t[0]["event_ms"] < Q else None

def oracle(root, role, denied, blocked):
    """Rows (time, action, symbol, before, after, locked, fee), unknown sale flag."""
    load = lambda p: json.loads((root/p).read_text())
    cards = {x["row"]["symbol"]: x["row"] for x in load(f"trial/{role}.json")["body"]["cards"]}
    tape = load("trial/outcome.json")["future"]["messages"]
    cash, held, cost, rows = 101, None, 0, []
    for s in (A, B):                              # OI 900 before 700
        if cards[s]["action"] != "idea" or s in denied: continue
        p = cards[s]["trigger"]["level"]
        if cash >= p+1:
            rows.append((D, "enter", s, cash, cash-p-1, p, 1)); cash -= p+1; held, cost = s, p
        else: rows.append((D, "skip", s, cash, cash, cost, 0))
    if held is None or held in blocked: return rows, False
    x = price(tape, held)
    if x is None: return rows, True
    return rows+[(x[1], "exit", held, cash, cash+x[0]-1, 0, 1)], False

def own_verdict(events, s):
    """Exit state at Q for one listing, chronological, from a fully covered journal."""
    state = "allowed"
    for at, kind, u in sorted(events, key=lambda e: e[0]):
        if u != s or at > Q: continue
        if kind == "delist": return "denied"
        if kind == "stop_exit": state = "denied"
        if kind == "go_exit": state = "allowed"
    return state

# ---------- project side ----------
def rows_of(ledger): return [(r["at_ms"], r["action"], r["key"][1], r["before"], r["after"], r["locked"], r["fee"]) for r in ledger]

def make(root, perms=None, permission="unconfirmed"):
    def hook(x):
        if perms is not None and type(x) is list and x and type(x[0]) is dict and x[0].get("kind") == "mark":
            x = perms
        return real_bytes(x)
    c.as_bytes = hook
    try: return c.prepare(root, permission)
    finally: c.as_bytes = real_bytes

def play(root, world, fix=None, perms=None, permission="unconfirmed"):
    pin = make(root, perms, permission)
    def w(_):
        t = real_world(world)
        for s, p, got in fix or ():
            t["messages"][s] += [dict(kind="trade", stream="synthetic/trade/v1/"+s, price=p, event_ms=Q-1, received_ms=got, seq=6),
                                 dict(kind="mark", stream="synthetic/trade/v1/"+s, through_ms=Q, received_ms=got, last_seq=6)]
        return t
    c._world = w
    try: rc = c.reveal(root, pin, world)
    finally: c._world = real_world
    args = c._restore(root, pin)[0]
    ses = linked._verified([args[3][SID].ref], args[4][1][1][1], [json.loads((root/"released").read_text())[1]])
    return pin, rc, ses, c.view(root, pin, rc)[1]

def worlds(rep):
    k = lambda ks: frozenset(u for _, u in ks)
    if "conditional_envelope" in rep:
        return {(k(w["denied"]), k(w["blocked_exits"])): w for w in rep["conditional_envelope"]}
    st = lambda rs: frozenset(r["uid"] for r in rs if r["status"] == "denied")
    return {(st(rep["attempts"]), st(rep["planned_exits"])): rep}

checks = 0
def verify(root, ses, rep):
    """Every world, joint path or not: project postings == independent postings."""
    global checks
    out = {}
    for (den, blk), w in worlds(rep).items():
        for i, role in enumerate(ROLES):
            want, unk = oracle(root, role, den, blk)
            key = lambda s: frozenset((SID, u) for u in s)
            acc = linked._account(role, ses, denied=key(den), blocked_exits=key(blk-den))
            p = acc["partial"]
            got = p["sure"] if p else acc["diagnostic"]["runs"][0]["ledger"] if acc["diagnostic"] else []
            assert rows_of(got) == want and bool(p) == unk, (den, blk, role, rows_of(got), want)
            if w["shared"]:
                assert len(w["shared"]) == 1 and not unk
                assert rows_of(w["shared"][0]["accounts"][i]["ledger"]) == want
            out[den, blk, role] = (want, unk); checks += 1
        missing = any(out[den, blk, r][1] for r in ROLES)
        assert (w["shared"] is None) == missing
    return out

def tail(rows):                                   # free cash, fees, open symbol
    held = [r[2] for r in rows if r[1] == "enter" and not any(x[1] == "exit" for x in rows)]
    return (rows[-1][4] if rows else 101, sum(r[6] for r in rows), short(held))

mk = lambda t, last, got: dict(kind="mark", source=c.SOURCE, through_ms=t, last=last, got_ms=got)
ev = lambda n, kind, u, at, got: dict(kind=kind, source=c.SOURCE, seq=n, uid=u, effective_ms=at, got_ms=got)
M0 = mk(D, 0, D+100)

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp); n = iter(range(10**6)); new = lambda: tmp/str(next(n))

    print("1. JOURNAL COMPLETIONS (own chronological rule vs project verdict)")
    menu = [[]]+[[(t, k, s)] for s in (A, B, C) for k in ("stop_exit", "delist", "stop") for t in (D+1, Q-1, Q, Q+1)] \
        +[[(t, "stop_exit", s), (u, "go_exit", s)] for s in (A, B) for t, u in ((D+1, Q-1), (Q-1, Q), (Q, Q+1))]
    pairs, total = {}, 0
    reqs = [dict(snapshot=SID, uid=u, at_ms=D, roles=[], status="allowed") for u in (A, B)]
    for x, y in product(menu, menu):
        es = sorted(x+y, key=lambda e: e[0])
        if len({(e[2], e[1]) for e in es}) < len(es) or {e[2] for e in x} & {e[2] for e in y}: continue
        cover = sum(e[0] <= Q for e in es)
        msgs = [M0]+[ev(i+1, k, u, at, Q+50) for i, (at, k, u) in enumerate(es)]+[mk(Q, cover, Q+100)]
        got = {r["uid"]: r["status"] for r in ex.decisions(c.PLAN, msgs, reqs, lr._read)}
        want = {u: own_verdict(es, u) for u in (A, B)}
        assert got == want, (es, got, want)
        key = frozenset(u for u in want if want[u] == "denied"); pairs[key] = pairs.get(key, 0)+1; total += 1
    print("  ", total, "completions; forbidden set:count", {short(k): v for k, v in pairs.items()})
    assert set(pairs) == set(SUBSETS)

    print("2. STOCK COMMANDS: prepare --permission unconfirmed, reveal --world")
    base = {}
    for world in ("demo", "mid-gap", "mid-gap-b", "reverse", "gap", "gap-b", "gap-both"):
        r = new(); _, _, ses, rep = play(r, world); o = verify(r, ses, rep); ws = worlds(rep)
        assert {b for _, b in ws} == set(SUBSETS) and len(ws) == 4 and rep["single_case"] is None
        base[world] = o
        print("  ", world, "| joint path for forbidden:", [short(b) for (_, b), w in ws.items() if w["shared"]])
        for role in ROLES:
            pre = {tuple(x for x in o[k][0] if x[0] < Q) for k in o if k[2] == role}
            assert len(pre) == 1
            allw = {(tail(v[0]), "sale price unknown" if v[1] else "") for k, v in o.items() if k[2] == role}
            naive = {tail(rows_of(w["shared"][0]["accounts"][ROLES.index(role)]["ledger"])) for w in ws.values() if w["shared"]}
            print("     ", role, "all:", sorted(allw), "| only joint paths:", sorted(naive))
        firsts = [x[0]-Q for v in o.values() for x in v[0] if x[1] == "exit"]
        print("      known sale postings at Q+", sorted(set(firsts)))
    print("   entry rows:", {r: base["demo"][frozenset(), frozenset(), r][0] for r in ROLES})

    print("3. FULL JOURNAL BEFORE FREEZE gives the matching envelope member")
    for world in ("demo", "gap", "gap-b", "gap-both"):
        for blk in SUBSETS:
            es = [ev(i+1, "stop_exit", u, D+30000, D+30100) for i, u in enumerate(sorted(blk))]
            r = new(); _, _, ses, rep = play(r, world, perms=[M0]+es+[mk(Q, len(es), Q+100)])
            o = verify(r, ses, rep); assert set(worlds(rep)) == {(frozenset(), blk)}
            assert all(o[k] == base[world][k] for k in o)
    print("   16 of 16 equal")

    print("4. PRICE COMPLETIONS of the missing trade, permission still unconfirmed")
    for world, lost in (("gap", (A,)), ("gap-b", (B,)), ("gap-both", (A, B))):
        seen, first = {}, set()
        for p, got in product((1, 2, 60, 500), (Q, Q+500, Q+5000)):
            r = new(); _, _, ses, rep = play(r, world, fix=[(s, p, got) for s in lost])
            o = verify(r, ses, rep); assert all(w["shared"] for w in worlds(rep).values())
            for k, (rows, _) in o.items():
                assert [x for x in rows if x[0] < Q] == base[world][k][0][:sum(x[0] < Q for x in base[world][k][0])]
                seen.setdefault(k[2], set()).add(tail(rows)); first |= {x[0]-Q for x in rows if x[1] == "exit"}
        print("  ", world, {k: sorted(v) for k, v in seen.items()}, "sales at Q+", sorted(first))

    print("5. TEST INPUT BEFORE FREEZE")
    def odd(tag, perms, world="demo"):
        r = new(); _, _, ses, rep = play(r, world, perms=perms); o = verify(r, ses, rep)
        print("  ", tag, "|", rep["status"], "|", [(x["uid"][5], x["status"], x["reason"]) for x in rep["planned_exits"]],
              "| entry", [(x["uid"][5], x["status"]) for x in rep["attempts"]], "| worlds", len(worlds(rep)))
        for role in ROLES:
            print("     ", role, "distinct entries:", len({tuple(x for x in v[0] if x[0] < Q) for k, v in o.items() if k[2] == role}),
                  "ends:", sorted({tail(v[0]) for k, v in o.items() if k[2] == role}))
        if rep["status"].startswith("unproven"): print("      screen:", c._unresolved(rep)[0])
    odd("mark to Q-1 only", [M0, mk(Q-1, 0, Q+100)])
    odd("mark at the deadline Q+1000, after the sale posting", [M0, mk(Q, 0, Q+1000)])
    try: make(new(), [M0, mk(Q, 0, Q+1001)]); print("   mark at Q+1001 ACCEPTED")
    except ValueError as e: print("   mark at Q+1001 refused:", e)
    odd("numbered change missing", [M0, mk(Q, 1, Q+100)])
    odd("stop A seen, no mark", [M0, ev(1, "stop_exit", A, D+30000, D+30100)])
    odd("delist A, no mark", [M0, ev(1, "delist", A, D+30000, D+30100)])
    odd("unclear A, mark", [M0, ev(1, "unclear", A, D+30000, D+30100), mk(Q, 1, Q+100)])
    odd("entry unproven too", [mk(D-1, 0, D+100)])

    print("6. BOTH ROLES HOLD B (choice changed before freeze)")
    def both(role, cand, vals):
        a = real_policy(role, cand, vals)
        if role == "local": a[A] = real_policy("B", cand, vals)[A]
        return a
    c._policy = both
    r = new(); _, _, ses, rep = play(r, "demo"); o = verify(r, ses, rep); c._policy = real_policy
    joint = {(tail(o[k[0], k[1], "local"][0]), tail(o[k[0], k[1], "A"][0])) for k in o}
    print("   worlds", len(worlds(rep)), "joint ends:", sorted(joint))
print("posting checks", checks)
~~~

</details>
