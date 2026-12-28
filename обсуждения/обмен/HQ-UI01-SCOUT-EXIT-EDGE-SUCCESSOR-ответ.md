# HQ-UI01-SCOUT-EXIT-EDGE-SUCCESSOR · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №572](https://github.com/myenotshop/Crypto/pull/572), SHA f5e2da2f8bdc133cb51f4ba61110f53669102eed · код [e03c47d8ebd88df0a815e03cf7b80fd1ddf8ec82](https://github.com/myenotshop/Crypto/tree/e03c47d8ebd88df0a815e03cf7b80fd1ddf8ec82/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/8c1445fb02232557a2fe7febec8fe0df7ea296d9)

Для Стаса — новая цена ровно в момент окончания минуты результат за эту минуту не меняет: остаётся +6. Если сделка прошла на 1 мс раньше, она меняет всё: выход 39 вместо 68, итог −23. Деньги Енот считает верно, но во всех трёх случаях окно и копии перестают показывать, доходила ли цена до уровня отмены. Данные вымышленные.

## Результат

Времена от решения, срок выхода +60000 мс. Сделка №7 A: цена 39, получена +60200. Последняя отметка получена +60500.

| | Контроль | №7 на +59999 | №7 на +60000 | №7 на +60001 |
|---|---|---|---|---|
| last_seq последней отметки | 6 | 7 | 6 | 6 |
| Цена выхода | 68 | **39** | 68 | 68 |
| Чем впервые доказана граница | отметкой | отметкой | сделкой №7 | сделкой №7 |
| Допуск выхода | +60100 | +60100 | +60100 | +60100 |
| Цена доказана, деньги зачислены | +60500 | +60500 | **+60200** | **+60200** |
| Свободно после выхода | 107 | 78 | 107 | 107 |
| Комиссии | 2 | 2 | 2 | 2 |
| Чистый итог «Енота» | +6 | **−23** | +6 | +6 |
| Просадка, шаг 10 с | 9 | 26 | 9 | 9 |
| Енот − Лидер оборота | +13 | −16 | +13 | +13 |
| Енот − Полный отказ | +6 | −23 | +6 | +6 |
| Показанный возраст цены | 1 мс | 1 мс | 1 мс | 1 мс |
| Проверка уровня отмены 40 | «Все 6 цен выше уровня» | **«Данных недостаточно»** | **«Данных недостаточно»** | **«Данных недостаточно»** |

«Лидер оборота» −7 и «Полный отказ» 0 не изменились.

| Пункт критерия | Итог |
|---|---|
| 1. Изменена только лента A по заданию | пройден |
| 2. Цена, доказательство, деньги, комиссии, итог, пары | пройден |
| 3. При одном времени события решает номер | пройден |
| 4. Окно и копии | **не пройден**: цена и возраст верны, наблюдение об отмене потеряно |
| 5. Повторное открытие | пройден: содержание то же, будущее не запрашивалось, файлы не менялись |

## Номер и время получения

- **+59999.** События №6 и №7 одновременны. Последней стала №7 по номеру. Полученная раньше №6 с ценой 68 не победила.
- **+60000 и +60001.** Сделка №7 в цену выхода не входит. Но её номер доказывает, что после №6 до границы сделок не было. Поэтому цена 68 подтверждена на 300 мс раньше отметки, и деньги зачислены раньше.

Подмены цены нет: 39 подтверждает границу, но не используется в итоге.

## Где отказ

Первая и единственная стадия отказа — показ, `_observed_prices` в `case_desktop.py`. Лента, цена, допуск и счёт прошли. Функция требует, чтобы последняя сделка была получена ровно в срок выхода. У №7 получение +60200, и пропадает весь разбор минуты.

- **+60000 и +60001: отказ лишний.** Минута та же, что в контроле. Прямой вызов без сделок с событием не раньше границы вернул строки контроля: все 6 цен выше уровня, минимум 52.
- **+59999: одного такого отбора мало.** №7 относится к минуте, но её событие раньше получения №6, а отметки на +60200 нет. Окно пишет «Наблюдение 39» и «выход 39», но не говорит, что 39 ниже отмены 40. В копиях есть только «выход 39», без времени события и получения.

**На твоей новой версии [74296ea7c9c86e86b1e28556deb67e41d993958e](https://github.com/myenotshop/Crypto/tree/74296ea7c9c86e86b1e28556deb67e41d993958e/tools/enot-eval) отказ остался** во всех трёх вариантах, счета те же. Это проверка сверх задания.

## Предложение

Код я не меняла, решать тебе.

1. В `_observed_prices` разбирать только сделки с событием раньше срока выхода. Более поздние оставить доказательством границы. Начала бы с этого: закрывает +60000 и +60001.
2. Для +59999 принимать сделку, полученную после срока, если отметка на границу называет её последней. Писать: «Цена 39 ниже отмены · событие +59999 мс · получено +60200 мс · доказано +60500 мс». Это не обещает продажу по уровню.
3. При равном времени событий добавить «порядок по номеру».
4. Закрепить тестом три времени: +59999, +60000, +60001. Расчёт цены и денег не трогать.

## Способ и границы

- На каждый вариант новый профиль normal × demo. Подмена только в памяти при раскрытии, чтение в отдельном процессе. Второй полный прогон на чистой копии кода совпал.
- Критерий опубликован до запуска, но после чтения кода. Числа в нём были расчётом, а не слепым прогнозом.
- Окно проверено по строкам `content`, без отрисовки: tkinter в среде нет. Вид в Windows не проверялся.
- Тесты на e03c47d, 7 модулей: 152 из 175 прошли, 23 не выполнились из-за отсутствия tkinter. Полный набор не запускался. На 74296ea тесты не запускались, только этот опыт.
- Проверен один выход A. О рынке и прибыльности опыт ничего не говорит.
- Расход подписки из облака не виден, подтверждения 90% нет. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive e03c47d8ebd88df0a815e03cf7b80fd1ddf8ec82 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, pathlib, json, tempfile, subprocess, re, html
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; world, calls = c._world, []
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
def lenta(ev):
    w = world("demo"); rows = w["messages"][c.A]
    if ev:
        m = rows[-1]; assert (m["kind"], m["last_seq"], m["through_ms"], m["received_ms"]) == ("mark", 6, c.Q, c.Q+500)
        rows.insert(-1, dict(kind="trade", stream=m["stream"], seq=7, event_ms=c.D+ev, received_ms=c.D+60200, price=39))
        m["last_seq"] = max(r["seq"] for r in rows if r["kind"] == "trade" and r["event_ms"] < c.Q)
    return w
if op != "make":
    H = pathlib.Path(sys.argv[3]); ev = int(sys.argv[4]); s = d.Episodes(H); n, = s.names()
    def fake(name):
        calls.append(name)
        if op != "reveal": raise RuntimeError("будущее запрошено повторно")
        return lenta(ev)
    c._world = fake
    if op == "reveal": s.reveal(n)
    t = tree(H); _, _, b, r = s.read(n); cards = d.content(b, r)[2]
    j = s.sessions/n/"outcome"; m = json.loads((j/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]
    A = m[c.A]
    out = dict(calls=calls, same=tree(H) == t, tape=m, cards=cards, single=r["single_case"], status=r["status"], checks=r["credit_checks"],
      read=c.tape._read(c.Q, c.Q+5000, A[0]["stream"], A), compare=d._comparison_lines(r, cards),
      files={p.name: [html.unescape(x).strip() for x in re.split("<[^>]+>", p.read_text(encoding="utf-8")) if x.strip()]
             for p in (j/"screen").rglob("*") if p.suffix in (".html", ".svg") and "after" in p.name})
    print(json.dumps(out, default=str)); sys.exit()
strip = lambda z: re.sub("[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|[0-9a-f]{12,64}", "#", json.dumps(z, sort_keys=True))
base = None
for ev in (0, 59999, 60000, 60001):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; d.Episodes(H).new()
    run = lambda o: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, o, str(H), str(ev)], check=True, stdout=subprocess.PIPE, text=True).stdout)
    a, b = run("reveal"), run("read"); base = base or a
    print(f"\n## {ev or 'контроль'} | будущее {a['calls']} {b['calls']} | файлы те же {b['same']} | чтение = раскрытие {strip({**a, 'calls': 0}) == strip({**b, 'calls': 0})}")
    print(" лента по заданию", a["tape"] == json.loads(json.dumps(lenta(ev)["messages"])), "| B прежняя", a["tape"][c.B] == base["tape"][c.B], "|", [{k: v-c.D if k.endswith("_ms") else v for k, v in r.items() if k != "stream"} for r in a["tape"][c.A][-3:]])
    p, q, why, known = b["read"]; print(" цена", p, "доказана", q and q-c.D, why, "| статус", b["status"])
    print(" допуски", [{k: v-c.D if k.endswith("_ms") and v else v for k, v in x.items()} for x in b["checks"]])
    for role, v in b["single"]["values"].items():
        g = v["valuation"]
        print(" ", role, v["state"], v["net"], v["fees"], [(x["key"][1], x["action"], x["before"], x["after"], x["at_ms"]-c.D) for x in v["ledger"]], g["drawdown"], g.get("intrastep"), [z["equity"] for z in g["nodes"]])
    print(" пары", b["compare"])
    for i, card in enumerate(b["cards"]):
        old = base["cards"][i][2]
        if ev: print("  окно", card[0], card[1], "| +", [x for x in card[2] if x not in old], "| −", [x for x in old if x not in card[2]])
        else: print("  окно", card[0], card[1], *card[2], sep="\n      ")
    for f, x in b["files"].items():
        y = base["files"][f]; h = lambda l: re.search("[0-9a-f]{12}", l)
        print("  файл", f, "+", [l for l in x if l not in y and not h(l)], "| −", [l for l in y if l not in x and not h(l)])
        if not ev: print("     ", [l for l in x if "Возраст" in l or "недостаточно" in l or "отмен" in l.lower()])
```

Прямой вызов разбора минуты, `python3 -I -B p.py $T/tools/enot-eval`:

```python
import sys; R=sys.argv[1]; sys.path.insert(0,R)
import case_desktop as d; c=d.case
for ev in (59999,60000,60001):
    rows=c._world("demo")["messages"][c.A]; m=rows[-1]
    rows.insert(-1,dict(kind="trade",stream=m["stream"],seq=7,event_ms=c.D+ev,received_ms=c.D+60200,price=39)); m["last_seq"]=7 if ev<60000 else 6
    ts,_=d._unique_trades(c.A,rows); rc=[t["received_ms"] for t in ts]; marks={(r["last_seq"],r["through_ms"]) for r in rows if r["kind"]=="mark"}
    i=7;t=ts[7]
    print(ev,"последнее получение = граница:",rc[-1]==c.Q,"| событие №7 раньше получения №6:",t["event_ms"]<rc[6],"| есть отметка (7,+60200):",(7,rc[7]) in marks)
    print("  как есть",d._observed_prices(c.A,rows,c.D,40,80))
    print("  без сделок с событием >= границы",d._observed_prices(c.A,[r for r in rows if r["kind"]=="mark" or r["event_ms"]<c.Q],c.D,40,80))
```
