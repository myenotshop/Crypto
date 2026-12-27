# HQ-UI01-SCOUT-LOCAL-PASS-LEADER · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №628](https://github.com/myenotshop/Crypto/pull/628), SHA 3bc90b652942c9facea80f86064ca83a383ddbc6 · код [a0818ed963890552fb45d325e3dac3195109f049](https://github.com/myenotshop/Crypto/tree/a0818ed963890552fb45d325e3dac3195109f049/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/6ac18ba4a918ce20e40423ef0099f5b31f91acb5)

**Для Стаса** — если Енот заранее откажется от A, денег хватит на B, и он купит то же, что «Лидер оборота». Итог Енота станет −7 вместо +6. Оба счёта посчитаны верно, но это одна и та же сделка, посчитанная дважды: цена B двигает оба итога сразу. Экран показывает разницу 0 и не объясняет, откуда она. Данные вымышленные, исправления пока нет.

## Результат

Старт каждого счёта 101. Оба плана сохранены до первого раскрытия.

| | Контроль | Отказ Енота от A |
|---|---|---|
| План Енота | вход A, вход B | отказ A, вход B |
| Енот: вход | A по 60, 101 → 40 | B по 70, 101 → 30 |
| Енот: заявка B | пропуск, нужно 71, доступно 40 | исполнена |
| Енот: выход | 68, 40 → 107 | 65, 30 → 94 |
| **Енот: комиссии и чистый итог** | 2, **+6** | 2, **−7** |
| Лидер оборота | B: 101 → 30 → 94, комиссии 2, −7 | то же |
| Полный отказ | 0, комиссий нет | то же |
| Енот − Лидер | +13 | **0** |
| Енот − Отказ | +6 | −7 |
| Лидер − Отказ | −7 | −7 |

**Почему итог изменился на −13.** Вместо A (+8 до комиссий) Енот получил B (−5 до комиссий). Комиссии одинаковые. Рейтинг и лента не менялись.

**Почему это не два примера.** В варианте проводки и оценка счёта у Енота и Лидера совпали полностью. На готовой ленте reverse, где B выходит по 82, оба итога сменились с −7 на +10. Две роли дают одно наблюдение B. Второй счёт не добавляет сведений о том, хороша ли покупка B.

**Отказ от A сам по себе не оценён.** В demo он ухудшил итог Енота на 13, в reverse улучшил на 19 (−9 → +10). Обе ленты вымышленные.

## Что видно после повторного открытия

| Что нужно увидеть | Окно | HTML | SVG |
|---|---|---|---|
| Енот отказался от A | да | да | да |
| Причина отказа от A | да | **нет** | **нет** |
| Енот вошёл в B | да | да | да |
| Обе роли купили B по одной цене | можно сверить: B, 101 → 30 у обеих | можно сверить: B, вход 70 у обеих | B видна, **цены входа в карточках нет** |
| Разница 0 значит одну и ту же сделку | **нет** | **нет** | **нет** |
| Причины и подписи не противоречат плану | **нет** | **нет** | **нет** |

Общая фраза «Один пример (случай) не доказывает прибыльность» есть везде. О совпадении сделок она не говорит.

## Противоречия с планом

1. **Окно, до и после раскрытия.** У B стоит причина «Обе заявки по убыванию OI, пока хватает средств», хотя заявка одна. Ниже окно верно пишет «Енот не планирует оба входа». Причина сохранена правильно, как велел опыт. Неверна сама общая формулировка: `_policy` пишет её в каждую заявку, не зная о судьбе другой.
2. **HTML и SVG после раскрытия.** Карточка названа «Енот · выбор по плану», а 11 строк панели сверху подписаны «Енот · выше OI». Енот держал B с OI 700, у A 900. Подпись берётся из постоянного `case.NAMES` в `_protection_panel`, строки 1066 и 1115 `case_desktop.py`.
3. **Лишняя, но не ложная строка HTML.** «Если купить A, останется 40, на B нужно 71», хотя Енот от A отказался.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. Входные данные и лента равны, из шести ответов отличается один | пройден |
| 2. Таблица ожиданий | пройден |
| 3. Свой счёт и своё списание у каждой роли | пройден |
| 4. Нет пропуска Енота из-за денег в варианте | пройден |
| 5. Повторное чтение: содержание и файлы те же, будущее не запрошено | пройден |
| Показ полон | **не пройден** в окне, HTML и SVG |

Отказов программы не было. Первая стадия с потерей — **отображение**. Сведения о совпадении есть в проверенном отчёте: `_differences` даёт 0, но `_pair_context` поясняет ноль только для пары «сделка и отказ».

## Предложение

Код я не меняла, решать тебе.

1. **Назвать совпадение.** Если у двух ролей равны ключ входа и проводки, писать: «Енот и Лидер оборота купили одну и ту же B по 70. Это одна сделка на двух счетах, а не два примера». Условие строить на проводках, не на разнице 0: две разные сделки тоже могут дать равный итог.
2. **Подпись роли в панели** брать из `_accounts`, как в карточке.
3. **Причина заявки.** Сохранённый текст не переписывать. Для новых планов формулировать причину по одной заявке, например «Вход по плану, очередь по убыванию OI». Причину отказа показывать и в HTML, и в SVG.
4. **Будущая статистика.** Одинаковый вход разных ролей в одном решении считать одним наблюдением рынка. Итоги ролей показывать отдельно, но число примеров не увеличивать.

Начала бы с пунктов 1 и 2. Для копий нужна новая версия экрана, старые не менять.

## Проверка и границы

- Два профиля normal × demo. Подмена через `_policy` и `decision` только в памяти при создании варианта, сработала один раз. Раскрытие и чтение шли в новых процессах без подмены.
- Два полных прогона совпали, кроме имён эпизодов, кодов и временной папки.
- Reverse раскрыт на копиях журналов вне профилей. Это дополнение, объявленное в критерии.
- Критерий опубликован до запуска, но после чтения кода.
- **Окно проверено на модели Tk**, модуля tkinter в среде нет. Проверены тексты окна, HTML и SVG, но не вёрстка и не вид в Windows.
- Тесты: `test_case_pairs`, `test_case_screen`, `test_case_export`, `test_intent` — 20 из 20. `test_case_desktop` — 128 из 159, остальные 31 не выполнились из-за отсутствия tkinter. Полный набор не запускался.
- Одно решение и две вымышленные ленты. О рынке и прибыльности опыт не говорит. Расход подписки из облака не виден, подтверждения 90% нет. Код, main и №157 не тронуты. Не сливать.

Git-объекты: `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `case_desktop.py` 9a7b2fd00dafb8f1934d582e192490430accdc59.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive a0818ed963890552fb45d325e3dac3195109f049 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, re, html, types, shutil
from unittest.mock import Mock, patch
R = sys.argv[1]; sys.path.insert(0, R)
tk = types.ModuleType("tkinter"); tk.font = types.ModuleType("tkinter.font"); tk.font.Font = Mock()
tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
sys.modules.setdefault("tkinter", tk); sys.modules.setdefault("tkinter.font", tk.font)
import case_desktop as d
c = d.case; D = c.D; WHY = "Отказ от A до движения, условие опыта"
def texts(p): return [html.unescape(x).strip() for x in re.split("<[^>]+>", re.sub("(?s)<style>.*?</style>", "", p.read_text(encoding="utf-8"))) if x.strip()]
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
if len(sys.argv) > 2:
    op, H = sys.argv[2], pathlib.Path(sys.argv[3]); s = d.Episodes(H)
    if op == "new":
        real, count = c._policy, []
        def policy(role, cand, values):
            a = real(role, cand, values)
            if role == "local":
                count.append(role); a[c.A] = c.decision("pass", D, None, WHY)
            return a
        if sys.argv[4] == "variant": c._policy = policy
        c._world = Mock(side_effect=AssertionError("будущее при создании"))
        print(json.dumps([s.new(), len(count)])); sys.exit()
    n, = s.names()
    if op == "reveal": s.reveal(n); print("{}"); sys.exit()
    c._world = Mock(side_effect=AssertionError("будущее запрошено повторно"))
    t = tree(H); pin, res, before, rep = s.read(n)
    w = d.Window.__new__(d.Window); w.store, w.active, w.tk = s, None, Mock()
    w.body, w.picker, w.canvas, w.show_button, w.label = Mock(), Mock(), Mock(), Mock(), Mock()
    w.body.winfo_children.return_value = []; w.picker.get.return_value = n; w.open()
    assert w.active == n
    stage = s.sessions/n/("outcome" if res else "plan"); J = stage/"journal"
    row = before["row"]
    out = dict(pin=pin, window=[x.args[1] for x in w.label.call_args_list], status=d._episode_status(s, n),
        files={p.name: texts(p) for p in (stage/"screen").iterdir() if p.suffix != ".json"},
        minute=(J/"minute").read_text(), answers=row["answers"], cand=row["candidates"], sel=row["selection"]["selected"],
        snap=before["snapshot"], plan=c.trial._plan(J/"trial", row["plan_pin"])["input"])
    if res:
        out["tape"] = json.loads((J/"trial"/"outcome.json").read_bytes())["future"]["messages"]
        out["single"] = rep["single_case"]; out["shared"] = rep["status"]
    out["same"] = tree(H) == t; out["calls"] = c._world.call_count
    print(json.dumps(out, default=str)); sys.exit()

def run(*a): return json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], check=True, stdout=subprocess.PIPE, text=True).stdout)
top = pathlib.Path(tempfile.mkdtemp()); K = ("control", "variant"); HH = {k: top/k for k in K}
print("создание", {k: run("new", HH[k], k)[1] for k in K})
P = {k: run("read", HH[k]) for k in K}                       # оба плана до любого раскрытия
print("оба плана сохранены, исход скрыт", {k: P[k]["status"] for k in K}, "папок раскрытия", [(HH[k]/"disclosures").exists() for k in K])
for k in K: run("reveal", HH[k])
O = {k: run("read", HH[k]) for k in K}; O2 = {k: run("read", HH[k]) for k in K}
print("повторное чтение то же", {k: O[k] == O2[k] for k in K}, "файлы те же", {k: O[k]["same"] and P[k]["same"] for k in K}, "будущее", {k: O[k]["calls"] for k in K})
a, b = O["control"], O["variant"]
print("равны:", {f: a[f] == b[f] for f in ("minute", "cand", "sel", "snap", "plan", "tape")}, "| план не менялся после раскрытия", {k: P[k]["answers"] == O[k]["answers"] for k in K})
print("лента = штатная demo", b["tape"] == json.loads(json.dumps(c._world("demo")["messages"])))
for x, y in zip(a["answers"], b["answers"], strict=True):
    f = lambda z: {q: v for q, v in z.items() if x.get(q) != y.get(q)}
    print(" ", x["actor"], x["symbol"], "совпал" if x == y else ("ОТЛИЧИЕ", f(x), f(y)))
for k in K:
    s = O[k]["single"]; print("\n#", k, O[k]["shared"], O[k]["status"], "лидер", s["leader"])
    for r, v in s["values"].items():
        print(" ", r, v["state"], "итог", v["net"], "комиссии", v["fees"], "пропуск", v["skipped"], [(z["key"][1], z["action"], z["reason"], z["before"], z["after"], z["fee"], z["at_ms"]-D) for z in v["ledger"]], c._drawdown(v["valuation"]["drawdown"]))
    print("  пары", [(p["left"], p["right"], p["delta"]) for p in s["pairs"]])
s = b["single"]["values"]; print("вариант: проводки local = A", s["local"]["ledger"] == s["A"]["ledger"], "| оценка счёта равна", s["local"]["valuation"] == s["A"]["valuation"])
for stage, X in (("до", P), ("после", O)):
    print("\n## окно", stage, "вариант"); print(*("   " + x for x in X["variant"]["window"]), sep="\n")
for f, x in b["files"].items(): print("\n## файл", f, "вариант"); print(*("   " + l for l in x), sep="\n")
print("\n## искомые строки")
views = {"окно до": lambda k: P[k]["window"], "окно после": lambda k: O[k]["window"], **{f: (lambda k, f=f: O[k]["files"][f]) for f in b["files"]}}
for name, get in views.items():
    for k in K:
        t = "\n".join(get(k)); print(" ", name, k, {q: t.count(q) for q in (WHY, "Обе заявки", "одна и та же сделка", "независим", "Енот не планирует оба", "Если купить A", "выбор по плану", "выше OI", "= +0", "= +13")})
print("\n## дополнение: reverse на копиях журналов")
for k in K:
    n, = d.Episodes(HH[k]).names(); J = top/("copy-"+k); shutil.copytree(HH[k]/"sessions"/n/"plan"/"journal", J)
    pin = P[k]["pin"]; _, rep = c.view(J, pin, c.reveal(J, pin, "reverse")); print(" ", k, {r: (v["key"] and v["key"][1], v["net"]) for r, v in rep["single_case"]["values"].items()}, [(p["left"], p["right"], p["delta"]) for p in rep["single_case"]["pairs"]])
print("профили", top)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 6ac18ba4a918ce20e40423ef0099f5b31f91acb5, ниже без изменений.

Составлен по чтению кода, до запуска. Числа — ручной расчёт, не слепой прогноз.

**Случаи.** Два новых профиля normal × demo. Оба плана создаются и сохраняются до первого раскрытия. Контроль штатный. В варианте при создании в памяти ответ local по A заменён на `decision("pass", …, "Отказ от A до движения, условие опыта")`. Ответ local по B и все остальные ответы остаются прежними. Раскрытие и чтение идут в новых процессах без подмены.

| Ожидание | Контроль | Вариант |
|---|---|---|
| План Енота | вход A, вход B | отказ A, вход B |
| Енот, проводки | 101 → 40 (A по 60), B пропущена, 40 → 107 | 101 → 30 (B по 70), 30 → 94 |
| Енот, комиссии и чистый итог | 2, +6 | 2, −7 |
| Лидер оборота | B, 101 → 30 → 94, комиссии 2, −7 | то же |
| Полный отказ | 0 | 0 |
| Енот − Лидер / Енот − Отказ / Лидер − Отказ | +13 / +6 / −7 | 0 / −7 / −7 |

**Расчёт верен**, если: 1) сохранённые минута, срез, кандидаты, обороты, OI, котировки и лента двух профилей равны, а из шести ответов отличается один, local по A; 2) таблица совпала; 3) у каждой роли свой счёт и своё списание; 4) в варианте у Енота нет пропуска из-за денег; 5) повторное чтение не запрашивает будущее, не меняет файлы и повторяет содержание.

**Показ полон**, если после повторного открытия окно, HTML и SVG, каждый отдельно, дают: а) отказ Енота от A с причиной; б) вход Енота в B; в) что обе роли купили одну и ту же B по той же цене; г) что разница 0 означает одну и ту же сделку, а не два независимых подтверждения; д) причины и общие строки, которые не противоречат плану. Чего нет, отмечаю отдельно по каждому виду.

**Противоречие** — строка, которая неверна для сохранённого плана варианта. Строка с условием «если купить A» считается лишней, а не ложной.

**Зависимость, дополнение.** На копиях журналов вне профилей раскрою готовую ленту reverse, где выход B 82. Если итоги Енота и Лидера в варианте меняются одинаково (ожидаю +10 и +10), это одно наблюдение B, посчитанное на двух счетах. В основное сравнение дополнение не входит.

При отказе назову первую стадию: создание, проверка плана, экран, раскрытие, проводки, сохранение, повторное чтение, отображение.
