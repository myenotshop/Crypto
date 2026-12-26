# HQ-ENOT-01-PAIRED-ORDER · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №186](https://github.com/myenotshop/Crypto/pull/186), запрос `f77a58fc679f0609585edcc2f8f5051c50d49aac`. Проверена изолированная копия `tools` на `f87d7a368f01b020ff7b1da4fc5ddc29bbafceb0`. Только синтетика, код проекта не менялся.

**Вывод.** Брать все сочетания итогов двух ролей нельзя. В примере на трёх решениях при общем порядке событий разница всегда **+18**, а все сочетания дают **−10, +18 и +46**, то есть ложную смену знака. Складывать пару можно, только если оба прогона допускают один и тот же внешний порядок.

Это правило для будущего сравнения, а не ошибка в текущем коде: `linked.evaluate` считает каждую роль отдельно и разницу не выдаёт.

## Допущения

Записаны до первого опыта.

- Получение выхода по ключу `(снимок, монета)` — одно событие для обоих счетов. Порядок внутри миллисекунды неизвестен.
- Порядок решений внутри роли задан кодом: OI по убыванию, затем ключ.
- Роль покупает или пропускает по своим допускам и своим деньгам. Её покупка не меняет цену, события и счёт другой роли.
- Пара возможна, если один линейный порядок даёт первый итог на первом счёте и второй на втором.

Код не говорит, принимают ли роли решение в один и тот же момент относительно выходов. Поэтому проверены два варианта:

- **Общий такт.** Решение по монете — одно событие для обеих ролей.
- **Свои часы.** У каждой роли своя цепочка решений, общие только выходы.

## Примеры

Начальная сумма каждого счёта 101, комиссия 1 с каждой стороны. Второй снимок приходится ровно на получение выходов первого. Все решения полные, прогоны прошли через `freeze`, `release_next` и `evaluate`.

**Пример 1.** Первый снимок: A 60→80. Второй: A 10→30, затем B 50→80. Роли 1 разрешены все три входа, роли 2 — первый A и B.

| Место выхода первой A | Роль 1, net | Роль 2, net | Разница |
|---|---:|---:|---:|
| До решения по второй A | 64 | 46 | 18 |
| Между второй A и B | 64 | 46 | 18 |
| После B | 36 | 18 | 18 |

Пары 64 с 18 и 36 с 46 требуют, чтобы один и тот же выход был и до, и после решения по B.

**Пример 2.** Первый снимок: A 50→20, B 30→60. Второй: A 50→40, B 30→40, C 10→1. Роли 1 разрешены оба первых входа и вторые B, C. Роли 2 — оба первых и вторые A, B.

| Способ | Пример 1 | Пример 2 |
|---|---|---|
| Общий такт | 18 | −11, 0, 1, 9 |
| Свои часы | −10, 18, 46 | −19, −11, −7, −3, 0, 1, 8, 9, 12 |
| Все сочетания | −10, 18, 46 | −19, −11, −7, −3, 0, 1, 8, 9, 12, **20** |
| Контроль: выходы на 1 мс раньше решения | 18 | 1 |
| Контроль: выходы на 1 мс позже | 18 | −11 |

В примере 2 разница +20 невозможна даже при своих часах. Итог роли 1 (+4) требует выхода A раньше B, итог роли 2 (−16) — выхода B раньше A.

Ещё два контроля на данных примера 1:

- **Одинаковые роли.** Общий такт даёт ровно 0. Свои часы и все сочетания дают −28, 0 и 28.
- **Вторая роль без входов** (`no_entry`). Все способы дают 36 и 64, её поток равен нулю.

## Правило сопоставления

1. Брать `diagnostic.runs` с полным журналом. Полей `net` и `entered` мало: в них нет порядка.
2. Для каждого момента выписать из журнала, какие выходы были до и после каких решений. Выходы между двумя соседними решениями взаимно не упорядочены, хотя в журнале стоят по очереди.
3. Объединить условия двух прогонов. Выход с одним ключом — общий узел. При общем такте решение по ключу тоже общий узел, и добавляется порядок всех монет снимка по OI.
4. Пара допустима, если в объединённом графе нет цикла. Повторы убирать только после сопоставления.
5. При `incomplete` хотя бы у одной роли разницу не считать. При `no_entry` поток равен нулю.

Порядок монет по OI в результате `evaluate` не возвращается, его нужно брать из закреплённого снимка.

**Что выбрать.** Рекомендую общий такт, если повтор подаёт обеим ролям одно событие решения; это надо закрепить до открытия исходов. Если такого события нет, показывать более широкое множество для своих часов. Количество пар не является вероятностью, усреднять по ним нельзя.

## Проверка

Прямой перебор порядков считает деньги сам и не вызывает `capital`, `linked` или правило.

| Проверка | Результат |
|---|---|
| 450 случайных миров через `linked.evaluate`, оба варианта | расхождений правила с перебором нет |
| Из них с несколькими сочетаниями | 294 |
| Все сочетания шире общего такта | 124, из них в 94 появляется ложный знак |
| Все сочетания шире своих часов | 2 |
| Те же миры со сдвигом на 1 мс в обе стороны, 900 прогонов | всегда одна пара |
| Штатные тесты копии | 139, пропущено 2, ошибок нет |

Дополнительно правило сверено с перебором на 6000 мирах прямо через `capital.compare`, до трёх снимков: расхождений нет. Этот прогон в файл не включён.

Намеренные поломки на 300 мирах, все обнаружены:

| Поломка | Миров с расхождением |
|---|---:|
| Все сочетания вместо правила | 89 |
| Порядок монет по алфавиту вместо OI | 191 |
| Соседние выходы считаются упорядоченными | 4 |
| Не добавлен порядок монет, выбранных только одной ролью | 3 |

Последние две редкие, поэтому малый набор тестов может их пропустить.

## Ограничения

- Доли относятся к выдуманному генератору и ничего не говорят о частоте на рынке.
- Общий такт — допущение, данными он не подтверждён.
- Не рассматривались неполные решения, влияние ролей друг на друга через рынок и более двух ролей сразу. Попарно допустимые итоги трёх ролей не обязаны быть совместимы все вместе.
- Перебор пар растёт как произведение числа прогонов, а их бывает до 4096 на роль. Для больших случаев нужен предел с отказом, без обрезки.
- Расход подписки из запуска не виден. Подтверждения 90% не было.

## Воспроизведение

Сохранить код как `tools/enot-eval/paired_probe.py` в отдельной копии `f87d7a3`, запускать из этой папки. Python 3.13.18.

~~~bash
export PYTHONPATH=../brain02
python3 -B paired_probe.py          # примеры и контроли
python3 -B paired_probe.py 1 150    # случайные миры, также с 2 и 3
~~~

<details><summary>paired_probe.py</summary>

~~~python
"""ACK HQ-ENOT-01-PAIRED-ORDER. Synthetic only. python3 -B paired_probe.py [seed count]"""
from collections import Counter
from graphlib import CycleError, TopologicalSorter
from itertools import permutations
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import sys

import linked
import trial
from test_trial import fx, A, B, C, T, ROLES

M = 60000


# ---- rule: works on runs already returned by linked.evaluate ----
def edges(run, role, shared):
    """Order facts this run needs. Exits in one gap stay unordered."""
    out, t, last, waiting = set(), None, None, []
    for r in run["ledger"]:
        if r["at_ms"] != t:
            t, last, waiting = r["at_ms"], None, []
        if r["action"] == "exit":
            node = "exit", r["key"]
            if last:
                out.add((last, node))
            waiting.append(node)
        else:
            node = "entry", None if shared else role, r["key"]
            out.update((x, node) for x in waiting + ([last] if last else []))
            last, waiting = node, []
    return out


def together(one, two, ranks, shared):
    facts = edges(one, 1, shared) | edges(two, 2, shared)
    if shared:  # snapshot order also places keys used by only one role
        for keys in ranks:
            facts |= {(("entry", None, a), ("entry", None, b)) for a, b in zip(keys, keys[1:])}
    graph = TopologicalSorter()
    for before, after in facts:
        graph.add(after, before)
    try:
        graph.prepare()
    except CycleError:
        return False
    return True


def runs(account):
    if account["status"] == "incomplete":
        raise ValueError("Complete decisions and exits only")
    d = account["diagnostic"]
    return d["runs"] if d else [dict(ledger=[], net=0, fees=0)]


def name(run):
    return tuple(r["key"] for r in run["ledger"] if r["action"] == "enter"), run["net"]


def pairs(one, two, ranks, shared):
    return {(name(a), name(b)) for a in runs(one) for b in runs(two)
            if together(a, b, ranks, shared)}


# ---- oracle: own cash arithmetic, one explicit order, no project code ----
def orders(e1, e2, sales, shared):
    chains = ([[("+", 3, k) for k in e1]] if shared else
              [[("+", 1, k) for k in e1], [("+", 2, k) for k in e2]])
    for p in permutations(sum(chains, []) + [("-", 3, k) for k in sales]):
        if all([x for x in p if x in c] == c for c in chains):
            yield p


def direct(buys, sells, ticks, allowed, shared, start=101):
    states = {((start, (), ()), (start, (), ()))}  # cash, held, entered
    for entries, exits in ticks:
        following = set()
        own = [[k for k in entries if k in a] for a in allowed]
        for state in states:
            sales = [k for k in exits if any(k in s[1] for s in state)]
            for order in orders(entries if shared else own[0], own[1], sales, shared):
                now = [list(s) for s in state]
                for op, who, k in order:
                    for i in (0, 1):
                        s = now[i]
                        if not who & (i+1):
                            continue
                        if op == "-" and k in s[1]:
                            s[0] += sells[k]-1
                            s[1] = tuple(x for x in s[1] if x != k)
                        elif op == "+" and k in allowed[i] and s[0] >= buys[k]+1:
                            s[0] -= buys[k]+1
                            s[1] += k,
                            s[2] += k,
                following.add(tuple(map(tuple, now)))
        states = following
    return {tuple((s[2], s[0]-start) for s in state) for state in states}


# ---- the real path: start, run, freeze, release_next, evaluate ----
def evaluate(groups, allowed, gap=M, late=0):
    """groups: [[(symbol, buy, sell)]] in decision order. gap = D2-D1."""
    refs, frozen, receipts = [], None, []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for n, group in enumerate(groups):
            at, sid = T+n*gap, "g"+str(n)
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
            for role in ROLES:
                ans = {}
                for s, p, _ in group:
                    yes = role in allowed and (n, s) in allowed[role]
                    lev = lambda v: dict(text="x", level=v)
                    ans[s] = (dict(action="idea", entry="now", side="long", reason="x",
                                   expires_ms=d+60001, trigger=lev(p), cancel=lev(p/2),
                                   target=lev(p+20)) if yes else
                              dict(action="pass", reason="x"))
                trial.run(root/sid, pin, role, lambda _: ans)
            refs.append((root/sid, pin))
        frozen = linked.freeze(refs)
        for n, group in enumerate(groups):
            end = T+n*gap+500+M
            receipts.append(linked.release_next(refs, frozen, receipts, lambda: dict(
                snapshot="g%d:snap" % n, through_ms=end, prices={s: x for s, _, x in group},
                received_ms={s: end+late for s, _, _ in group})))
        return linked.evaluate(refs, frozen, receipts)


def check(groups, r1, r2, gap=M, late=0):
    """Returns pairs under S, L, and the product. Asserts rule == oracle."""
    def key(k):
        return "g%d:snap" % k[0], k[1]
    acc = evaluate(groups, dict(local=r1, A=r2), gap, late)
    ranks = [[key((n, s)) for s, _, _ in g] for n, g in enumerate(groups)]
    buys = {key((n, s)): p for n, g in enumerate(groups) for s, p, _ in g}
    sells = {key((n, s)): x for n, g in enumerate(groups) for s, _, x in g}
    times = sorted({T+n*gap for n in range(len(groups))} |
                   {T+n*gap+M+late for n in range(len(groups))})
    ticks = [(sum((ranks[n] for n in range(len(groups)) if T+n*gap == t), []),
              sum((ranks[n] for n in range(len(groups)) if T+n*gap+M+late == t), []))
             for t in times]
    allowed = [set(map(key, r)) for r in (r1, r2)]
    got = []
    for shared in (True, False):
        truth = direct(buys, sells, ticks, allowed, shared)
        assert pairs(acc["local"], acc["A"], ranks, shared) == truth, (groups, r1, r2)
        got.append(truth)
    full = {(name(a), name(b)) for a in runs(acc["local"]) for b in runs(acc["A"])}
    assert got[0] <= got[1] <= full
    return got + [full]


def diffs(z):
    return sorted({a[1]-b[1] for a, b in z})


ONE = [[(A, 60, 80)], [(A, 10, 30), (B, 50, 80)]]
TWO = [[(A, 50, 20), (B, 30, 60)], [(A, 50, 40), (B, 30, 40), (C, 10, 1)]]


def examples():
    r1, r2 = {(0, A), (1, A), (1, B)}, {(0, A), (1, B)}
    q1, q2 = {(0, A), (0, B), (1, B), (1, C)}, {(0, A), (0, B), (1, A), (1, B)}
    out = {}
    for label, g, a, b in (("ONE", ONE, r1, r2), ("TWO", TWO, q1, q2),
                           ("same roles", ONE, r1, r1), ("no entry", ONE, r1, set())):
        res = check(g, a, b)
        out[label] = [diffs(x) for x in res]
        print(label, "S/L/product", *out[label], [len(x) for x in res])
        if label == "ONE":
            print("  S pairs", sorted((x[1], y[1]) for x, y in res[0]))
        for tag, kw in (("exit 1 ms earlier", dict(gap=M+1)), ("exit 1 ms later", dict(late=1))):
            c = check(g, a, b, **kw)
            assert c[0] == c[1] == c[2] and len(c[0]) == 1
            print("  ", tag, diffs(c[0]))
    assert out["ONE"] == [[18], [-10, 18, 46], [-10, 18, 46]]
    assert out["TWO"][1] != out["TWO"][2]
    assert out["same roles"][0] == [0] != out["same roles"][1]


def world(rng):
    groups = [[(s, rng.randint(3, 80), rng.randint(1, 100))
               for s in rng.sample([A, B, C], rng.randint(1, 3))] for _ in range(2)]
    keys = [(n, s) for n, g in enumerate(groups) for s, _, _ in g]
    return groups, *({k for k in keys if rng.random() < .75} for _ in range(2))


def grid(seed, count):
    rng, c = Random(seed), Counter()
    sign = lambda z: {(d > 0)-(d < 0) for d in diffs(z)}
    for _ in range(count):
        w = world(rng)
        s, l, full = check(*w)
        c["worlds"] += 1
        c["several outcomes"] += len(full) > 1
        c["product too wide, S"] += s != full
        c["product too wide, L"] += l != full
        c["false sign, S"] += sign(s) != sign(full)
        for kw in (dict(gap=M+1), dict(late=1)):
            x = check(*w, **kw)
            c["control not single"] += not (x[0] == x[2] and len(x[2]) == 1)
    print(seed, dict(c))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        grid(int(sys.argv[1]), int(sys.argv[2]))
    else:
        examples()
~~~

</details>
