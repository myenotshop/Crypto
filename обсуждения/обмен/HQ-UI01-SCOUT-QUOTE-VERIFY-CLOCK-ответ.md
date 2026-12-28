# HQ-UI01-SCOUT-QUOTE-VERIFY-CLOCK · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №604](https://github.com/myenotshop/Crypto/pull/604), SHA f0e8794d2e1716f07f8b969b7ae0ca6246996ba3 · код [b9d857c790264b7fc55bf79ca4f49650f27d5e8f](https://github.com/myenotshop/Crypto/tree/b9d857c790264b7fc55bf79ca4f49650f27d5e8f/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/9f693549810aabaa3b33bfdc7373f99310a66a66)

**Для Стаса** — если проверка котировки закончилась хотя бы на 1 мс позже решения, «Разведчик» не использует такую котировку и план не создаёт. Это правильно. Но на экране видна только «неполная запись», как после обрыва программы. Опоздала проверка или её не было совсем, по сохранённым файлам узнать нельзя: они одинаковы. Можно доказать только, что котировка пришла вовремя, а подтверждения к решению не было. Данные вымышленные, исправления пока нет.

## Результат

D — момент решения. У котировки B менялось только время проверки. Значение 70, событие D−400 и получение D−280 прежние.

| Проверка B | D−100, контроль | D−1 | D | D+1 | нет времени |
|---|---|---|---|---|---|
| Котировка B у участников | 70 | 70 | 70 | **пусто**, `unverified` | **пусто**, `unverified` |
| Карточки B у трёх ролей | решения | решения | решения | **нет данных** (`insufficient`) | то же |
| План и квитанция | есть | есть | есть | **нет** | **нет** |
| Окно при создании | план | план | план | «Создание не подтверждено» | то же |
| Список после перезапуска | «План · исход скрыт» | то же | то же | «Не проверено · неполная запись · остаток возможен» | то же |
| Окно после открытия | план, «проверено 100 мс» | «проверено 1 мс» | «проверено 0 мс» | «Неполная запись. Результат скрыт.» | то же |

Граница включает D. Вход и решения по A во всех случаях одинаковы. Раскрытие после отказа не проходит, будущее не запрашивалось, чтение не изменило ни одного файла. Все ожидания критерия совпали.

## Что известно из опыта и что доказуемо по записи

Для сравнения добавила три профиля: проверка раньше получения (D−281), котировка B не пришла вовсе, обрыв штатного контроля перед `freeze`.

| Что произошло | Состояние B в `plan.json` | Отличимо от D+1 |
|---|---|---|
| Проверка в D+1 | 70, событие и получение есть, `verified_ms` пусто, `unverified` | — |
| Времени проверки нет | то же | **нет, `plan.json` совпал побайтно** |
| Проверка раньше получения | то же | **нет, `plan.json` совпал побайтно** |
| Котировка не пришла | свидетельства нет, `missing` | да, только в журнале |
| Обрыв | проверено D−100, `ok` | да, только в журнале |

В первых трёх случаях файлы ролей тоже совпали, если убрать реальные часы запуска. Список, окно после открытия и перечень файлов одинаковы во всех пяти случаях.

- **Доказуемо по журналу:** котировка B со значением 70 получена за 280 мс до решения, но пригодного времени проверки к решению у неё нет.
- **Известно только из входа опыта:** что проверка закончилась в D+1. Ни это время, ни опоздание на 1 мс нигде не сохранены.
- Журнал не доказывает, что программа дошла до отказа: квитанции нет. Внешнего отпечатка тоже нет, поэтому файлы согласованы только между собой.

## Где теряется причина

1. `journal.with_confirmation` заменяет время проверки позже решения на пустое **до записи плана**. Здесь пропадает различие между опозданием и отсутствием. Сама замена нужна: к моменту решения будущую проверку знать нельзя.
2. `trial._project` ставит `unverified` и убирает котировку из данных участникам. Это состояние сохраняется.
3. Карточки B становятся `unknown`, `lr.freeze` останавливает `prepare` с `incomplete_decisions`.
4. `Episodes._admission_problem` ждёт только `ok` и падает с `Unverified quote refusal`. Квитанции нет, поэтому окно и список показывают общий текст.

Сохранённая карточка тоже говорит одно и то же для полученной и для непришедшей котировки: «Нет подтверждения цены на момент решения». Причину надо брать из `confirmation_state`, а не из этого текста.

## Предложение

Код я не меняла, решать тебе. Место то же, что у отказа по OI из №602, поэтому удобно делать вместе. Правка только в `case_desktop.py`; `trial.py` и `journal.py` входят в отпечаток версии, их трогать не нужно.

1. В `_admission_problem` распознавать `unverified` и сохранять отдельную квитанцию: инструмент, значение, событие, получение, решение. Пересчитывать её из `quote_evidence` при создании и при каждом чтении.
2. В окне и списке писать: «Котировка TEST-B#1 получена за 280 мс до решения, но к решению не подтверждена · план не создан · без входа».
3. **Не писать «проверка опоздала»** и не показывать 1 мс: запись этого не доказывает.
4. `missing` описывать отдельно: «пригодной котировки к решению нет». `stale` и спорный порядок с этим не смешивать.
5. Старые записи без квитанции оставить неполными.

Если Стасу понадобится сама величина опоздания, её можно вести отдельной записью после решения. План и допуск она менять не должна.

Тестом закрепить D, D+1, отсутствие времени, непришедшую котировку, подмену `quote_evidence` и обрыв до квитанции. Для D+1 и отсутствия времени текст должен совпадать.

## Проверка и границы

- Новый профиль на каждый случай, создание и чтение в отдельных процессах. Три прогона приведённого ниже кода дали одинаковый вывод. В первых версиях он различался только отпечатками `frozen`, `cohort.json` и `efficiency.json` у принятых планов, где есть реальные часы запуска. Их сравнение я исключила.
- Тесты `test_case_desktop`, `test_case_screen`, `test_trial`, `test_quote_tie`: 137 из 166 прошли, 29 не выполнились, у всех причина — нет модуля tkinter. Полный набор не запускался.
- Окно проверено по вызовам `Window.new` и `Window.open` с подставными элементами, без отрисовки.
- Проверена одна котировка B. Опоздание у A, у обеих сразу и несколько котировок подряд не проверялись. О рынке опыт не говорит.
- Расход подписки из облака не виден. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `trial.py` 6825c48867e5829d92c9d43d2b7d83a23732572a · `case_desktop.py` c9d8d4daa4741253081c44b1516c2a789853ad27 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `brain02/journal.py` aac5fbde372f840afa4fbfc435256940ee30c087 · `brain02/review.py` 614345643ab8319541266a885a5893615b75a1c3.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive b9d857c790264b7fc55bf79ca4f49650f27d5e8f tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval all
```

```python
import sys, pathlib, json, tempfile, subprocess, os, re, traceback
from unittest.mock import Mock
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; A, B, D = c.A, c.B, c.D
CASES = {"control": D-100, "D-1": D-1, "D": D, "D+1": D+1, "none": None, "early": D-281, "absent": 0, "crash": D-100}
future = []
def stop(*a): future.append(a); raise RuntimeError("запрошено будущее")
c._world = stop
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in sorted(H.rglob("*"))}
def window(store):
    w = d.Window.__new__(d.Window); w.store, w.active, w.shown_pin = store, None, None
    w.body, w.picker, w.canvas, w.show_button, w.draw, w.label = (Mock() for _ in range(6))
    w.body.winfo_children.return_value = []; w.picker.get.return_value = ""
    w.picker.set.side_effect = lambda n: setattr(w.picker.get, "return_value", n)
    return w
def shown(w): return "план показан" if w.draw.called else [x.args[1] for x in w.label.call_args_list]
def spy(o, name, log):
    f = getattr(o, name)
    def g(*a, **k):
        try: return f(*a, **k)
        except Exception as e:
            log.append([type(e).__name__, str(e), [x.name for x in traceback.extract_tb(e.__traceback__)][1:]]); raise
    setattr(o, name, g)
def journal(J):
    """Только файлы профиля."""
    raw = (J/"trial"/"plan.json").read_bytes(); pin = d.digest(raw); p = c.trial._plan(J/"trial", pin)
    cards = c.trial._read(J/"trial", pin, p)
    row = {x["symbol"]: x for x in p["input"]["candidates"]}
    ans = {}
    for r in c.ROLES:
        b = json.loads((J/"trial"/(r+".json")).read_bytes())["body"]; v = json.loads(b["response_json"])[B]
        ans[r] = [v["action"], v.get("entry"), v["reason"]]
    # всё, кроме часов запуска; отпечатки файлов ролей зависят от них
    stable = {}
    for f in sorted(J.rglob("*")):
        if f.is_file() and f.suffix not in (".started", ".receipt") and f.name not in ("frozen", "cohort.json", "efficiency.json"):
            o = f.read_bytes()
            if f.name in ("local.json", "A.json", "B.json"):
                o = json.loads(o)["body"]; o.pop("began_ns"); o.pop("ended_ns"); o = d.as_bytes(o)
            stable[str(f.relative_to(J))] = d.digest(o)
    return dict(plan=pin, свидетельство_B=p["quote_evidence"][B], вход_B={k: row[B][k] for k in ("confirmation", "confirmation_state", "gap")},
        цена_среза_B=row[B]["inputs"]["price"], вход_A=d.digest(d.as_bytes(row[A])),
        карточки=[(x["row"]["actor"], x["row"]["symbol"], x["status"], x["row"]["action"], x["row"]["reason"]) for x in cards],
        сырой_ответ_B=ans, часы=stable)
if op == "make":
    H, kind = pathlib.Path(sys.argv[3]), sys.argv[4]
    obs, run, start, sent, errors, prep, hits = c.fx.obs, c.trial.run, c.trial.start, [], [], [], []
    def fake(value, event, *a, **k):
        x = obs(value, event, *a, **k)
        if (value, event) == (70, c.T+1100): hits.append(dict(x)); x["verified_ms"] = CASES[kind]; hits.append(dict(x))
        return x
    def begin(*a, **k):
        if kind == "absent": a = (*a[:6], [q for q in a[6] if q["symbol"] != B])
        return start(*a, **k)
    def role(folder, pin, who, cb):
        def tap(raw): sent.append((who, d.digest(raw), {x["symbol"]: x["confirmation"] for x in json.loads(raw)["candidates"]})); return cb(raw)
        return run(folder, pin, who, tap)
    c.fx.obs, c.trial.run, c.trial.start = fake, role, begin
    if kind == "crash": c.lr.freeze = lambda *a, **k: os._exit(9)
    w = window(d.Episodes(H)); spy(c, "prepare", prep); spy(w.store, "new", errors); w.new()
    print(json.dumps(dict(подмена=hits, участникам=sent, prepare=prep, new=errors, окно=shown(w), кнопка_раскрытия=w.show_button.configure.call_args_list and str(w.show_button.configure.call_args_list[-1]), будущее=len(future)))); sys.exit()
if op == "read":
    H = pathlib.Path(sys.argv[3]); st = d.Episodes(H); t = tree(H); n, = st.names(); errors = []
    status = d._episode_status(st, n); spy(st, "read", errors)
    w = window(st); w.picker.set(n); w.open(); lines = None; rv = []
    if not errors:
        lines = [x for q in d.content(st.read(n)[2], None)[0] for x in q[3] if "Котировка" in x or "котировк" in x]
    else:
        try: st.reveal(n)
        except Exception as e: rv = [type(e).__name__, str(e)]
    J = st.sessions/n/"plan"/"journal"
    print(json.dumps(dict(список=status, ошибки=errors, окно=shown(w), раскрытие=rv, котировки_в_карточках=lines, те_же_файлы=tree(H) == t, будущее=len(future),
        квитанции=sorted(p.name for p in (st.receipts/n).iterdir()), файлы=[k for k, v in t.items() if v[1] is not None], журнал=journal(J)))); sys.exit()
def go(*a):
    p = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], stdout=subprocess.PIPE, text=True)
    s = re.sub(r"[0-9]{8}-[0-9]{6}-[a-f0-9]{10}", "<имя>", p.stdout)
    return json.loads(s) if s else dict(exit=p.returncode)
out = {}
for k in CASES:
    H = pathlib.Path(tempfile.mkdtemp())/"h"; out[k] = a, b = go("make", H, k), go("read", H)
    print("\n##", k)
    for part, x in (("создание", a), ("чтение", b)):
        for q, v in x.items():
            if q == "журнал":
                for m, y in v.items(): print("   журнал", m, json.dumps(y, ensure_ascii=False))
            else: print(" ", part, q, json.dumps(v, ensure_ascii=False))
print()
def same(x, y):
    a, b = out[x][1], out[y][1]; p, q = a["журнал"]["часы"], b["журнал"]["часы"]
    print(x, "и", y, "| список, окно, файлы:", [a[k] == b[k] for k in ("список", "окно", "файлы")], "| создание, окно:", out[x][0].get("окно") == out[y][0].get("окно"),
          "| байты участникам:", [z[1] for z in out[x][0].get("участникам", [])] == [z[1] for z in out[y][0].get("участникам", [])], "| журнал различается:", sorted(k for k in p.keys() | q.keys() if p.get(k) != q.get(k)))
for x, y in (("D+1", "none"), ("D+1", "early"), ("D+1", "absent"), ("D+1", "crash")): same(x, y)
print("вход A одинаков:", len({v[1]["журнал"]["вход_A"] for v in out.values()}) == 1)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 9f693549810aabaa3b33bfdc7373f99310a66a66, ниже без изменений.

Записано по чтению кода b9d857c790264b7fc55bf79ca4f49650f27d5e8f, до запуска, поэтому это не слепой прогноз. D — момент решения. Котировка B штатно: значение 70, событие D−400, получена D−280, проверена D−100.

**Случаи.** Новый профиль normal на каждый. Через подстановку `case_screen.fx.obs` у подтверждения B меняется только verified_ms: контроль D−100, затем D−1, D, D+1 и нет значения. Цена среза B (тоже 70), OI, M1 и всё по A прежние. Создание через `Window.new`, чтение в новом процессе через список и `Window.open`. Запрос будущего (`_world`) считается ошибкой. Для сравнения причин ещё три профиля: котировка B не пришла вовсе, проверка раньше получения (D−281), штатный контроль с обрывом перед `lr.freeze`.

| Ожидание | D−100, D−1, D | D+1 | нет значения |
|---|---|---|---|
| Котировка B у участников | 70, проверка как на входе | null, `gap` «Нет подтверждения цены на момент решения» | то же |
| Карточки B у трёх ролей | решения | `unknown`, `insufficient` | то же |
| Карточки A | решения | решения, прежние | то же |
| План и квитанция | есть | нет | нет |
| Окно при создании | план | «Создание не подтверждено» | то же |
| Список и открытие после перезапуска | план | неполная запись | то же |
| В `quote_evidence` | 70 и время проверки | 70, событие и получение есть, verified_ms null | байт в байт как D+1 |

**Граница верна**, если D допущено, а D+1 нет.

**Опоздание отличимо от отсутствия проверки по записи**, только если файлы профиля различаются чем-то, кроме имени и служебных часов запуска. Ожидаю, что `plan.json` совпадёт побайтно, то есть различие известно лишь из входа опыта.

**Полученная, но не проверенная котировка отличима от непришедшей**, если `quote_evidence` B различается. Ожидаю, что да, но только в журнале.

**Причина видна пользователю**, если окно или список называют B и отсутствие проверки к решению. Общего текста недостаточно.

**Чтение неизменно**, если состав, байты и время изменения файлов до и после совпали.
