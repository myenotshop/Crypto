# HQ-UI01-SCOUT-SAME-MS-LEVEL-ORDER · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №620](https://github.com/myenotshop/Crypto/pull/620), SHA bfb3f4e1ded850c54b882358fd1183e599d5e05d · код [5200849af7bf445b3322b3d44f85198f593b2e62](https://github.com/myenotshop/Crypto/tree/5200849af7bf445b3322b3d44f85198f593b2e62/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/4278d89eed79fbbbe311ab51392bfee2f1f20a39)

**Для Стаса** — порядок двух сделок восстановить можно, он сохранён в журнале номерами. Для оценки на следующую миллисекунду годится только вторая сделка, 39 или 81. Но экран этот порядок не показывает и пишет, что данных за минуту недостаточно, хотя в журнале они есть. Сделок по этим ценам не было, итог остался +6. Данные вымышленные, исправления пока нет.

## Порядок и цена на +15001

Времена от решения, мс. Обе сделки произошли в +15000, №2 получена в +15001, №3 в +15002.

| К сроку | Получено | Цена на +15001 при 81 → 39 | При 39 → 81 |
|---|---|---|---|
| +15001 | №2 | неизвестна | неизвестна |
| +15002 | №2, №3 | неизвестна, граница не подтверждена | то же |
| +15003 | №2, №3 и отметка | **39** | **81** |

- **Порядок.** Время события одинаковое, порядок дают номера №2 и №3. Это верно, пока источник нумерует сделки подряд. Перестановка строк журнала цену не меняет.
- **Цена среза.** Подходит только №3. Цена №2 была настоящим наблюдением, но в оценку на конец миллисекунды не попадает.
- **Исполнение.** Ни 81, ни 39 не стали продажей. Правила исполнения по уровням нет.

## Сверка

| | Контроль | 81 → 39 | 39 → 81 |
|---|---|---|---|
| Вход, выход, зачисление | 60, 68, +60500 | то же | то же |
| Комиссии, чистый итог «Енота» | 2, +6 | то же | то же |
| Счёт на +15001 | нет оценки | 79 | 121 |
| Просадка между шагами / по шагам | 9 / 9 | ≥ 22 / 9 | ≥ 29 / 9 |
| Блок об уровнях | «Все 6 цен выше уровня» | «Данных недостаточно для проверки всей минуты» | то же |
| Какая из двух цен есть на экране | – | только 39 | **ни одной** |

Проводки и пары всех участников совпали с контролем. «Лидер оборота» −7, «Полный отказ» 0.

| Пункт критерия | Итог |
|---|---|
| 1. Лента изменена только по заданию, порядок восстановим | пройден |
| 2. Цена №3 доказана с +15003, раньше неизвестна | пройден |
| 3. Проводки и итоги прежние | пройден |
| 4. Окно и копии называют обе цены и их порядок | **не пройден** |
| 5. Просадка не выдана за точную | пройден, стоит «≥» |
| 6. Повторное открытие | пройден: содержание то же, будущее не запрашивалось, файлы не менялись |

## Где теряются сведения

Первая потеря — **показ**, `_observed_prices` в `case_desktop.py`. Лента и оценка прошли. HTML и SVG повторяют текст окна.

1. **Две проверки отвергают всю минуту.** Одна требует, чтобы №3 произошла не раньше получения №2. Другая признаёт №2 подтверждённой следующим номером при том же условии. Здесь №3 произошла в +15000, а №2 получена в +15001. Отметка доказывает полноту, но для №2 не учитывается.
2. **Причина шире одинакового времени.** События +14999 и +15000 с теми же сроками получения дают тот же отказ. Если №3 произошла в +15001, экран показывает обе цены и верный порядок.
3. **Снять одну проверку мало.** При снятии обеих в памяти появляются обе цены, их время и верный порядок. Это подтверждает причину, но готовым исправлением не является.
4. **Варианты на экране различаются только косвенно.** При 81 → 39 видны счёт 79 и цена 39. При 39 → 81 видно лишь «≥ 29», без вершины 121. Подпись вершины ты уже делаешь по №618.

**Предел оценки.** Счёт берётся на конец миллисекунды, поэтому цена №2 в просадку не входит. Если считать каждую сделку подряд, при 81 → 39 падение было бы 42 (121 → 79), а показано ≥ 22. Знак «≥» верен, но причина не названа. При 39 → 81 оба способа дают 29.

## Предложение

Код я не меняла, решать тебе.

1. Для показа подтверждать сделки непрерывными номерами и ближайшей точной отметкой, даже если события произошли раньше получения предыдущей. Начала бы с этого. Настоящие пропуски и конфликты должны по-прежнему давать отказ.
2. При равном времени писать «№2 перед №3 · одно время события · порядок по номеру». Похожая строка уже есть для конца минуты.
3. Рядом с оценкой писать «цена среза №3 · доказана +15003 мс», отдельно «№2 наблюдалась, в срез не вошла» и «продажа по уровню не задана».
4. Закрепить тестом оба порядка, соседние миллисекунды и пропуск номера. Для копий нужна новая версия экрана, старые не трогать.

Правило оценки на конец миллисекунды я бы не меняла.

## Проверка и границы

- На каждый вариант новый профиль normal × demo. Подмена только в памяти при раскрытии, чтение в отдельном процессе. Два полных прогона совпали.
- Критерий опубликован до запуска, но после чтения кода, это не слепой прогноз. Прямые вызовы и расчёт 42 добавлены после первого результата.
- Окно проверено по строкам `content`, без отрисовки. Вид в Windows и браузере не проверялся.
- Тесты: test_case_desktop, test_tick_horizon, test_equity_grid, test_intrastep_equity, test_price_messages, test_boundary_trades, test_early_trades. Прошли 171 из 200, 29 не выполнились, у всех причина — нет модуля tkinter. Полный набор не запускался.
- Одна пара сделок, одна позиция. О рынке и прибыльности опыт не говорит. Расход подписки из облака не виден, подтверждения 90% нет. Код, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` ff81a1de9245197161f5d99c27542b0ff1afd34a · `tick_horizon.py` d2e3e40a1708450651e515dcd79848712011fc42 · `equity_grid.py` c8bfb7ec88362ba0ad650464df66086505aa117e.

<details><summary>Как повторить</summary>

Сохранить блоки как `s.py` и `p.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 5200849af7bf445b3322b3d44f85198f593b2e62 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
python3 -I -B p.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, re, html
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; D = c.D; world, calls = c._world, []
V = {"0": None, "1": (81, 39), "2": (39, 81)}
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
def lenta(v):
    w = world("demo"); rows = w["messages"][c.A]
    if V[v]:
        i, = [k for k, r in enumerate(rows) if r["kind"] == "trade" and r["seq"] == 2]
        for r in rows[i:]: r["seq" if r["kind"] == "trade" else "last_seq"] += 2
        st = rows[0]["stream"]
        rows[i:i] = [dict(kind="trade", stream=st, seq=2+k, event_ms=D+15000, received_ms=D+15001+k, price=p) for k, p in enumerate(V[v])] + [
                     dict(kind="mark", stream=st, last_seq=3, through_ms=D+15001, received_ms=D+15003)]
    return w
if op != "make":
    H = pathlib.Path(sys.argv[3]); v = sys.argv[4]; s = d.Episodes(H); n, = s.names()
    def fake(name):
        calls.append(name)
        if op != "reveal": raise RuntimeError("будущее запрошено повторно")
        return lenta(v)
    c._world = fake
    if op == "reveal": s.reveal(n)
    t = tree(H); _, _, b, r = s.read(n); _, notes, cards = d.content(b, r); j = s.sessions/n/"outcome"
    m = json.loads((j/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]; A = m[c.A]; st = A[0]["stream"]
    print(json.dumps(dict(calls=calls, same=tree(H) == t, tape=m, cards=cards, notes=notes, single=r["single_case"],
      known=[(x, c.tape._read(D+15001, D+x, st, A), [q["seq"] for q in A if q["kind"] == "trade" and q["received_ms"] <= D+x]) for x in (15001, 15002, 15003, 20000)],
      spans=[(x-D, y-D, q, p, z-D) for x, y, q, p, z in c.eq._price_spans(st, c.Q+5000, 5000, A)],
      files={p.name: [html.unescape(x).strip() for x in re.split("<[^>]+>", p.read_text(encoding="utf-8")) if x.strip()]
             for p in (j/"screen").rglob("*") if p.suffix in (".html", ".svg") and "after" in p.name}), default=str)); sys.exit()
strip = lambda z: re.sub("[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|[0-9a-f]{12,64}", "#", json.dumps(z, sort_keys=True))
off = lambda x: ({k: off(v) for k, v in x.items()} if isinstance(x, dict) else [off(v) for v in x] if isinstance(x, list)
                 else x-D if type(x) is int and x > 10**4*7 else x)
res = {}
for v in V:
    H = pathlib.Path(tempfile.mkdtemp())/"h"; d.Episodes(H).new()
    run = lambda o: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, o, str(H), v], check=True, stdout=subprocess.PIPE, text=True).stdout)
    a, b = run("reveal"), run("read"); res[v] = b; base = res["0"]
    print(f"\n## {V[v] or 'контроль'} | будущее {a['calls']} {b['calls']} | файлы те же {a['same'], b['same']} | чтение = раскрытие {strip({**a, 'calls': 0}) == strip({**b, 'calls': 0})}")
    print(" лента по заданию", b["tape"] == json.loads(json.dumps(lenta(v)["messages"])), "| B прежняя", b["tape"][c.B] == base["tape"][c.B])
    print(" лента A", *[{k: x for k, x in off(r).items() if k != "stream"} for r in b["tape"][c.A]], sep="\n   ")
    for k in b["known"]: print("  к", off(k))
    print(" интервалы (от, до, №, цена, доказано)", b["spans"])
    for role, x in b["single"]["values"].items():
        g, w = x["valuation"], base["single"]["values"][role]
        print(" ", role, x["state"], x["net"], x["fees"], "проводки = контроль", x["ledger"] == w["ledger"], [(z["action"], z["before"], z["after"], off(z["at_ms"])) for z in x["ledger"]], g["drawdown"], [z["equity"] for z in g["nodes"]])
        print("    ", off(g.get("intrastep")))
    print(" пары = контроль", b["single"]["pairs"] == base["single"]["pairs"])
    for i, card in enumerate(b["cards"]):
        old = base["cards"][i][2]
        if v == "0": print("  окно", *card[:2], *card[2], sep="\n      ")
        else: print("  окно", card[0], card[1], "| +", [x for x in card[2] if x not in old], "| −", [x for x in old if x not in card[2]])
    if v == "0": print("  общие", *b["notes"], sep="\n      ")
    else: print("  общие те же", b["notes"] == base["notes"])
    h = lambda l: re.search("[0-9a-f]{12}", l)
    for f, x in b["files"].items():
        y = base["files"][f]
        print("  файл", f, "+", [l for l in x if l not in y and not h(l)], "| −", [l for l in y if l not in x and not h(l)])
        print("     ищу 81/39/+1500x:", [l for l in x if re.search(r"\b(81|39|79|121|1500\d)\b", l) and not h(l)])
a, b = res["1"], res["2"]
print("\n## вариант 1 против 2")
for i in range(3): print("  окно", a["cards"][i][0], [x for x in a["cards"][i][2] if x not in b["cards"][i][2]], [x for x in b["cards"][i][2] if x not in a["cards"][i][2]])
for f in a["files"]: print("  файл", f, [x for x in a["files"][f] if x not in b["files"][f] and not h(x)], [x for x in b["files"][f] if x not in a["files"][f] and not h(x)])
```

Прямые вызовы: сроки, перестановка строк, снятие проверок, падение счёта.

```python
import sys, copy, inspect; sys.path.insert(0, sys.argv[1])
import case_desktop as d
c = d.case; D = c.D; base = c._world("demo")["messages"][c.A]; st = base[0]["stream"]; S = inspect.getsource(d._observed_prices)
def tape(p, e=(15000, 15000), g=(15001, 15002), through=15001, mark=15003):
    rows = copy.deepcopy(base); i, = [k for k, r in enumerate(rows) if r["kind"] == "trade" and r["seq"] == 2]
    for r in rows[i:]: r["seq" if r["kind"] == "trade" else "last_seq"] += 2
    rows[i:i] = [dict(kind="trade", stream=st, seq=2+k, event_ms=D+e[k], received_ms=D+g[k], price=p[k]) for k in (0, 1)] + [
                 dict(kind="mark", stream=st, last_seq=3, through_ms=D+through, received_ms=D+mark)]
    return rows
def show(rows, f=d._observed_prices): return f(c.A, rows, D, 40, 80, permission=D+100)[1:]
at = lambda rows, h: c.tape._read(D+h, D+20000, st, rows)[0]
print("A. показ, меняются только времена")
for name, k in [("по заданию", {}), ("события 14999 и 15000, порознь", dict(e=(14999, 15000))),
                ("событие №3 не раньше получения №2", dict(e=(15000, 15001), through=15002)),
                ("получены вместе +15002", dict(g=(15002, 15002))), ("№3 получена раньше №2", dict(g=(15002, 15001)))]:
    for p in ((81, 39), (39, 81)):
        r = tape(p, **k); print(" ", name, p, "| цена среза", at(r, k.get("through", 15001)), "|", show(r))
print("B. перестановка строк журнала:", [at(list(reversed(tape(p))), 15001) for p in ((81, 39), (39, 81))])
print("C. снятие условий показа, только в памяти")
g1 = '''                   or (i and t["event_ms"] < received[i-1]
                       and not (boundary and received[i-1] >= case.Q))\n'''
g2 = 'and trades[i+1]["event_ms"] >= received[i])'
assert S.count(g1) == S.count(g2) == 1
for name, s in [("без проверки «событие раньше прошлого получения»", S.replace(g1, "")), ("без проверки следующего номера", S.replace(g2, ")")),
                ("без обеих", S.replace(g1, "").replace(g2, ")"))]:
    ns = dict(vars(d)); exec(s, ns)
    for p in ((81, 39), (39, 81)): print(" ", name, p, show(tape(p), ns["_observed_prices"]))
print("D. падение счёта: по всем сделкам подряд / по концам миллисекунд")
def drop(prices):
    top, worst = 101, 0
    for x in prices: top = max(top, 40+x); worst = max(worst, top-40-x)
    return worst
for p in ((81, 39), (39, 81)): print(" ", p, drop([60, 54, *p, 52, 56, 63, 64, 68]), drop([60, 54, p[1], 52, 56, 63, 64, 68]))
```

</details>
