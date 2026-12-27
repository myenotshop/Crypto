# HQ-UI01-SCOUT-TARGET-BEFORE-ADMISSION · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №616](https://github.com/myenotshop/Crypto/pull/616), SHA 75c45c7f6494653a089a406962bf1d526f141af1 · код [caaaf753f34ee0b4f684c3abe2200cb354ba23c0](https://github.com/myenotshop/Crypto/tree/caaaf753f34ee0b4f684c3abe2200cb354ba23c0/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/9b6e5a9186b23a97a2749ca589469df5ee03dde1)

**Для Стаса** — отличить можно, но только сопоставив несколько строк экрана. Цена 81 действительно была выше цели 80, но продать по ней было нельзя. Прибыль по 81 нигде не засчитана, итог остался +6. Экран честно пишет, что сделок по уровням нет, но рядом с ценой 81 не сказано, что она случилась до подтверждения входа. Данные вымышленные, исправления пока нет.

## Что и когда было известно

Времена от решения, мс. Сделка 81 произошла в +98. Вход A действует с 0, его допуск подтверждён в +100. Полнота ленты с последней №1 доказана в +102.

| К сроку | Допуск входа | Цена 81 получена: вариант +99 / +100 / +101 | Полнота с №1 | Допуск продажи |
|---|---|---|---|---|
| +99 | неизвестен | да / нет / нет | нет | неизвестен |
| +100 | подтверждён | да / да / нет | нет | неизвестен |
| +101 | подтверждён | да / да / да | нет | неизвестен |
| +102 | подтверждён | да / да / да | доказана | неизвестен |
| +60100 | подтверждён | да / да / да | доказана | подтверждён, в том числе задним числом для +99…+102 |

- **Цена.** Одной полученной сделки 81 достаточно, чтобы сказать «выше цели 80». Отметка в +102 доказывает другое: после №1 и до момента её получения сделок не было.
- **Позиция.** До +100 неизвестно, есть ли что продавать. В варианте +100 цена и допуск пришли в одну миллисекунду, порядок установить нельзя.
- **Продажа по цели.** Говорить о ней нельзя ни в одном варианте. К +102 допуска продажи нет, а исполнение по цели модель не задаёт. Поздний допуск в +60100 не превращает 81 в проданную цену.
- **Вариант +101 не исключение.** Цена получена после допуска, но сама сделка была в +98, то есть до него.

## Сверка

| | Контроль | +99 | +100 | +101 |
|---|---|---|---|---|
| Вход, выход, зачисление | 60, 68, +60500 | то же | то же | то же |
| Комиссии, чистый итог «Енота» | 2, +6 | то же | то же | то же |
| Строка о цели | «нет цены выше цели» | «Первая цена выше цели · 81», +98 / +99 | то же, +98 / +100 | то же, +98 / +101 |
| Порядок цены 81 и допуска назван | – | **нет** | **нет** | **нет** |
| Просадка между шагами / по шагам | 9 / 9 | ≥ 29 / 9 | ≥ 29 / 9 | ≥ 29 / 9 |

Проводки и пары всех участников совпали с контролем полностью. «Лидер оборота» −7, «Полный отказ» 0.

| Пункт критерия | Итог |
|---|---|
| 1. Лента изменена только по заданию | пройден |
| 2. Допуски прежние | пройден |
| 3. Сроки цены и полноты, права на продажу по цели нет | пройден |
| 4. Проводки и итог прежние | пройден |
| 5. Окно и копии сами отличают наблюдение от прибыли | **не пройден** |
| 6. Повторное открытие | пройден: содержание то же, будущее не запрашивалось, файлы не менялись |

## Где отказ

Первая стадия отказа — **показ**, `_observed_prices` в `case_desktop.py`. Лента, допуск, проводки и оценка прошли.

1. **Цель и отмена объясняются по-разному.** Функция знает срок допуска, но сравнивает с ним только цену ниже отмены. Прямой вызов вне профилей, меняется только цена:

| Получена | Цена 39, ниже отмены | Цена 81, выше цели |
|---|---|---|
| +99 | «получена до подтверждения входа», «продажа по уровню не задана» | пояснения нет |
| +100 | «в одну миллисекунду · порядок неизвестен», «продажа по уровню не задана» | пояснения нет |
| +101 | пояснения нет | пояснения нет |

2. **Близкая по виду строка относится к другой цене.** «Цена для оценки доказана +99 мс · допуск входа +100 мс» и «порядок неизвестен» говорят о цене 60 на решение, а не о 81. Легко принять их за пояснение к цели. В варианте +101 этих строк нет вовсе.
3. **Вершина счёта не показана.** Просадка ≥ 29 — это 121 − 92, где 121 = 40 + 81 в +99. В карточке и копиях есть 92, а 121, его времени и связи с ценой 81 нет. Сам расчёт я не пересматривала.

Что показано верно: общий срок допуска 100 мс, время события и получения 81, «выход 68», чистые +6. Общая оговорка есть и в окне («не запускают виртуальный выход»), и в HTML («без исполнения по уровням»), и в SVG («без сделок по уровням»). Поэтому ложного обещания прибыли нет, не хватает прямой связи в нужном месте.

## Предложение

Код я не меняла, решать тебе.

1. Для первой цены выше цели добавить то же сравнение с допуском, что уже есть для отмены, и «продажа по уровню не задана». Начала бы с этого.
2. Сравнивать с допуском и событие, и получение. Для +101 писать «сделка была до подтверждения входа, получена после». Это же закроет пробел у отмены.
3. Когда вершина лежит между шагами, назвать её: «Вершина 121 на +99 мс · цена 81 · известно с +102 мс · оценка, не выручка».
4. Закрепить тестом все три срока для цели и отмены. Для копий нужна новая версия экрана, старые не трогать.

## Проверка и границы

- На каждый вариант новый профиль normal × demo. Подмена только в памяти при раскрытии, чтение в отдельном процессе. Два полных прогона совпали.
- Критерий опубликован до запуска, но после чтения кода, это не слепой прогноз. Прямой вызов с ценой 39 и поиск вершины 121 добавлены после первого результата.
- Окно проверено по строкам `content` и коду вывода, без отрисовки. Вид в Windows и браузере не проверялся.
- Тесты, 7 модулей: 164 из 193 прошли, 29 не выполнились, у всех причина — нет модуля tkinter. Полный набор не запускался.
- Одна ранняя сделка, одна позиция. О рынке и прибыльности опыт не говорит. Расход подписки из облака не виден, подтверждения 90% нет. Код, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` d2d939610a30ed6dc39b7a127e63c8615b11ebb3 · `tick_horizon.py` d2e3e40a1708450651e515dcd79848712011fc42 · `equity_grid.py` c8bfb7ec88362ba0ad650464df66086505aa117e.

<details><summary>Как повторить</summary>

Сохранить блоки как `s.py` и `p.py` вне репозитория.

```bash
T=$(mktemp -d); git archive caaaf753f34ee0b4f684c3abe2200cb354ba23c0 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
python3 -I -B p.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, re, html
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; D = c.D; world, calls = c._world, []
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
def lenta(got):
    w = world("demo"); rows = w["messages"][c.A]
    if got:
        i, = [k for k, r in enumerate(rows) if r["kind"] == "mark" and r["last_seq"] == 0]
        for r in rows[i+1:]: r["seq" if r["kind"] == "trade" else "last_seq"] += 1
        st = rows[0]["stream"]
        rows[1:1] = [dict(kind="trade", stream=st, seq=1, event_ms=D+98, received_ms=D+got, price=81),
                     dict(kind="mark", stream=st, last_seq=1, through_ms=D+got, received_ms=D+102)]
    return w
def known(j, A, t, got):
    """Только сообщения, полученные не позже t."""
    ev, marks, _ = c.lr._read(c.PLAN, json.loads((j/"listings").read_bytes()), D+t)
    seen = [r for r in A if r["received_ms"] <= D+t]; V = c.lr.entry.verdict
    return dict(t=t, entry=V(c.PLAN.initial, ev, marks, c.A, D), sell=V(c.PLAN.initial, ev, marks, c.A, D+t, closing=True),
                trades=[(r["seq"], r["price"]) for r in seen if r["kind"] == "trade"],
                price=c.tape._read(D+(got or 99), D+t, A[0]["stream"], seen))
if op != "make":
    H = pathlib.Path(sys.argv[3]); got = int(sys.argv[4]); s = d.Episodes(H); n, = s.names()
    def fake(name):
        calls.append(name)
        if op != "reveal": raise RuntimeError("будущее запрошено повторно")
        return lenta(got)
    c._world = fake
    if op == "reveal": s.reveal(n)
    t = tree(H); _, _, b, r = s.read(n); _, notes, cards = d.content(b, r); j = s.sessions/n/"outcome"
    m = json.loads((j/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]; A = m[c.A]
    print(json.dumps(dict(calls=calls, same=tree(H) == t, tape=m, cards=cards, notes=notes, single=r["single_case"],
      attempts=r["attempts"], checks=r["credit_checks"], known=[known(j/"journal", A, x, got) for x in (98, 99, 100, 101, 102, 60099, 60100)],
      spans=[(x-D, y-D, q, p, z-D) for x, y, q, p, z in c.eq._price_spans(A[0]["stream"], c.Q+5000, 5000, A)][:4],
      files={p.name: [html.unescape(x).strip() for x in re.split("<[^>]+>", p.read_text(encoding="utf-8")) if x.strip()]
             for p in (j/"screen").rglob("*") if p.suffix in (".html", ".svg") and "after" in p.name}), default=str)); sys.exit()
strip = lambda z: re.sub("[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|[0-9a-f]{12,64}", "#", json.dumps(z, sort_keys=True))
off = lambda x: ({k: off(v) for k, v in x.items()} if isinstance(x, dict) else [off(v) for v in x] if isinstance(x, list)
                 else x-D if type(x) is int and x > 10**4*7 else x)
base = None
for got in (0, 99, 100, 101):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; d.Episodes(H).new()
    run = lambda o: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, o, str(H), str(got)], check=True, stdout=subprocess.PIPE, text=True).stdout)
    a, b = run("reveal"), run("read"); base = base or a
    print(f"\n## {got or 'контроль'} | будущее {a['calls']} {b['calls']} | файлы те же {a['same'], b['same']} | чтение = раскрытие {strip({**a, 'calls': 0}) == strip({**b, 'calls': 0})}")
    print(" лента по заданию", b["tape"] == json.loads(json.dumps(lenta(got)["messages"])), "| B прежняя", b["tape"][c.B] == base["tape"][c.B])
    print(" лента A", [{k: v for k, v in off(r).items() if k != "stream"} for r in b["tape"][c.A][:6]])
    print(" допуски", off(b["attempts"]), "| выход", off(b["checks"]))
    for k in b["known"]: print("  к", k["t"], off({x: y for x, y in k.items() if x != "t"}))
    print(" интервалы цены (от, до, №, цена, доказано)", b["spans"])
    for role, v in b["single"]["values"].items():
        g = v["valuation"]; w = base["single"]["values"][role]
        print(" ", role, v["state"], v["net"], v["fees"], "проводки = контроль", v["ledger"] == w["ledger"], [(x["action"], x["before"], x["after"], off(x["at_ms"])) for x in v["ledger"]], g["drawdown"], [z["equity"] for z in g["nodes"]])
        print("    ", off(g.get("intrastep")))
    print(" пары = контроль", b["single"]["pairs"] == base["single"]["pairs"])
    for i, card in enumerate(b["cards"]):
        old = base["cards"][i][2]
        if got: print("  окно", card[0], card[1], "| +", [x for x in card[2] if x not in old], "| −", [x for x in old if x not in card[2]])
        if card[0].startswith("Енот") and got in (0, 100): print("  целиком", *card[2], sep="\n      ")
    if not got: print("  общие", *b["notes"], sep="\n      ")
    for f, x in b["files"].items():
        y = base["files"][f]; h = lambda l: re.search("[0-9a-f]{12}", l)
        print("  файл", f, "+", [l for l in x if l not in y and not h(l)], "| −", [l for l in y if l not in x and not h(l)])
        print("     про цель и допуск:", [l for l in x if re.search("опуск вход|выше цели|цел[иь] |продаж", l)])
```

Прямые вызовы, цена 39 против 81 и сроки допуска продажи:

```python
import sys,json,tempfile,pathlib,copy; sys.path.insert(0,sys.argv[1])
import case_desktop as d; c=d.case; D=c.D; base=c._world("demo")["messages"][c.A]
for got in (99,100,101):
    for price in (39,81):
        rows=copy.deepcopy(base)
        for r in rows[2:]: r["seq" if r["kind"]=="trade" else "last_seq"]+=1
        st=rows[0]["stream"]; rows[1:1]=[dict(kind="trade",stream=st,seq=1,event_ms=D+98,received_ms=D+got,price=price),dict(kind="mark",stream=st,last_seq=1,through_ms=D+got,received_ms=D+102)]
        print(got,price,[x for x in d._observed_prices(c.A,rows,D,40,80,permission=D+100) if "опуск" in x or "подтвержд" in x])
r=pathlib.Path(tempfile.mkdtemp())/"x"; c.prepare(r); m=json.loads((r/"listings").read_bytes())
for at in (99,100,102,60000):
    print("продажа на",at,[(t,c.lr.entry.verdict(c.PLAN.initial,*c.lr._read(c.PLAN,m,D+t)[:2],c.A,D+at,closing=True)) for t in (102,60099,60100)])
```

</details>
