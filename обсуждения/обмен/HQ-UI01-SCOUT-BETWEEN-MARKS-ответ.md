# HQ-UI01-SCOUT-BETWEEN-MARKS · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №568](https://github.com/myenotshop/Crypto/pull/568), SHA f75317e02e8f8c027a83ee0ca8974042c2740186 · код [61e3c90d8ebd1a2a9c4f46885a2d346394bfe028](https://github.com/myenotshop/Crypto/tree/61e3c90d8ebd1a2a9c4f46885a2d346394bfe028/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/172333482df41d583cafdb920d0dac6c7644318a)

Для Стаса — падение до 39 между проверками не теряется: в окне видно, что счёт проседал не меньше чем на 22, а не на 9. Но если на этот миг нет отдельной отметки полноты, окно не показывает саму цену 39. А в сохранённых копиях просадки 22 нет никогда, там только 9. Данные вымышленные.

## Результат

Времена от решения. Уровень отмены A — 40, цель — 80.

| | Контроль | С отметкой | Без отметки |
|---|---|---|---|
| Цена A на +25000 | нет, `stale` | 39, доказана +25500 | 39, доказана +30000 |
| Чем доказана | – | отметкой | следующей сделкой №4 |
| Счёт на +25000 | нет оценки | 40 + 39 = 79 | 40 + 39 = 79 |
| Оценки по шагам 10 с | 100, 94, 92, 96, 103, 104, 107, 107 | те же | те же |
| Просадка по шагам | 9 | 9 | 9 |
| Просадка между шагами | не больше 9 | **≥ 22** | **≥ 22** |
| Окно: просадка | 9 | ≥ 22 и 9 | ≥ 22 и 9 |
| Окно: цена 39 и её время | – | есть | **нет**, «Данных недостаточно для проверки всей минуты» |
| `after.html`, `after.svg`: цена 39 | – | есть | **нет**, та же фраза |
| `after.html`, `after.svg`: просадка ≥ 22 | – | **нет**, только 9 | **нет**, только 9 |
| Вход и выход A | 60 → 68 | те же | те же |
| Комиссии, итог «Енота» | 2, +6 | те же | те же |

«Лидер оборота» −7 и «Полный отказ» 0 не изменились.

| Пункт критерия | Итог |
|---|---|
| 1. Изменена только лента A по заданию | пройден |
| 2. Цена 39 доказуема в обоих вариантах | пройден |
| 3. Счёт 79, падение от 22 | пройден |
| 4. Исполнение прежнее | пройден |
| 5. Окно и копии совпадают с журналом | **не пройден** |
| 6. Перезапуск | пройден: содержание то же, будущее не запрашивалось, файлы не менялись |

## Три разных факта

- **Отдельная сделка.** 39 с событием +24999 и получением +25000 есть в журнале обоих вариантов.
- **Последняя цена до границы +25000.** Одной сделки мало, нужно знать, что после неё до границы других не было. Это доказывает отметка или следующий номер. До доказательства, то есть до +25500 или +30000, использовать 79 в решении нельзя. Оценка восстановлена задним числом.
- **Исполнение.** 39 ниже отмены 40, но продажи по 39 не было и модель её не обещает. Выход остаётся по времени, 68, зачисление +60500.

22 — нижняя граница. Что было в непокрытых промежутках, неизвестно.

## Где теряется

1. **Копии, оба варианта.** `intrastep.lower` = 22 посчитан верно. Строку «≥ 22» добавляет `_drawdown_lines`, а её вызывает только `content` для окна. `_desktop_export` берёт карточки из `case_screen`, там одна просадка по шагам.
2. **Цена, вариант без отметки.** Первый отказ в `_observed_prices`: для каждой сделки нужна отметка ровно на время её получения, у №3 её нет. Из-за одной сделки пропадает весь разбор минуты, включая минимум и цель.

Второй отказ строже контракта ленты. Номера 0–7 идут подряд, а следующая отметка через +30000 называет последней №4. Значит, пропущенных сделок нет. В итоге одна карточка показывает падение ≥ 22 и тут же пишет, что данных недостаточно, не называя цену.

## Запас по сроку

Без отметки доказательство для +25000 пришло ровно в срок +30000. Прямым вызовом `_price_spans`, вне профилей, я задержала получение сделки №4:

| Задержка | С отметкой, 39 доказана на | Без отметки |
|---:|---|---|
| 0 | +25000…+26999 | +25000…+26999 |
| 1 мс | +25000…+26999 | +25001…+26999 |
| 500 мс | +25000 и +25500…+26999 | +25500…+26999 |
| 2000 мс | только +25000 | **нигде** |

При задержке 2000 мс цена останется в журнале, но этих интервалов для просадки 22 не будет. Поэтому отдельная отметка полезна.

## Предложение

Код я не меняла, решать тебе.

1. В `after.html` и `after.svg` выводить ту же строку «≥ 22», что и в окне. Понадобится новая версия экрана, старые копии не трогать. Начала бы с этого.
2. Рядом с «≥ 22» писать основание из готового `intrastep.witness`: «Счёт 79 на +25000 мс · цена 39 · доказано +25500 мс».
3. В `_observed_prices` принимать и доказательство следующим номером. Если покрытия всё же нет, показывать известную цену ниже отмены с пометкой, что минута проверена не вся.
4. Закрепить тестом оба варианта и задержку 2000 мс.

## Способ и границы

- Новый профиль normal × demo на каждый вариант. Раскрытие и чтение в отдельных процессах. Два полных прогона совпали.
- Критерий опубликован до запуска, но после чтения кода: числа в нём были расчётом, а не слепым прогнозом. Таблица задержек добавлена сверх критерия.
- Окно проверено по строкам `content`, без отрисовки: модуля tkinter в среде нет. Вид в Windows не проверялся.
- Тесты `test_case_screen`, `test_case_desktop`, `test_equity_grid`, `test_intrastep_equity`, `test_tick_horizon`, `test_trial`: 141 из 164 прошли, 23 не выполнились из-за отсутствия tkinter. Полный набор не запускался.
- Проверено одно падение у одной позиции A. О рынке и прибыльности опыт ничего не говорит. Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 61e3c90d8ebd1a2a9c4f46885a2d346394bfe028 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, pathlib, json, tempfile, subprocess, re, copy
from unittest.mock import Mock
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; world, calls = c._world, []
NEW = dict(event_ms=c.D+24999, received_ms=c.D+25000, price=39)
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
def lenta(mode):
    w = world("demo"); rows = w["messages"][c.A]
    if mode == "контроль": return w
    i, = [k for k, r in enumerate(rows) if r["kind"] == "trade" and r["seq"] == 3]
    st = rows[0]["stream"]
    for r in rows[i:]: r["seq" if r["kind"] == "trade" else "last_seq"] += 1
    add = [dict(kind="trade", stream=st, seq=3, **NEW)]
    if mode == "с отметкой": add.append(dict(kind="mark", stream=st, last_seq=3, through_ms=c.D+25000, received_ms=c.D+25500))
    rows[i:i] = add
    return w
if op != "make":
    H = pathlib.Path(sys.argv[3]); mode = sys.argv[4]; s = d.Episodes(H); n, = s.names()
    def fake(name):
        calls.append(name)
        if op != "reveal": raise RuntimeError("будущее запрошено повторно")
        return lenta(mode)
    c._world = fake
    if op == "reveal": s.reveal(n)
    t = tree(H); _, _, b, r = s.read(n); cards = d.content(b, r)[2]
    j = s.sessions/n/"outcome"; fut = json.loads((j/"journal"/"trial"/"outcome.json").read_bytes())["future"]
    m = fut["messages"]; A = m[c.A]; st = A[0]["stream"]
    v = r["single_case"]["values"]; ro = list(c.ROLES)[0]; g = v[ro]["valuation"]
    out = dict(calls=calls, same=tree(H) == t, tape=m, cards=cards, single=r["single_case"],
      nodes=[(x["at_ms"]-c.D, x["equity"]) for x in g["nodes"]], grid=g["drawdown"], inside=g.get("intrastep"),
      read25=c.tape._read(c.D+25000, c.D+30000, st, A), spans=[(a-c.D, e-c.D, *z) for a, e, *z in c.eq._price_spans(st, c.Q+5000, 5000, A)],
      files={p.name: p.read_text(encoding="utf-8") for p in (j/"screen").rglob("*") if p.suffix in (".html", ".svg")})
    print(json.dumps(out, default=str)); sys.exit()
strip = lambda z: re.sub("[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|[0-9a-f]{12,64}", "#", json.dumps(z, sort_keys=True))
base = None
for mode in ("контроль", "с отметкой", "без отметки"):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; d.Episodes(H).new()
    run = lambda o: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, o, str(H), mode], check=True, stdout=subprocess.PIPE, text=True).stdout)
    a, b = run("reveal"), run("read"); base = base or a
    print(f"\n## {mode}\n раскрытие/чтение вызвали будущее", a["calls"], b["calls"], "| файлы те же", b["same"], "| чтение = раскрытие", strip({**a, "calls": 0}) == strip({**b, "calls": 0}))
    print(" лента по заданию", a["tape"] == json.loads(json.dumps(lenta(mode)["messages"])), "| B как в контроле", a["tape"][c.B] == base["tape"][c.B])
    print(" узлы", a["nodes"], "как в контроле", a["nodes"] == base["nodes"], "| сетка", a["grid"])
    i = b["inside"]; print(" между шагами", i)
    print(" read(+25000, срок +30000)", b["read25"]); print(" интервалы цен", b["spans"])
    for role, q in b["single"]["values"].items():
        z = base["single"]["values"][role]; print(" ", role, q["state"], q["net"], q["fees"], "журнал счёта как в контроле", q["ledger"] == z["ledger"], "| оценка та же", strip(q["valuation"]) == strip(z["valuation"]))
    for k, card in enumerate(b["cards"]):
        old = base["cards"][k][2]; print("  карта", card[0], card[1], "| +", [x for x in card[2] if x not in old], "| −", [x for x in old if x not in card[2]])
    if mode == "контроль": print(*b["cards"][0][2], sep="\n     ")
    for f, x in b["files"].items():
        p = re.sub(r"<[^>]+>", "\n", x); print("  ", f, {q: bool(re.search(q, p)) for q in ("Цена 39|· 39", "24999", "≥ 22", "Просадка 9", "недостаточно")}, "как в контроле", strip(x) == strip(base["files"][f]))
        o = re.sub(r"<[^>]+>", "\n", base["files"][f]).split("\n")
        for l in p.split("\n"):
            if l.strip() and l not in o and not re.search("[0-9a-f]{12}", l): print("      +", l)
print("\n## прямой вызов: следующая сделка получена на δ мс позже +30000, в памяти, вне профилей")
for mode in ("с отметкой", "без отметки"):
    for q in (0, 1, 500, 2000):
        A = copy.deepcopy(lenta(mode)["messages"][c.A])
        for r in A:
            if r["kind"] == "trade" and r["seq"] == 4: r["received_ms"] += q
        print(" ", mode, q, [(x-c.D, y-c.D, *z) for x, y, *z in c.eq._price_spans(A[0]["stream"], c.Q+5000, 5000, A) if 39 in z])
```
