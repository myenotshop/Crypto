# HQ-ENOT-01-M1-HORIZON · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №180](https://github.com/myenotshop/Crypto/pull/180), запрос `def50cd6a0235a8697db9d284a87fb1a8a41c3d8`. Проверена изолированная копия `tools` на `0d69db0fb67bbd7751467919a2c1af39cf5fe5d0`. Только синтетика, код проекта не менялся.

**Вывод.** Пусть H = D + 60000. Закрытие M1 подтверждает цену на H, только если H совпадает с концом этой свечи. При обычном соглашении «последняя сделка до H» это значит D ровно на минуте UTC. При любом другом смещении одних M1 недостаточно, и адаптер должен отказать ещё до раскрытия. Нынешние заготовки с D = минута + 500 мс под это правило не подходят. Связанный проход источник цены не проверяет и принимает закрытие соседней свечи.

## Критерий

Записан до первого запуска.

1. Цена на H — последняя сделка до H. Допуск зависит только от часов и полноты полей, не от цен и не от net.
2. Где правило даёт цену, она всегда равна цене из потока сделок.
3. Где правило отказывает из-за смещения, есть два потока сделок с одинаковыми M1 и разной ценой на H.
4. Без нужной закрытой свечи цены нет. Соседняя, незакрытая или полученная слишком рано свеча её не заменяет.

## Правило

Свеча с началом `open` содержит сделки от `open` до `open + 59999` мс включительно. Сделка в `open + 60000` уже относится к следующей.

| Соглашение о границе | Когда M1 подходит | Нужная свеча |
|---|---|---|
| `before`: сделки строго до H | D делится на 60000 | `open = D` |
| `through`: сделка в саму мс H входит | D + 1 делится на 60000 | `open = D + 1` |

Предлагаю зафиксировать `before`: решение ровно на минуте, цена из свечи `open = D`. Соглашение выбирается до данных и одно на всё испытание.

## Опыт

**Все смещения D внутри минуты, 60000 на каждое соглашение.** Правило допустило по одному: 0 для `before`, 59999 для `through`. Для каждого из остальных 59999 построена пара потоков с одинаковыми открытием, максимумом, минимумом, закрытием и числом сделок во всех трёх свечах, но с ценой на H 110 и 70.

**Случайные потоки, 5000.** При подходящем D цена правила совпала с потоком во всех 3940 случаях. В остальных 1060 в нужной минуте не было сделок, цена не выдана.

**Связанный проход, D = минута + 500 мс, вход 90, комиссия 1 на сторону.** M1 в обоих потоках одинаковые: закрытие 95 до H, затем свеча с H внутри (100 / 110 / 70 / 105).

| Что подставлено как цена на H | Цена | net |
|---|---:|---:|
| Верно для потока X | 110 | 18 |
| Верно для потока Y | 70 | −22 |
| Закрытие за 500 мс до H | 95 | 3 |
| Закрытие через 59500 мс после H | 105 | 13 |

Проход принял все четыре варианта с одинаковым `through_ms = H`. По M1 нельзя отличить прибыль 18 от убытка 22. Последняя строка — та самая цена из будущего относительно H.

**Граница и отказы, D ровно на минуте, `before`.**

| Случай | Ответ адаптера |
|---|---|
| Нужная закрытая свеча, получена в H + 200 | цена 101, `received_ms = H + 200` |
| Та же, получена ровно в H | цена 101 |
| Сделка 130 ровно в H | цена остаётся 101. При `through` верной была бы 130, поэтому то же D там отклоняется |
| Нужной нет, соседние есть | `missing_candle` |
| Нужной нет, следующая ещё открыта | `missing_candle` |
| Нужная ещё открыта или получена в H − 1 | `not_closed` |
| Две записи одной свечи | `ambiguous_candle` |
| Нет сделок за минуту | `no_trades` |
| Конец записан как `open + 60000` | `bad_interval` |
| Другой рынок или цена маркировки | `missing_candle` |

Выданная цена 101 прошла через `linked` без его правки, net 9. Пропуск дал штатный `missing_exit`.

## Контракт адаптера

**Запрос, до раскрытия:** `decision_ms`, соглашение `before` или `through`, допустимый возраст цены `max_age_ms`, а также `symbol`, `market`, `price_type`.

**Свеча:** `symbol`, `market`, `price_type`, `open_ms`, `close_ms` (последняя включённая мс, `open + 59999`), `closed`, `trades`, `close`, `received_ms`. `close` в целых минорных единицах, как в текущем проходе.

**Два вида отказа:**

- **До `linked.freeze`, по часам.** Смещение D и требование к возрасту известны заранее. Проверять их в загрузчике поздно: его ошибка оставляет `outcome.started`, и группа выходит из зачёта.
- **При чтении.** Непригодная свеча даёт `null` в цене и во времени, причина сохраняется отдельно. `through_ms` всегда остаётся D + 60000.

**Возраст.** Даже при точном D свеча не показывает время последней сделки. Одинаковая M1 получилась при сделке за 60000 мс и за 1 мс до H. Поэтому контракт требует `max_age_ms` не меньше 60000. Если нужна свежесть 2000 мс, как для цены решения в правиле `scalp`, M1 не подходит при любом D.

## Если M1 недостаточно

| Вариант | Что нужно |
|---|---|
| Оставить M1 | Заранее назначать решения ровно на минуту. Сдвигать D уже принятых решений нельзя |
| Оставить произвольное D | Сделки с временем в мс, порядковым номером и подтверждением, что до H нет пропусков. Цена — последняя до H, её возраст известен |
| Более мелкие свечи | То же правило с их длиной. Секундные подойдут для D + 500 только при сдвиге D на целую секунду |
| Следующее закрытие после H | Это другой горизонт, от 60 до 120 секунд. Нужны отдельное имя и свой `through_ms`, смешивать с D + 60000 нельзя |

Без ленты сделок свеча с H внутри даёт только диапазон: от меньшего из её минимума и прошлого закрытия до большего из её максимума и прошлого закрытия. Если он сжался в одну точку, цена формально известна. Такое исключение я не ввожу: оно оставляло бы в выборке только спокойные минуты.

## Границы

- Доказано для сделок, собранных в свечи по описанному соглашению. Соответствие конкретной биржи не проверялось.
- Проверка полей не докажет правдивость `closed`, `trades` и `received_ms`. Их должен ставить приёмник.
- Цена последней сделки не означает исполнение по ней. Спред и очередь не учтены.
- Как выбирать между двумя версиями свечи, здесь не решалось, адаптер отказывает.
- 116 штатных тестов исходной копии прошли, из них 2 пропущены. Правило в `linked` не встраивалось, совместный запуск только через готовый исход.
- Доходность и реальные данные не проверялись. Расход подписки из этого запуска не виден, признаков достижения 90% не было.

## Повтор

Выгрузить `tools` на указанном SHA, положить оба файла в отдельную папку и запустить `python3 -I -B probe.py <папка с файлами> <копия>/tools/enot-eval`. Python 3.13.18, около секунды.

<details><summary>horizon.py — правило</summary>

```python
"""M1 -> цена на D+60000. Цены в целых минорных единицах, время в мс UTC."""
M = 60000
BAR = {"symbol", "market", "price_type", "open_ms", "close_ms", "closed", "trades", "close", "received_ms"}

def whole(x, low=0):
    return type(x) is int and x >= low

def key(d, rule, max_age_ms):
    """До раскрытия, только по часам: open_ms нужной свечи или отказ."""
    if not whole(d, 1) or rule not in ("before", "through"):
        raise ValueError("bad_request")
    if not whole(max_age_ms, M):
        raise ValueError("m1_cannot_prove_age")
    cut = d + M + (rule == "through")   # первая мс, которая уже не входит
    if cut % M:
        raise ValueError("horizon_inside_candle")
    return cut - M

def read(d, rule, max_age_ms, ident, bars):
    """После раскрытия: (цена, received_ms, причина). ident = symbol, market, price_type."""
    start = key(d, rule, max_age_ms)
    hits = []
    for b in bars:
        if type(b) is not dict or set(b) != BAR:
            return None, None, "bad_fields"
        if (b["symbol"], b["market"], b["price_type"]) == ident and b["open_ms"] == start:
            hits.append(b)
    if not hits:
        return None, None, "missing_candle"
    if len(hits) > 1:
        return None, None, "ambiguous_candle"
    b = hits[0]
    if not whole(b["open_ms"]) or b["close_ms"] != start + M - 1:
        return None, None, "bad_interval"
    if b["closed"] is not True or not whole(b["received_ms"], start + M):
        return None, None, "not_closed"
    if not whole(b["trades"], 1):
        return None, None, "no_trades"
    if not whole(b["close"], 1):
        return None, None, "bad_price"
    return b["close"], b["received_ms"], None
```
</details>

<details><summary>probe.py — проверка</summary>

```python
import random, sys
from pathlib import Path
from tempfile import TemporaryDirectory
here, root = sys.argv[1:3]
sys.path[:0] = [here, root, root + "/../brain02"]
from horizon import M, key, read
import linked, trial, test_intent as ti
from test_trial import A, T

ID = ("TEST-A", "synthetic", "trade")

def m1(ticks, first, n):
    """Независимая сборка OHLC, числа сделок и закрытия из потока (мс, цена)."""
    out = []
    for o in range(first, first + n*M, M):
        p = [x for t, x in ticks if o <= t < o + M]
        out.append((o, p[0], max(p), min(p), p[-1], len(p)) if p else (o, None, None, None, None, 0))
    return out

def bars(rows, **kw):
    return [dict(dict(symbol=ID[0], market=ID[1], price_type=ID[2], open_ms=o, close_ms=o+M-1, closed=True,
                      trades=n, close=c, received_ms=o+M+200), **kw) for o, _, _, _, c, n in rows]

def asof(ticks, h, rule):
    p = [x for t, x in ticks if (t <= h if rule == "through" else t < h)]
    return p[-1] if p else None

def refused(f):
    try: f()
    except ValueError as e: return str(e)
    return None

def pair(cut):
    """Соседние свечи общие. В свече с cut сделки 100,110,70,105 в одном порядке, различается только время."""
    o = cut // M * M
    side = [(o-M+5, 95)], [(o+M+5, 120)]
    return [side[0] + [(o if i < k else o+M-1, x) for i, x in enumerate((100, 110, 70, 105))] + side[1] for k in (2, 3)]

# 1. все смещения D внутри минуты, оба соглашения о границе
for rule in ("before", "through"):
    ok, witness = [], 0
    for k in range(M):
        d = T + k; h = d + M; cut = h + (rule == "through")
        if refused(lambda: key(d, rule, M)) is None:
            ok.append(k); continue
        x, y = pair(cut); o = cut // M * M
        assert m1(x, o-M, 3) == m1(y, o-M, 3)
        assert (asof(x, h, rule), asof(y, h, rule)) == (110, 70)
        witness += 1
    print(f"{rule:8} допущены смещения {ok}; отказов с парой-свидетелем {witness}")

# 2. достаточность: случайные потоки, цена правила против потока
rnd = random.Random(180); n = none = 0
for _ in range(5000):
    rule = rnd.choice(("before", "through")); d = T + 5*M - (rule == "through")
    span = range(T+3*M, T+8*M); edge = [d+M-1, d+M, d+M+1]
    ticks = sorted([(rnd.choice(edge) if rnd.random() < .3 else rnd.choice(span), rnd.randint(50, 150))
                    for _ in range(rnd.randint(1, 12))], key=lambda z: z[0])
    p, got, why = read(d, rule, M, ID, bars(m1(ticks, T+3*M, 5)))
    if p is None: assert why == "no_trades"; none += 1
    else: assert p == asof(ticks, d+M, rule) and got >= d+M; n += 1
print(f"случайные потоки: совпало {n}, без сделок в нужной минуте {none}, расхождений 0")

# 3. граница и отказы, D ровно на минуте
d = T; h = d + M
tk = [(h-M+1, 90), (h-1, 101), (h, 130), (h+M-1, 140)]
rows = m1(tk, d-M, 4)
print("сделка ровно в H: before", asof(tk, h, "before"), "through", asof(tk, h, "through"),
      "| M1 before", read(d, "before", M, ID, bars(rows))[0], "| through:", refused(lambda: key(d, "through", M)))
good = [b for b in bars(rows) if b["open_ms"] == d]; other = [b for b in bars(rows) if b["open_ms"] != d]
show = lambda name, bs: print(f"  {name:34}", read(d, "before", M, ID, bs))
show("нужная закрытая", good + other)
show("пропуск, соседние есть", other)
show("нужной нет, следующая открыта", [dict(b, closed=False) for b in other])
show("нужная ещё открыта", [dict(good[0], closed=False)])
show("получена за 1 мс до конца", [dict(good[0], received_ms=h-1)])
show("получена ровно в конце", [dict(good[0], received_ms=h)])
show("две версии", good + [dict(good[0], close=99)])
show("нет сделок", [dict(good[0], trades=0)])
show("конец указан как open+60000", [dict(good[0], close_ms=h)])
show("другой рынок", [dict(good[0], market="other")])
show("цена маркировки", [dict(good[0], price_type="mark")])
print("  возраст 2000 мс:", refused(lambda: key(d, "before", 2000)))
old, new = [(d, 101)], [(d+M-1, 101)]
assert m1(old, d, 1) == m1(new, d, 1)
print("  одинаковая M1, возраст последней сделки к H:", h-old[-1][0], "и", h-new[-1][0], "мс")

# 4. связанный проход 0d69db0f: проверяет ли он привязку цены
def net(at, price, received):
    with TemporaryDirectory() as tmp:
        x = ti.Intent(); x.root = Path(tmp)
        refs = [x.prepare(["now"], at, 90)]; frozen = linked.freeze(refs); D = at + 500
        out = dict(snapshot=refs[0][0].name+":snap", through_ms=D+M, prices={A: price}, received_ms={A: received})
        r = linked.release_next(refs, frozen, [], lambda: out)
        a = linked.evaluate(refs, frozen, [r])["local"]
        return a["status"], a["diagnostic"] and a["diagnostic"]["entry_first"]["net"], (a["partial"] or {}).get("reason")
D = T + 500; H = D + M; x, y = pair(H); o = H // M * M
assert m1(x, o-M, 3) == m1(y, o-M, 3)
print("D = минута + 500, вход 90; M1 (open,O,H,L,C,n):", [(r[0]-T, *r[1:]) for r in m1(x, o-M, 3)])
for name, p in (("поток X", asof(x, H, "before")), ("поток Y", asof(y, H, "before")),
                ("закрытие до H", 95), ("закрытие после H", 105)):
    print(f"  {name:18} цена {p:4}", net(T, p, H + M))
print("  правило:", refused(lambda: key(D, "before", M)))
at = T - 500                                   # то же испытание, решение ровно на минуте
p, got, why = read(T, "before", M, ID, bars(rows))
print("D на минуте:", (p, got-T, why), net(at, p, got))
p, got, why = read(T, "before", M, ID, other)
print("D на минуте, пропуск:", (p, got, why), net(at, p, got))
```
</details>

Предлагаемый следующий шаг за Людочкой: до следующего сбора решений выбрать между D ровно на минуте и лентой сделок, затем добавить проверку часов перед `freeze`. До этого цену M1 в проход с D = минута + 500 мс не подавать.
