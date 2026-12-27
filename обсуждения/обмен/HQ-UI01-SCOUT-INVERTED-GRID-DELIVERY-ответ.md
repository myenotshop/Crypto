# HQ-UI01-SCOUT-INVERTED-GRID-DELIVERY · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №624](https://github.com/myenotshop/Crypto/pull/624), SHA 81776165c58c00ca79240c8ce7aa3e01822fce9a · код [b44cfc949d29776d4114bc6f9c70c7c3b1af8a6b](https://github.com/myenotshop/Crypto/tree/b44cfc949d29776d4114bc6f9c70c7c3b1af8a6b/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/3671f92289bb82e7df69b36a0eb083ec389254e0)

**Для Стаса** — когда опоздавшая цена всё же приходит, можно точно восстановить, что сначала было 39 (ниже отмены), а потом 81 (выше цели). Но вписать 39 в прежнюю оценку счёта нельзя: к её сроку цены не было. Если 39 приходит одновременно с 81 или позже, экран теряет цену 81 и порядок, хотя в журнале они есть. Итог остался +6. Данные вымышленные, исправления пока нет.

## Что известно и когда

Времена от решения, мс. №1 (39) произошла в +9999, №2 (81) в +19999. №2 всегда получена в +20000. Срок первой оценки, точки +10000, равен +15000.

| Получение №1 | +10000, контроль | +19999 | +20000 | +20001 |
|---|---|---|---|---|
| Известно к +15000 | цена 39 | №1 была, цена неизвестна | то же | то же |
| Счёт в точке +10000 | 79 | нет оценки | нет оценки | нет оценки |
| Получено к +20000 | №1, №2 | №1, №2 | №1, №2 | **только №2** |
| Счёт в точке +20000, доказан +20500 | 121 | 121 | 121 | 121 |
| Просадка по шагам | 25 | от 25, верх неизвестен | то же | то же |
| Порядок поступления | №1, №2 | №1, №2 | **неизвестен** | №2, №1 |
| Порядок событий | №1, №2 | №1, №2 | №1, №2 | №1, №2 |
| Обе цены и порядок событий на экране | есть | есть | **нет** | **нет** |

## Что можно установить без №1

- **Можно.** Отметка от +10500 называет последней сделкой №1. Вместе с отметкой на 0 это значит, что №1 существует и произошла между 0 и +9999. Проверено: событие −1 или +10000 даёт конфликт с отметками.
- **Нельзя.** Цену №1 и прохождение уровня. Пока она не пришла, видимая лента одинакова при цене 39, 60, 85 и совсем без №1.
- **При +20001 в момент +20000** видно, что 81 выше цели. Но нельзя сказать, была ли это первая цена выше цели и была ли раньше цена ниже отмены.
- **После прихода №1** порядок восстанавливается по времени событий и номерам. Время получения на него не влияет.
- **При равном получении +20000** порядок поступления не определён. Перестановка строк журнала не меняет ни чтение цен, ни показ.

**Прежняя оценка.** Цена 39 для точки +10000 доказана не раньше прихода №1. Счёт 79 можно назвать только задним числом, с этим временем. Он не заменяет «нет оценки» и не снимает «верх неизвестен». Цена №2 пропуск не закрывает: её событие позже границы +10000.

## Сверка

| Пункт критерия | Итог |
|---|---|
| 1. Лента равна поданной, отличается одно поле | пройден |
| 2. Таблица ожиданий | пройден |
| 3. Проводки, комиссии, итоги, пары прежние | пройден |
| 4. Перестановка строк не меняет чтение цен | пройден |
| 5. Повторное открытие: содержание и файлы те же, будущее не запрашивалось | пройден |
| Показ полон | **не пройден** при +20000 и +20001 |

«Енот» во всех случаях: вход 60, выход 68, зачисление +60500, комиссии 2, итог +6. «Лидер оборота» −7, «Полный отказ» 0. Ни 39, ни 81 продажей не стали.

## Где теряются сведения

Первая потеря — **отображение**, `_observed_prices` в `case_desktop.py`. Подготовка, раскрытие, проводки, оценка, сохранение и чтение прошли. Окно, HTML и SVG ведут себя одинаково.

- **Что остаётся при +20000 и +20001.** «Точка +10000 мс · цена 39 не вошла в оценку» и «Сделка №1 пришла … · срок +15000 мс». Это верно.
- **Что пропадает.** Цена 81, время обоих событий и порядок уровней. Вместо них «Данных недостаточно для проверки всей минуты».
- **Граница проходит между +19999 и +20000.** В +19999 экран ещё полный.
- **Причина.** Мешают три условия: №1 должна прийти до следующей точки сетки, получения должны строго возрастать, событие №2 не должно быть раньше получения №1. Снять любое одно мало. При снятии всех трёх в памяти появляются обе цены и верный порядок, а лента без №1 по-прежнему отклоняется. Это подтверждает причину, но не является готовым исправлением.

## Предложение

Код я не меняла. Оценку и срок трогать не нужно.

1. Для показа уровней связывать сделку с её точкой по номеру в точной отметке, без требований к порядку получения. Непрерывность номеров и отказ при пропуске или конфликте оставить. Это тот же блок, что в твоей работе по №622, поэтому лучше одно общее изменение.
2. Отдельно писать порядок поступления: «№2 получена раньше №1» или «Получены в одну миллисекунду · порядок поступления неизвестен».
3. Закрепить тестом +19999, +20000, +20001 и ленту без №1. Для копий нужна новая версия экрана, старые не менять.

## Проверка и границы

- На каждый случай новый профиль normal × demo, подмена только в памяти при раскрытии, чтение в отдельном процессе. Два полных прогона совпали.
- Критерий опубликован до запуска, но после чтения кода. Проверка границ события №1 и снятие условий добавлены после первого результата.
- Окно проверено по строкам `content`, без отрисовки. Вид в Windows и браузере не проверялся.
- Тесты test_case_desktop, test_tick_horizon, test_equity_grid, test_intrastep_equity, test_price_messages, test_boundary_trades, test_early_trades: 172 из 202 прошли, 30 не выполнились, у всех причина — нет модуля tkinter. Полный набор не запускался.
- Одна позиция и одна пара цен. О рынке и прибыльности опыт не говорит. Расход подписки из облака не виден, подтверждения 90% нет. Код, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` 72cd31c051ae538bce01a72c647687aef1596ccd · `tick_horizon.py` d2e3e40a1708450651e515dcd79848712011fc42 · `equity_grid.py` c8bfb7ec88362ba0ad650464df66086505aa117e.

<details><summary>Как повторить</summary>

Сохранить блоки как `s.py` и `p.py` вне репозитория.

```bash
T=$(mktemp -d); git archive b44cfc949d29776d4114bc6f9c70c7c3b1af8a6b tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
python3 -I -B p.py $T/tools/enot-eval
```

Профили, раскрытие, повторное чтение, сроки:

```python
import sys, pathlib, json, tempfile, subprocess, re, html, copy
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; D = c.D; world, calls = c._world, []
GOT = (10000, 19999, 20000, 20001)
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
def lenta(got, one=39):
    w = world("demo")
    for r in w["messages"][c.A]:
        if r["kind"] == "trade" and r["seq"] == 1: r.update(price=one, received_ms=D+got)
        if r["kind"] == "trade" and r["seq"] == 2: r["price"] = 81
    return w
if op != "make":
    H, got = pathlib.Path(sys.argv[3]), int(sys.argv[4]); s = d.Episodes(H); n, = s.names()
    def fake(name):
        calls.append(name)
        if op != "reveal": raise RuntimeError("будущее запрошено повторно")
        return lenta(got)
    c._world = fake
    if op == "reveal": s.reveal(n)
    t = tree(H); _, _, b, r = s.read(n); _, notes, cards = d.content(b, r); j = s.sessions/n/"outcome"
    m = json.loads((j/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]
    print(json.dumps(dict(calls=calls, same=tree(H) == t, tape=m, cards=cards, notes=notes, single=r["single_case"],
      files={p.name: [html.unescape(x).strip() for x in re.split("<[^>]+>", p.read_text(encoding="utf-8")) if x.strip()]
             for p in (j/"screen").rglob("*") if p.suffix in (".html", ".svg") and "after" in p.name}), default=str)); sys.exit()
strip = lambda z: re.sub("[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|[0-9a-f]{12,64}", "#", json.dumps(z, sort_keys=True))
hx = lambda l: re.search("[0-9a-f]{12}", l)
base = None
for got in GOT:
    H = pathlib.Path(tempfile.mkdtemp())/"h"; d.Episodes(H).new()
    run = lambda o: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, o, str(H), str(got)], check=True, stdout=subprocess.PIPE, text=True).stdout)
    a, b = run("reveal"), run("read"); base = base or b
    print(f"\n## №1 получена +{got} | будущее {a['calls']} {b['calls']} | файлы те же {a['same'], b['same']} | чтение = раскрытие {strip({**a, 'calls': 0}) == strip({**b, 'calls': 0})}")
    print(" лента = поданной", b["tape"] == lenta(got)["messages"], "| отличия", [(p["kind"], p.get("seq"), k, x-D, q[k]-D) for s in b["tape"] for p, q in zip(base["tape"][s], b["tape"][s], strict=True) for k, x in p.items() if x != q[k]])
    for role, x in b["single"]["values"].items():
        g, w = x["valuation"], base["single"]["values"][role]
        print(" ", role, x["state"], "итог", x["net"], "комиссии", x["fees"], "проводки = контроль", x["ledger"] == w["ledger"], [(z["action"], z["before"], z["after"], z["at_ms"]-D) for z in x["ledger"]], g["drawdown"])
        if role == "local": print("    ", [(z["at_ms"]-D, z["equity"], [m["proof_ms"]-D for m in z["marks"]], [i["reason"] for i in z["missing"]]) for z in g["nodes"]], "\n     между шагами", {k: g["intrastep"][k] for k in ("lower", "proven_ms")})
    print(" пары = контроль", b["single"]["pairs"] == base["single"]["pairs"])
    for i, card in enumerate(b["cards"]):
        old = base["cards"][i][2]
        if got == 10000: print("  окно", *card[:2], *card[2], sep="\n      ")
        else: print("  окно", card[0], card[1], "| +", [x for x in card[2] if x not in old], "| −", [x for x in old if x not in card[2]])
    for f, x in b["files"].items():
        y = base["files"][f]
        print("  файл", f, "+", [l for l in x if l not in y and not hx(l)], "| −", [l for l in y if l not in x and not hx(l)])
        print("     81/39/121/79/время:", [l for l in x if re.search(r"\b(81|39|79|121|9999|19999|20000|20001)\b", l) and not hx(l)])
print("\n## прямые вызовы. к сроку: видимые №, цена точки +10000, цена точки +20000")
st = lenta(10000)["messages"][c.A][0]["stream"]
read = lambda rows, h, cut: (lambda q: (q[0], q[1] and q[1]-D, q[2]))(c.tape.read(D+h, D+cut, st, rows))
for got in GOT:
    rows = lenta(got)["messages"][c.A]
    for cut in (10500, 15000, 19999, 20000, 20001, 20500, 65000):
        print(" ", got, "к", cut, [r["seq"] for r in rows if r["kind"] == "trade" and r["received_ms"] <= D+cut], read(rows, 10000, cut), read(rows, 20000, cut))
    rev = rows[::-1]
    print("   перестановка строк: чтение то же", all(read(rows, h, k) == read(rev, h, k) for h in (10000, 20000) for k in (15000, 20000, 20500, 65000)),
          "| показ тот же", d._observed_prices(c.A, rows, D, 40, 80, permission=D+500) == d._observed_prices(c.A, rev, D, 40, 80, permission=D+500))
    print("   интервалы цен", [(x-D, y-D, q, p, z-D) for x, y, q, p, z in c.eq._price_spans(st, c.Q+5000, 5000, rows) if q in (1, 2)])
print("\n## видимая часть при разных скрытых ценах №1")
for got in GOT[1:]:
    for cut in (15000, 19999, 20000, 20001):
        vis = [[r for r in lenta(got, p)["messages"][c.A] if r["received_ms"] <= D+cut] for p in (39, 60, 85)]
        vis.append([r for r in lenta(got)["messages"][c.A] if r["received_ms"] <= D+cut and not (r["kind"] == "trade" and r["seq"] == 1)])
        print(" ", got, "к", cut, "39=60=85=без №1:", all(v == vis[0] for v in vis))
print("\n## какие условия показа не выполнены")
for got in GOT:
    t, _ = d._unique_trades(c.A, lenta(got)["messages"][c.A]); g = [x["received_ms"]-D for x in t]; e = [x["event_ms"]-D for x in t]
    print(" ", got, "получения строго по возрастанию", g == sorted(set(g)), "| событие раньше прошлого получения у №", [i for i in range(1, len(t)) if e[i] < g[i-1]], d._observed_prices(c.A, lenta(got)["messages"][c.A], D, 40, 80, permission=D+500)[1:3])
```

Границы события №1 и условия показа:

```python
import sys, inspect; sys.path.insert(0, sys.argv[1])
import case_desktop as d
c = d.case; D = c.D; S = inspect.getsource(d._observed_prices)
def tape(got, event=9999, drop=False):
    rows = c._world("demo")["messages"][c.A]
    for r in rows:
        if r["kind"] == "trade" and r["seq"] == 1: r.update(price=39, received_ms=D+got, event_ms=D+event)
        if r["kind"] == "trade" and r["seq"] == 2: r["price"] = 81
    return [r for r in rows if not (drop and r["kind"] == "trade" and r["seq"] == 1)]
st = tape(10000)[0]["stream"]
print("A. где могла произойти №1 при известных отметках")
for e in (-1, 0, 9999, 10000): print(" ", e, c.tape.read(D+10000, D+20500, st, tape(20001, e))[::2])
print("B. условия показа, снятие только в памяти")
slot = 'trade["event_ms"] < at < received[i] < at+10000'
srt = 'or received != sorted(set(received)) or received[0] != case.D'
ev = '''                   or (i and t["event_ms"] < received[i-1]
                       and not (boundary and received[i-1] >= case.Q))\n'''
own = 'if received[i] not in scheduled:'
assert all(S.count(x) == 1 for x in (slot, srt, ev, own))
F = {"привязка к своей точке": lambda s: s.replace(own, "if True:").replace(slot, 'trade["event_ms"] < at < received[i]'),
     "порядок получения": lambda s: s.replace(srt, "or received[0] != case.D"), "событие раньше прошлого получения": lambda s: s.replace(ev, "")}
def show(s, rows):
    ns = dict(vars(d)); exec(s, ns); return ns["_observed_prices"](c.A, rows, D, 40, 80, permission=D+500)[1:]
for name, use in [(n, [n]) for n in F] + [("все три", list(F))]:
    s = S
    for u in use: s = F[u](s)
    for got in (20000, 20001): print(" ", name, got, show(s, tape(got)))
    print(" ", name, "без №1:", show(s, tape(20001, drop=True)))
```

</details>

## Критерий до опыта

Записано до запуска в коммите 3671f92289bb82e7df69b36a0eb083ec389254e0, ниже без изменений.

Составлен по чтению кода, до запуска. Числа — ручной расчёт, не слепой прогноз. Времена от решения, мс.

**Случаи.** Новый профиль normal × demo на каждый. План сохранён штатно, затем при раскрытии в памяти A №1 = 39, A №2 = 81. Контроль: №1 получена +10000. Варианты: №1 получена +19999, +20000, +20001, меняется только это поле. №2 получена +20000 всегда. События №1 +9999, №2 +19999. Отметки +10500 и +20500. Чтение отдельным процессом.

| Ожидание | Контроль | +19999 | +20000 | +20001 |
|---|---|---|---|---|
| Точка +10000 к сроку +15000 | 39, счёт 79 | нет, gap | нет, gap | нет, gap |
| Точка +20000 к +20500 | 81, счёт 121 | то же | то же | то же |
| Просадка по шагам | ровно 25 | от 25, верх неизвестен | то же | то же |
| Порядок поступления | №1, №2 | №1, №2 | неизвестен | №2, №1 |
| Порядок событий по журналу | №1, №2 | то же | то же | то же |
| Блок уровней на экране | полный | полный | «Данных недостаточно» | «Данных недостаточно» |

**Верно**, если: 1) сохранённая лента равна поданной, варианты отличаются от контроля одним полем; 2) таблица совпала; 3) проводки, комиссии, итоги и пары прежние; 4) перестановка строк журнала не меняет чтение цен; 5) повторное чтение не запрашивает будущее, не меняет файлы и даёт то же содержание.

**Чего нельзя установить.** Пока №1 не получена, видимая часть ленты должна быть одинаковой при любой её цене. Проверю прямым вызовом с №1 = 39, 60 и 85 и совсем без №1. Если видимая часть совпадает, прохождение уровня ценой №1 на этот срок утверждать нельзя.

**Показ полон**, если окно, HTML и SVG дают обе цены, их события, времена получения и порядок событий, а при равном получении не называют порядок поступления. Иначе назову первую стадию потери: подготовка, раскрытие, проводки, оценка, сохранение, повторное чтение, отображение.
