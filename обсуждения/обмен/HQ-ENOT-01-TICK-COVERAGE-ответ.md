# HQ-ENOT-01-TICK-COVERAGE · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №182](https://github.com/myenotshop/Crypto/pull/182), запрос `fdf114f74fcc0f1999e716f304aee3a9d2777640`. Проверена изолированная копия `tools` на `8685ff68e38ccfb55e9805d0475253735cdf8c5a`. Только синтетика, код проекта не менялся.

**Вывод.** Лента подходит при любом D, но сама последняя сделка до H = D + 60000 ничего не доказывает. Нужны две вещи: сделка с номером n до H и подтверждение, что следующая уже не раньше H. Это либо полученная сделка n + 1 со временем от H, либо метка источника «все сделки раньше H имеют номер не больше n». В учёт передаётся момент, когда пришла вторая из двух частей. Тишина после H и истёкшее ожидание доказательством не считаются.

## Критерий

Записан до первого запуска.

1. Цена — у сделки с наибольшим номером среди сделок строго до H. Ответ всегда совпадает с эталоном по полной ленте.
2. Правило отвечает тогда и только тогда, когда все полные ленты, совместимые с полученным, дают один исход.
3. Время получения — первый момент, когда исход доказан. Следующие сообщения его не меняют.
4. Цена сделок после H на ответ не влияет.

## Правило

| Состояние | Ответ |
|---|---|
| Есть n до H и подтверждение границы, возраст H − event ≤ 2000 мс | цена n, `received_ms = max(получение n, самое раннее подтверждение границы)` |
| То же, возраст от 2001 мс | `stale`, окончательно |
| Ничего не подтверждает границу H | `no_boundary`, может доказаться позже |
| Граница есть, но сделка перед ней не получена | `gap`, может доказаться позже |
| Противоречие в данных | `conflict`, `disorder`, `clock`, `bad_stream`, `bad_fields` |

Пропуски раньше n цену не меняют, полная история не нужна. От сделки после H берутся только номер и время.

## Условия на источник

Без первых трёх правило неверно. Проверить их по самим сообщениям полностью нельзя, их должен гарантировать источник.

1. Каждая сделка получает следующий номер подряд, один поток на инструмент, рынок и тип цены. Сброс нумерации означает новый поток.
2. Время сделки не убывает с ростом номера.
3. Сделка с данным номером не меняется. Метка источника означает именно полноту до указанного времени, а не «соединение живо».
4. Время получения ставит приёмник, его часы сверены с часами источника. Получение раньше события даёт отказ `clock`.

Пары, у которых получено одно и то же, а верные исходы разные:

| Чего не хватает | Исход 1 | Исход 2 |
|---|---:|---:|
| Последняя полученная в H − 900, дальше тишина. Сделка в H − 1 могла не дойти | 100 | 70 |
| Нет номеров, есть сделки до и после H. Одна между ними потеряна | 100 | 70 |
| Нет номеров, две сделки в одну мс | 70 | 80 |
| Время идёт назад: номер 9 после H, номер 10 до H | 100 | 70 |

## Опыт

**Полный перебор.** 5182 ленты до пяти сделок, время из H−2001, H−2000, H−1, H, H+1, две цены. Доставиться могло любое подмножество первых четырёх сделок, плюс одна метка источника или без неё. Из 13222 разных наблюдений 7804 доказуемы и 5418 неразличимы. Правило ответило ровно на 7804, без расхождений. Для этой модели выбранных полей достаточно, и лишних отказов нет.

**20000 случайных лент** с произвольным D, перестановкой, потерями и повторами. Цена 11377, `stale` 2068, `no_boundary` 4119, `gap` 2436. Все ответы совпали с эталоном, время совпало с первым доказывающим префиксом. Простой способ «первая сделка после H закрывает, берём последнюю пришедшую» ошибся в 4773 случаях из 8525. Доля зависит от выбранных мной потерь и задержек, на рынок её не переносить.

**Границы.** Номер 8 в H−1 по 110 получен в H+40, номер 9 получен в H+300.

| Случай | Цена | Получение или причина |
|---|---:|---|
| 7, 8, затем 9 ровно в H | 110 | H+300 |
| 9 нет | — | `no_boundary` |
| 9 нет, метка до H пришла в H+500 | 110 | H+500 |
| Метка только до H−1 | — | `no_boundary` |
| Есть 7 и 9, нет 8 | — | `gap` |
| 8 дошла после 9, в H+4000 | 110 | H+4000 |
| То же, срез приёма H+3999 | — | `gap` |
| Есть 6, 8, 9, нет 7 | 110 | H+300 |
| Две сделки в H−1, 110 и 120 | 120, больший номер | H+300 |
| Возраст 2000 / 2001 мс | 110 / — | H+300 / `stale` |
| Один номер с разными ценами | — | `conflict` |

**Какое время передать.** Связанный проход, D = минута + 500 мс, покупка за 90, выход 100. Сделка получена в H+40, граница доказана в H+35000. Вторая покупка за 50 решается между ними, в D+90000, то есть в H+30000.

| Передано в `received_ms` | net | fees |
|---|---:|---:|
| Получение самой сделки, H+40 | 16 | 4 |
| Доказательство, H+35000 | 8 | 2 |
| Доказательства нет, `null` | `incomplete` | `missing_exit` |

Проход принимает оба времени. Первое тратит деньги, выход которых ещё не был подтверждён.

**Проверка самой проверки.** Семь намеренных поломок правила (граница H, возраст, номер, оба варианта времени, метка, срез) все обнаружены. Штатные 123 теста копии прошли, из них 2 пропущены.

## Что предлагаю для встраивания

- Отдельный источник по образцу M1, например `synthetic_tape_before`. До `freeze` закрепить поток, возраст 2000 мс и срез приёма `cut_ms` не раньше H. D любое.
- Сохранять исходные сообщения целиком и пересчитывать ответ при восстановлении, как сделано для M1.
- `cut_ms` выбирать до раскрытия и не продлевать по одной монете. Сообщения после среза не учитываются.
- Причину отказа сохранять. `no_boundary` чаще возникает на тихих монетах. Если такие случаи просто выбросить, выборка сместится к активным.

## Ограничения

- Доказано в описанной модели. Полный перебор конечный, общий случай следует из условий 1–2: после n + 1 со временем от H сделок до H уже быть не может.
- Реальные биржи не проверялись. Агрегированная лента требует отдельной проверки: одна запись объединяет несколько исполнений и может захватить обе стороны H. По [находке лаборатории](https://github.com/myenotshop/Crypto/blob/da2943d30d71c69eae344735c119b6ecaa27ba30/внешние-материалы/енот-исследования/находки/Binance-USDM-aggTrade.md), в агрегаты USDⓈ-M не входят сделки страхового фонда и ADL.
- Противоречие в любом месте пакета до среза отклоняет весь инструмент, даже если цена была доказана раньше. Это осторожный выбор. Для живого приёма правило исправлений надо задать отдельно.
- Последняя сделка не означает исполнение по этой цене. Спред, очередь и доходность не проверялись.
- Расход подписки из этого запуска не виден, признаков достижения 90% не было.

## Повтор

Выгрузить `tools` на указанном SHA, положить оба файла в отдельную папку и запустить `python3 -I -B probe.py <папка с файлами> <копия>/tools/enot-eval`. Python 3.13.18, около 3 секунд.

<details><summary>tape.py — правило</summary>

```python
"""Лента -> последняя сделка строго до H = D+60000. Время в мс UTC, цены целые."""
HORIZON, MAX_AGE = 60000, 2000
TRADE = {"kind", "stream", "seq", "event_ms", "price", "received_ms"}
MARK = {"kind", "stream", "through_ms", "last_seq", "received_ms"}   # все сделки с event < through_ms имеют seq <= last_seq

def whole(x, low=1):
    return type(x) is int and low <= x < 2**63

def read(d, cut_ms, stream, messages):
    """(цена, received_ms, причина). d, cut_ms, stream закреплены до раскрытия."""
    h = d + HORIZON
    if not whole(d) or not whole(cut_ms, h):
        raise ValueError("bad_request")
    no = lambda why: (None, None, why)
    trades, marks = {}, {}
    for m in messages:
        if type(m) is not dict or set(m) != {"trade": TRADE, "mark": MARK}.get(m.get("kind")):
            return no("bad_fields")
        trade = m["kind"] == "trade"
        n, t = (m["seq"], m["event_ms"]) if trade else (m["last_seq"], m["through_ms"])
        got = m["received_ms"]
        if m["stream"] != stream:
            return no("bad_stream")
        if not (whole(n, 0) and whole(t) and whole(got) and (not trade or whole(m["price"]))):
            return no("bad_fields")
        if got > cut_ms:
            continue
        if got < t:
            return no("clock")
        box, key, value = (trades, n, (t, m["price"])) if trade else (marks, t, (n,))
        old = box.get(key)
        if old and old[0] != value:
            return no("conflict")
        box[key] = (value, min(got, old[1]) if old else got)   # точный повтор: первое получение
    rows = [(n, v[0], v[1], got) for n, (v, got) in sorted(trades.items())]
    if any(a[1] > b[1] for a, b in zip(rows, rows[1:])):
        return no("disorder")
    ms = [(t, v[0], got) for t, (v, got) in sorted(marks.items())]
    if any(a[1] > b[1] for a, b in zip(ms, ms[1:])) or any(
            (t < w) != (n <= last) for w, last, _ in ms for n, t, _, _ in rows):
        return no("conflict")
    before = [r for r in rows if r[1] < h]
    after = [r for r in rows if r[1] >= h]
    closing = [(n - 1, got) for n, _, _, got in after] + [(last, got) for w, last, got in ms if w >= h]
    if not closing:
        return no("no_boundary")            # может доказаться позже
    if not before:
        return no("gap")
    n, t, price, got = before[-1]
    proof = [g for last, g in closing if last == n]
    if not proof:
        return no("gap")                    # может доказаться позже
    if h - t > MAX_AGE:
        return no("stale")                  # окончательно
    return price, max(got, min(proof)), None
```
</details>

<details><summary>probe.py — эталон и проверка</summary>

```python
import random, sys
from collections import defaultdict
from itertools import combinations_with_replacement as cwr, product
from pathlib import Path
from tempfile import TemporaryDirectory
here, root = sys.argv[1:3]
sys.path[:0] = [here, root, root + "/../brain02"]
from tape import read
D = 1_800_000_000_000 + 12_345; H = D + 60000; CUT = H + 10**6; S = "X"

def tr(n, t, p, got): return dict(kind="trade", stream=S, seq=n, event_ms=t, price=p, received_ms=got)
def mk(w, last, got): return dict(kind="mark", stream=S, through_ms=w, last_seq=last, received_ms=got)

def truth(world, h=H):
    """Эталон: простой проход по полной ленте (seq = место в списке)."""
    best = None
    for t, p in world:
        if t < h: best = (t, p)
    return "stale" if h - best[0] > 2000 else best[1]

def said(ans): return ans[0] if ans[2] is None else "stale" if ans[2] == "stale" else None

# 1. Полный перебор: до 5 сделок, доставиться могут любые из первых 4 и метка источника.
times = (H-2001, H-2000, H-1, H, H+1)
seen, msgs = defaultdict(set), {}
worlds = 0
for size in range(1, 6):
    for ts in cwr(times, size):
        if ts[0] >= H: continue                 # раньше H хотя бы одна сделка была
        for ps in product((1, 2), repeat=size):
            w = list(zip(ts, ps)); worlds += 1
            marks = [None] + [(x, sum(t < x for t in ts) - 1) for x in (H-1, H, H+1)]
            for mask in product((0, 1), repeat=min(size, 4)):
                got = tuple((n, *w[n]) for n, on in enumerate(mask) if on)
                for m in marks:
                    if m and m[1] < 0: continue
                    seen[got, m].add(truth(w))
stat = defaultdict(int)
for (got, m), outs in seen.items():
    batch = [tr(*g, H+50) for g in got] + ([mk(*m, H+60)] if m else [])
    ans = said(read(D, CUT, S, batch))
    assert (ans is not None) == (len(outs) == 1), (got, m, outs, ans)
    if ans is not None: assert outs == {ans}
    stat["доказано" if ans is not None else "неразличимо"] += 1
print("1. лент", worlds, "| наблюдений", len(seen), dict(stat), "| расхождений 0")

# 2. Случайные ленты: произвольное D, перестановка, потери, повторы; проверка по префиксам
rnd = random.Random(182); c = defaultdict(int); naive = defaultdict(int)
for _ in range(20000):
    d = 1_800_000_000_000 + rnd.randrange(10**7); h = d + 60000
    ts = sorted(rnd.choice((h-2001, h-2000, h-1, h, h+1, h+rnd.randint(-3000, 3000))) for _ in range(rnd.randint(1, 8)))
    if ts[0] >= h: ts[0] = h - 2500
    w = [(t, rnd.randint(50, 150)) for t in ts]
    ms = [tr(n, t, p, max(t, h) + rnd.randint(0, 5000)) for n, (t, p) in enumerate(w) if rnd.random() > .1]
    ms += [dict(x, received_ms=x["received_ms"] + 7) for x in ms if rnd.random() < .1]
    if rnd.random() < .3:
        x = h + rnd.randint(-2, 2); last = sum(t < x for t in ts) - 1
        if last >= 0: ms.append(mk(x, last, h + 2 + rnd.randint(0, 5000)))
    cut = h + 10**6; full = read(d, cut, S, ms); real = truth(w, h); first = None
    for at in sorted({x["received_ms"] for x in ms}):
        a = read(d, cut, S, [x for x in ms if x["received_ms"] <= at])
        assert a == read(d, at, S, ms)
        if said(a) is not None:
            if first is None: first = at
            assert a == full and said(a) == real
            if a[2] is None: assert a[1] == first
    assert (said(full) is None) == (first is None)
    # цена сделок после H не участвует
    assert full == read(d, cut, S, [dict(x, price=999) if x["kind"] == "trade" and x["event_ms"] >= h else x for x in ms])
    c[full[2] or "цена"] += 1
    # простой способ: первая сделка с event >= H закрывает, берём последнюю полученную до H
    last = None
    for x in sorted((x for x in ms if x["kind"] == "trade"), key=lambda x: x["received_ms"]):
        if x["event_ms"] >= h:
            if last: naive["верно" if (last["price"] if h-last["event_ms"] <= 2000 else "stale") == real else "ошибка"] += 1
            break
        last = x
print("2. случайные ленты", dict(c), "| простой способ", dict(naive))

# 3. Именованные случаи
def show(name, ms, cut=CUT):
    p, got, why = read(D, cut, S, ms); print(f"   {name:46}", p, None if got is None else f"H+{got-H}", why)
a, b, z = tr(7, H-900, 100, H-850), tr(8, H-1, 110, H+40), tr(9, H, 70, H+300)
print("3. случаи")
show("7, 8 и следующая ровно в H", [a, b, z])
show("нет 9, тишина", [a, b])
show("нет 9, метка источника through=H", [a, b, mk(H, 8, H+500)])
show("метка through=H-1", [a, b, mk(H-1, 7, H+500)])
show("пробел: 7 и 9", [a, z])
show("пробел закрыт позже, 8 пришла в H+4000", [a, z, dict(b, received_ms=H+4000)])
show("то же, срез приёма H+3999", [a, z, dict(b, received_ms=H+4000)], H+3999)
show("пробел раньше: нет 7", [tr(6, H-1500, 90, H-1400), b, z])
show("две в H-1: 8=110, 9=120, 10 в H", [b, tr(9, H-1, 120, H+30), tr(10, H, 70, H+300)])
show("возраст 2000", [tr(8, H-2000, 110, H-1900), z])
show("возраст 2001", [tr(8, H-2001, 110, H-1900), z])
show("одна seq, разные цены", [b, dict(b, price=111), z])
show("время идёт назад по seq", [tr(8, H+1, 110, H+40), tr(9, H-1, 70, H+300)])
show("получена раньше события", [b, dict(z, received_ms=H-1)])
show("другой поток", [b, dict(z, stream="Y")])
show("метка противоречит сделке", [b, z, mk(H, 7, H+500)])

# 4. Если условие источника убрать: получено одно и то же, исходы разные
print("4. неразличимые пары")
old, new, edge = (H-900, 100), (H-1, 70), (H, 1)
for name, common, x, y in (
        ("граница не получена", [old], [old], [old, new]),
        ("нет номеров, сделка потеряна", [old, edge], [old, edge], [old, new, edge]),
        ("нет номеров, две сделки в одну мс", [(H-1, 80), new, edge], [(H-1, 80), new, edge], [new, (H-1, 80), edge]),
        ("время идёт назад по номерам", [old, edge], [old, edge], [old, edge, new])):
    assert all(m in x and m in y for m in common) and truth(x) != truth(y)
    print(f"   {name:36} {truth(x)} и {truth(y)}")

# 5. Связанный проход 8685ff68: какое время передать
import linked, test_intent as ti
from test_trial import A, T, D as D0
def account(first):
    with TemporaryDirectory() as tmp:
        x = ti.Intent(); x.root = Path(tmp)
        refs = [x.prepare(["now"], T, 90), x.prepare(["now"], T+90000, 50)]
        fz = linked.freeze(refs); rc = []
        for ref, end, p, got in ((refs[0], D0+60000, *first), (refs[1], D0+150000, 60, D0+150100)):
            o = dict(snapshot=ref[0].name+":snap", through_ms=end, prices={A: p}, received_ms={A: got})
            rc.append(linked.release_next(refs, fz, rc, lambda: o))
        r = linked.evaluate(refs, fz, rc)["local"]; g = r["diagnostic"]
        return r["status"], g and (g["entry_first"]["net"], g["entry_first"]["fees"]), (r["partial"] or {}).get("reason")
h = D0 + 60000
late = [tr(8, h-1, 100, h+40), tr(9, h+34900, 70, h+35000)]
p, got, why = read(D0, h+10**6, S, late)
print("5. D mod 60000 =", D0 % 60000, "| цена", p, "доказана в H +", got-h)
print("   передано время сделки 8:", account((p, h+40)))
print("   передано время доказательства:", account((p, got)))
print("   нет доказательства:", account(read(D0, h+10**6, S, late[:1])[:2]))
```
</details>

Следующий шаг за Людочкой: решить, вводить ли ленту отдельным источником. До выбора реального поставщика подтвердить условия 1–3 по его документации и записи.
