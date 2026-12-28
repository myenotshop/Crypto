# HQ-ENOT-01-THREE-ACCOUNTS · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №188](https://github.com/myenotshop/Crypto/pull/188), запрос `9f7216d1bbcd52ee99747b75ce143a6394073c97`. Проверена изолированная копия `tools` на `23da1805fa981f0586eec11e8918cb5dc16c46b2`. Только синтетика, код проекта не менялся.

**Вывод.** Трёх попарных проверок `linked.compare_pair` в общем случае недостаточно. Ответ зависит от часов и от того, что сравниваем.

| Что сравниваем | Общий такт (`shared`) | Свои часы (`separate`) |
|---|---|---|
| Три журнала по индексам прогонов | **Достаточно**, если в одну миллисекунду решает только один снимок | **Недостаточно** |
| Только три суммы net | **Недостаточно** | **Недостаточно** |

Сам `compare_pair` не ошибается: каждая его пара возможна. Ошибка появляется, когда из трёх верных пар собирают один общий сценарий.

## Допущения

Записаны до первого опыта, вместе с ожидаемым ответом.

- Выход по ключу `(снимок, монета)` — одно событие для трёх счетов. Порядок внутри миллисекунды неизвестен.
- Решения внутри роли идут по убыванию OI. Счета независимы, начальная сумма каждого 101, комиссия 1 с каждой стороны.
- Общий такт: решение по ключу одно для всех ролей. Свои часы: у каждой роли своя цепочка решений, общие только выходы.
- Тройка возможна, если один порядок событий даёт все три журнала сразу.

## Контрпримеры через реальный проход

Все прошли `freeze`, `release_next` и `compare_pair`. Второй снимок приходится ровно на получение выходов первого. Запись «A 30→40» — цена входа и выхода.

**1. Свои часы, индексы.** Первый снимок: A 30→40, B 30→45, C 30→50. Второй: A 20→30, его берут все три роли.

| Роль | Держит | Индекс прогона | Что требует журнал |
|---|---|---:|---|
| local | A, B | 2 | выход A раньше выхода B |
| A | B, C | 2 | выход B раньше выхода C |
| B | C, A | 1 | выход C раньше выхода A |

Любые два условия совместимы, все три образуют круг. Попарно проходят 64 тройки, возможны 62. Лишние — `(2, 2, 1)` и обратная `(1, 1, 2)`. Суммы здесь одинаковы во всех прогонах (29, 39, 34), поэтому по net ошибка не видна.

**2. Свои часы, суммы.** Первый снимок: A 20→47, B 24→27, C 42→65. Второй: A 75→66, затем B 23→116. Роли держат те же пары монет, оба вторых входа разрешены всем. Тройка net **(15, 11, 35)** проходит попарно, но невозможна. Каждую пару этих сумм даёт единственная пара прогонов, индексы `(2, 2, 6)`, и они снова требуют круга.

**3. Общий такт, только суммы.** Первый снимок: A 44→61, B 49→66. Второй: A 60→81. Роль local держит B, роль A — A и B, роль B — A. Вторую A могут взять все.

| Net | Что это значит |
|---|---|
| local = 15 | выход B после решения |
| B = 15 | выход A после решения |
| A = 49 | хотя бы один из двух выходов до решения |

Тройка **(15, 49, 15)** проходит попарно, но невозможна: если оба выхода после решения, роль A получает 30. Для пар 15–49 подходят разные журналы роли A с одной и той же суммой 49. По индексам на этом же примере лишних троек нет.

**4. Граница общего такта.** Три снимка с одинаковым `decision_ms`, каждая роль выбирает только из своего. Код это принимает со статусом `complete`, но порядок между снимками не задан, и единой цепочки решений нет. Возвращаются те же две лишние тройки, что в примере 1.

**Контроль без спорной очереди.** Во всех четырёх примерах сдвиг выходов на 1 мс раньше или позже решения оставляет ровно одну тройку, лишних нет.

## Почему граница именно такая

- **Общий такт.** Решения стоят на одной линии. Журнал ограничивает каждый выход промежутком на ней. Если на прямой любые два из трёх промежутков пересекаются, у всех трёх есть общая точка. Выходы между собой напрямую не связаны, поэтому такие точки можно выбрать для каждого отдельно.
- **Свои часы.** Общей линии нет, каждая роль задаёт свой порядок выходов. Чтобы пары сходились, а тройка нет, нужны минимум три разных выхода в одну миллисекунду и решение каждой роли между ними. Пример 1 минимален в этом смысле.
- **Суммы.** Одна сумма может соответствовать нескольким разным журналам, и каждая пара опирается на свой.

## Минимальное правило для трёх ролей

1. Хранить полные `diagnostic.runs` и индексы до конца сопоставления.
2. Построить условия `_constraints` для всех трёх прогонов и сложить в **один** граф. Для общего такта добавить `_common_order`. Тройка допустима, если цикла нет: `_compatible(a[i], b[j], c[k], common)`.
3. Только после этого сворачивать до net, комиссий и разниц.
4. При `incomplete` у любой роли тройку не выдавать. Роль `no_entry` — один пустой прогон.
5. Нужен отдельный предел на число троек с отказом, без обрезки: 4096 прогонов на роль дают до 4096³ сочетаний, `MAX_PAIRS` от этого не защищает.

Для общего такта можно быстрее: соединять три списка `run_pairs` по одинаковым индексам. Но тогда нужно явно отказывать при нескольких снимках в одну миллисекунду. Рекомендую единый граф: он верен в обоих режимах и в примере 4.

**Что не меняется.** Каждая возможная пара продолжается хотя бы до одной возможной тройки. Поэтому отдельные таблицы разниц из `compare_pair` остаются верными. Нельзя только брать по значению из трёх таблиц и называть это одним сценарием.

## Что теряется при раннем сворачивании

| Что оставили | Что потеряно |
|---|---|
| Журналы и индексы | Ничего |
| net, комиссии, список входов (`scenarios`) | Место выхода между решениями. Лишние тройки остаются, пример 3 тоже не ловится |
| Только net | Ещё и состав входов |
| Только `net_differences` | Ещё и то, какие прогоны дали разницу |

Комиссии и список входов почти не помогают: лишние тройки при общем такте были в 55 мирах по net и в 56 по полному набору полей.

## Проверка

Эталон перебирает события по одному, ведёт три остатка сам и не вызывает `capital`, `linked` или `paired_order`. Он сверяет журналы, net и комиссии всех троек.

| Проверка | Результат |
|---|---|
| 240 случайных миров, оба режима | единый граф совпал с эталоном везде |
| Попарная проверка индексов, общий такт | лишних троек нет |
| Попарная проверка индексов, свои часы | лишние тройки в 109 мирах |
| Попарная проверка net, общий такт | лишние тройки в 55 мирах |
| Попарная проверка net, свои часы | в случайных мирах не встретилось, есть пример 2 |
| Те же миры со сдвигом на 1 мс, 480 прогонов | всегда одна тройка |
| Штатные тесты копии | 144, пропущено 2, ошибок нет |

Половина миров построена специально: роли держат разные пары из трёх монет. На них приходятся 108 из 109 случаев со своими часами. В обычных случайных мирах нашёлся один, поэтому обычный случайный тест легко пропустит эту ошибку.

Намеренные поломки правила, все обнаружены:

| Поломка | Миров с расхождением из 240 |
|---|---:|
| Нет общего порядка монет по OI | 13 |
| Соседние выходы считаются упорядоченными, общий такт | 131 |
| То же, свои часы | 182 |
| Все сочетания вместо правила, свои часы | 165 |

## Ограничения

- Доли относятся к выдуманному генератору и ничего не говорят о частоте на рынке. Количество троек не является вероятностью.
- Какие часы верны, данные не показывают. Это надо закрепить до открытия исходов.
- Случайные миры — два снимка, до трёх монет в каждом. Общий вывод для такта опирается на рассуждение выше, перебор его только подтверждает.
- Не рассматривались неполные решения, влияние ролей друг на друга через рынок и смешанный режим, где общий такт только у двух ролей.
- Победитель не выбирался. Расход подписки из запуска не виден, подтверждения 90% не было.

## Воспроизведение

Сохранить код как `tools/enot-eval/triple_probe.py` в отдельной копии `23da180`, запускать из этой папки. Python 3.13.18.

~~~bash
export PYTHONPATH=../brain02
python3 -B triple_probe.py            # четыре примера и контроли, около 1 с
python3 -B triple_probe.py any 1 60   # случайные миры, также any 2 60
python3 -B triple_probe.py ring 1 60  # миры с разными парами монет, также ring 2 60
~~~

<details><summary>triple_probe.py</summary>

~~~python
"""ACK HQ-ENOT-01-THREE-ACCOUNTS. Synthetic only. python3 -B triple_probe.py [any|ring seed count]"""
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import sys

import linked
import paired_order as po
import trial
from test_trial import fx, A, B, C, T, ROLES

M = 60000
MODES = "shared", "separate"


# ---- candidate rule: one graph for all three journals ----
def joint(runs, common):
    owners = ROLES if common is None else ("both",)*3
    e = [[po._constraints(r, w) for r in rs] for rs, w in zip(runs, owners)]
    return {ix for ix in product(*map(range, map(len, runs)))
            if po._compatible(*(e[n][i] for n, i in enumerate(ix)), common or ())}


def triangles(ab, ac, bc):
    """Pairwise only: every two members of the triple appear in a pair list."""
    return {(i, j, k) for i, j in ab for x, k in ac if x == i and (j, k) in bc}


# ---- oracle: own cash, explicit event-by-event interleaving, no project code ----
def oracle(snaps, exits, allowed, shared, start=101):
    """snaps {ms: [[(key, buy)] per snapshot]}, exits {ms: [(key, sell)]}.
    Account: cash, held, fees, journal. Journal rows of one gap are a set."""
    def sell(a, key, price, t):
        cash, held, fees, log = a
        if key not in held:
            return a
        last = log[-1] if log else None
        row = (key, "exit")
        log = (log[:-1]+((t, last[1] | {row}),) if last and last[0] == t and type(last[1]) is frozenset
               else log+((t, frozenset([row])),))
        return cash+price-1, held-{key}, fees+1, log

    def buy(a, key, price, t):
        cash, held, fees, log = a
        if cash < price+1:
            return cash, held, fees, log+((t, (key, "skip")),)
        return cash-price-1, held | {key}, fees+1, log+((t, (key, "enter")),)

    states = {((start, frozenset(), 0, ()),)*3}
    for t in sorted(snaps.keys() | exits.keys()):
        chains = []
        for group in snaps.get(t, []):
            if shared:
                chains.append([((0, 1, 2), k, p) for k, p in group])
            else:
                chains += [[((n,), k, p) for k, p in group] for n in range(3)]
        # a decision nobody takes changes nothing and cannot separate exits
        chains = [[(tuple(n for n in who if k in allowed[n]), k, p) for who, k, p in c] for c in chains]
        chains = [[d for d in c if d[0]] for c in chains]
        todo = {((0,)*len(chains), frozenset(exits.get(t, [])), s) for s in states}
        states, seen = set(), set(todo)
        while todo:
            at, left, s = todo.pop()
            if not left and all(i == len(c) for i, c in zip(at, chains)):
                states.add(s)
                continue
            after = [(at, left-{x}, tuple(sell(a, *x, t) for a in s)) for x in left]
            for q, c in enumerate(chains):
                if at[q] < len(c):
                    who, k, p = c[at[q]]
                    after.append((at[:q]+(at[q]+1,)+at[q+1:], left,
                                  tuple(buy(a, k, p, t) if n in who else a for n, a in enumerate(s))))
            for z in after:
                if z not in seen:
                    seen.add(z)
                    todo.add(z)
    return {tuple((a[3], a[0]-start, a[2]) for a in s) for s in states}


def journal(run):
    log = ()
    for r in run["ledger"]:
        t, row = r["at_ms"], (r["key"], r["action"])
        if r["action"] != "exit":
            log += (t, row),
        elif log and log[-1][0] == t and type(log[-1][1]) is frozenset:
            log = log[:-1]+((t, log[-1][1] | {row}),)
        else:
            log += (t, frozenset([row])),
    return log, run["net"], run["fees"]


# ---- the real path: start, run, freeze, release_next, compare_pair ----
def real(groups, allowed, times, late=0):
    """groups [[(symbol, buy, sell)]] in decision order at T+times[n]."""
    refs, receipts = [], []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for n, group in enumerate(groups):
            at, sid = T+times[n], "g"+str(n)
            d = at+500
            roster, snap = fx.market(sid, at)
            roster["symbols"] = sorted(s for s, _, _ in group)
            snap["rejected"] = {}
            snap["candidates"] = [dict(symbol=s, reason="test", inputs=dict(
                price=fx.obs(p, at-600), oi=fx.obs(900-i, at-600)))
                for i, (s, p, _) in enumerate(group)]
            db = trial.j.Journal(":memory:", clock=lambda: at)
            try:
                db.add(roster)
                db.add(snap)
                head = db.export(root/(sid+".src"))
            finally:
                db.close()
            quotes = [dict(fx.obs(p, d-300), symbol=s) for s, p, _ in group]
            pin = trial.start(root/sid, root/(sid+".src"), head, snap["id"], d,
                              dict.fromkeys(ROLES, "1"), quotes, needs=["oi"])
            for w, role in enumerate(ROLES):
                lev = lambda v: dict(text="x", level=v)
                ans = {s: dict(action="idea", entry="now", side="long", reason="x",
                               expires_ms=d+60001, trigger=lev(p), cancel=lev(p/2),
                               target=lev(p+20)) if (n, s) in allowed[w]
                       else dict(action="pass", reason="x") for s, p, _ in group}
                trial.run(root/sid, pin, role, lambda _: ans)
            refs.append((root/sid, pin))
        frozen = linked.freeze(refs)
        for n, group in enumerate(groups):
            end = T+times[n]+500+M
            receipts.append(linked.release_next(refs, frozen, receipts, lambda: dict(
                snapshot="g%d:snap" % n, through_ms=end, prices={s: x for s, _, x in group},
                received_ms={s: end+late for s, _, _ in group})))
        plans = [p for p, _, _ in linked._verified(refs, frozen, receipts)]
        ab, ac, bc = (linked.compare_pair(refs, frozen, receipts, x, y) for x, y in
                      ((ROLES[0], ROLES[1]), (ROLES[0], ROLES[2]), (ROLES[1], ROLES[2])))
    assert {x["status"] for x in (ab, ac, bc)} == {"complete"}
    runs = [po._runs(a) for a in (ab["accounts"][ROLES[0]], ab["accounts"][ROLES[1]],
                                  ac["accounts"][ROLES[2]])]
    pairs = {m: [set(x[m]["run_pairs"]) for x in (ab, ac, bc)] for m in MODES}
    return runs, pairs, po._common_order(plans)


def net(run):
    return run["net"]


def outcome(run):
    return run["net"], run["fees"], tuple(r["key"] for r in run["ledger"] if r["action"] == "enter")


def collapsed(runs, pairs, view):
    """What a pairwise check accepts after journals were reduced to view(run)."""
    v = [[view(r) for r in rs] for rs in runs]
    ab, ac, bc = ({(v[p][i], v[q][j]) for i, j in s}
                  for s, (p, q) in zip(pairs, ((0, 1), (0, 2), (1, 2))))
    return triangles(ab, ac, bc)


def check(groups, allowed, times=None, late=0):
    times = times or [n*M for n in range(len(groups))]
    runs, pairs, common = real(groups, allowed, times, late)
    key = lambda n, s: ("g%d:snap" % n, s)
    snaps, exits = {}, {}
    for n, g in enumerate(groups):
        t = T+times[n]+500
        snaps.setdefault(t, []).append([(key(n, s), p) for s, p, _ in g])
        exits.setdefault(t+M+late, []).extend((key(n, s), x) for s, _, x in g)
    allow = [{key(*k) for k in a} for a in allowed]
    names = [[journal(r) for r in rs] for rs in runs]
    assert all(len(set(x)) == len(x) for x in names)
    res = {}
    for m in MODES:
        index = joint(runs, common if m == "shared" else None)
        truth = oracle(snaps, exits, allow, m == "shared")
        assert {tuple(names[n][i] for n, i in enumerate(ix)) for ix in index} == truth, (m, groups, allowed)
        # every compatible pair extends to a triple
        for s, (p, q) in zip(pairs[m], ((0, 1), (0, 2), (1, 2))):
            assert {(ix[p], ix[q]) for ix in index} == s
        tri = triangles(*pairs[m])
        assert index <= tri
        res[m] = dict(common=common, index=index, false_index=tri-index, runs=runs, pairs=pairs[m])
        for name, view in (("net", net), ("outcome", outcome)):
            real_v = {tuple(view(runs[n][i]) for n, i in enumerate(ix)) for ix in index}
            res[m][name] = real_v
            res[m]["false_"+name] = collapsed(runs, pairs[m], view)-real_v
    return res


RING = [{(0, A), (0, B)}, {(0, B), (0, C)}, {(0, C), (0, A)}]
HOLD = [(A, 30, 40), (B, 30, 45), (C, 30, 50)]
CASES = dict(
    ring=([HOLD, [(A, 20, 30)]], [r | {(1, A)} for r in RING], None),
    ring_sums=([[(A, 20, 47), (B, 24, 27), (C, 42, 65)], [(A, 75, 66), (B, 23, 116)]],
               [r | {(1, A), (1, B)} for r in RING], None),
    shared_sums=([[(A, 44, 61), (B, 49, 66)], [(A, 60, 81)]],
                 [{(0, B), (1, A)}, {(0, A), (0, B), (1, A)}, {(0, A), (1, A)}], None),
    same_ms=([HOLD, [(A, 20, 30)], [(B, 20, 30)], [(C, 20, 30)]],
             [RING[0] | {(1, A)}, RING[1] | {(2, B)}, RING[2] | {(3, C)}], [0, M, M, M]))


def examples():
    out = {}
    for name, (g, a, times) in CASES.items():
        out[name] = r = check(g, a, times)
        for m in MODES:
            x = r[m]
            print(name, m, "runs", [len(q) for q in x["runs"]], "triples", len(x["index"]),
                  "false index", sorted(x["false_index"]), "net", sorted(x["false_net"]),
                  "outcome", len(x["false_outcome"]))
        base = times or [n*M for n in range(len(g))]
        for tag, kw in (("early", dict(times=[t+(t > 0) for t in base])), ("late", dict(times=times, late=1))):
            c = check(g, a, **kw)
            assert all(len(c[m]["index"]) == 1 and not c[m]["false_index"] and not c[m]["false_net"]
                       for m in MODES)
            print("  ", tag, *c["shared"]["net"])
    f = lambda n, m, k: out[n][m]["false_"+k]
    assert len(f("ring", "separate", "index")) == 2 and not f("ring", "shared", "index")
    assert f("ring_sums", "separate", "net") and f("shared_sums", "shared", "net") == {(15, 49, 15)}
    assert not f("shared_sums", "shared", "index") and len(f("same_ms", "shared", "index")) == 2


def world(rng, snapshots=2):
    groups = [[(s, rng.randint(3, 60), rng.randint(1, 100))
               for s in rng.sample([A, B, C], rng.randint(2, 3))] for _ in range(snapshots)]
    keys = [(n, s) for n, g in enumerate(groups) for s, _, _ in g]
    return groups, [{k for k in keys if rng.random() < .7} for _ in range(3)]


def ring_world(rng):
    """Each role holds its own two of three positions, then chooses again."""
    first = [(s, rng.randint(20, 48), rng.randint(5, 99)) for s in (A, B, C)]
    then = [(s, rng.randint(5, 99), rng.randint(1, 120)) for s in rng.sample([A, B, C], 2)]
    return [first, then], [r | {(1, s) for s, _, _ in then if rng.random() < .8} for r in RING]


def mutants(runs, common):
    """Deliberate faults of the rule. Each must differ from the checked index set somewhere."""
    def order_neighbours(run, owner):
        e, last = po._constraints(run, owner), None
        for r in run["ledger"]:
            if last and last["at_ms"] == r["at_ms"] and last["action"] == r["action"] == "exit":
                e.add((("exit", last["key"]), ("exit", r["key"])))
            last = r
        return e

    def graph(facts, owners, extra=()):
        e = [[facts(r, w) for r in rs] for rs, w in zip(runs, owners)]
        return {ix for ix in product(*map(range, map(len, runs)))
                if po._compatible(*(e[n][i] for n, i in enumerate(ix)), extra)}
    return dict(no_oi_chain=("shared", graph(po._constraints, ("both",)*3)),
                neighbours=("shared", graph(order_neighbours, ("both",)*3, common)),
                neighbours_sep=("separate", graph(order_neighbours, ROLES)),
                product=("separate", set(product(*map(range, map(len, runs))))))


def grid(kind, seed, count):
    rng, c = Random(seed), Counter()
    for _ in range(count):
        g, a = kind(rng)
        r = check(g, a)
        c["worlds"] += 1
        c["several"] += len(r["separate"]["index"]) > 1
        for m in MODES:
            for f in ("index", "outcome", "net"):
                c[m, "false_"+f] += bool(r[m]["false_"+f])
        for name, (m, wrong) in mutants(r["shared"]["runs"], r["shared"]["common"]).items():
            c["mutant "+name] += wrong != r[m]["index"]
        for kw in (dict(times=[0, M+1]), dict(late=1)):
            x = check(g, a, **kw)
            c["control_bad"] += any(len(x[m]["index"]) != 1 or x[m]["false_index"] or x[m]["false_net"]
                                    for m in MODES)
    print(kind.__name__, seed, {k if type(k) is str else " ".join(k): v for k, v in c.items()})


if __name__ == "__main__":
    if len(sys.argv) > 1:
        grid(dict(any=world, ring=ring_world)[sys.argv[1]], int(sys.argv[2]), int(sys.argv[3]))
    else:
        examples()
~~~

</details>
