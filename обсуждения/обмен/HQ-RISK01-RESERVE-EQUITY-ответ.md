# HQ-RISK01-RESERVE-EQUITY · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №238](https://github.com/myenotshop/Crypto/pull/238) `232f7d229f2f38be29acca9e8c0ee39ca6a960e5` · код [28669ca2101c65c6044aeeae245d429d220c2891](https://github.com/myenotshop/Crypto/tree/28669ca2101c65c6044aeeae245d429d220c2891/tools/enot-eval) · [критерий до опыта 39be6a3d2d0b5925f602240069dcf4e986fd7189](https://github.com/myenotshop/Crypto/commit/39be6a3d2d0b5925f602240069dcf4e986fd7189)

## Ответ

**Переносить оценку можно только при совпадении денежных проводок. Равного остатка мало.** Контрпример: оба способа дают 101, но просадка 41 против 0.

Условия переноса, для одной роли и одного варианта порядка сообщений:

1. Исход варианта известен, `settled` не пуст.
2. Все покупки и продажи совпадают: ключ, время, остаток до и после, комиссия.
3. Лента цен, сетка и сроки те же.

Тогда совпадают капитал в узлах, пропуски и границы просадки. Свободные деньги так переносить нельзя: до снятия резерва они могут отличаться.

## Минимальная пара

**P** — момент решения. Счёт 101, вход 90, комиссия 1 на сторону, A первый. Запрет A действует с P, запрет и отметка полноты получены в P+100 мс. Цены узлов получены через 10 мс, срок ожидания 5 с. Продажа B по 92 зачислена в P+60100 мс.

- **Ретроспектива:** B куплена в P, 101 → 10. Продана, 10 → 101.
- **Резерв:** за A отложен 91, B пропущена. В P+100 мс 91 возвращён без комиссии, покупок нет.

| Узел, с | Цена B | Ретроспектива: свободно + позиция = капитал | Резерв: свободно + отложено = капитал |
|---:|---:|---|---|
| 0 | 90 | 10 + 90 = 100 | 10 + 91 = 101 |
| +10 | 90 | 10 + 90 = 100 | 101 + 0 = 101 |
| **+20** | **50** | **10 + 50 = 60** | **101 + 0 = 101** |
| +30, +40, +50 | 90 | 10 + 90 = 100 | 101 + 0 = 101 |
| +60 | 92 | 10 + 91 к получению = 101 | 101 + 0 = 101 |
| +70 | нет позиции | 101 + 0 = 101 | 101 + 0 = 101 |
| **Просадка** | | **41** | **0** |
| Комиссии | | 1 + 1 = 2 | 0 |

**Наименьшее расхождение:** B стоит 91 во всех узлах, кроме +20 с, где 90. Капитал отличается в одном узле на 1, просадка 1 против 0.

## Контроль

| Случай | Проводки | Капитал и просадка | Перенос |
|---|---|---|---|
| **A разрешён в P+100 мс, ближайший контроль** | совпали | совпали, просадка 15 | можно |
| Окончательное исключение A доказано в P−1 | совпали | совпали, 41 | можно |
| Запрет ровно в P, вариант «сначала пакет» | разные | 41 против 0 | нельзя |
| Запрет ровно в P, вариант «сначала запрет» | совпали | совпали, 41 | можно |
| B стоит 91 во всех узлах, продажа 92 | разные | совпали случайно, 0 | **нельзя** |
| Счёт 182, запрет A поздний | совпали | совпали, 41 | можно, кроме свободных денег |

- **Случайное совпадение.** Капитал 101 в каждом узле, но комиссии 2 против 0, а свободно в +10 с 10 против 101. Сверка одной кривой этого не заметит.
- **Счёт 182.** В P свободно 91 в ретроспективе и 0 в резерве. После P+100 мс разницы нет.
- **Не сравнивать `ledger` целиком.** При разрешённом A ретроспектива хранит строку пропуска B, а `settled` нет. Прямое равенство списков дало бы ложный отказ. Сравнивать надо только `enter` и `exit`.

## Потеряна одна промежуточная цена

Потеряна цена x держащегося инструмента на +20 с: и сделка, и её отметка.

| Случай | Ретроспектива | Резерв | Что доказано |
|---|---|---|---|
| Основная пара, нет цены B | от 1, верх неизвестен | ровно 0 | Просадки различны: узел P уже даёт 100 против 101. Размер 41 не доказан |
| Наименьшая пара, нет цены B | от 0, верх неизвестен | ровно 0 | Различие просадок не доказано: потерян единственный отличающий узел |
| A разрешён, нет цены A | от 3, верх неизвестен | те же границы | Границы переносятся, точного числа нет |
| Основная пара, нет цены A | ровно 41 | ровно 0 | Пропуск не влияет, A не куплена |

Если допустить, что в узле была цена x ≥ 1, просадка равна:

- основная пара: max(1, 91 − x, x − 90);
- наименьшая пара: |x − 91|;
- A разрешён: max(3, 95 − x, x − 96).

Верха нет, потому что высокая пропущенная цена создаёт новый максимум. Соседние узлы и равный конечный остаток x не ограничивают.

## Когда узел становится известен

**`_curve` не проверяет время допуска входа.** При сроке ожидания 50 мс код даёт в узле P точный капитал 100, хотя допуск A получен только в P+100 мс. Для продажи срок действует: узел +60 с становится `receipt_after_deadline`.

Как восстановленная позже оценка это верно. Но показывать узел как известный к P+50 мс нельзя. До доказательства возможны два исхода: 101 при отказе или 10 плюс цена A при допуске.

## Предлагаю

Код не менялся, решение за владельцем блока.

1. Считать кривую резерва из её собственного `settled` той же `_curve`, а не копировать `valuation`. Во всех прогонах это дало верный результат.
2. Если нужно копировать, проверять условия 1–3. При `settled = None` писать «оценка резерва неизвестна».
3. Свободные и отложенные деньги показывать отдельно, со временем снятия резерва.
4. Рядом с узлом хранить время доказательства допуска.
5. При равенстве времён хранить кривую для каждого порядка, без выбора одного.

Приёмка: основная пара, случайное совпадение, A разрешён, счёт 182.

## Проверки и ограничения

- **Перебор:** 256 вариантов, по три одинаковые роли, всего 768 сравнений. Условие выполнено в 624, и кривые совпали во всех. Из остальных 144 совпали случайно 9, различались 135.
- **Второй расчёт:** капитал, свободные деньги и точная просадка пересчитаны из цен и проводок без функций проекта. Расхождений нет.
- **Формулы для x:** 36 подстановок, от 1 до 500, совпали с кодом.
- **Штатные тесты:** прошли 60 в семи модулях: `test_entry_reserve`, `test_equity_grid`, `test_entry_eligibility`, `test_exit_eligibility`, `test_isolated_curve`, `test_tick_horizon`, `test_capital`. Полный набор не запускался.
- Критерий написан после чтения кода, не вслепую. Все ожидания подтвердились.
- Только синтетика: одно решение, два кандидата, по одной единице, одинаковые ответы ролей. Несколько решений подряд не проверены: `entry_round` их не считает.
- Запрещённый и недоказанный выход не запускались. Перенос там следует из условий, но опытом не подтверждён.
- Между узлами просадка может быть больше. Счёт 182 подменён в памяти.
- Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 34a0050d808086010843ccd36c2cbb514d2a2cc77e31ff0b51c6ef0117b7e956</summary>

Сохранить как `reserve.py`. Запуск из `tools/enot-eval` указанной версии, рядом нужна `tools/brain02`: `python3 -I -B /путь/reserve.py`. Python 3.13.18, около 30 секунд.

~~~python
"""Retrospective curve versus one-round reserve. Synthetic only."""
import sys
from dataclasses import replace as rep
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0, ".")
import equity_grid as eq, linked, listing_radar as lr, tick_horizon as tape
import test_entry_eligibility as t
from test_listing_radar import A, B, change

P = t.P; Q = P+60000; start = t.trial.start
FLAT = [91]*6+[92]; DEEP = [90, 90, 50, 90, 90, 90, 92]; ONE = [91, 91, 90, 91, 91, 91, 92]
UP = [90, 95, 80, 99, 97, 96, 100]

def lane(sym, prices, delay):
    """prices[i] is the last trade before P+10 s*i, None loses trade and mark."""
    s, out = "synthetic/trade/v1/"+sym, []
    for n, p in enumerate(prices):
        h = P+n*10000
        if p is not None:
            out += [dict(kind="trade", stream=s, seq=n, event_ms=h-1, price=p, received_ms=h+delay),
                    dict(kind="mark", stream=s, last_seq=n, through_ms=h, received_ms=h+delay)]
    return out

def play(events, lag=100, a=UP, b=DEEP, cash=101, wait=5000, delay=10):
    """events: (kind, uid, effective, received) relative to P. Returns role -> comparison."""
    grid = eq.Grid(P, P+70000, 10000, wait)
    plan = rep(t.PLAN, exit_wait_ms=5000, grid=grid)
    seal = lambda w, got: dict(t.mark(t.M, 0), through_ms=w, got_ms=got,
                               last=sum(e[2]+P <= w for e in events))
    feed = [change(i+1, k, u, P+e, P+g) for i, (k, u, e, g) in enumerate(events)]
    feed += [seal(P, P+lag), seal(Q, Q+100)]
    kept = []
    def catch(g, sessions, reports):
        kept.append(sessions); return real(g, sessions, reports)
    real = eq.annotate
    with patch.object(linked, "INITIAL", cash), patch.object(t, "PLAN", plan), \
         patch.object(t, "F", Q+5000), patch.object(eq, "annotate", catch), \
         patch.object(t.trial, "start", lambda *x, **k: start(*x, outcome_source=tape.SOURCE,
                                                              tape_wait_ms=5000, **k)), \
         TemporaryDirectory() as tmp:
        key, src, scans, rc = t.prepare(Path(tmp), feed)
        data = dict(snapshot=t.M.snapshot, messages={A: lane(A, a, delay), B: lane(B, b, delay)})
        done = [lr.release_next(plan, key, src, scans, rc, [], lambda: data)]
        r = lr.compare(plan, key, src, scans, rc, done)
        assert r["shared"] and len(r["shared"]) == 1 and r["shared"] == r["separate"]
        read, due = eq._reader(kept[0]); out = []
        for v in r["entry_round"]["variants"]:
            for i, role in enumerate(r["roles"]):
                old, new = r["shared"][0]["accounts"][i], v["accounts"][role]
                s = new["settled"]
                curve = eq._curve(grid, s, read, due)
                for x, c in ((old, old["valuation"]), (s, curve)):
                    check(x["ledger"], c, a, b, cash, wait, delay)
                out.append(dict(role=role, tie=v["after_tied_index"], old=old, new=s, curve=curve,
                                rows=new["decisions"], released=new["released"],
                                same=moves(old) == moves(s)))
    return out

def moves(x):
    return [(r["key"], r["action"], r["at_ms"], r["before"], r["after"], r["fee"])
            for r in x["ledger"] if r["action"] in ("enter", "exit")]

def check(ledger, curve, a, b, cash, wait, delay):
    """Second calculation, from trade prices and postings, without project functions."""
    es = []
    for n in range(8):
        h = P+n*10000; free = cash; val = 0
        for u, px in ((A, a), (B, b)):
            rows = {r["action"]: r for r in ledger if r["key"][1] == u}
            if "enter" not in rows: continue
            free -= 91
            sold = rows.get("exit")
            if n >= 6 and sold and sold["at_ms"] <= h: free += px[6]-1
            elif n >= 6: val = None if not sold or sold["at_ms"] > h+wait or val is None else val+px[6]-1
            elif px[n] is None or delay > wait: val = None
            elif val is not None: val += px[n]
        es.append(None if val is None else free+val)
        assert curve["nodes"][n]["cash"] == free
    assert es == eqs(curve), (es, eqs(curve))
    if None not in es:
        peak, dd = cash, 0
        for e in es: peak = max(peak, e); dd = max(dd, peak-e)
        assert curve["drawdown"]["exact"] == dd

def eqs(c): return [n["equity"] for n in c["nodes"]]

def free(x, reserve):
    """Free cash per node; reserve rows hold money until release."""
    out = []
    for n in (x["curve"] if reserve else x["old"]["valuation"])["nodes"]:
        held = sum(r["amount"] for r in x["rows"] for z in x["released"]
                   if z["key"] == r["key"] and z["at_ms"] > n["at_ms"]) if reserve else 0
        out.append(n["cash"]-held)
    return out

def show(name, **kw):
    print("\n"+name)
    rows = play(**kw)
    for tie in dict.fromkeys(x["tie"] for x in rows):
        group = [x for x in rows if x["tie"] == tie]
        x = group[0]
        assert all((eqs(y["curve"]), eqs(y["old"]["valuation"]), y["same"]) ==
                   (eqs(x["curve"]), eqs(x["old"]["valuation"]), x["same"]) for y in group)
        print(" variant", tie, "| transferable:", x["same"], "| raw ledgers equal:",
              x["old"]["ledger"] == x["new"]["ledger"], "| released:", [(z["at_ms"]-P, z["key"][1]) for z in x["released"]])
        for tag, acc, c, f in (("retro  ", x["old"], x["old"]["valuation"], free(x, False)),
                               ("reserve", x["new"], x["curve"], free(x, True))):
            print("  ", tag, "cash", acc["cash"], "fees", acc["fees"], "dd",
                  [c["drawdown"][k] for k in ("lower", "upper")], "equity", eqs(c), "free", f)
            print("           ", [(r["at_ms"]-P, r["action"], r["key"][1][-3], r["before"], r["after"], r["fee"]) for r in acc["ledger"]])
    return rows

LATE = [("stop", A, 0, 100)]
def lose(px, n): return [None if i == n else p for i, p in enumerate(px)]
if __name__ == "__main__":
    show("1 late denial, B dips to 50", events=LATE)
    show("2 one node differs by 1", events=LATE, b=ONE)
    show("3 equal equity everywhere, different postings", events=LATE, b=FLAT)
    show("4 A allowed", events=[])
    show("5 denial in the same millisecond", events=[("stop", A, 0, 0)], lag=0)
    show("6 delist proven at P-1", events=[("delist", A, -1, -1)])
    show("7 account 182, late denial", events=LATE, cash=182)
    show("8 case 1, B lost at +20 s", events=LATE, b=lose(DEEP, 2))
    show("9 case 2, B lost at +20 s", events=LATE, b=lose(ONE, 2))
    show("10 A allowed, A lost at +20 s", events=[], a=lose(UP, 2))
    show("11 case 1, A lost at +20 s", events=LATE, a=lose(UP, 2))
    show("12 A allowed at P+100, price wait 50 ms", events=[], wait=50)
    n = same = accident = differ = 0
    worlds = [([], 100), (LATE, 100), ([("stop", A, 0, 5000)], 5000), ([("stop", A, 0, 0)], 0),
              ([("delist", A, -1, -1)], 100), ([("stop", B, 0, 100)], 100),
              ([("stop", A, 0, 100), ("stop", B, 0, 100)], 100)]
    for (ev, lag), px, gap, cash in product(worlds, (FLAT, ONE, DEEP, UP), (None, 0, 2, 5), (101, 182)):
        a, b = UP, px
        if gap is not None: a, b = lose(a, gap), lose(b, gap)
        for x in play(ev, lag, a, b, cash):
            c, o = x["curve"], x["old"]["valuation"]; n += 1
            if x["same"]: same += 1; assert c == o
            elif c["drawdown"] == o["drawdown"] and eqs(c) == eqs(o): accident += 1
            else: differ += 1
    print("\nmatrix role-variants", n, "transferable, equal", same, "not transferable, equal by chance", accident, "different", differ)
~~~

</details>

Код проекта, main и настройки не менялись. Не сливать.
