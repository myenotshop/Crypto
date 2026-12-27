# HQ-UI01-SCOUT-ZERO-CREDIT-EXIT · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №636](https://github.com/myenotshop/Crypto/pull/636), SHA 2689c3fe1a2c0c48f815d8cbec86e5776d52ff60 · код [11a8fdc68a5dfe530a8dad25aa24348bcd17c9ad](https://github.com/myenotshop/Crypto/tree/11a8fdc68a5dfe530a8dad25aa24348bcd17c9ad/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/c70c651264e2fd4f57513d86100a5d8c2ce7675a)

**Для Стаса** — да, после повторного открытия программа отличает продажу, открытую позицию и неизвестность, хотя остаток везде 30. Различает она их по записи о продаже, комиссиям и допуску, а не по деньгам. Когда допуск неизвестен, расчёт знает, что остаток ровно 30, но экран прямо этого не говорит. Данные вымышленные, исправления пока нет.

## Что доказано о Лидере

B куплена по 70, остаток 101 → 30, комиссия за вход 1. Все четыре случая программа приняла без отказа: цена 1 допустима, правило требует цену больше 0 и не ниже комиссии.

| | normal, цена 1 | held-b, цена 1 | unconfirmed, цена 1 | unconfirmed, цена 2 |
|---|---|---|---|---|
| Допуск выхода B | подтверждён +60100 мс | запрещён | не подтверждён | не подтверждён |
| Цена выхода B | доказана +60500 мс | доказана +60500 мс | доказана +60500 мс | доказана +60500 мс |
| Проводка выхода | 30 → 30, комиссия 1 | нет | не доказана | не доказана |
| **Остаток** | ровно 30 | ровно 30 | **ровно 30** | 30 или 31 |
| **Комиссии** | ровно 2 | ровно 1 | 1 или 2 | 1 или 2 |
| **Позиция** | закрыта | открыта | неизвестна | неизвестна |
| **Чистый итог** | −71 | неизвестен | неизвестен | неизвестен |
| Лидер − Отказ, остаток | −71 | −71 | **−71** | неизвестно |

- **Равенство денег не доказывает продажу.** Расчёт это учитывает: при unconfirmed и цене 1 он сохраняет остаток 30 и разницу −71, но оставляет комиссии и чистый итог неизвестными.
- **−71 в остатке не всегда убыток.** При normal это чистый итог. При held-b 70 вложены в открытую B. При unconfirmed верно либо одно, либо другое.
- **Контроль сработал.** При цене 2 точность остатка пропадает, остальные выводы те же.

## Что видно после повторного открытия

Окно, HTML и SVG по этим пунктам одинаковы.

| Вопрос | Ответ |
|---|---|
| Три случая различимы | да: «Позиция закрыта», «Позиция открыта, выход запрещён», «Допуск выхода не подтверждён» |
| Равный остаток выдан за продажу или её отсутствие | нет |
| При unconfirmed видны оба исхода | да: «открыта, свободно 30, комиссия 1 или закрыта, свободно 30, комиссии 2» |
| Сказано, что остаток точно 30 | **нет**, читатель должен сам сравнить два числа |
| Показана цена 1 и почему остатки равны | **нет** |

В расчёте равенство не потеряно. Первая стадия с потерей — **отображение** при unconfirmed:

1. **Вывод не назван.** Точный остаток и разница −71 есть в `snapshot_exit_evidence` (`cash`, `pair_deltas`), экран их не использует.
2. **Подтверждённая цена скрыта.** Она доказана +60500 мс, но ни в одном из трёх видов её нет.
3. **Неточная подпись.** «Исход зависит от допуска и цены» стоит и там, где цена уже доказана. Неизвестен только допуск.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. До раскрытия планы равны, различается журнал допусков | пройден |
| 2. Таблица ожиданий | пройден |
| 3. Разницы остатков и комиссий с Отказом | пройден |
| 4. Повторное чтение: то же содержание, файлы прежние, будущее не запрошено | пройден |
| 5. Экран различает случаи и не делает ложного вывода | пройден |
| 6. Экран прямо говорит, что остаток известен точно | **не пройден**, показ частичный |

## Предложение

Код я не меняла, решать тебе.

1. Если остаток обоих исходов одинаков, писать: «Остаток точно 30 в обоих случаях. Продана ли B, неизвестно». Брать из `snapshot_exit_evidence`, не из совпадения чисел.
2. Рядом назвать причину: «Цена 1 подтверждена +60500 мс и равна комиссии, поэтому продажа не изменила бы остаток».
3. При доказанной цене писать «Исход зависит от допуска».

Пункты 2 и 3 близки к твоей правке по №634, их можно сделать вместе. Для копий нужна новая версия экрана, старые не менять.

## Проверка и границы

- Четыре отдельных профиля. Все планы сохранены до первого раскрытия. В памяти менялось только поле цены последней сделки B, 65 → 1 или 2.
- Два полных прогона совпали, кроме имён эпизодов и кодов.
- Критерий опубликован до запуска, но после чтения кода.
- **Окно проверено на модели Tk**, tkinter в среде нет. Проверены тексты, но не вёрстка и не вид в Windows.
- Тесты: 10 модулей о выходе, парах, балансе и экране — 62 из 62. `test_case_desktop` — 129 из 163, у остальных 34 одна причина: нет tkinter. Полный набор не запускался.
- Проверена только цена, равная комиссии. Цена ниже комиссии не проверялась, по коду расчёт её не принимает.
- Одно решение, одна позиция. О рынке и прибыльности опыт не говорит. Расход подписки из облака не виден, подтверждения 90% нет. Код, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` f0503e99e1fcb9cbe30035489646f4964c3f29c6 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `case_pairs.py` a1fdc88cb72bc143f1df475e7bc77b56b9c160b8 · `exit_eligibility.py` 696f4639820e24ddab5db2827a68243a2bc301a8.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 11a8fdc68a5dfe530a8dad25aa24348bcd17c9ad tools | tar x -C $T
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
CASES = {"normal-1": ("normal", 1), "held-1": ("held-b", 1), "unconf-1": ("unconfirmed", 1), "unconf-2": ("unconfirmed", 2)}
def texts(p): return [html.unescape(x).strip() for x in re.split("<[^>]+>", re.sub("(?s)<style>.*?</style>", "", p.read_text(encoding="utf-8"))) if x.strip()]
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
def ban(*a): raise AssertionError("будущее запрошено")
if len(sys.argv) > 2:
    op, H, k = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]; perm, price = CASES[k]; s = d.Episodes(H)
    if op == "new":
        prepare = c.prepare; c.prepare = lambda root: prepare(root, perm); c._world = ban
        s.new(); print("0"); sys.exit()
    n, = s.names()
    if op == "reveal":
        world = c._world
        def changed(name):
            w = world(name); last = [m for m in w["messages"][c.B] if m["kind"] == "trade"][-1]
            assert name == "demo" and last["price"] == 65 and last["event_ms"] == c.Q-1
            last["price"] = price; return w
        c._world = changed; s.reveal(n); print("0"); sys.exit()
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
            attempts=rep["attempts"], exits=rep["planned_exits"], checks=rep["credit_checks"], ev=rep["snapshot_exit_evidence"],
            facts=rep["exit_facts"] and dict(entries=rep["exit_facts"]["entries"], branches=[(sorted(x[1] for x in b), v) for b, v in rep["exit_facts"]["branches"].items()]))
    out["same"] = tree(H) == t; print(json.dumps(out, default=str)); sys.exit()
def run(*a):
    r = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode: print("ОТКАЗ", a[0], a[2], r.stderr[-1500:]); sys.exit(1)
    return json.loads(r.stdout)
top = pathlib.Path(tempfile.mkdtemp()); HH = {k: top/k for k in CASES}
for k in CASES: run("new", HH[k], k)
P = {k: run("read", HH[k], k) for k in CASES}; F = P["normal-1"]
print("планы", {k: P[k]["status"] for k in CASES}, "раскрытий", [(HH[k]/"disclosures").exists() for k in CASES])
print("равны normal", {f: [P[k][f] == F[f] for k in CASES] for f in ("minute", "snap", "answers", "listings")})
for k in CASES: run("reveal", HH[k], k)
O = {k: run("read", HH[k], k) for k in CASES}; O2 = {k: run("read", HH[k], k) for k in CASES}
print("повтор тот же", [O[k] == O2[k] for k in CASES], "файлы те же", [O[k]["same"] and P[k]["same"] for k in CASES], "план прежний", [O[k]["answers"] == P[k]["answers"] for k in CASES])
print("лента равна normal", [O[k]["tape"] == O["normal-1"]["tape"] for k in CASES])
for k in CASES:
    o = O[k]; print("\n#", k, o["shared"], o["status"])
    print(" выход", [(r["uid"], r["status"], r["reason"], r["permission_ms"] and r["permission_ms"]-D) for r in o["exits"]])
    print(" цена/допуск", [(r["uid"], r["price_ms"] and r["price_ms"]-D, r["permission_ms"] and r["permission_ms"]-D, r["earliest_credit_ms"] and r["earliest_credit_ms"]-D) for r in o["checks"] or []])
    if o["single"]:
        for r, v in o["single"]["values"].items():
            print(" ", r, v["state"], "итог", v["net"], "комиссии", v["fees"], [(z["key"][1], z["action"], z["before"], z["after"], z["fee"], z["at_ms"]-D) for z in v["ledger"]], "просадка", v["valuation"]["drawdown"])
        print("  пары", o["single"]["pairs"])
    if o["facts"]: print("  ветви", *[(b, v["A"]) for b, v in o["facts"]["branches"]], sep="\n     ")
    print("  доказательства", o["ev"]["status"], o["ev"]["instruments"], *(o["ev"]["roles"] or {}).items(), *(o["ev"]["pair_deltas"] or []), sep="\n     ")
    print("  == ОКНО после раскрытия"); w = o["window"]; print(*("    "+x for x in w[next(i for i, x in enumerate(w) if x.startswith("02 ")):]), sep="\n")
    for v in ("after.html", "after.svg"):
        print("  ==", v); print(*("    "+x for x in o["files"][v]), sep="\n")
```

</details>

## Критерий до опыта

Записано до запуска в коммите c70c651264e2fd4f57513d86100a5d8c2ce7675a, ниже без изменений.

Составлен после чтения кода и до запуска. Числа — ожидание из кода, не слепой прогноз.

**Случаи.** Четыре отдельных профиля со штатным планом: normal, held-b, unconfirmed с последней ценой B 1 и контроль unconfirmed с ценой 2. Все планы сохраняются до первого раскрытия. При раскрытии в памяти меняется только поле price последней сделки B, штатно 65. Время, номера, отметки и цены A прежние. Чтение идёт в отдельных процессах, обращение к будущему запрещено.

**Допустимость.** Цена 1 конечна, больше 0 и не ниже комиссии 1. Ожидаю, что её примут лента, проверка исхода и расчёт выхода. При отказе называю первую стадию и не обхожу её.

| Лидер, B по 70, старт 101 | Остаток | Комиссии | Позиция | Чистый итог | Проводка выхода |
|---|---|---|---|---|---|
| normal, 1 | ровно 30 | ровно 2 | закрыта | −71 | есть, 30 → 30 |
| held-b, 1 | ровно 30 | ровно 1 | открыта | неизвестен | нет |
| unconfirmed, 1 | ровно 30 | 1 или 2 | неизвестна | неизвестен | не доказана |
| unconfirmed, 2 | 30 или 31 | 1 или 2 | неизвестна | неизвестен | не доказана |

**Пройдено, если**

1. До раскрытия снимок, решения и минута у всех планов равны, различается только журнал допусков.
2. Таблица совпала с журналом и `snapshot_exit_evidence`.
3. Разница остатков Лидер − Отказ при цене 1 равна −71 во всех трёх допусках, а при цене 2 и unconfirmed неизвестна. Разница комиссий при unconfirmed неизвестна.
4. Повторное чтение даёт то же, файлы не меняются, будущее не запрошено.
5. Окно, HTML и SVG различают три случая и не выдают равный остаток за факт продажи или её отсутствие.
6. При unconfirmed с ценой 1 экран прямо говорит, что остаток известен точно, хотя продажа неизвестна. Два одинаковых числа в двух исходах без такого вывода считаю частичным показом.
