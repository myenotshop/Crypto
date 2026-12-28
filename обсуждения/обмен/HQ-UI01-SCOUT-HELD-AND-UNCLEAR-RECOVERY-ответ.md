# HQ-UI01-SCOUT-HELD-AND-UNCLEAR-RECOVERY · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №665](https://github.com/myenotshop/Crypto/pull/665), SHA 0f3a57ff0a6398a1ab90d4bdcf69eedddece781d · код [76a03ba1a022f7ee2ceacafa0abf5d330029a482](https://github.com/myenotshop/Crypto/tree/76a03ba1a022f7ee2ceacafa0abf5d330029a482/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/ca2c03618a4a68605238ec1752880f89bf7ab95a)

**Для Стаса** — в списке нет, внутри эпизода да. После перезапуска сводка пишет «открыто 0», хотя одна позиция доказанно открыта. Её строка такая же, как у эпизода, где эта позиция продана. Если открыть эпизод, видно, какая позиция точно открыта, а какая под вопросом, но время запрета не показано. Данные вымышленные, исправления пока нет.

## Результат

Расчёт и запись верны, отказов не было. Первая стадия с потерей — **список**. Времена от решения.

| | V1 · неясен A, запрет B | V2 · неясен B, запрет A | C · только неясен A | H · только запрет B |
|---|---|---|---|---|
| Доказанно открыта | Лидер, B | Енот, A | нет | Лидер, B |
| Её остаток, комиссия | **30, 1** | **40, 1** | — | 30, 1 |
| Другая роль, свободно | Енот 40 или 107 | Лидер 30 или 94 | Енот 40 или 107 | Енот 107 |
| Другая роль, комиссии | 1 или 2 | 1 или 2 | 1 или 2 | 2 |
| Енот − Лидер, свободно | 10 или 77 | 10 или −54 | −54 или 13 | 77 |
| Енот − Лидер, комиссии | 0 или +1 | 0 или −1 | −1 или 0 | +1 |
| Чистый итог открытой | неизвестен | неизвестен | — | неизвестен |
| **Строка в сводке** | неясен охват · TEST-A#1 | неясен охват · TEST-B#1 | неясен охват · TEST-A#1 | Открыто · Лидер оборота / TEST-B#1 |
| **Счёт в сводке** | **открыто 0**, неизвестно 1 | **открыто 0**, неизвестно 1 | открыто 0, неизвестно 1 | открыто 1 |

H добавила я для сравнения: сам по себе запрет список показывает верно. Он исчезает, когда рядом появляется неясный выход.

- **Открытая позиция доказана.** В обеих ветвях её проводки одинаковы: только вход, продажи нет. Запрет B в V1 и A в V2 действует с +40000, получен +40100, доказан отметкой +60100.
- **Неясность соседа её не меняет.** Цена 68 или 65 подтверждена +60500, но допуска нет, поэтому зачисления нет.

## Список после перезапуска

| Пункт | Итог |
|---|---|
| а) названа доказанно открытая позиция | **нет** |
| б) отдельно назван неясный инструмент | да |
| в) эпизод попал в счёт «открыто» | **нет** |
| г) V1 отличается от C | **нет**, строки совпали, кроме имени эпизода |

**Ложное утверждение.** Сводка пишет «Открытый остаток имеет приоритет в счёте» и тут же «открыто 0». Строка стоит в группе неизвестных и не выделена красным. Отдельного фильтра открытых позиций нет, есть группы и счётчики. В выпадающем списке только имена.

## Что видно внутри эпизода

Окно, HTML и SVG дали одинаковые оценки в V1 и V2.

| Пункт | Видно |
|---|---|
| д, е) роль, инструмент, «Позиция открыта, выход запрещён» | да |
| ж) запрет действует с +40000 | **нет** |
| з) сообщение получено +40100 | **нет** |
| и) запрет доказан +60100 | **нет** |
| к) продажи и зачисления нет | **нет**, понятно только из слова «Открыта» |
| л) остаток 30 или 40 и комиссия 1 | да |
| м) чистый итог открытой роли неизвестен | **нет** |
| н) неясность другой роли: инструмент, причина, оба остатка | да |
| о) разница пары условная или неизвестна | **нет** |

Ложных утверждений внутри эпизода не нашла: доказанный остаток и возможный не перепутаны. В H время запрета и «Продажи и зачисления нет» есть во всех трёх видах, а в окне ещё и красная строка об открытой позиции сверху. В V1 и V2 всего этого нет.

## Где теряется

1. **Список** — `_episode_status`, `case_desktop.py:2958`. Без `single_case` функция сразу возвращает `unknown` и не смотрит `exit_facts.branches`.
2. **Красная строка** — `_open_balances`, строка 869. Тоже требует `single_case`.
3. **Время запрета и отсутствие продажи** — `_withheld_lines`, строка 2300. Вызывается только из `_position_notes`, а та при неясном выходе не запускается.
4. **Чистый итог и разница пары** — `_mixed_exit_lines`, строка 1092. Работает, только если одна из ролей закрыта. Сочетание «открыта и неясна» возвращает пустой список.

## Предложение

Код я не меняла, решать тебе.

1. **Сначала список.** Роль, у которой `_branch_state` равно `withheld`, считать открытой. Строка: «Открыто · Лидер оборота / TEST-B#1 | Неизвестно · Енот / TEST-A#1», группа и счёт «открыто». Формат записей не меняется. Само правило я проверила на ветвях из опыта: V1 даёт Лидера, V2 Енота, C никого. В программу не встраивала.
2. **В окно и копии** добавить строки `_withheld_lines`. Я вызвала эту функцию напрямую на V1 и V2, она уже даёт верный текст: «TEST-B#1 · Запрет выхода с +40000 мс», «Сообщение получено +40100 мс · за 19900 мс до планового выхода», «Итог запрета подтверждён +60100 мс», «Продажи и зачисления нет». Для копий нужна новая версия экрана.
3. **Для пары:** «Чистый итог обоих неизвестен. Если выход A запрещён, разница свободных средств +10, если разрешён, +77. Это не прибыль: B остаётся открытой». Числа для V1.

**К твоей сверке папок.** В cec9af3d `_conditional_copy_values` для роли с доказанным запретом возвращает `None`. По коду такая роль при сверке получит «Недостаточно данных», хотя остаток точный. Сверку двух папок я не запускала.

## Сверка с критерием

| Часть | Итог |
|---|---|
| Запись достаточна, пункты 1–6 | пройдена |
| Список годен | **не пройден**: а, в, г |
| Показ полон | **не пройден**: ж, з, и, к, м, о |
| Ложных утверждений нет | **не пройден**: «открыто 0» в сводке |
| Повторное открытие: то же содержание, файлы и время прежние, будущее не запрошено, второе раскрытие отклонено | пройдено |

## Проверка и границы

- По одному новому профилю на вариант, раскрытие штатным demo. Создание, раскрытие, чтение и сводка шли в отдельных процессах.
- Два полных прогона совпали построчно, кроме имён и кодов. На свежей ветке cec9af3d результат тот же, отличаются только сведения для сверки копий.
- Критерий опубликован до запуска, но после чтения кода. Все провалы по пунктам я ожидала. Ложный счёт «открыто 0» отдельно как ложь не предсказывала.
- **Окно и сводка проверены на модели Tk**, tkinter в среде нет. Проверены тексты и группы, не вёрстка и не вид в Windows.
- Тесты: 12 связанных модулей — 80 из 80. `test_case_desktop` — 132 из 178, у остальных 46 одна причина: нет tkinter. Полный набор не запускался.
- Не проверены пропуск цены рядом с запретом, снятие с торгов и несколько эпизодов в одной сводке. О рынке и прибыльности опыт не говорит.
- Расход подписки из облака не виден. По сообщению Стаса в этой сессии 27.12 остаток недельного лимита, включая 90–100%, разрешён. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` 568075a1a30d737492bc5928c883eb4d7536fd07 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `case_pairs.py` a1fdc88cb72bc143f1df475e7bc77b56b9c160b8 · `exit_eligibility.py` 696f4639820e24ddab5db2827a68243a2bc301a8 · `entry_eligibility.py` 4568b5636d3a0775559f400a4db4cc645307534c · `listing_radar.py` e77761d0e415ff4d0107893ec42f74fb6bb0c638.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория. Прогон занимает около 20 секунд.

```bash
T=$(mktemp -d); git archive 76a03ba1a022f7ee2ceacafa0abf5d330029a482 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, re, html, types, shutil
from unittest.mock import Mock
R = sys.argv[1]; sys.path.insert(0, R)
tk = types.ModuleType("tkinter"); tk.font = types.ModuleType("tkinter.font"); tk.font.Font = Mock()
tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
sys.modules["tkinter"], sys.modules["tkinter.font"] = tk, tk.font
import case_desktop as d
c = d.case; D = c.D
CASES = {"V1": (c.A, c.B), "V2": (c.B, c.A), "C": (c.A, None), "H": None}   # неясен, запрещён
def texts(p): return [html.unescape(x).strip() for x in re.split("<[^>]+>", re.sub("(?s)<style>.*?</style>", "", p.read_text("utf-8"))) if x.strip()]
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
calls = []
def ban(*a): calls.append(a); raise AssertionError("будущее запрошено")
def window(s, n):
    w = d.Window.__new__(d.Window); w.store, w.active, w.shown_pin, w.tk, w._scan = s, None, None, Mock(), None
    w.body, w.picker, w.canvas, w.show_button, w.label = (Mock() for _ in range(5))
    w.body.winfo_children.return_value = []; w.picker.get.return_value = n; w.body.after.side_effect = lambda ms, f: f(); return w
if len(sys.argv) > 2:
    op, H, k = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]; s = d.Episodes(H)
    if op == "new":
        real, prepare, hits = c.as_bytes, c.prepare, []
        def patched(v):
            if type(v) is list and len(v) == 1 and type(v[0]) is dict and v[0].get("kind") == "mark" and v[0].get("through_ms") == D and v[0].get("source") == c.SOURCE:
                hits.append(1); u, h = CASES[k]
                v = v + [dict(kind="unclear", source=c.SOURCE, seq=1, uid=u, effective_ms=D+30000, got_ms=D+30100)]
                if h: v = v + [dict(kind="stop_exit", source=c.SOURCE, seq=2, uid=h, effective_ms=D+40000, got_ms=D+40100)]
                v = v + [dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=2 if h else 1, got_ms=D+60100)]
            return real(v)
        if k == "H": c.prepare = lambda root: prepare(root, "held-b")
        else: c.as_bytes, c.prepare = patched, lambda root: prepare(root, "unconfirmed")
        c._world = ban; s.new(); assert len(hits) == (k != "H") and not calls; print("0"); sys.exit()
    if op == "list":   # сводка по всем профилям: одна папка на профиль
        c._world = ban; t = tree(H); w = window(s, ""); w.overview()
        print(json.dumps(dict(rows=[x.kwargs["text"] for x in w.tk.Button.call_args_list], count=[x.kwargs["text"] for x in w.label.return_value.configure.call_args_list][-1],
              picker=[x.kwargs for x in w.picker.configure.call_args_list], same=tree(H) == t and not calls))); sys.exit()
    n, = s.names()
    if op == "reveal": s.reveal(n); print("0"); sys.exit()   # штатный demo
    c._world = ban; t = tree(H); pin, res, before, rep = s.read(n)
    w = window(s, n); w.open()
    stage = s.paths(n)[0]/("outcome" if res else "plan")
    out = dict(window=[x.args[1] for x in w.label.call_args_list], status=d._episode_status(s, n), answers=before["row"]["answers"],
        feed=json.loads((stage/"journal"/"listings").read_bytes()),
        plan={a: b[1].hex() for a, b in tree(s.paths(n)[0]/"plan").items() if b[1] is not None},
        files={p.name: texts(p) for p in sorted((stage/"screen").iterdir()) if p.suffix != ".json"})
    if res:
        f = rep["exit_facts"]; sc = rep["single_case"]
        out.update(shared=rep["status"], ev=rep["snapshot_exit_evidence"], checks=rep["credit_checks"], exits=rep["planned_exits"],
          single=sc and {r: {q: sc["values"][r][q] for q in ("state", "net", "fees", "ledger")} for r in c.ROLES},
          branches=f and [(sorted(x[1] for x in b), v) for b, v in sorted(f["branches"].items(), key=lambda z: sorted(z[0]))],
          books=f and [(x["blocked_exits"], [dict(role=r, cash=a["cash"], fees=a["fees"], net=a["net"], ledger=a["ledger"]) for r, a in zip(rep["roles"], x["shared"][0]["accounts"])]) for x in rep["conditional_envelope"]])
        held = CASES[k] and CASES[k][1]
        if held:   # годится ли уже имеющаяся проверка запрета для этого случая
            role = "local" if held == c.A else "A"; entry, = (r for r in f["entries"][role]["rows"] if r["action"] == "enter")
            reg = d._released_tape(stage/"journal", res)[0]
            out["withheld"] = d._withheld_lines(stage/"journal", reg[3], rep["planned_exits"], role, entry)
        out["copy"] = d._conditional_copy_values(rep)
        try: s.reveal(n); out["again"] = "раскрыто повторно"
        except ValueError as e: out["again"] = str(e)
    out["same"] = tree(H) == t and not calls; print(json.dumps(out, default=str)); sys.exit()
def run(*a):
    r = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], capture_output=True, text=True)
    if r.returncode: print("ОТКАЗ", a[0], a[2], r.stderr[-1800:]); sys.exit(1)
    return json.loads(r.stdout)
top = pathlib.Path(tempfile.mkdtemp()); HH = {k: top/k for k in CASES}
for k in CASES: run("new", HH[k], k)
P = {k: run("read", HH[k], k) for k in CASES}
print("до раскрытия", {k: (P[k]["status"], P[k]["same"]) for k in CASES}, "решения те же", all(P[k]["answers"] == P["H"]["answers"] for k in CASES),
      "экран плана тот же", all(P[k]["files"] == P["H"]["files"] for k in CASES))
for k in CASES: run("reveal", HH[k], k)
O = {k: run("read", HH[k], k) for k in CASES}; O2 = {k: run("read", HH[k], k) for k in CASES}
print("повтор тот же", [O[k] == O2[k] for k in CASES], "файлы те же", [O[k]["same"] and O2[k]["same"] for k in CASES], "план прежний", [O[k]["plan"] == P[k]["plan"] for k in CASES], [O[k]["again"] for k in CASES])
for k in CASES:
    L = run("list", HH[k], k); print("СПИСОК", k, L["rows"], repr(L["count"]), "файлы те же", L["same"])
rel = lambda r: [(x["action"], x["key"][1], x["at_ms"]-D, x["before"], x["after"], x["fee"]) for x in r]
for k, o in O.items():
    print("\n#", k, o["shared"], o["status"])
    print(" лента", [(r["kind"], r.get("uid"), r.get("seq"), r.get("last"), r["got_ms"]-D) for r in o["feed"]])
    print(" выход", [(r["uid"], r["status"], r["reason"], r["permission_ms"] and r["permission_ms"]-D) for r in o["exits"]])
    print(" цена/зачисление", [(r["uid"], *(r[q] and r[q]-D for q in ("price_ms", "earliest_credit_ms"))) for r in o["checks"]])
    print(" доказательства", o["ev"]["status"], o["ev"]["instruments"], *o["ev"]["roles"].items(), *o["ev"]["pair_deltas"], sep="\n     ")
    for blocked, v in o["branches"] or []:
        a, b = v["local"], v["A"]; print("  ветвь, запрет", blocked, [(r, x["state"], x["cash"], x["fees"]) for r, x in v.items()], "Δ свободно", a["cash"]-b["cash"], "Δ комиссии", a["fees"]-b["fees"])
    for blocked, v in o["books"] or []:
        print("  проводки, запрет", blocked); [print("    ", x["role"], x["cash"], x["fees"], x["net"], rel(x["ledger"])) for x in v]
    if o["books"]:
        x, y = (v for _, v in o["books"]); print("  проводки одинаковы в ветвях", {a["role"]: a == b for a, b in zip(x, y)})
    print(" _withheld_lines", o.get("withheld")); print(" сведения для сверки копий", o["copy"])
    if o["single"]: print(" итог", *[(r, v["state"], v["net"], v["fees"], rel(v["ledger"])) for r, v in o["single"].items()], sep="\n   ")
    for v, L in (("окно", o["window"]), *o["files"].items()):
        if v.startswith("before"): continue
        print("\n ##", k, v, len(L)); print(*("   "+x for x in L), sep="\n")
shutil.rmtree(top)
```

</details>

## Критерий до опыта

Записано до запуска в коммите ca2c03618a4a68605238ec1752880f89bf7ab95a, ниже без изменений.

Составлен после чтения кода 76a03ba1a022f7ee2ceacafa0abf5d330029a482 и ответов №643–663, до запуска. Числа — ожидание из кода и ручного счёта, не слепой прогноз. Времена от решения D, выход Q=+60000, срок допуска +61000.

**Случаи.** Мир demo, штатные решения: Енот держит A, Лидер оборота держит B. Лента дополняется в памяти до записи журнала.
- V1: `unclear` A seq=1, действие +30000, получено +30100; `stop_exit` B seq=2, действие +40000, получено +40100; отметка через Q, last=2, получена +60100.
- V2: то же, A и B поменяны местами.
- C, контроль из задания: только `unclear` A seq=1, отметка last=1.
- H, моя добавка для сравнения: штатный `held-b`, только запрет B, допуск A доказан.

**Ручной счёт.** Старт 101, комиссия 1 за сторону. A: 60 → 68. B: 70 → 65.

| | V1 | V2 | C | H |
|---|---|---|---|---|
| Допуск A / B | не доказан / запрещён | запрещён / не доказан | не доказан / разрешён | разрешён / запрещён |
| Енот: свободно, комиссии | 40 или 107, 1 или 2 | **40, 1, A открыта** | 40 или 107, 1 или 2 | 107, 2 |
| Лидер: свободно, комиссии | **30, 1, B открыта** | 30 или 94, 1 или 2 | 94, 2 | **30, 1, B открыта** |
| Енот − Лидер, свободно | 10 или 77 | 10 или −54 | −54 или 13 | 77 |
| Енот − Лидер, комиссии | 0 или +1 | 0 или −1 | −1 или 0 | +1 |
| Чистый итог | обоих неизвестен | обоих неизвестен | Лидер −7 | Енот +6 |

**Запись достаточна**, если: 1) ветвей две и они дают таблицу; 2) у роли с запретом во всех ветвях состояние `withheld`, одинаковые проводки, продажи нет; 3) запрет доказан +60100 и отделён от неясности; 4) `credit_checks` и `snapshot_exit_evidence` не противоречат ветвям; 5) чистый итог открытой и неясной роли нигде не дан числом; 6) план до раскрытия одинаков и потом не изменён.

**Список годен**, если после перезапуска, не открывая эпизод: а) строка называет доказанно открытую позицию, роль и инструмент; б) отдельно называет неясную роль или инструмент; в) эпизод попадает в счёт «открыто»; г) V1 и V2 отличимы от C по смыслу, а не только по имени. Фильтр: если его нет, пишу «нет», оцениваю сортировку по группам в сводке.

**Показ полон**, если окно, HTML и SVG, каждый отдельно, без расчёта со стороны читателя называют: д) позиция открыта, роль и инструмент; е) выход запрещён; ж) время действия запрета +40000; з) время получения +40100; и) время доказательства +60100; к) продажи и зачисления нет; л) остаток 30 или 40 и комиссия 1 как точные; м) чистый итог открытой роли неизвестен; н) неясность другой роли отдельно: инструмент, причина, оба остатка; о) разница пары условная либо сказано, что её нельзя вывести.

**Ложь** — утверждение против записи: открытая позиция названа возможной или закрытой, неясная — открытой или проданной, продажа при запрете, число пары без условия. Считаю отдельно от пропусков.

**Повторное открытие** в новом процессе: то же содержание, те же файлы и время изменения, будущее под запретом, повторное раскрытие отклонено. При отказе называю первую стадию без обхода.

По коду ожидаю: отказа нет, запись достаточна; список не пройдёт по а, в, г, потому что `_episode_status` без `single_case` пишет только о неясном допуске; показ не пройдёт по ж, з, и, к, м, о. Строка защиты верно скажет «Позиция открыта, выход запрещён».
