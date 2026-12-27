# HQ-UI01-SCOUT-UNCERTAIN-COPY-CASH · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №639](https://github.com/myenotshop/Crypto/pull/639), SHA 012e6b06fe582ad94571b68e5a23a419b498fdd8 · код [a280bd0e9953c93885a830876b9e75589e175ce6](https://github.com/myenotshop/Crypto/tree/a280bd0e9953c93885a830876b9e75589e175ce6/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/4a8cfe85e921a25b7004759b6f8aedcd5aa802ca)

**Для Стаса** — нет, в самой сверке этого не видно. Программа верно говорит, что исходы двух копий разные, и просит сохранить обе. Но она не показывает, что в одной копии остаток точно 30, а в другой он может быть 30 или 31. Сами записи эти сведения содержат. Данные вымышленные, исправления пока нет.

## Что знает запись и что показывает сверка

Различается только Лидер оборота: B куплена по 70, после входа свободно 30.

| Копия | Остаток Лидера | Цена выхода B | Лидер − Отказ, остаток |
|---|---|---|---|
| P1 · demo, цена 1 | **ровно 30** | доказана +60500 мс, 1 | −71 |
| P2 · demo, цена 2 | **30 или 31** | доказана +60500 мс, 2 | неизвестно |
| PG · gap-b | **не ниже 30**, верх неизвестен | не доказана | неизвестно |

Во всех трёх допуск выхода не подтверждён, комиссии Лидера 1 или 2, чистый итог неизвестен. У Енота всюду 40 или 107, у Отказа 101.

| Сверка, в обе стороны | Статус | Участник | Остаток | Цена | Сторона |
|---|---|---|---|---|---|
| P1 и P2 | conflict | не назван | нет | нет | только у кодов исхода |
| P1 и PG | conflict | не назван | нет | нет | только у кодов исхода |
| P1 и точная копия K | match | — | — | — | — |

Текст обоих конфликтов одинаков, меняются только коды:

> Один план, разные исходы. Сохраните обе копии.
> Недостаточно данных для сравнения карточек.
> Текущий исход · <64 знака>
> Во второй папке · <64 знака>

Поэтому по сверке нельзя отличить другую доказанную цену от отсутствия цены.

## Где теряются сведения

Чтение и проверка обеих записей проходят. Первая стадия с потерей — `_copy_differences`, `case_desktop.py:2501`: если хотя бы у одной записи нет `single_case`, функция сразу возвращает общую фразу. При неподтверждённом допуске `single_case` нет у всех трёх копий. При этом в уже прочитанном отчёте есть `snapshot_exit_evidence` с нужными границами остатка.

Обходной путь для человека: открыть копии по очереди. Там видны «30 или 30», «30 или 31» и «Цена выхода не подтверждена. Свободно от 30». Критерий это не засчитывает, вопрос был о самой сверке.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. План один, коды исходов P1, P2, PG разные, у K как у P1 | пройден |
| 2. Таблица остатка и цены подтверждена записями | пройден |
| 3. Статусы, полные коды и их стороны | пройден |
| 4. Файлы прежние, будущее не запрошено, повтор отклонён, победителя нет | пройден |
| 5. В сверке видны участник, остаток и цена каждой стороны | **не пройден** |
| 6. При обмене сторон меняются и сведения | коды меняются, сведений об остатке и цене нет |

## Предложение

Код я не меняла, решать тебе. Когда план один, а `single_case` нет хотя бы у одной стороны, сравнивать участников по `snapshot_exit_evidence` и выводить только различия. Пример для P1 и P2:

> Лидер оборота · TEST-B#1
> Текущая · свободно точно 30 · цена выхода 1 подтверждена · допуск неизвестен
> Вторая · свободно 30 или 31 · цена выхода 2 подтверждена · допуск неизвестен

- Для PG: «свободно не ниже 30, точно неизвестно · цена выхода не подтверждена».
- «30 или 31» выводить из ветвей `exit_facts`. Границы `cash_min` и `cash_max` сами по себе не означают, что возможны все значения между ними: у Енота это 40 или 107.
- Точный остаток не называть итогом или доказанной продажей.
- Когда таких сведений нет, оставить нынешнюю фразу. Коды и отказ выбирать верную копию сохранить.

## Проверка и границы

- Все копии сделаны из одного нераскрытого профиля. При раскрытии менялся только ответ будущего в памяти. P1 и P2 различаются одним полем цены, в PG нет последней сделки B и её отметки.
- Каждое чтение и каждая сверка шли отдельным процессом с запретом обращения к будущему. Файлы сравнены по составу, содержимому и времени изменения.
- Сценарий прошёл три раза, выводы те же. В первых двух прогонах моя проверка файлов плана ошибочно захватывала новый файл исхода и дала False. Я исправила фильтр, в третьем прогоне план и все прежние файлы совпали побайтно. Критерий не менялся.
- **Окно проверено на модели Tk**, tkinter в среде нет. Тексты окна и функции совпали. Вёрстка и вид в Windows не проверены.
- Тесты: 7 модулей о выходе, парах и балансе — 44 из 44. `test_case_desktop` — 129 из 165, у остальных 36 одна причина: нет tkinter. Полный набор не запускался.
- Критерий опубликован до запуска, но после чтения кода, провал пункта 5 я ожидала.
- Не проверены копии с разным видом допуска, например подтверждённый против неподтверждённого. О рынке и прибыльности опыт не говорит. Расход подписки из облака не виден, подтверждения 90% нет. Код, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` e220fa38acb167424b3f020bc5ab60459e9a0db5 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `case_pairs.py` a1fdc88cb72bc143f1df475e7bc77b56b9c160b8 · `exit_eligibility.py` 696f4639820e24ddab5db2827a68243a2bc301a8.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive a280bd0e9953c93885a830876b9e75589e175ce6 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, shutil, types
from unittest.mock import Mock, patch
R = sys.argv[1]; sys.path.insert(0, R)
tk = types.ModuleType("tkinter"); tk.font = types.ModuleType("tkinter.font"); tk.filedialog = types.ModuleType("tkinter.filedialog")
tk.font.Font = Mock(); tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
for m in ("", ".font", ".filedialog"): sys.modules["tkinter"+m] = eval("tk"+m)
import case_desktop as d
c = d.case; D = c.D
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
calls = []
def ban(*a): calls.append(a); raise AssertionError("будущее запрошено")
def window(s, n):
    w = d.Window.__new__(d.Window); w.store, w.active, w.tk = s, None, Mock()
    w.body, w.picker, w.canvas, w.show_button, w.label = Mock(), Mock(), Mock(), Mock(), Mock()
    w.body.winfo_children.return_value = []; w.picker.get.return_value = n; w.open(); return w
def said(w): return [x.args[1] for x in w.label.call_args_list]
if len(sys.argv) > 2:
    op, H, x = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]; s = d.Episodes(H)
    if op == "new":
        prepare = c.prepare; c.prepare = lambda root: prepare(root, "unconfirmed"); c._world = ban
        s.new(); print("0"); sys.exit()
    n, = s.names()
    if op == "reveal":
        world = c._world
        def changed(name):
            assert name == "demo"
            if x == "gap-b": return world(x)
            w = world(name); last = [m for m in w["messages"][c.B] if m["kind"] == "trade"][-1]
            assert last["price"] == 65 and last["event_ms"] == c.Q-1
            last["price"] = int(x); return w
        c._world = changed; s.reveal(n); print("0"); sys.exit()
    c._world = ban; t = tree(H)
    if op == "read":
        pin, res, before, rep = s.read(n); out = dict(name=n, pin=pin, res=res, window=said(window(s, n)), status=d._episode_status(s, n))
        if res:
            ev = rep["snapshot_exit_evidence"]
            J = s.sessions/n/"outcome"/"journal"
            out.update(shared=rep["status"], single=rep["single_case"], ev=ev, checks=rep["credit_checks"],
                tape=json.loads((J/"trial"/"outcome.json").read_bytes())["future"]["messages"],
                branches=[(sorted(k[1] for k in b), v["A"], v["local"]) for b, v in rep["exit_facts"]["branches"].items()])
            try: s.reveal(n); out["again"] = "раскрыто повторно"
            except ValueError as e: out["again"] = str(e)
        out["same"] = tree(H) == t and not calls
    else:
        O = pathlib.Path(x); t2 = tree(O); o = d.Episodes(O)
        out = dict(direct=d._compare_episode(s, o, n))
        w = window(s, n); pin, res = s.read(n)[:2]; w.label.reset_mock()
        tk.filedialog.askdirectory = lambda **k: str(O.resolve())
        w.compare_copy(n, pin, res); out["window"] = said(w)
        out["same"] = tree(H) == t and tree(O) == t2 and not calls
    print(json.dumps(out, default=str)); sys.exit()
def run(*a):
    r = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode: print("ОТКАЗ", a[0], a[2], r.stderr[-1800:]); sys.exit(1)
    return json.loads(r.stdout)
top = pathlib.Path(tempfile.mkdtemp()); H = {k: top/k for k in ("P0", "P1", "P2", "PG", "K")}
run("new", H["P0"], "-"); p0 = run("read", H["P0"], "-"); print("до раскрытия", p0["status"], p0["res"])
for k, x in (("P1", "1"), ("P2", "2"), ("PG", "gap-b")): shutil.copytree(H["P0"], H[k]); run("reveal", H[k], x)
shutil.copytree(H["P1"], H["K"])
O = {k: run("read", H[k], "-") for k in ("P1", "P2", "PG", "K")}
plan = lambda k: {p: v[1] for p, v in tree(H[k]).items() if "plan" in pathlib.Path(p).parts}
print("план тот же", {k: (o["pin"] == p0["pin"], o["name"] == p0["name"], plan(k) == plan("P0")) for k, o in O.items()}, p0["pin"])
print("новые пути после раскрытия", sorted({"/".join(q for q in pathlib.Path(p).parts[:4] if q != p0["name"]) for p in set(tree(H["P1"]))-set(tree(H["P0"]))}), "изменены прежние", [p for p, v in tree(H["P0"]).items() if v[1] != tree(H["P1"])[p][1]])
print("коды", {k: o["res"] for k, o in O.items()})
print("чтение без изменений", {k: o["same"] for k, o in O.items()}, "повтор", {k: o["again"] for k, o in O.items()})
diff = lambda a, b: {s: [(x, y) for x, y in zip(a[s], b[s]) if x != y] or len(a[s])-len(b[s]) for s in a if a[s] != b[s]}
for k in ("P2", "PG"): print("лента P1 против", k, diff(O["P1"]["tape"], O[k]["tape"]))
for k in ("P1", "P2", "PG"):
    o = O[k]; print("\n#", k, o["shared"], "single_case", o["single"], o["status"])
    print(" цена/допуск", [(r["uid"], r["price_ms"] and r["price_ms"]-D, r["permission_ms"]) for r in o["checks"] or []])
    print(" доказательства", o["ev"]["status"], o["ev"]["instruments"], *(o["ev"]["roles"] or {}).items(), *(o["ev"]["pair_deltas"] or []), sep="\n   ")
    print(" ветви", *o["branches"], sep="\n   ")
    w = o["window"]; print(" окно", *w[next(i for i, x in enumerate(w) if x.startswith("02 ")):], sep="\n   ")
print()
for a, b in (("P1","P2"),("P2","P1"),("P1","PG"),("PG","P1"),("P1","K"),("K","P1")):
    r = run("compare", H[a], H[b]); st, m = r["direct"]
    print(f"== {a} → {b}", st, "файлы те же, будущее не запрошено", r["same"], "окно = функция", r["window"][1] == m)
    print("  стороны", m.endswith(f"Текущий исход · {O[a]['res']}\nВо второй папке · {O[b]['res']}"))
    print("  "+"\n  ".join(r["window"]))
shutil.rmtree(top)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 4a8cfe85e921a25b7004759b6f8aedcd5aa802ca, ниже без изменений.

Составлен после чтения кода и до запуска. Ожидания взяты из кода, это не слепой прогноз.

**Копии.** Один план unconfirmed, созданный штатно и не раскрытый. Три полные копии профиля раскрываются отдельно: P1 — demo с последней ценой B 1, P2 — demo с ценой 2, PG — gap-b. Меняется только ответ будущего в памяти. K — точная копия P1 после раскрытия. Чтение и сверка идут в отдельных процессах, обращение к будущему запрещено.

**Что известно о Лидере в самой записи (ожидание).** B куплена по 70, после входа свободно 30.

| Копия | Остаток | Цена выхода B |
|---|---|---|
| P1 | ровно 30 | доказана, 1 |
| P2 | 30 или 31 | доказана, 2 |
| PG | не ниже 30, точно неизвестен | не доказана |

Факты Енота (вход A) и Отказа во всех копиях одинаковы.

**Пройдено, если**

1. Полный код плана и файлы плана у всех копий одинаковы. Коды исходов P1, P2, PG разные, у K тот же, что у P1.
2. Таблица подтверждена чтением записей.
3. P1–P2 и P1–PG в обоих направлениях дают conflict с двумя полными кодами на правильных сторонах. P1–K в обоих направлениях даёт match.
4. Сверка не меняет файлы (содержимое, состав, время изменения), не запрашивает будущее, повторное раскрытие отклоняется, ни одна копия не названа верной.
5. **Главный пункт.** В тексте самой сверки назван участник (Лидер) и для каждой стороны сказано, что остаток точно 30, возможен 30 или 31, либо точно неизвестен, и доказана ли цена выхода. Общие слова о нехватке данных или только коды — не пройдено. Открытие двух записей по очереди не засчитывается.
6. При обмене сторон меняются местами и сведения сторон.

При блокировке называю первую стадию и не обхожу её. По коду ожидаю, что пункт 5 не пройден: без итоговых карточек сверка пишет общую фразу.
