# HQ-UI01-SCOUT-SHARED-B-EXIT-EVIDENCE · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №632](https://github.com/myenotshop/Crypto/pull/632), SHA 2e02259badaf506c8ef59fd88e8722707d17179c · код [d3b1529798c468308e0da979787fd4a5a55581a5](https://github.com/myenotshop/Crypto/tree/d3b1529798c468308e0da979787fd4a5a55581a5/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/095501cd931c7766f51aaa20b242f94d3db89ac8)

**Для Стаса** — запрет выхода и нехватку цены экран различает верно. При запрете монета B точно осталась на руках. Без цены неизвестно, продана она или нет. Ноль в сравнении не означает нулевую прибыль: обе роли купили одну и ту же B, и разница была бы 0, если бы обе продали её по одной цене. Когда есть и запрет, и нехватка цены, экран называет только запрет. Данные вымышленные, исправления пока нет.

## Результат

У обеих ролей во всех трёх случаях одна проводка: вход B по 70, 101 → 30, комиссия 1. Проводки выхода нет, чистый итог неизвестен.

| | normal × gap-b | held-b × demo | held-b × gap-b |
|---|---|---|---|
| Допуск входа B | подтверждён +100 мс | то же | то же |
| Допуск выхода B | подтверждён +60100 мс | **запрещён** | **запрещён** |
| Цена выхода B | **не доказана** к +65000 мс | 65, доказана +60500 мс | **не доказана** |
| Позиция | неизвестно, продана ли | открыта | открыта |
| Остаток каждой роли | от 30, верх неизвестен | ровно 30 | ровно 30 |
| Комиссии каждой роли | 1 или 2 | ровно 1 | ровно 1 |
| Полный отказ | 101, комиссий 0, итог 0 | то же | то же |

**Допустимость разниц**

| Пара | normal × gap-b | Оба случая held-b |
|---|---|---|
| Енот − Лидер, чистый итог | 0 **только при общем исполнении** | не определён, позиции не закрыты |
| Енот − Лидер, остаток | 0 только при общем исполнении | **0 без условия** |
| Енот − Лидер, комиссии | 0 только при общем исполнении | **0 без условия** |
| Роль − Отказ, чистый итог | неизвестен | неизвестен |
| Роль − Отказ, остаток и комиссии | неизвестны | −71 и +1. Это не убыток: 70 вложено в открытую B |

- **Что зависит от общей цены.** Весь ноль в первом случае. Нужны два условия: обе роли продали и цена одна. Неизвестная цена и вторая комиссия тогда сокращаются. В этой модели лента B одна на всех, поэтому условие задано её устройством, а не проверено опытом.
- **Чего ноль не значит.** Он не говорит о прибыли, о факте продажи и о двух независимых подтверждениях.
- **При запрете цена роли не играет.** 65 доказана, но в деньги не попала. Наличие цены не меняет ни остаток, ни состояние.

## Что видно после повторного открытия

| Пункт критерия | Окно | HTML | SVG |
|---|---|---|---|
| а) обе роли держали B, 30, комиссия 1 | да | да | да |
| б) запрет отличён от нехватки цены | да | да | да |
| в) при запрете видно, была ли цена | **нет** | **нет** | **нет** |
| г) ноль назван условным | да | да | да |
| д) объяснено, почему при запрете нет разницы и что остатки равны | **нет** | **нет** | **нет** |
| е) нет выхода, выручки или нулевой прибыли | да | да | да |

Ложных строк о выходе или прибыли нет. Найдены только пропуски:

1. **Второе препятствие скрыто.** `_exit_age_lines` и `_cash_lines` молчат, когда выход запрещён. Поэтому ни цена 65, ни её отсутствие не названы. Случаи held-b отличаются только строками о наблюдениях, например «Данных недостаточно для проверки всей минуты». Они относятся к уровню отмены, а не к выходу.
2. **«Нет подтверждённых пар» стоит там, где равенство доказано строже.** При неизвестной цене экран показывает «+0» с условием. При запрете, где остатки и комиссии равны без условия, он пишет, что пар нет. Для чистого итога это верно, но слово «итог» в строке не стоит. Доказанные 0 и 0 уже есть в отчёте, в `snapshot_exit_evidence.pair_deltas`, но экран их не показывает.
3. **Допуск выхода в первом случае назван только в окне.** В HTML и SVG есть «нет цены выхода», но не сказано, что продажа была разрешена.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. Планы до раскрытия равны, различается только журнал допусков | пройден |
| 2. Таблица ожиданий | пройден |
| 3. Нет выхода, зачисления и второй комиссии | пройден |
| 4. Цена 65 не попала в деньги | пройден |
| 5. Повторное чтение: то же содержание, файлы прежние, будущее не запрошено | пройден |
| Показ полон | **не пройден**, пункты в и д |

Отказов программы не было. Первая стадия с потерей — **отображение**.

## Предложение

Код я не меняла, решать тебе.

1. При запрете отдельной строкой показывать цену. Есть цена: «Цена 65 подтверждена +60500 мс, но продажа запрещена. В счёт не вошла». Нет цены: «Цена выхода тоже не подтверждена. Без запрета итог остался бы неизвестен».
2. Для одной общей открытой позиции вместо «Нет подтверждённых пар» писать: «Обе роли держат одну и ту же B. Остатки и комиссии равны, чистый итог обеих неизвестен». Брать из `pair_deltas`, не из совпадения чисел.
3. Условный ноль дополнить: «если обе продали по одной цене. Это не нулевая прибыль».

Начала бы с пункта 2: он меняет понимание сравнения. Для копий нужна новая версия экрана, старые не менять.

## Проверка и границы

- Три новых профиля, ответ local по A подменён только в памяти при создании. Допуски и ленты штатные. Все три плана сохранены до первого раскрытия, до него экраны трёх планов в SVG совпали.
- Два полных прогона совпали, кроме имён эпизодов и кодов.
- Критерий опубликован до запуска, но после чтения кода.
- **Окно проверено на модели Tk**, tkinter в среде нет. Проверены тексты окна, HTML и SVG, но не вёрстка и не вид в Windows.
- Тесты: 10 модулей о выходе, парах, балансе и экране — 59 из 59. `test_case_desktop` — 129 из 161, у остальных 32 одна причина: нет tkinter. Полный набор не запускался.
- Подпись «Енот · выше OI» и причина «Обе заявки…» видны и здесь. Это уже описано в №631, новой находкой не считаю.
- Одно решение, одна позиция. О рынке и прибыльности опыт не говорит. Расход подписки из облака не виден, подтверждения 90% нет. Код, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` 1331e24b37c5cdb3a24e94482550dedeaea17e49 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `case_pairs.py` a1fdc88cb72bc143f1df475e7bc77b56b9c160b8 · `exit_eligibility.py` 696f4639820e24ddab5db2827a68243a2bc301a8.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive d3b1529798c468308e0da979787fd4a5a55581a5 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, re, html, types
from unittest.mock import Mock
R = sys.argv[1]; sys.path.insert(0, R)
tk = types.ModuleType("tkinter"); tk.font = types.ModuleType("tkinter.font"); tk.font.Font = Mock()
tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
sys.modules.setdefault("tkinter", tk); sys.modules.setdefault("tkinter.font", tk.font)
import case_desktop as d
c = d.case; D = c.D
CASES = {"1": ("normal", "gap-b"), "2": ("held-b", "demo"), "3": ("held-b", "gap-b")}
def texts(p): return [html.unescape(x).strip() for x in re.split("<[^>]+>", re.sub("(?s)<style>.*?</style>", "", p.read_text(encoding="utf-8"))) if x.strip()]
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
def ban(*a): raise AssertionError("будущее запрошено")
if len(sys.argv) > 2:
    op, H, k = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]; perm, world = CASES[k]; s = d.Episodes(H)
    if op == "new":
        policy, prepare = c._policy, c.prepare
        def deny(role, cand, values):
            a = policy(role, cand, values)
            if role == "local": a[c.A] = c.decision("pass", D, None, "Отказ от A до движения, условие опыта")
            return a
        c._policy, c.prepare, c._world = deny, lambda root: prepare(root, perm), ban
        s.new(); print("0"); sys.exit()
    n, = s.names()
    if op == "reveal":
        reveal = c.reveal; c.reveal = lambda j, pin, name: reveal(j, pin, world)
        s.reveal(n); print("0"); sys.exit()
    c._world = ban; t = tree(H); pin, res, before, rep = s.read(n)
    w = d.Window.__new__(d.Window); w.store, w.active, w.tk = s, None, Mock()
    w.body, w.picker, w.canvas, w.show_button, w.label = Mock(), Mock(), Mock(), Mock(), Mock()
    w.body.winfo_children.return_value = []; w.picker.get.return_value = n; w.open()
    stage = s.sessions/n/("outcome" if res else "plan"); J = stage/"journal"
    out = dict(window=[x.args[1] for x in w.label.call_args_list], status=d._episode_status(s, n), minute=(J/"minute").read_text(),
        answers=before["row"]["answers"], snap=before["snapshot"], listings=json.loads((J/"listings").read_bytes()),
        files={p.name: texts(p) for p in sorted((stage/"screen").iterdir()) if p.suffix != ".json"})
    if res:
        out.update(tape=json.loads((J/"trial"/"outcome.json").read_bytes())["future"]["messages"], shared=rep["status"], single=rep["single_case"],
                   attempts=rep["attempts"], exits=rep["planned_exits"], checks=rep["credit_checks"], ev=rep["snapshot_exit_evidence"])
    out["same"] = tree(H) == t; print(json.dumps(out, default=str)); sys.exit()
def run(*a): return json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], check=True, stdout=subprocess.PIPE, text=True).stdout)
top = pathlib.Path(tempfile.mkdtemp()); HH = {k: top/k for k in CASES}
for k in CASES: run("new", HH[k], k)
P = {k: run("read", HH[k], k) for k in CASES}
print("планы до раскрытия", {k: P[k]["status"] for k in CASES}, "раскрытий", [(HH[k]/"disclosures").exists() for k in CASES])
print("равны 1", {f: [P[k][f] == P["1"][f] for k in CASES] for f in ("minute", "snap", "answers", "listings")})
print("экран до равен 1", [[x for x in P[k]["files"]["before.svg"] if x not in P["1"]["files"]["before.svg"]] for k in CASES])
for k in CASES: run("reveal", HH[k], k)
O = {k: run("read", HH[k], k) for k in CASES}; O2 = {k: run("read", HH[k], k) for k in CASES}
strip = lambda z: re.sub("[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|[0-9a-f]{12,64}", "#", json.dumps(z, sort_keys=True))
print("повтор тот же", {k: O[k] == O2[k] for k in CASES}, "файлы те же", {k: O[k]["same"] and P[k]["same"] for k in CASES}, "план прежний", {k: O[k]["answers"] == P[k]["answers"] for k in CASES})
print("лента B: 3 = 1", O["3"]["tape"] == O["1"]["tape"], "| журнал допусков: 3 = 2", O["3"]["listings"] == O["2"]["listings"])
for k in CASES:
    o = O[k]; print("\n#", k, CASES[k], o["shared"], o["status"])
    print(" вход", [(r["uid"], r["status"], r["proof_ms"]-D) for r in o["attempts"]])
    print(" выход", [(r["uid"], r["status"], r["reason"], r["permission_ms"] and r["permission_ms"]-D) for r in o["exits"]])
    print(" цена/допуск", [(r["uid"], r["price_ms"] and r["price_ms"]-D, r["permission_ms"] and r["permission_ms"]-D, r["earliest_credit_ms"]) for r in o["checks"]])
    for r, v in o["single"]["values"].items():
        print(" ", r, v["state"], "итог", v["net"], "комиссии", v["fees"], [(z["key"][1], z["action"], z["before"], z["after"], z["fee"], z["locked"], z["at_ms"]-D) for z in v["ledger"]])
        print("    просадка", v["valuation"]["drawdown"], [((z["at_ms"]-D)//1000, z["equity"], [m["reason"] for m in z["missing"]]) for z in v["valuation"]["nodes"]])
    print("  проводки ролей равны", o["single"]["values"]["local"]["ledger"] == o["single"]["values"]["A"]["ledger"])
    print("  пары", o["single"]["pairs"]); print("  доказательства", o["ev"]["status"], o["ev"]["instruments"], *(o["ev"]["roles"] or {}).items(), *o["ev"]["pair_deltas"], sep="\n     ")
hashy = re.compile("[0-9a-f]{12}")
for v in ("окно", "after.html", "after.svg"):
    get = lambda k: O[k]["window"] if v == "окно" else O[k]["files"][v]
    print("\n##", v, "случай 1 после раскрытия"); L = get("1"); print(*("   "+x for x in L), sep="\n")
    for a, b in (("1", "2"), ("2", "3")):
        print(f" -- {a} → {b}, + :", *[x for x in get(b) if x not in get(a) and not hashy.search(x)], " −:", *[x for x in get(a) if x not in get(b) and not hashy.search(x)], sep="\n    ")
```

</details>

## Критерий до опыта

Записано до запуска в коммите 095501cd931c7766f51aaa20b242f94d3db89ac8, ниже без изменений.

Составлен по чтению кода, до запуска. Числа — ожидание из кода, не слепой прогноз.

**Случаи.** Три новых профиля, в каждом при создании в памяти ответ local по A заменён на `decision("pass", …)`. Допуск (`normal`, `held-b`) задаётся штатным аргументом `prepare`, лента (`demo`, `gap-b`) штатным именем в `reveal`. Все три плана сохраняются до первого раскрытия. Раскрытие и чтение в отдельных процессах, при чтении обращение к будущему запрещено.

| Ожидание | normal × gap-b | held-b × demo | held-b × gap-b |
|---|---|---|---|
| Допуск выхода B | подтверждён | запрещён | запрещён |
| Цена выхода B | не доказана | 65 доказана | не доказана |
| Енот и Лидер, проводки | 101 → 30, вход B по 70, комиссия 1, выхода нет | то же | то же |
| Состояние | неизвестно, `missing_exit` | открыта, `withheld` | открыта, `withheld` |
| Чистый итог | неизвестен | неизвестен | неизвестен |
| Енот − Лидер, чистый итог | 0 только при общей цене | пары нет | пары нет |
| Енот − Лидер, остаток и комиссии | зависят от общей цены | 0 и 0 без условия | 0 и 0 без условия |
| Роли − Отказ, чистый итог | нет | нет | нет |

**Расчёт верен**, если: 1) до раскрытия три плана равны по минуте, срезу и ответам, различается только журнал допусков; 2) таблица совпала; 3) нет проводки выхода, зачисления, комиссии за выход и чистого итога 0 у купивших ролей; 4) цена 65 при запрете не попала в деньги; 5) повторное чтение даёт то же содержание, не меняет файлы и не запрашивает будущее.

**Показ полон**, если окно, HTML и SVG, каждый отдельно, дают: а) обе роли держали B, свободно 30, комиссия за вход 1; б) препятствие названо верно, запрет отличён от нехватки цены; в) при запрете видно, была ли цена, то есть второй и третий случаи различимы по существу; г) ноль в первом случае назван условным; д) в запрете понятно, почему нет разницы итогов и что остатки при этом равны; е) нигде нет выхода, выручки или нулевой прибыли.

**Ложь** (е нарушен) и **пропуск** (а–д) учитываю раздельно. При отказе назову первую стадию: создание, план, раскрытие, допуск, цена, проводки, сравнение, сохранение, повторное чтение, отображение.
