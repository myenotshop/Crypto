# HQ-UI01-SCOUT-OI-AGE-CUTOFF · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №600](https://github.com/myenotshop/Crypto/pull/600), SHA ce86ba69cf2619623d750bb23c36ca0c22fdfec3 · код [2bcd795e3da2deb941ec17e72b1356a10072ae73](https://github.com/myenotshop/Crypto/tree/2bcd795e3da2deb941ec17e72b1356a10072ae73/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/68494326b3282b6eae54b6e5b30ccb4707782055)

**Для Стаса** — устаревший открытый интерес «Разведчик» не использует и с меньшим числом не путает: план просто не создаётся. Но причину он не называет. В списке остаётся «неполная запись», как после обрыва программы. Данные для разбора сохранились, по ним вручную видно, что OI первой монеты опоздал на 1 мс. Данные вымышленные, исправления пока нет.

## Результат

Предел возраста OI — 15000 мс включительно, он совпал в коде и в сохранённых планах. Возраст считается от события до решения. Менялось только время события OI A, значение 900 прежнее.

| Возраст OI A к решению, мс | 1400, контроль | 14999 | 15000 | 15001 |
|---|---|---|---|---|
| Возраст на момент среза, на 500 мс раньше | 900 | 14499 | 14500 | 14501, ещё пригоден |
| OI A у участников | 900 | 900 | 900 | **пусто**, «Нет обязательного OI» |
| Карточки A у трёх ролей | решения | решения | решения | **нет данных** (`insufficient`) |
| План | создан | создан | создан | **нет** |
| Квитанция | плана | плана | плана | **никакой** |
| Окно при создании | план | план | план | «Создание не подтверждено» |
| Список после перезапуска | «План · исход скрыт» | то же | то же | «Не проверено · неполная запись · остаток возможен» |

В созданных планах возраст показан верно, например «OI · возраст 15000 из 15000 мс». B у участников во всех четырёх случаях одинакова. Чтение не изменило ни одного файла, будущее не запрашивалось. Все ожидания критерия совпали.

## Где наступает отказ

1. **Срез** принимает OI A: на его момент данные свежие.
2. **Первая стадия отказа — `trial.start`.** `panel.packet` пересчитывает возраст на момент решения и убирает OI A до передачи участникам.
3. Карточки A у всех трёх ролей становятся `unknown`. Карточки B сохраняются как обычно.
4. `lr.freeze` останавливает `prepare`: `incomplete_decisions`.
5. **Здесь теряется причина.** `Episodes.new` передаёт отказ в `_admission_problem`. Она знает истёкшую идею и расхождение котировки, а на пробеле в данных падает с `Unverified quote refusal`. Квитанции нет, окно показывает общий текст.

## Отличает ли от меньшего OI

| Где | Отличает | Почему |
|---|---|---|
| Решения и журнал | да | при 699 участники видят число 699, при 15001 — пустое поле |
| Окно и список | **нет** | при 699 названы оба числа и «без входа». При 15001 ни A, ни OI, ни возраст не названы |

При 15001 программа не сравнивает OI A и B: до проверки порядка дело не доходит.

## Можно ли восстановить причину

- **Программой — нет.** Без квитанции `read` отказывает раньше, чем смотрит журнал.
- **Вручную — да.** В `trial/plan.json` лежат исходное значение 900, время события и предел. Пересчёт дал те же байты для участников, а готовая функция `capital.select` назвала причину: `oi_stale`.
- **От обрыва** (я прервала штатный контроль перед `freeze`) список, окно и перечень файлов не отличаются. Различие только внутри журнала.

Границы доказуемого:

- Записи отказа нет. Журнал показывает, что с такими данными план невозможен, но не что программа дошла до отказа.
- Внешней квитанции нет, поэтому подлинность журнала не подтверждена. Файлы согласованы только между собой.
- Текст «Нет обязательного OI» не отличает устаревший OI от отсутствующего: байты участникам в обоих случаях совпали. Причину надо брать из исходного среза, а не из этого текста.

## Попутно

В учебном примере ответы ролей готовятся из исходного среза, а не из переданных байтов. Поэтому при 15001 в сыром ответе Енота остался вход в A «по убыванию OI», хотя OI ему не передали. На карточку это не повлияло, пробел важнее ответа. Но такой пример не доказывает, что участник сам откажется без OI.

## Предложение

Код я не меняла, решать тебе. Правка только в `case_desktop.py`, он не входит в отпечаток `_engine`, поэтому прежние планы не закроются.

1. В `_admission_problem` до сверки котировок распознавать пробел в OI и сохранять отдельную квитанцию, например `input-refused`: инструмент, поле, причина, возраст, предел.
2. Причину пересчитывать из сохранённого среза при создании и при каждом чтении. Устаревание, отсутствие и отзыв не смешивать.
3. В окне и списке писать: «OI TEST-A#1 устарел к решению · 15001 из 15000 мс · план не создан · без входа». Значение 900 с B не сравнивать.
4. Старые записи без квитанции оставить неполными.

Тестом закрепить 15000, 15001, отсутствие OI, повреждение журнала и обрыв до квитанции.

## Проверка и границы

- Новый профиль на каждый случай, создание и чтение в отдельных процессах. Три прогона дали одинаковый вывод. Случай 699 и обрыв нужны только для сравнения причин.
- Тесты `test_case_desktop`, `test_case_screen`, `test_trial`, `test_capital`: 144 из 173 прошли, 29 не выполнились, у всех причина — нет модуля tkinter. Полный набор не запускался.
- Окно проверено по вызовам `Window.new` и `Window.open` с подставными элементами, без отрисовки.
- Проверен только OI A. Возраст OI B и цены не проверялся. О рынке и о том, хорош ли предел 15 секунд, опыт не говорит.
- Расход подписки из облака не виден. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `trial.py` 6825c48867e5829d92c9d43d2b7d83a23732572a · `panel.py` 2fa70b24b2da8b3a2073d37a38cf8ee54e395c52 · `capital.py` ebdce319bcec41fd400ff5dc15de26bbcc899870 · `case_desktop.py` a6f1d109d180d230388956303bd2edb33ef04499 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `brain02/journal.py` aac5fbde372f840afa4fbfc435256940ee30c087.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 2bcd795e3da2deb941ec17e72b1356a10072ae73 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval all
```

```python
import sys, pathlib, json, tempfile, subprocess, traceback, os, re
from unittest.mock import Mock
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d, capital
c = d.case; A, B, D = c.A, c.B, c.D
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
            log.append([type(e).__name__, str(e), [x.name for x in traceback.extract_tb(e.__traceback__)][1:], e.__context__ and [str(e.__context__), [x.name for x in traceback.extract_tb(e.__context__.__traceback__)][1:]]]); raise
    setattr(o, name, g)
def journal(J):
    """Только файлы профиля, как их увидит разбор после перезапуска."""
    raw = (J/"trial"/"plan.json").read_bytes(); pin = d.digest(raw); p = c.trial._plan(J/"trial", pin); snap = p["source"][1]
    oi = {x["symbol"]: x["inputs"]["oi"] for x in snap["candidates"]}; lim = p["input"]["limits"]
    cards = c.trial._read(J/"trial", pin, p)
    sel = capital.select(capital.Batch(snap, D, lim["price"], lim["oi"], c.linked.FEE))
    # та же запись, но OI A отсутствует: различают ли её байты участникам
    gone = json.loads(json.dumps(snap)); gone["candidates"][0]["inputs"]["oi"] = c.fx.obs(None, 0)
    q = [dict(p["quote_evidence"][s]["alternatives"][0]["quote"]) for s in (A, B)]
    inp = lambda s: c.trial.as_bytes(c.trial._project(s, D, lim, q, {A: {}, B: {}}, ("oi",))[0])
    body = json.loads((J/"trial"/"local.json").read_bytes())["body"]
    return dict(oi={s: dict(v=x["value"], возраст=D-x["event_ms"], получено=D-x["available_ms"], проверено=D-x["verified_ms"]) for s, x in oi.items()},
        limits=lim, возраст_на_срезе={s: snap["at_ms"]-x["event_ms"] for s, x in oi.items()},
        пригоден_на_срезе={s: json.loads(c.trial.packet(snap, s, ("price", "oi"), limits=lim, decision_ms=snap["at_ms"]))["inputs"]["oi"] is not None for s in oi},
        вход={x["symbol"]: dict(oi=x["inputs"]["oi"] and x["inputs"]["oi"]["value"], gap=x["gap"], котировка=x["confirmation_state"]) for x in p["input"]["candidates"]},
        карточки=[(x["row"]["actor"], x["row"]["symbol"], x["status"], x["row"]["action"], x["row"]["reason"]) for x in cards],
        сырой_ответ_local={k: (v["action"], v.get("entry"), v["reason"]) for k, v in json.loads(body["response_json"]).items()},
        capital={k[1]: v for k, v in sel.items()}, проекция_совпала=inp(snap) == c.trial.as_bytes(p["input"]),
        как_при_отсутствии_OI=inp(gone) == inp(snap))
if op == "make":
    H, kind = pathlib.Path(sys.argv[3]), sys.argv[4]
    obs, run, sent, errors, hits, seals = c.fx.obs, c.trial.run, [], [], [], []
    def fake(value, event, *a, **k):
        x = obs(value, event, *a, **k)
        if value == 900 and event == c.T+100:
            hits.append(1)
            if kind.isdigit(): x["event_ms"] = D-int(kind)
            if kind == "low": x["value"] = 699
        return x
    def role(folder, pin, who, cb):
        def tap(raw): sent.append((who, d.digest(raw), {x["symbol"]: (x["inputs"]["oi"], x["gap"]) for x in json.loads(raw)["candidates"]})); return cb(raw)
        return run(folder, pin, who, tap)
    c.fx.obs, c.trial.run = fake, role
    if kind == "crash": c.lr.freeze = lambda *a, **k: os._exit(9)
    w = window(d.Episodes(H)); 
    import case_desktop
    log2 = []; spy(c, "prepare", log2); spy(w.store, "new", errors); w.new()
    print(json.dumps(dict(подмен=len(hits), участникам=sent, prepare=log2, new=errors, окно=shown(w), активен=bool(w.active), будущее=len(future)))); sys.exit()
if op == "read":
    H = pathlib.Path(sys.argv[3]); st = d.Episodes(H); t = tree(H); n, = st.names(); errors = []
    status = d._episode_status(st, n); spy(st, "read", errors)
    w = window(st); w.picker.set(n); w.open()
    cont = None
    if not errors:
        _, _, b, _ = st.read(n); cards, notes = d.content(b, None)[:2]
        cont = [x for q in cards for x in q[3] if "OI" in x] + [x for x in notes if "OI" in x]
    rv = []
    if errors:
        try: st.reveal(n)
        except Exception as e: rv = [type(e).__name__, str(e)]
    J = st.sessions/n/"plan"/"journal"
    print(json.dumps(dict(список=status, ошибки=errors, окно=shown(w), раскрытие=rv, OI_в_плане=cont, те_же_файлы=tree(H) == t, будущее=len(future),
        квитанции=sorted(p.name for p in (st.receipts/n).iterdir()), экран=(J.parent/"screen").exists(), файлы=[k for k, v in t.items() if v[1] is not None], журнал=journal(J)))); sys.exit()
def go(*a):
    p = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], stdout=subprocess.PIPE, text=True)
    s = re.sub(r"[0-9]{8}-[0-9]{6}-[a-f0-9]{10}", "<имя>", p.stdout)
    return json.loads(s) if s else dict(exit=p.returncode)
out = {}
for k in ("control", "14999", "15000", "15001", "low", "crash"):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; out[k] = a, b = go("make", H, k), go("read", H)
    print("\n##", k)
    for part, x in (("создание", a), ("чтение", b)):
        for q, v in x.items():
            if q == "журнал":
                for m, y in v.items(): print("   журнал", m, json.dumps(y, ensure_ascii=False))
            else: print(" ", part, q, json.dumps(v, ensure_ascii=False))
x, y = out["15001"][1], out["crash"][1]
print("\n15001 и обрыв: список, окно, файлы одинаковы:", [x[k] == y[k] for k in ("список", "окно", "файлы")])
g = lambda k: out[k][0].get("участникам", [])
print("B участникам одинакова:", len({json.dumps(q[2][B]) for k in ("control", "14999", "15000", "15001") for q in g(k)}) == 1)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 68494326b3282b6eae54b6e5b30ccb4707782055, ниже без изменений.

Записано по чтению кода, до запуска, поэтому это не слепой прогноз. D — момент решения, срез сделан в D−500. Предел возраста OI 15000 мс взят из `journal.LIMITS["scalp"]["oi"]`, в опыте сверяется с `limits` сохранённого плана. Возраст = D − event_ms.

**Случаи.** Новый профиль normal на каждый. У OI A меняется только event_ms: контроль 1400, затем 14999, 15000, 15001. Значение 900, получение D−1280 и проверка D−1100 прежние. Создание через `Window.new`, чтение в новом процессе через список и `Window.open`. Запрос будущего (`_world`) считается ошибкой. Для сравнения причин ещё два профиля: свежий OI A 699 и штатный контроль, оборванный прямо перед `lr.freeze`.

| Ожидание | 1400 | 14999 | 15000 | 15001 |
|---|---|---|---|---|
| OI A пригоден по возрасту на момент среза | да | да | да | да (14501) |
| OI A в байтах участникам | 900 | 900 | 900 | null, `gap` «Нет обязательного OI» |
| Карточки A у трёх ролей | решения | решения | решения | `unknown`, `insufficient` |
| B | без изменений | без изменений | без изменений | без изменений |
| План создан | да | да | да | нет |
| Квитанция | план | план | план | никакой |
| Окно при создании | план | план | план | «Создание не подтверждено» |
| Список и открытие после перезапуска | план | план | план | неполная запись |

**Граница верна**, если 15000 допущено, а 15001 нет.

**Устаревание отличимо от меньшего OI** проверяю отдельно в журнале, в окне и в списке. Для пользователя «да» только если окно или список называют A и возраст или устаревание OI. Другого текста, чем при 699, недостаточно.

**Причина восстановима программой**, если её называет штатное чтение. **Восстановима вручную**, если по файлам профиля пересчитываются исходный event_ms, предел и отказ. Подлинность таких файлов без внешней квитанции доказанной не считаю.

**Чтение неизменно**, если состав, байты и время изменения файлов до и после совпали.
