# HQ-UI01-SCOUT-EARLY-CANCEL-PROOF · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №576](https://github.com/myenotshop/Crypto/pull/576), SHA 196c35a3e34bbcb3bacc58e14139de7180d842aa · код [74296ea7c9c86e86b1e28556deb67e41d993958e](https://github.com/myenotshop/Crypto/tree/74296ea7c9c86e86b1e28556deb67e41d993958e/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/fe47aaf5e698573a2603065ab0b034491ec0babb)

Для Стаса — в +99 мс Енот уже видел цену 39 ниже отмены 40, но ещё не знал, разрешён ли учебный вход. Разрешение пришло в +100. Деньги посчитаны верно, продажи по 39 нет. Ошибка в показе: окно пишет, что счёт 100 подтверждён в +99, хотя о самом входе тогда ещё не было известно. Данные вымышленные.

## Что было известно на каждом сроке

Времена от решения, мс. Вход A действует с 0, допуск подтверждён в +100. Это одинаково во всех вариантах и от ленты не зависит. Каждая ячейка ниже получена из сообщений, пришедших не позже этого срока.

| Срок | Допуск входа | Сделка 39 (событие +98) | 39 — последняя цена до +99: отметка в +99 / +100 / +101 |
|---|---|---|---|
| +99 | неизвестен, `no_mark` | видна | доказано / нет / нет |
| +100 | подтверждён | видна | доказано / доказано / нет |
| +101 | подтверждён | видна | доказано / доказано / доказано |

| Срок | Что можно сказать о позиции | Что можно сказать о плане |
|---|---|---|
| +99 | Под A отложен 61, свободно 40. Открыта ли позиция, неизвестно | Цена 39 строго ниже отмены 40. Есть ли что закрывать, неизвестно |
| +100 | Вход подтверждён, действует с 0. Счёт 79 на +99 известен, если пришла и отметка | Уровень пройден. Права на продажу нет |
| +101 | То же. Счёт 79 известен во всех вариантах | То же |

При отметке в +100 она и допуск пришли в одну миллисекунду. Что было раньше, по записи установить нельзя. К концу этой миллисекунды известно и то и другое.

## Три разных факта

- **Цена.** Одной сделки 39 достаточно, чтобы сказать «ниже отмены». Отметка для этого не нужна. Она доказывает другое: после 39 и до +99 сделок не было.
- **Счёт задним числом.** 40 + 39 = 79, просадка не меньше 22. Счёт открытой позиции известен по более позднему из двух подтверждений: +100, +100, +101.
- **Право действовать.** Его не было ни на одном из трёх сроков. Допуск продажи подтверждается только в +60100. Исполнение по отмене модель не считает. Что делать, если отмена пройдена до подтверждения входа, план не задаёт.

Неизвестность в +99 настоящая. В заготовке `late-entry` сообщения о допуске к +99 дают тот же ответ «неизвестно», а в +100 вход A запрещён. Это прямой вызов сверх задания, без нового профиля.

## Сверка с журналом

| | Контроль | +99 | +100 | +101 |
|---|---|---|---|---|
| Цена 39 доказана | – | +99 | +100 | +101 |
| Цена 60 на решение доказана | +500 | **+99** | **+99** | **+99** |
| Окно и копии: «Оценка счёта 100 · подтверждена» | +500 | **+99** | **+99** | **+99** |
| Просадка между шагами / по шагам | 9 / 9 | ≥ 22 / 9 | ≥ 22 / 9 | ≥ 22 / 9 |
| Вход, выход, зачисление | 60, 68, +60500 | то же | то же | то же |
| Комиссии, итог «Енота» | 2, +6 | то же | то же | то же |

«Лидер оборота» −7 и «Полный отказ» 0 не изменились.

| Пункт критерия | Итог |
|---|---|
| 1. Изменена только лента A по заданию | пройден |
| 2. Вход с 0, допуск +100 | пройден |
| 3. Наблюдение и его доказательство | пройден |
| 4. Счёт 79, просадка ≥ 22 | пройден |
| 5. Исполнение прежнее | пройден |
| 6. Окно и копии | **не пройден** |
| 7. Повторное открытие | пройден: содержание то же, будущее не запрашивалось, файлы не менялись |

## Где отказ

Первая и единственная стадия отказа — показ, `_tape_notes` в `case_desktop.py`. Лента, допуск, проводки и счёт прошли.

Сделка №1 доказывает, что после №0 до решения других сделок не было. Поэтому цена 60 на решение подтверждена уже в +99, а не в +500. Функция берёт это время за подтверждение всего счёта и не смотрит на допуск входа. Верный срок — **+100** во всех трёх вариантах. В контроле ошибка не видна: там цена пришла позже допуска.

Что показано верно:

- «Первая цена ниже уровня · 39 · событие +98 · получено +99».
- «Цена 39 · доказано +99», «+100» или «+101».
- «Счёт 79 на +99 · оценка задним числом».
- Общая строка «Допуск входов подтверждён через 100 мс». Но рядом с оценкой счёта этого срока нет, сопоставлять приходится самим.

Продажа по 39 нигде не обещана, порядок в +100 не выдуман.

## Предложение

Код я не меняла, решать тебе.

1. В `_tape_notes` считать срок оценки счёта как более поздний из доказательства цены и `proof_ms` допуска этой пары. Здесь выйдет +100, в контроле останется +500. Начала бы с этого.
2. Возле «Счёт 79» добавить: «цена доказана +99 · допуск входа +100 · известно с +100». При равенстве писать «в одну миллисекунду, порядок неизвестен». В расчёте с резервом срок допуска уже есть, это `entry_proof_ms`.
3. Для копий нужна новая версия экрана, старые не трогать.
4. Закрепить тестом все три срока.
5. Отдельно решить, что значит отмена, пройденная до подтверждения входа. Это правило плана, а не показа.

## Способ и границы

- На каждый вариант новый профиль normal × demo. Подмена только в памяти при раскрытии, чтение в отдельном процессе. Два полных прогона совпали.
- Критерий опубликован до запуска, но после чтения кода. Числа в нём были расчётом, а не слепым прогнозом. Раннее подтверждение цены на решение я в нём не предусмотрела.
- Окно проверено по строкам `content` и коду вывода, без отрисовки: tkinter в среде нет. Вид в Windows не проверялся.
- Тесты, 8 модулей: 163 из 187 прошли, 24 не выполнились из-за отсутствия tkinter. Полный набор не запускался.
- Проверен один ранний тик одной позиции A. О рынке и прибыльности опыт ничего не говорит.
- Расход подписки из облака не виден, подтверждения 90% нет. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 74296ea7c9c86e86b1e28556deb67e41d993958e tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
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
        rows[1:1] = [dict(kind="trade", stream=st, seq=1, event_ms=D+98, received_ms=D+99, price=39),
                     dict(kind="mark", stream=st, last_seq=1, through_ms=D+99, received_ms=D+got)]
    return w
def known(j, A, t):
    """Только сообщения, полученные не позже t."""
    ev, marks, pre = c.lr._read(c.PLAN, json.loads((j/"listings").read_bytes()), D+t)
    v = c.lr.entry.verdict(c.PLAN.initial, ev, marks, c.A, D)
    seen = [r for r in A if r["received_ms"] <= D+t]
    return dict(t=t, entry=v, trades=[(r["seq"], r["price"]) for r in seen if r["kind"] == "trade"],
                price99=c.tape._read(D+99, D+t, A[0]["stream"], seen))
if op != "make":
    H = pathlib.Path(sys.argv[3]); got = int(sys.argv[4]); s = d.Episodes(H); n, = s.names()
    def fake(name):
        calls.append(name)
        if op != "reveal": raise RuntimeError("будущее запрошено повторно")
        return lenta(got)
    c._world = fake
    if op == "reveal": s.reveal(n)
    t = tree(H); _, _, b, r = s.read(n); cards = d.content(b, r)[2]; j = s.sessions/n/"outcome"
    m = json.loads((j/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]; A = m[c.A]
    out = dict(calls=calls, same=tree(H) == t, tape=m, cards=cards, single=r["single_case"], attempts=r["attempts"], checks=r["credit_checks"],
      known=[known(j/"journal", A, x) for x in (98, 99, 100, 101)], read0=c.tape._read(D, D+5000, A[0]["stream"], A),
      spans=[(x-D, y-D, q, p, z-D) for x, y, q, p, z in c.eq._price_spans(A[0]["stream"], c.Q+5000, 5000, A)][:4],
      note=c._entry_note(r), reserve=r["entry_round"], compare=d._comparison_lines(r, cards), notes=d.content(b, r)[1],
      files={p.name: [html.unescape(x).strip() for x in re.split("<[^>]+>", p.read_text(encoding="utf-8")) if x.strip()]
             for p in (j/"screen").rglob("*") if p.suffix in (".html", ".svg") and "after" in p.name})
    print(json.dumps(out, default=str)); sys.exit()
strip = lambda z: re.sub("[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|[0-9a-f]{12,64}", "#", json.dumps(z, sort_keys=True))
rel = lambda x: {k: v-D if k.endswith("_ms") and type(v) is int and v > D-10**6 else v for k, v in x.items()}
base = None
for got in (0, 99, 100, 101):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; d.Episodes(H).new()
    run = lambda o: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, o, str(H), str(got)], check=True, stdout=subprocess.PIPE, text=True).stdout)
    a, b = run("reveal"), run("read"); base = base or a
    print(f"\n## {got or 'контроль'} | будущее {a['calls']} {b['calls']} | файлы те же {b['same']} | чтение = раскрытие {strip({**a, 'calls': 0}) == strip({**b, 'calls': 0})}")
    print(" лента по заданию", a["tape"] == json.loads(json.dumps(lenta(got)["messages"])), "| B прежняя", a["tape"][c.B] == base["tape"][c.B])
    print(" лента A", [{k: v for k, v in rel(r).items() if k != "stream"} for r in b["tape"][c.A][:6]])
    print(" допуск входа", [rel(x) for x in b["attempts"]]); print(" выход", [rel(x) for x in b["checks"]])
    for k in b["known"]: print("  к моменту", k["t"], k["entry"], k["trades"], [x-D if type(x) is int and x > 10**4 else x for x in k["price99"]])
    print(" цена на D", b["read0"][0], b["read0"][1]-D, "| интервалы (от, до, №, цена, доказано)", b["spans"])
    for role, v in b["single"]["values"].items():
        g = v["valuation"]
        print(" ", role, v["state"], v["net"], v["fees"], [(x["key"][1], x["action"], x["before"], x["after"], x["at_ms"]-D) for x in v["ledger"]], g["drawdown"], [z["equity"] for z in g["nodes"]]); print("    ", g.get("intrastep"))
    print(" резерв", json.dumps([{k: x["accounts"]["local"]["valuation"].get(k) for k in ("drawdown", "intrastep")} for x in b["reserve"]["variants"]]))
    print(" резерв решения", [x["accounts"]["local"]["decisions"] for x in b["reserve"]["variants"]])
    print(" примечание допуска:", b["note"], "| пары", b["compare"])
    for i, card in enumerate(b["cards"]):
        old = base["cards"][i][2]
        if got: print("  окно", card[0], card[1], "| +", [x for x in card[2] if x not in old], "| −", [x for x in old if x not in card[2]])
        else: print("  окно", card[0], card[1], *card[2], sep="\n      ")
    print("  окно: допуск входа упомянут", [l for x in (b["notes"], *[k[2] for k in b["cards"]]) for l in x if "опуск вход" in l or "одтвержд" in l])
    for f, x in b["files"].items():
        y = base["files"][f]; h = lambda l: re.search("[0-9a-f]{12}", l)
        print("  файл", f, "+", [l for l in x if l not in y and not h(l)], "| −", [l for l in y if l not in x and not h(l)])
        print("     ", [l for l in x if "опуск вход" in l])
```

Допуски по срокам, в том числе `late-entry`: `python3 -I -B p.py $T/tools/enot-eval`.

```python
import sys,json,tempfile,pathlib; sys.path.insert(0,sys.argv[1])
import case_desktop as d; c=d.case; D=c.D
for perm in ("normal","late-entry"):
    r=pathlib.Path(tempfile.mkdtemp())/"x"; pin=c.prepare(r,perm); m=json.loads((r/"listings").read_bytes())
    for t in (99,100,101,60099,60100):
        ev,mk,_=c.lr._read(c.PLAN,m,D+t)
        print(perm,t,"вход на D",c.lr.entry.verdict(c.PLAN.initial,ev,mk,c.A,D),"| выход на +100",c.lr.entry.verdict(c.PLAN.initial,ev,mk,c.A,D+100,closing=True))
    if perm=="normal":
        b,_=c.view(r,pin); print([ (a["actor"],a["status"],a["entry"],a["trigger"],a["cancel"],a["target"]) for a in b["row"]["answers"] if a["symbol"]==c.A and a["status"]=="idea"])
```
