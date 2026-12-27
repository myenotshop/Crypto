# HQ-UI01-SCOUT-INCOMPLETE-THIRD-M1 · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №597](https://github.com/myenotshop/Crypto/pull/597), SHA 965b8bd8a71667f101fb88038357f0971248c010 · код [013871929f91a4df751c56ccd57dc8608582c87a](https://github.com/myenotshop/Crypto/tree/013871929f91a4df751c56ccd57dc8608582c87a/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/253c9c8cf5c77a429c0d70bf2de434b7e3ba102c)

**Для Стаса** — нет, за отсеянную третью монету «Разведчик» не принимает. Если её сделка не успела к отбору, план не создаётся. Но причина теряется: после перезапуска в списке остаётся только «неполная запись», как после обрыва программы. Какой монете чего не хватило, узнать нельзя. Данные вымышленные, исправления нет.

## Результат

Времена от конца минуты M1, отбор в +1000. Сдвигалась или убиралась только сделка №4 C.

| | контроль, −14970 | +1000 | +1001 | сделки нет |
|---|---|---|---|---|
| C в отборе | отсеяна, оборот 98 | отсеяна, оборот 98 | не определена, `missing_trades` | не определена, `missing_trades` |
| Обороты A и B | 230 и 287 | 230 и 287 | 230 и 287 | 230 и 287 |
| План | создан | создан | **нет** | **нет** |
| Окно при создании | план | план | «Создание не подтверждено» | «Создание не подтверждено» |
| Список после перезапуска | «План · исход скрыт» | то же | «Не проверено · неполная запись · остаток возможен» | то же |
| Открытие после перезапуска | план | план | «Неполная запись. Результат скрыт» | то же |
| Доказательство в профиле | минута и план | минута и план | **ничего** | **ничего** |

Чтение не изменило ни одного файла. Будущее ни разу не запрашивалось.

| Пункт критерия | Итог |
|---|---|
| Таблица ожиданий | совпала |
| C ошибочно принята за отсеянную | **нет** |
| Попытка сохранна | **нет** |
| Отличима от оборванной записи | **после перезапуска нет** |
| Чтение неизменно | да |

## Где теряется причина

1. `_fixture_minute` верно находит у C `no_data / missing_trades` и уже держит в памяти готовое доказательство.
2. `_refuse_selection` для неопределённой монеты намеренно возвращает «нет», поэтому ветка с сохранением минуты и квитанции не срабатывает.
3. `prepare` повторяет отбор и доходит до `volume_scan.attach`. Та отказывает с `Unresolved selection` до записи минуты.
4. `new` не распознаёт этот отказ, окно показывает общий текст. Ни C, ни причина в нём не названы.

В профиле остаются шесть пустых папок, файлов нет.

## Что можно отличить

- **От обрыва.** Я прервала процесс внутри `prepare` прямо перед отбором на штатной минуте. Дерево папок, строка списка и текст открытия совпали с +1001 и с отсутствием сделки. Различаются только имя эпизода и время папок, причину они не называют. В момент создания различие есть: при отказе окно остаётся открытым и показывает сообщение.
- **Опоздание от отсутствия.** Доказательства отбора совпали побайтно. Так и должно быть: в +1000 сделка +1001 ещё неизвестна. Сохранять стоит причину «к отбору не хватает сделок», без утверждения, что сделка потеряна.
- **«Остаток возможен»** здесь излишне тревожно: входа не было. Но без записи о причине программа не может этого доказать, поэтому смягчать текст для старых пустых записей нельзя.

## Предложение

Код я не меняла. Советую в `Episodes.new` до вызова `prepare` обработать непустой `unresolved` отдельным видом отказа:

- сохранить минуту и квитанцию тем же порядком, что у `selection-refused`, но под своим именем. Иначе неполные данные смешаются с полным отбором;
- при чтении пересчитать отбор из сохранённых сообщений. Пересчёт в памяти уже дал тот же результат, `missing_trades` у C, байт в байт;
- в окне и списке писать «Не хватает сделок M1 к отбору · TEST-C#1 · план не создан · без входа», без оборота C и без слова «отсеяна».

Правка касается только `case_desktop.py`. Этот файл не входит в отпечаток `_engine`, значит, прежние планы из-за него не перестанут открываться. Уже созданные пустые записи останутся неполными, восстанавливать их задним числом не из чего.

Тестом закрепить +1000, +1001, отсутствие, перезапуск и обрыв между минутой и квитанцией. Последний случай должен остаться «неполной записью».

## Проверка и границы

- Новый профиль на каждый случай, создание и чтение в отдельных процессах. Три прогона последней версии скрипта дали одинаковый вывод. До них я исправила в скрипте только сравнение: убрала из него имя эпизода и добавила пересчёт доказательства.
- Тесты `test_case_desktop`, `test_case_screen`, `test_m1_turnover`, `test_selection_attempt`: 128 из 157 прошли, 29 не выполнились, у всех причина — нет модуля tkinter. Полный набор не запускался.
- Окно проверено по вызовам `Window.new` и `Window.open` с подставными элементами, без отрисовки. Содержимое планов в контроле и при +1000 не разбиралось.
- Проверена одна недостающая сделка C. Отсутствие итогового числа, A и B не проверялись. О рынке опыт не говорит.
- Расход подписки из облака не виден. Код проекта, main и №157 не тронуты, №595 не повторялся. Не сливать.

Git-объекты: `case_desktop.py` c9c7138498f389d04fcc47a77a625951a04a82cb · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `volume_scan.py` 6ff0df5adea2db243cc1fe7f3693afc955407670 · `m1_turnover.py` 06d0c3b80f3715e62481637589238d7d9870421a.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория. Случай `crash` обрывает процесс перед отбором в `prepare`.

```bash
T=$(mktemp -d); git archive 013871929f91a4df751c56ccd57dc8608582c87a tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval all
```

```python
import sys, pathlib, json, tempfile, subprocess, traceback, os, re
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; T, C = c.T, c.C
future = []
def stop(*a): future.append(a); raise RuntimeError("запрошено будущее")
c._world = stop
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in sorted(H.rglob("*"))}
def window(store):
    w = d.Window.__new__(d.Window); w.store, w.active = store, None
    w.body, w.picker, w.canvas, w.show_button, w.draw, w.label = (Mock() for _ in range(6))
    w.body.winfo_children.return_value = []; w.picker.get.return_value = ""
    w.picker.set.side_effect = lambda n: setattr(w.picker.get, "return_value", n)
    return w
def shown(w): return dict(text=[x.args[1] for x in w.label.call_args_list], plan=w.draw.called, active=w.active, picker=w.picker.get(), button=str(w.show_button.configure.call_args))
def spy(o, name, log):
    f = getattr(o, name)
    def g(*a, **k):
        try: return f(*a, **k)
        except Exception as e: log.append([type(e).__name__, str(e), [x.name for x in traceback.extract_tb(e.__traceback__)][1:]]); raise
    setattr(o, name, g)
if op == "make":
    H, case = pathlib.Path(sys.argv[3]), sys.argv[4]
    trade, select, calls, errors = c.trade, c.volume_scan.select, [], []
    def t(seq, event, price=10, qty=4, got=None, **k):
        if case.isdigit() and k["symbol"] == C and seq == 4: got = T + int(case)
        return trade(seq, event, price, qty, got, **k)
    def s(rule, sid, at, names, rows):
        who = sys._getframe(1).f_code.co_name
        if case == "crash" and who == "prepare": os._exit(9)
        if case == "absent":
            n = len(rows); rows = [m for m in rows if not (m["symbol"] == C and m.get("seq") == 4)]; assert len(rows) == n-1
        r = select(rule, sid, at, names, rows)
        calls.append(dict(who=who, cand=r["candidates"], rej=r["rejected"], unres=r["unresolved"], C=r["measured"][C], A=r["measured"][c.A]["value"], B=r["measured"][c.B]["value"],
            C_msgs=[(m["kind"], m.get("seq", m.get("count")), m["got_ms"]-T) for m in json.loads(r["proof"])["messages"] if m["symbol"] == C], raw=r["proof"].decode(), proof=d.digest(r["proof"])))
        return r
    c.trade, c.volume_scan.select = t, s
    w = window(d.Episodes(H)); spy(w.store, "new", errors); w.new()
    names = c.lr.before(c.PLAN, c.lr.pin(c.PLAN), c.SID, [])[0]
    for x in calls:
        r = select(c.M.rule, c.SID, c.M.at_ms, names, json.loads(x["raw"])["messages"]); x["replay"] = r["proof"].decode() == x.pop("raw"), r["measured"][C]["status"], r["measured"][C].get("reason")
    print(json.dumps(dict(calls=calls, errors=errors, window=shown(w), future=len(future)))); sys.exit()
if op == "read":
    H = pathlib.Path(sys.argv[3]); st = d.Episodes(H); before = tree(H); n, = st.names(); errors = []
    status = d._episode_status(st, n); spy(st, "read", errors)
    w = window(st); w.picker.set(n); w.open(); after = tree(H)
    rej = None
    if not errors: rej = st.read(n)[2]["row"]["rejected"]
    J = st.sessions/n/"plan"/"journal"
    print(json.dumps(dict(status=status, errors=errors, window=shown(w), same=before == after, future=len(future), rejected=rej, minute=(J/"minute").is_file(),
        minute_sha=d.digest((J/"minute").read_bytes()) if (J/"minute").is_file() else None,
        named=[k for k, (_, b) in after.items() if b and (C.encode() in b or b"missing_trades" in b)][:9],
        tree=[[k.replace(n, "<имя>"), None if b is None else len(b)] for k, (_, b) in after.items()]))); sys.exit()
def run(*a):
    p = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], stdout=subprocess.PIPE, text=True)
    return json.loads(re.sub(r"[0-9]{8}-[0-9]{6}-[a-f0-9]{10}", "<имя>", p.stdout)) if p.stdout else dict(exit=p.returncode)
def pair(case):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; return case, run("make", H, case), run("read", H)
out = {}
for case, a, b in ThreadPoolExecutor(3).map(pair, ("control", "1000", "1001", "absent", "crash")):
    print("\n##", case)
    for x in a.get("calls", []): print("  отбор", x)
    print("  создание", {k: v for k, v in a.items() if k != "calls"} if not a.get("window", {}).get("plan") else ("план показан", a["window"]["button"], a["errors"], "будущее", a["future"]))
    tr = b.pop("tree"); print("  файлов и папок", len(tr), tr if len(tr) < 12 else "")
    if b["window"]["plan"]: b["window"] = "план показан"
    print("  чтение", b); out[case] = a, b, tr
print("\nпрофиль как у обрыва", {k: (v[2] == out["crash"][2], v[1] == out["crash"][1]) for k, v in out.items()})
print("окно создания +1001 и absent одинаково", out["1001"][0]["window"] == out["absent"][0]["window"])
```

</details>

## Критерий до опыта

Записано до запуска в коммите 253c9c8cf5c77a429c0d70bf2de434b7e3ba102c, ниже без изменений.

Записано по чтению кода, до запуска, поэтому это не слепой прогноз. Времена от T, конца минуты M1. Отбор M.at_ms +1000. Сделка №4 C: цена 24, количество 1, событие −15000, штатно получена −14970. Итоговое число 4 получено +10.

**Случаи.** Новый профиль normal на каждый: №4 C получена −14970 (контроль), +1000, +1001, отсутствует. Создание через `Window.new`, чтение отдельным процессом через сводку и `Window.open`. Запрос будущего (`_world`) считается ошибкой.

| Ожидание | контроль | +1000 | +1001 | нет сделки |
|---|---|---|---|---|
| C в предварительном отборе | отсеяна, оборот 98 | отсеяна, оборот 98 | не определена, missing_trades | не определена, missing_trades |
| План создан | да | да | нет | нет |
| Квитанция отказа или план в receipts | план | план | ничего | ничего |
| Минута сохранена в профиле | да | да | нет | нет |
| Окно при создании | план | план | «Создание не подтверждено» | «Создание не подтверждено» |
| Список и открытие после перезапуска | план | план | неполная запись | неполная запись |

**C ошибочно принята за отсеянную**, если при +1001 или без сделки она попала в `rejected` либо создан план.

**Попытка сохранна**, если после перезапуска по профилю можно назвать C и причину missing_trades и пересчитать её из сохранённых сообщений. Одного имени эпизода недостаточно.

**От оборванной записи отличима**, если набор файлов, их содержимое, строка списка или текст окна отличаются от процесса, прерванного на том же месте. Для сравнения прерываю создание штатной минуты внутри `prepare` перед отбором.

**Чтение неизменно**, если состав, байты и время изменения файлов профиля до и после сводки и открытия совпали.
