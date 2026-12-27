# HQ-UI01-SCOUT-CLOSED-CREDIT-COPY · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №696](https://github.com/myenotshop/Crypto/pull/696), SHA d050e22b8419c9187c3f5ef06a0fe72d70ee10fe · код [2e210c3a0bb049cdd00a83130737b8f521c3ac06](https://github.com/myenotshop/Crypto/tree/2e210c3a0bb049cdd00a83130737b8f521c3ac06/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/d58ab566a78506cc00ef4450d640e7843047e084)

**Для Стаса** — нет, в сверке копий этого не видно. В одной копии выручка стала доступна через 60,5 секунды после решения, в другой через 62. Сверка сообщает, что записи различаются, но не говорит чем, и пишет, что показанные итоги совпадают. Время правильно сохранено в каждой записи и видно, если открыть её отдельно. Данные вымышленные, исправления пока нет.

## Что в записях

P1 — demo. P2 — та же лента, где отметка полноты B получена в +62000 мс вместо +60500. Вариант принят, это единственное отличие лент. Обе продажи подтверждены, запрета нет.

| Лидер оборота, TEST-B#1 | P1 | P2 |
|---|---|---|
| Цена сделки, событие, получение | 65, +59999, +60000 мс | то же |
| Допуск выхода | +60100 мс | то же |
| **Цена доказана** | **+60500 мс** | **+62000 мс** |
| **Зачислено по бумажному журналу** | **+60500 мс** | **+62000 мс** |
| Свободно до и сразу после проводки | 30 → 94 | 30 → 94 |
| Чистый итог, комиссии, просадка | −7, 2, 9 | то же |

От +60500 до +62000 мс у Лидера свободно 94 в P1 и 30 в P2, разница 64. В его счёте отличаются только время продажи и время доказательства цены в последнем узле оценки. Счета Енота (+6, 40 → 107 в +60500 мс) и Полного отказа одинаковы полностью.

## Что показывает сверка

| Пара, в обе стороны | Статус | Разница во времени |
|---|---|---|
| P1 и P2 | conflict, коды на верных сторонах | **не показана** |
| P1 и K, отдельное раскрытие demo | match | ложной разницы нет |
| P1 и S, файловая копия P1 | match | ложной разницы нет |

Полный текст конфликта, при обмене сторон меняются только коды:

> Один план, разные исходы. Сохраните обе копии.
> Показанные итоги и границы просадки карточек совпадают. Записи исхода различаются.
> Текущий исход · <64 знака>
> Во второй папке · <64 знака>

**Где теряется.** `_copy_value` (`case_desktop.py:2909`) собирает для сравнения только итог, просадку и состояние. Поэтому `_copy_differences` (строка 3054) считает закрытые карточки одинаковыми. Сама фраза про итоги и просадку верна, но карточки различаются строками «Зачислено» и «Цена подтверждена».

Для случая, когда единого итога нет, `_copy_role_value` уже выводит время цены и зачисления. Пробел относится к двум полностью закрытым исходам.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. Один план, одно изменённое поле, коды исходов | пройден |
| 2. Продажи подтверждены, итог и просадка одинаковы | пройден |
| 3. Время 60500 и 62000, остаток 30 → 94, Енот без отличий | пройден |
| 4. Статусы и полные коды | пройден |
| 5. Сверка называет Лидера и время каждой стороны | **не пройден** |
| 6. Времена меняются местами, Енот и Отказ не названы | лишние участники не названы, времён в тексте нет |
| 7. Файлы прежние, будущее не запрошено, повтор отклонён | пройден |

## Предложение

Код не меняла, решать тебе. Когда у участника в обеих копиях закрыта одна и та же позиция, сравнивать ещё время строки продажи и время доказательства цены. При различии выводить:

> Лидер оборота · TEST-B#1 · продажа подтверждена
> Текущая · цена 65 подтверждена +60500 мс · зачисление +60500 мс · свободно 30 → 94
> Вторая · цена 65 подтверждена +62000 мс · зачисление +62000 мс · свободно 30 → 94

- Время зачисления брать из строки продажи журнала. Время цены показывать отдельно: если допуск пришёл позже цены, они не равны.
- Для проверки исправления подойдут P1–P2 в обе стороны и P1–K.

## Проверка и границы

- Каждое чтение и каждая сверка шли отдельным процессом с запретом обращения к будущему. Файлы сравнены по составу, содержимому и времени изменения. Сценарий прошёл дважды, выводы те же.
- **Окно проверено на модели Tk**, tkinter в среде нет. Текст окна и функции совпал, возврат к записи работает. Вёрстка и вид в Windows не проверены.
- Тесты: 8 связанных модулей — 46 из 46. `test_case_desktop` — 139 из 189, остальные 50 не выполнились из-за отсутствия tkinter. Полный набор не запускался.
- Критерий опубликован до запуска, но после чтения кода. Провал пункта 5 я ожидала.
- Не проверены: разное время допуска при одинаковой цене, задержка у Енота, одновременное различие итога и времени. О рынке и прибыльности опыт не говорит.
- Расход подписки из облака не виден, признаков 90% нет. Код продукта и main не тронуты. Не сливать.

Git-объекты: `case_desktop.py` 258f83c47cf41577103adef90261345bc19be62a · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `case_pairs.py` a1fdc88cb72bc143f1df475e7bc77b56b9c160b8 · `listing_radar.py` e77761d0e415ff4d0107893ec42f74fb6bb0c638.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 2e210c3a0bb049cdd00a83130737b8f521c3ac06 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, shutil, types
from unittest.mock import Mock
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
    if op == "new": c._world = ban; s.new(); print("0"); sys.exit()
    n, = s.names()
    if op == "reveal":
        world = c._world
        def changed(name):
            assert name == "demo"
            w = world(name); mark = w["messages"][c.B][-1]
            assert mark["kind"] == "mark" and mark["received_ms"] == D+60500
            mark["received_ms"] = D+int(x); return w
        c._world = changed; s.reveal(n); print("0"); sys.exit()
    c._world = ban; t = tree(H)
    if op == "read":
        pin, res, before, rep = s.read(n); out = dict(pin=pin, res=res)
        if res:
            J = s.sessions/n/"outcome"/"journal"
            out.update(status=rep["status"], checks=rep["credit_checks"], values=rep["single_case"]["values"],
                tape=json.loads((J/"trial"/"outcome.json").read_bytes())["future"]["messages"],
                cards=[x[:3] for x in d.content(before, rep)[2]], window=said(window(s, n)))
            try: s.reveal(n); out["again"] = "раскрыто повторно"
            except ValueError as e: out["again"] = type(e).__name__+" "+str(e)
        out["same"] = tree(H) == t and not calls
    else:
        O = pathlib.Path(x); t2 = tree(O); o = d.Episodes(O)
        out = dict(direct=d._compare_episode(s, o, n)); w = window(s, n)
        key = s.read(n)[:2]; w.label.reset_mock()
        tk.filedialog.askdirectory = lambda **k: str(O.resolve())
        w.compare_copy(n, *key); out["window"] = said(w)
        w.open(); out["reopened"] = w.active == n
        out["same"] = tree(H) == t and tree(O) == t2 and not calls
    print(json.dumps(out, default=str)); sys.exit()
def run(*a):
    r = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], capture_output=True, text=True)
    if r.returncode: print("ОТКАЗ", a[0], a[2], r.stderr[-1800:]); sys.exit(1)
    return json.loads(r.stdout)
top = pathlib.Path(tempfile.mkdtemp()); H = {k: top/k for k in ("P0", "P1", "P2", "K", "S")}
run("new", H["P0"], "-"); p0 = run("read", H["P0"], "-"); print("до раскрытия исход", p0["res"])
for k, x in (("P1", 60500), ("P2", 62000), ("K", 60500)): shutil.copytree(H["P0"], H[k]); run("reveal", H[k], x)
shutil.copytree(H["P1"], H["S"])
O = {k: run("read", H[k], "-") for k in ("P1", "P2", "K", "S")}
old = tree(H["P0"])
print("план тот же", {k: (o["pin"] == p0["pin"], all(tree(H[k])[p][1] == v[1] for p, v in old.items())) for k, o in O.items()})
print("исход как у P1", {k: o["res"] == O["P1"]["res"] for k, o in O.items()})
print("файлы те же", {k: o["same"] for k, o in O.items()}, "повтор", {k: o["again"] for k, o in O.items()})
def diff(a, b, at=()):
    if isinstance(a, dict) and isinstance(b, dict): return [x for k in sorted(a.keys()|b.keys()) for x in diff(a.get(k), b.get(k), at+(k,))]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b): return [x for i, (u, v) in enumerate(zip(a, b)) for x in diff(u, v, at+(i,))]
    return [] if a == b else [("/".join(map(str, at)), a, b)]
print("D", D, "лента P1/P2", diff(O["P1"]["tape"], O["P2"]["tape"]))
print("credit_checks P1/P2", diff(O["P1"]["checks"], O["P2"]["checks"]))
for r in ("local", "A", "B"): print("счёт", r, *diff(O["P1"]["values"][r], O["P2"]["values"][r]) or ["без отличий"], sep="\n   ")
for k in ("P1", "P2"):
    o = O[k]; print("\n#", k, o["status"], [(r["uid"], r["price_ms"]-D, r["permission_ms"]-D, r["earliest_credit_ms"]-D) for r in o["checks"]])
    for r in ("local", "A", "B"):
        v = o["values"][r]; print("  ", r, v["state"], "net", v["net"], "fees", v["fees"], {q: v["valuation"]["drawdown"][q] for q in ("exact","lower","upper")})
        for l in v["ledger"]: print("      ", l["action"], l["key"][1], l["at_ms"]-D, "до", l["before"], "после", l["after"], "комиссия", l["fee"])
    print("  карточка Лидера", o["cards"][1])
print()
for a, b in (("P1","P2"),("P2","P1"),("P1","K"),("K","P1"),("P1","S"),("S","P1")):
    r = run("compare", H[a], H[b]); st, m = r["direct"]
    print(f"== {a} → {b}", st, "файлы/будущее", r["same"], "окно=функция", r["window"][1] == m, "вернулись", r["reopened"],
          "стороны", m.endswith(f"Текущий исход · {O[a]['res']}\nВо второй папке · {O[b]['res']}"), "\n  "+m.replace("\n","\n  "))
shutil.rmtree(top)
```

</details>

## Критерий до опыта

Записано до запуска в коммите d58ab566a78506cc00ef4450d640e7843047e084, ниже без изменений.

Составлен после чтения кода и до запуска. Ожидания взяты из кода, это не слепой прогноз.

**Копии.** Один штатный план normal, не раскрытый. Полные копии профиля раскрываются отдельно: P1 — demo, P2 — demo, где у последней отметки ленты B получение +62000 мс вместо +60500 (в памяти, до раскрытия). K — отдельное раскрытие demo, S — файловая копия P1 после раскрытия. Чтение и сверка идут отдельными процессами, обращение к будущему запрещено.

**Пройдено, если**

1. План у всех копий одинаков. Лента P1 и P2 отличается ровно одним полем. Код исхода P2 другой, у K и S тот же, что у P1.
2. В P1 и P2 позиции Енота (A) и Лидера (B) закрыты, продажи подтверждены, запрета нет. Цена B, событие, получение самой сделки, допуск, комиссии, чистый итог и просадка Лидера одинаковы.
3. У Лидера цена доказана и деньги зачислены в +60500 мс в P1 и в +62000 мс в P2. Свободный остаток до и после проводки 30 и 94 в обеих. Время зачисления взято из строки продажи бумажного журнала и совпадает с credit_checks. Записи Енота одинаковы.
4. P1–P2 в обе стороны дают conflict с полными кодами на верных сторонах. P1–K и P1–S в обе стороны дают match без сведений о разнице.
5. **Главный пункт.** Текст самой сверки P1–P2 называет Лидера и для каждой стороны время зачисления. Одни коды, общая фраза о различии записей или открытие копий по очереди не засчитываются.
6. При обмене сторон времена меняются местами. Енот и Полный отказ среди различий не названы.
7. Чтение и сверка не меняют файлы и не запрашивают будущее. Повторное раскрытие отклоняется.

Если вариант отклонён, называю первую стадию и причину, не обхожу. По коду ожидаю провал пункта 5: `_copy_value` сравнивает итог, просадку и состояние без времени.
