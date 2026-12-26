# HQ-RISK01-INTRASTEP-TAPE · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №304](https://github.com/myenotshop/Crypto/pull/304) 8f59b0df78b65db23d8d9cf30473e9b969e1da81 · код [5c161d0038208c60f37ac492d0b7525e7a211eb4](https://github.com/myenotshop/Crypto/tree/5c161d0038208c60f37ac492d0b7525e7a211eb4/tools/enot-eval) · [критерий до опыта 2ec47fb6faab9beac718d4f8649ba809862dde1a](https://github.com/myenotshop/Crypto/commit/2ec47fb6faab9beac718d4f8649ba809862dde1a)

Для Стаса — между точками сетки счёт может просесть гораздо сильнее, чем видно в отчёте. В учебном примере отчёт показывает 2, а по сделкам доказывается 42, если две монеты упали одновременно, и 22, если по очереди. Складывать худшие цены двух монет можно, только когда доказано, что они действовали в одну и ту же миллисекунду. Данные учебные, код не менялся.

## Критерий

Проводок в интервале нет, обе позиции открыты и до срока выхода. Тогда деньги постоянны, и меняются только две цены.

1. **Доказанная миллисекунда h:** `read(h, min(h+wait, cut))` дал цену и по A, и по B.
2. **Нижняя оценка:** наибольшая разница между более ранним доказанным уровнем и счётом в более поздней доказанной h. Ранний уровень — 101, точка сетки, внутренняя точка или её нижняя граница.
3. **Минимумы складываются,** только если есть общая h, где обе минимальные цены последние строго до h, не старше 2000 мс и подтверждены к h+wait.

Без пропусков цена действует в миллисекундах от «событие+1» до события следующей сделки включительно. Общая h есть, когда эти отрезки у A и B пересекаются.

## Пара лент

Счёт 101, A куплена по 45, B по 40, комиссия 1 на сторону. Сетка 3000 мс, ожидание 1000 мс. Время ниже — мс от левого края интервала. A в обеих лентах падает до 25 в 1000 и возвращается к 45 в 1010.

| Лента B | Сетка | Доказано внутри | Полный перебор | Сумма минимумов |
|---|---|---|---|---|
| 20 в 1005, 40 в 1015 | 2 | **42** | 42 | 42 |
| 20 в 1020, 40 в 1030 | 2 | **22** | 22 | **42, неверно** |

Проводки, комиссии, итог и вся кривая сетки у пары равны. В обоих случаях отчёт пишет `complete` и `exact` 2. Это точное значение **на сетке**, а не внутри шага.

## Границы

| Проверка | Результат |
|---|---|
| B восстановилась в ту же мс, когда упала A | 22: общей миллисекунды нет |
| B восстановилась на 1 мс позже | 42, ровно в одной миллисекунде |
| A упала и вернулась в одну мс | падение A не видно ни в одном срезе |
| B упала через 1999 мс после A | 42, в одной миллисекунде |
| B упала через 2000 мс после A | доказано 22: цена A уже стара. По последним ценам было бы 42 |
| Следующая сделка A (событие 1010) получена в 2010 | 42, только в h = 1010 |
| Она же получена в 2011 | 22 |
| A выросла до 60 и вернулась | просадка 15, сумма минимумов дала бы 2 |

Сумма минимумов поэтому не граница ни сверху, ни снизу.

## Какие свидетельства достаточны

Для просадки 42 нужны четыре факта: цена 25 у A, цена 20 у B и правая граница каждой. Граница — следующая по номеру сделка или отметка с `through_ms` ≥ h и тем же последним номером. Каждый факт получен не позже h+wait.

Я убирала по одной сделке и перебирала все допустимые миллисекунды и цены от 1 до 130:

| Потеряно | Доказано | Наименьшая возможная просадка |
|---|---|---|
| падение A | 22 | 22 |
| возврат A | 2 | 20 |
| падение B | 2 | 11 |
| возврат B | 22 | 22 |

- **42 не доказывается** без любого из четырёх.
- **Сетка потерю не замечает:** края известны, `exact` остаётся 2, `verify_group` ленту принимает. Пропуск виден только при чтении внутренней h.
- **Отметка заменяет потерянный возврат A.** Отметка в 1006 даёт 42, в 1005 только 22, потому что общая h начинается с 1006.
- **В тишине тоже нужны отметки.** Без них в паре 2 доказано 1986 из 2999 миллисекунд.

## Сверка с полным перебором

- **Какие h проверять.** Достаточно «событие+1» и «время поступления − wait» по всем сообщениям обеих лент плюс края. Результат равен перебору всех 2999 миллисекунд во всех мирах. Одного «событие+1» мало: в 221 из 1000 миров оценка стала ниже.
- **Случайные миры, 1000,** с потерями и задержками. Доказанное ни разу не превысило прямой расчёт. Выше сетки оно в 409, а в полной ленте просадка выше сетки в 981.
- **Ошибочные способы на них же.** Сумма минимумов завысила просадку в 117 мирах и занизила в 660. Если не замечать пропуск номера, завышение в 36.
- **Без потерь, 300 миров.** Доказана каждая миллисекунда, и оценка точна во всех.
- **Одна потеря, 1000 миров.** Доказанное не выше минимума по восстановлениям. Равно ему в 624, ниже в 376.

Это свойства выбранных миров, не частоты на рынке.

## Граница точности

- **Оценка верна, но не всегда наибольшая.** Она считает неизвестные цены независимыми и требует срок для каждой h. Неизвестная, но общая цена может дать больше, как в №296.
- **Точной** её можно называть, только если доказана каждая миллисекунда. Тогда она точна для срезов строго до h. Порядок сделок A и B внутри одной миллисекунды неизвестен.
- **Верхней оценки** при пропуске нет.
- **Только задним числом.** Доказательство не появляется раньше h: в основном примере падение в 1006–1010 доказано к 1020. В решение на h его брать нельзя.

## Предлагаю

Решение за владельцем блока.

1. Хранить внутреннюю оценку отдельным полем с h, двумя номерами сделок и `proof_ms`. `exact` сетки не заменять.
2. Рядом с `exact` указать, что он относится к точкам сетки.
3. Внутренние точки вставлять в общий ряд по времени, чтобы пик не оказался позже падения.
4. Приёмка: пара лент, сдвиг на 1 мс, 1999/2000, 2010/2011, четыре потери.

## Ограничения

- Одна пара позиций, один интервал, без проводок внутри. Интервал с покупкой, продажей или сроком выхода не проверялся.
- Лента шла через `verify_group` и `_curve`, без полной регистрации плана.
- Прямой расчёт берёт последнюю цену без ограничения возраста.
- После первого прогона я добавила отметки в тишине и миры без потерь: раньше ни один случайный мир не был доказан целиком. Критерий не менялся, в первом прогоне опровержений тоже не было.
- Все шесть ожиданий подтвердились. Тесты пяти связанных модулей: 36 из 36.
- Только синтетика, без вывода о стратегии. Расход подписки мне не виден, признаков лимита не было.

## Повтор

Из сборки 5c161d0 нужны `tools/enot-eval` и `tools/brain02`. Сохранить код в `intrastep.py` вне репозитория и запустить `python3 -I -B intrastep.py <полный путь к tools>`. Python 3.13, четыре процесса, около 50 секунд. SHA-256 файла `1f25523bcaa90e82e01069f0394cf66797080fddf384f616fb551800b79a2046`.

```python
"""python3 -I -B intrastep.py <tools сборки 5c161d0>. Только синтетика."""
import random, sys
from collections import Counter
from multiprocessing import Pool
sys.path[:0] = [sys.argv[1]+"/enot-eval", sys.argv[1]+"/brain02"]
import capital, equity_grid as eq, tick_horizon as tape

P = 1800000000000
STEP, WAIT = 3000, 1000
GRID = eq.Grid(P, P+63000, STEP, WAIT)
H0, H1 = P+STEP, P+2*STEP
CASH, BUY, SELL = 14, dict(A=45, B=40), dict(A=45, B=42)
KEY = {s: ("s"+s, s) for s in "AB"}

def trades(s, inner):
    """inner: (смещение от H0, цена[, задержка]). Полная лента с номерами."""
    raw = [(P+j*STEP-1, SELL[s] if j == 20 else BUY[s], 1) for j in range(21)]
    raw += [(H0+x[0], x[1], x[2] if len(x) > 2 else 5) for x in inner]
    raw.sort(key=lambda r: r[0])                      # устойчиво: порядок inner внутри мс сохранён
    return [dict(kind="trade", stream="synthetic/trade/v1/"+s, seq=n, event_ms=e, price=p, received_ms=e+d)
            for n, (e, p, d) in enumerate(raw)]

def mark(s, full, edge, delay=0):
    return dict(kind="mark", stream="synthetic/trade/v1/"+s, through_ms=edge, received_ms=edge+delay,
                last_seq=max(r["seq"] for r in full if r["event_ms"] < edge))

def observed(s, full, lost=(), marks=()):
    edges = [(P+j*STEP, 0) for j in range(21)]+[(H0+m, d) for m, d in marks]
    return [r for r in full if r["seq"] not in lost]+[mark(s, full, e, d) for e, d in edges]

def grid_curve(rows):
    acc, sess, exits = capital._Account(101), [], []
    for s in "AB":
        cfg = tape.contract(P, WAIT, [dict(symbol=s)])
        tape.verify_group([(cfg["streams"][s], cfg["from_ms"], cfg["cut_ms"], rows[s])])
        sess.append((dict(source=[{}, dict(id="s"+s)], tape=cfg),
                     dict(future=dict(prices={s: SELL[s]}, through_ms=P+60000), tape_messages={s: rows[s]}), None))
        acc.apply(P, [(KEY[s], (None, BUY[s], None, 1))], [], [])
        exits.append(capital.Exit(KEY[s], P+60500, SELL[s], 1))
    acc.apply(P+60500, [], exits, [0, 0])
    a = acc.result()
    return a, eq._curve(GRID, a, *eq._reader(sess))

def nodes_at(rows, hs):
    """Точки через read проекта; срок каждой точки свой."""
    out = []
    for h in hs:
        known, miss, proof = CASH, 0, 0
        for s in "AB":
            p, got, why = tape.read(h, min(h+WAIT, P+60000+WAIT), "synthetic/trade/v1/"+s, rows[s])
            if p is None: miss += 1
            else: known += p; proof = max(proof, got); assert got >= h
        out.append(dict(at_ms=h, floor=known+miss, equity=None if miss else known, proof_ms=None if miss else proof))
    return out

def candidates(rows):
    hs = set()
    for s in "AB":
        for r in rows[s]:
            hs.add(r["received_ms"]-WAIT)
            if r["kind"] == "trade": hs.add(r["event_ms"]+1)
    return sorted(h for h in hs if H0 < h < H1)

def lower(curve, inner):
    ns = [n for n in curve["nodes"] if n["at_ms"] <= H0]+inner+[n for n in curve["nodes"] if n["at_ms"] >= H1]
    return eq._bounds(ns)["lower"]

# --- без функций проекта ---
def fall(path):
    peak, dd = 101, 0
    for e in path: peak = max(peak, e); dd = max(dd, peak-e)
    return dd

def truth(full):
    """Счёт в каждой мс интервала: последняя цена строго до h, без ограничения возраста."""
    path = [CASH+85]                                  # точка P
    ix = {s: [(r["event_ms"], r["price"]) for r in full[s]] for s in "AB"}
    at, cur = dict(A=0, B=0), {}
    for h in range(H0, H1+1):
        for s in "AB":
            while at[s] < len(ix[s]) and ix[s][at[s]][0] < h: cur[s] = ix[s][at[s]][1]; at[s] += 1
        path.append(CASH+cur["A"]+cur["B"])
    return fall(path+[99])

def fast(full):
    """То же по отрезкам: смена счёта только в событие+1."""
    ev = sorted({r["event_ms"]+1 for s in "AB" for r in full[s] if H0 < r["event_ms"]+1 < H1} | {H0, H1})
    last = lambda s, h: [r["price"] for r in full[s] if r["event_ms"] < h][-1]
    return fall([CASH+last("A", h)+last("B", h) for h in ev]+[99])

def own_nodes(rows):
    """Своя проверка доказанности каждой мс интервала."""
    out = []
    for h in range(H0+1, H1):
        val, miss = CASH, 0
        for s in "AB":
            vis = [r for r in rows[s] if r["received_ms"] <= h+WAIT]
            tr = {r["seq"]: r for r in vis if r["kind"] == "trade"}
            old = [n for n, r in tr.items() if r["event_ms"] < h]
            n = max(old, default=None)
            ok = n is not None and h-tr[n]["event_ms"] <= 2000 and (n+1 in tr or any(
                r["kind"] == "mark" and r["through_ms"] >= h and r["last_seq"] == n for r in vis))
            if ok: val += tr[n]["price"]
            else: miss += 1
        out.append((val+miss, None if miss else val))
    return out

def own_lower(ns):
    peak, dd = 101, 0
    for f, e in [(99, 99)]*2+ns+[(99, 99)]*2:
        if e is not None: dd = max(dd, peak-e)
        peak = max(peak, f)
    return dd

QUIET = ((900, 0), (1800, 0), (2700, 0), (2999, 0))    # отметки в тишине

def world(a, b, la=(), lb=(), ma=QUIET, mb=QUIET):
    full = dict(A=trades("A", a), B=trades("B", b))
    return full, dict(A=observed("A", full["A"], la, ma), B=observed("B", full["B"], lb, mb))

def study(name, *args, **kw):
    full, rows = world(*args, **kw)
    acc, c = grid_curve(rows)
    assert (c["status"], c["drawdown"], acc["cash"]) == ("complete", dict(lower=2, upper=2, exact=2), 99)
    scan = nodes_at(rows, range(H0+1, H1)); lo = lower(c, scan)
    assert lo == lower(c, nodes_at(rows, candidates(rows))) == own_lower(own_nodes(rows))
    t = truth(full); assert t == fast(full) and lo <= t
    mins = {s: min(r["price"] for r in full[s] if H0 <= r["event_ms"] < H1) for s in "AB"}
    low = min((n["equity"] for n in scan if n["equity"] is not None), default=None)
    at = [n for n in scan if n["equity"] == low]
    print(f"{name}: сетка 2, доказано {lo}, полная лента {t}, сумма минимумов дала бы {101-CASH-sum(mins.values())}; "
          f"min счёта {low} в мс {at[0]['at_ms']-H0}..{at[-1]['at_ms']-H0} ({len(at)}), доказан к {min(n['proof_ms'] for n in at)-H0}; "
          f"доказано мс {sum(n['equity'] is not None for n in scan)}/{len(scan)}")
    return acc, c, lo, t

DA = [(1000, 25), (1010, 45)]
SYNC, ASYNC = [(1005, 20), (1015, 40)], [(1020, 20), (1030, 40)]

def completions(a, b, s, k):
    """Потеряна k-я внутренняя сделка s: все допустимые время и цена 1..130."""
    inner = dict(A=list(a), B=list(b)); full, _ = world(a, b)
    lost = next(r["seq"] for r in full[s] if r["event_ms"] == H0+inner[s][k][0] and r["price"] == inner[s][k][1])
    ev = [r["event_ms"]-H0 for r in full[s]]; lo, hi = ev[lost-1], ev[lost+1]
    lo = max([lo]+[m for m, _ in QUIET if m <= ev[lost]]); hi = min([hi]+[m-1 for m, _ in QUIET if m > ev[lost]])
    best = {}
    for t in range(max(lo, 0), min(hi, STEP-1)+1):
        for x in range(1, 131):
            row = [dict(r) for r in full[s]]; row[lost].update(event_ms=H0+t, price=x)
            v = fast({**full, s: row}); best.setdefault(v, (t, x))
    _, rows = world(a, b, **{"l"+s.lower(): (lost,)})
    _, c = grid_curve(rows)
    assert c["drawdown"]["exact"] == 2
    return lower(c, nodes_at(rows, candidates(rows))), min(best), best[min(best)], max(best)

def rand_world(seed):
    r = random.Random(seed); arg = {}
    base = r.choice((5, 700, 2400))
    for s in "AB":
        n = r.randint(0, 5)
        ts = sorted(r.choice((base+r.randint(0, 25), r.randint(0, 2990))) for _ in range(n))
        arg[s] = [(t, max(1, BUY[s]+r.randint(-30, 30)), r.choice((0, 5, 5, 40, 999, 1000, 1001, 1015, 2500))) for t in ts]
    full = {s: trades(s, arg[s]) for s in "AB"}; rows = {}
    for s in "AB":
        inner = [x["seq"] for x in full[s] if H0 <= x["event_ms"] < H1-1]
        lost = r.sample(inner, min(len(inner), r.choice((0, 0, 1, 2))))
        marks = [(r.choice((base+r.randint(1, 30), r.randint(1, 2990))), r.choice((0, 5, 1000, 1001))) for _ in range(r.randint(0, 2))]
        rows[s] = observed(s, full[s], lost, sorted(set(marks), key=lambda m: m[0]))
    acc, c = grid_curve(rows); assert c["drawdown"]["exact"] == 2
    scan = nodes_at(rows, range(H0+1, H1)); lo = lower(c, scan); t = truth(full)
    cand = lower(c, nodes_at(rows, candidates(rows)))
    ev1 = {x["event_ms"]+1 for s in "AB" for x in rows[s] if x["kind"] == "trade"}
    only = lower(c, nodes_at(rows, sorted(h for h in ev1 if H0 < h < H1)))
    mine = own_nodes(rows)
    assert [(n["floor"], n["equity"]) for n in scan] == mine and lo == cand == own_lower(mine) and lo <= t == fast(full)
    whole = all(n["equity"] is not None for n in scan)
    assert not whole or lo == t
    mins = 101-CASH-sum(min(x["price"] for x in full[s] if H0 <= x["event_ms"] < H1) for s in "AB")
    seen = {s: [x for x in rows[s] if x["kind"] == "trade"] for s in "AB"}
    return Counter({"миров": 1, "доказано больше сетки": lo > 2, "в полной ленте больше сетки": t > 2, "доказано = полной": lo == t,
        "все мс доказаны": whole, "сумма минимумов завысила": mins > t, "сумма минимумов занизила": mins < t,
        "без проверки пропуска номера завысили": fast(seen) > t, "только событие+1 потеряло оценку": only < lo})

def tiny(seed):
    """Одна потерянная сделка на коротком отрезке: доказанное против минимума по восстановлениям."""
    r = random.Random(10**6+seed); arg = {}
    for s in "AB":
        ts = sorted(r.randint(1000, 1012) for _ in range(r.randint(1, 3)))
        arg[s] = [(999, BUY[s])]+[(t, max(1, BUY[s]+r.randint(-30, 30))) for t in ts]+[(1013, BUY[s])]
    s = r.choice("AB"); k = r.randint(1, len(arg[s])-2)
    lo, mn, _, mx = completions(arg["A"], arg["B"], s, k)
    assert lo <= mn, (seed, lo, mn)
    return Counter({"миров": 1, "совпало с минимумом": lo == mn, "ниже минимума": lo < mn, "восстановления дают разные просадки": mn < mx})

def dense(seed):
    """Без потерь, частые отметки: доказана каждая мс, оценка обязана быть точной."""
    r = random.Random(2*10**6+seed); arg = {}; ms = [(m, 0) for m in range(300, 3000, 300)]
    for s in "AB":
        ts = sorted(r.choice((1000+r.randint(0, 20), r.randint(0, 2990))) for _ in range(r.randint(1, 5)))+[1500]
        arg[s] = [(t, max(1, BUY[s]+r.randint(-30, 30)), r.randint(0, 600)) for t in sorted(ts)]
    full, rows = world(arg["A"], arg["B"], ma=ms, mb=ms); _, c = grid_curve(rows)
    scan = nodes_at(rows, range(H0+1, H1)); lo, t = lower(c, scan), truth(full)
    assert all(n["equity"] is not None for n in scan) and lo == t == lower(c, nodes_at(rows, candidates(rows)))
    return Counter({"миров": 1, "все мс доказаны и оценка точна": 1, "больше сетки": t > 2})

def main():
    a1, c1, l1, _ = study("пара 1, вместе", DA, SYNC); a2, c2, l2, _ = study("пара 2, врозь ", DA, ASYNC)
    assert a1 == a2 and c1 == c2 and (l1, l2) == (42, 22); print("  счёт, проводки и вся кривая сетки у пары равны; проводок", len(a1["ledger"]))
    study("обмен в одну мс", [(1010, 25), (1020, 45)], [(1000, 20), (1010, 40)])
    study("восстановление +1 мс", [(1010, 25), (1020, 45)], [(1000, 20), (1011, 40)])
    study("те же ленты без отметок в тишине", DA, [(1020, 20), (1030, 40)], ma=(), mb=())
    study("две сделки A в одну мс", [(1000, 25), (1000, 45)], ASYNC)
    study("внутренний пик", [(1000, 60), (1010, 45)], [(1005, 40)])
    study("минимумы, затем пик", DA+[(1100, 60), (1110, 45)], SYNC)
    print("возраст A в общей мс:")
    for d in (1999, 2000): study(f"  B упала через {d}", [(500, 25), (2900, 45)], [(500+d, 20), (2900, 40)])
    print("срок: следующая сделка A (событие 1010) получена в")
    for got in (2006, 2007, 2010, 2011): study(f"  {got}", [(1000, 25), (1010, 45, got-1010)], SYNC)
    print("отметка вместо потерянной следующей сделки A (после 25):")
    lost = next(r["seq"] for r in trades("A", DA) if r["event_ms"] == H0+1010)
    for m in (1005, 1006): study(f"  отметка {m}", DA, SYNC, la=(lost,), ma=((m, 0),)+QUIET)
    print("потеря одной сделки (доказано, min по восстановлениям, пример мс и цены, max при цене до 130):")
    for name, s, k in (("цена A", "A", 0), ("граница A", "A", 1), ("цена B", "B", 0), ("граница B", "B", 1)):
        print("  ", name, completions(DA, SYNC, s, k))
    with Pool(4) as pool:
        print("случайные миры, все 2999 мс:", dict(sum(pool.imap_unordered(rand_world, range(1000), 10), Counter())))
        print("восстановления:", dict(sum(pool.imap_unordered(tiny, range(1000), 10), Counter())))
        print("плотные миры:", dict(sum(pool.imap_unordered(dense, range(300), 10), Counter())))

if __name__ == "__main__": main()
```
