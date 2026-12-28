# HQ-UI01-SCOUT-MISSING-ROLE-DECISION · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №608](https://github.com/myenotshop/Crypto/pull/608), SHA 1e8add532433eaef0b38c263002d789d6afc73e0 · код [f2f3d2c0da9c73e7c4917adecc871901eee2c74e](https://github.com/myenotshop/Crypto/tree/f2f3d2c0da9c73e7c4917adecc871901eee2c74e/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/02c34b4cffd3879dccf728e64661fbe71018dbae)

**Для Стаса** — осознанный пропуск и пропавший ответ по журналу отличить можно, по окну нельзя понять, что именно случилось. Если ответа одного участника по одной монете нет, «Разведчик» не выдаёт это за отказ и план не создаёт. Это правильно. Но на экране видна только «неполная запись», как после обрыва программы: ни участник, ни монета не названы. Данные вымышленные, исправления пока нет.

## Результат

Менялся только ответ роли B («Полный отказ») по TEST-B#1.

| | Штатный pass | Ключа нет | Значение None |
|---|---|---|---|
| Карточек | 6 | 6 | 6 |
| Карточка роли B по TEST-B#1 | `pass`, «Без входа по правилу» | **`invalid` / `unknown`, «Некорректная карточка»** | то же |
| Остальные пять карточек | штатные | совпали со штатными | совпали со штатными |
| Пробелы роли B при допуске | 0 | **1** | **1** |
| План и квитанция | есть | **нет**, `incomplete_decisions` | **нет**, `incomplete_decisions` |
| Окно при создании | план | «Создание не подтверждено» | то же |
| Список после перезапуска | «План · исход скрыт» | «Не проверено · неполная запись · остаток возможен» | то же |
| Окно после открытия | план, «отказ до движения · причина «Без входа по правилу»» | «Неполная запись. Результат скрыт.» | то же |

`plan.json` и вход ролей во всех случаях одинаковы. После отказа раскрытие не проходит, будущее не запрашивалось, чтение не изменило ни одного файла.

## Где различие доказуемо

| Что различаем | Карточка | `response_json` в `trial/B.json` | Окно и список |
|---|---|---|---|
| Пропуск и пропавший ответ | да | да | видно только, что плана нет, без причины |
| Ключа нет и None | **нет**, карточки одинаковы полностью | **да**: ключа нет либо `null` | нет |
| Пропавший ответ и обрыв перед `freeze` | да, при обрыве остаётся `pass` | да | **нет**, список и окно после открытия одинаковы |
| Пропавший ответ и pass без причины | **нет**, та же `invalid` | да | нет |

- **Доказуемо по журналу:** в сохранённом ответе роли B решения по TEST-B#1 нет либо стоит `null`, а сам вызов завершился без записанного сбоя (`failure` пуст).
- **Не доказуемо:** почему решения нет. Участник мог его не дать, или оно потерялось до записи. Журнал хранит только то, что вернул вызов.
- Квитанции отказа нет, внешнего отпечатка тоже. Файлы согласованы только между собой.

## Попадает ли пропажа в добровольные отказы

**Нет, на проверенном пути.** Карточка получает `invalid`, допуск считает её пробелом, до плана и счёта участников она не доходит. В сводке эпизодов запись идёт в «не проверено», а не в «без входа».

**Есть скрытая слабость.** `case_desktop._intent_lines` подписывает отказом всё, что не `idea`. При прямом вызове с этой карточкой получилось «Полный отказ · отказ до движения · причина «Некорректная карточка»». Сейчас строка недостижима: раньше срабатывает допуск, за ним по коду стоит `case_pairs.validate_choices`. Но если показывать карточки отклонённых попыток этой функцией, пропажа станет отказом на экране.

## Где теряется причина

1. `trial._card` превращает отсутствие ключа, None и неверную форму в одну карточку `invalid`. Исходный ответ при этом сохраняется рядом, данные не потеряны.
2. `case_desktop._admission_problem` разбирает среди `invalid` только истёкший срок идеи. Здесь возвращает `None, []`.
3. `Episodes.new` поэтому не пишет квитанцию, и чтение видит обычную незавершённую запись.

## Предложение

Код я не меняла, решать тебе. Достаточно `case_desktop.py`; `trial.py` входит в отпечаток версии, его трогать не нужно.

1. В `_admission_problem` добавить вид «нет решения»: роль, инструмент и признак `absent` или `null`. Брать из проверенного `response_json`, а не из текста карточки, и пересчитывать при каждом чтении. Только при пустом `failure`: после сбоя ответ тоже пуст, но причина другая.
2. Текст: «Полный отказ · нет решения по TEST-B#1 · план не создан · без входа». Не писать «участник отказался» и не писать «ответ потерян».
3. Неверную форму, например pass без причины, описывать отдельно или оставить как сейчас. С пропажей не смешивать.
4. В `_intent_lines` писать «отказ» только при `pass`, для остального останавливаться ошибкой.
5. Старые записи без квитанции оставить неполными.

Тестом закрепить pass, отсутствие ключа, None, pass без причины, сбой вызова, подмену `response_json` и обрыв до квитанции.

## Проверка и границы

- Новый профиль на каждый случай, создание и чтение в отдельных процессах. Три прогона кода ниже дали побайтно одинаковый вывод. Файлы с реальными часами запуска из сравнения исключены.
- Все ожидания критерия совпали, с одной поправкой: я допускала разный `id` карточек при «ключа нет» и None, а он тоже одинаков.
- Случай «pass без причины» добавлен после первого прогона, в критерии его нет. Тогда же исправлен номер строки в прямом вызове подписи: сначала выводилась строка «Отмена».
- Тесты `test_case_desktop`, `test_case_screen`, `test_trial`, `test_joint_capacity`: из 166 прошли 137, 29 не выполнились, у всех причина — нет модуля tkinter. Полный набор не запускался.
- Окно проверено по вызовам `Window.new` и `Window.open` с подставными элементами, без отрисовки.
- Проверена одна роль и один инструмент. Пропажа у local или A, сразу у нескольких ролей и сбой вызова не проверялись. О рынке опыт не говорит.
- Расход подписки из облака не виден. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `trial.py` 6825c48867e5829d92c9d43d2b7d83a23732572a · `case_desktop.py` 2201b8bbeea6f17fce455fe8e0e3c3dc64996287 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `linked.py` e23741780a35eb4f86a93e3a585a44081afe7d75 · `audit_schedule.py` 9e9aeb3c1eacd931f9f930cb514ea1da3db02c2f.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive f2f3d2c0da9c73e7c4917adecc871901eee2c74e tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval all
```

```python
import sys, pathlib, json, tempfile, subprocess, os, re
from unittest.mock import Mock
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; A, B = c.A, c.B
CASES = ("pass", "missing", "none", "crash", "malformed")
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
        except Exception as e: log.append([type(e).__name__, str(e)]); raise
    setattr(o, name, g)
def show(x): print(json.dumps(x, ensure_ascii=False)); sys.exit()
if op == "make":
    H, kind = pathlib.Path(sys.argv[3]), sys.argv[4]
    policy, run, sent, errors, prep = c._policy, c.trial.run, [], [], []
    def changed(role, *a):
        x = policy(role, *a)
        if role == "B" and kind == "missing": del x[B]
        if role == "B" and kind == "none": x[B] = None
        if role == "B" and kind == "malformed": x[B] = dict(action="pass")
        return x
    def tap(folder, pin, who, cb):
        return run(folder, pin, who, lambda raw: (sent.append([who, d.digest(raw)]), cb(raw))[1])
    c._policy, c.trial.run = changed, tap
    if kind == "crash": c.lr.freeze = lambda *a, **k: os._exit(9)
    w = window(d.Episodes(H)); spy(c, "prepare", prep); spy(w.store, "new", errors); w.new()
    show(dict(вход_ролей=sent, prepare=prep, new=errors, окно=shown(w), будущее=len(future)))
if op == "read":
    H = pathlib.Path(sys.argv[3]); st = d.Episodes(H); t = tree(H); n, = st.names(); errors, rv, lines = [], [], None
    status = d._episode_status(st, n); spy(st, "read", errors)
    w = window(st); w.picker.set(n); w.open()
    if errors:
        try: st.reveal(n)
        except Exception as e: rv = [type(e).__name__, str(e)]
    else: lines = [x for q in d.content(st.read(n)[2], None)[0] for x in q[3] if "Полный отказ" in x]
    J = st.sessions/n/"plan"/"journal"; T = J/"trial"
    raw = (T/"plan.json").read_bytes(); pin = d.digest(raw); p = c.trial._plan(T, pin); cards = c.trial._read(T, pin, p)
    body = json.loads((T/"B.json").read_bytes())["body"]
    row = next(x for x in cards if x["row"]["actor"] == "B" and x["row"]["symbol"] == B)
    try: problem = d._admission_problem(J.parent)
    except Exception as e: problem = [type(e).__name__, str(e)]
    # Подпись вызвана напрямую, штатный путь сюда для отказа не ведёт
    ans = {x["row"]["actor"]: dict(x["row"], status=x["status"]) for x in cards if x["row"]["symbol"] == B}
    direct = d._intent_lines(ans, next(x for x in p["input"]["candidates"] if x["symbol"] == B)["inputs"])
    cap = c.linked.capacity([(T, pin)])
    # всё, кроме часов запуска
    stable = {}
    for f in sorted(J.rglob("*")):
        if f.is_file() and f.suffix not in (".started", ".receipt") and f.name not in ("frozen", "cohort.json", "efficiency.json"):
            o = f.read_bytes()
            if f.name in ("local.json", "A.json", "B.json"):
                o = json.loads(o)["body"]; o.pop("began_ns"); o.pop("ended_ns"); o = d.as_bytes(o)
            stable[str(f.relative_to(J))] = d.digest(o)
    show(dict(список=status, ошибки=errors, окно=shown(w), раскрытие=rv, строки_окна=lines, те_же_файлы=tree(H) == t, будущее=len(future),
        квитанции=sorted(x.name for x in (st.receipts/n).iterdir()), файлы=[k for k, v in t.items() if v[1] is not None],
        карточки=[[x["row"]["actor"], x["row"]["symbol"], x["status"], x["row"]["action"], x["row"].get("entry"), x["row"]["reason"]] for x in cards],
        полные=[d.digest(d.as_bytes(x)) for x in cards], карточка_BB=row, ответ_B=body["response_json"], failure_B=body["failure"],
        пробелы={r: cap[r]["gaps"] for r in cap}, диагноз=problem, подпись_напрямую=direct[-1], стабильное=stable))
def go(*a):
    p = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], stdout=subprocess.PIPE, text=True)
    s = re.sub(r"[0-9]{8}-[0-9]{6}-[a-f0-9]{10}", "<имя>", p.stdout)
    return json.loads(s) if s else dict(exit=p.returncode)
out = {}
for k in CASES:
    H = pathlib.Path(tempfile.mkdtemp())/"h"; out[k] = go("make", H, k), go("read", H)
    print("\n##", k)
    for part, x in zip(("создание", "чтение"), out[k]):
        for q, v in x.items(): print(" ", part, q, json.dumps(v, ensure_ascii=False))
print()
for x, y in (("pass", "missing"), ("missing", "none"), ("pass", "crash"), ("missing", "crash"), ("missing", "malformed")):
    a, b = out[x][1], out[y][1]; p, q = a["стабильное"], b["стабильное"]
    print(x, "и", y, "| список, окно, файлы:", [a[k] == b[k] for k in ("список", "окно", "файлы")],
          "| карточки совпали:", [i == j for i, j in zip(a["полные"], b["полные"])], "| различаются:", sorted(k for k in p.keys() | q.keys() if p.get(k) != q.get(k)))
print("вход ролей одинаков:", len({json.dumps(v[0]["вход_ролей"]) for v in out.values() if "вход_ролей" in v[0]}) == 1)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 02c34b4cffd3879dccf728e64661fbe71018dbae, ниже без изменений.

Записано по чтению кода f2f3d2c0da9c73e7c4917adecc871901eee2c74e, до запуска, поэтому это не слепой прогноз.

**Случаи.** Новый профиль normal на каждый. Подстановка `case_screen._policy` меняет только ответ роли B («Полный отказ») по TEST-B#1: штатный pass; ключа нет; ключ есть, значение None. Её ответ по A, роли local и A, весь вход прежние. Для сравнения четвёртый профиль: штатный pass и обрыв процесса перед `lr.freeze`. Создание через `Window.new`, чтение в новом процессе через список и `Window.open`. Запрос будущего (`_world`) считается ошибкой.

| Ожидание | pass | ключа нет | None | обрыв |
|---|---|---|---|---|
| Карточек | 6 | 6 | 6 | 6 |
| Карточка роли B по B | `pass`, «Без входа по правилу» | `invalid` / `unknown`, «Некорректная карточка» | то же, что без ключа | `pass` |
| Остальные пять карточек | штатные | прежние | прежние | прежние |
| План и квитанция | есть | нет, `incomplete_decisions` | то же | нет |
| Окно при создании | план | «Создание не подтверждено» | то же | процесса нет |
| Список и открытие | план | неполная запись | то же | неполная запись |
| `response_json` роли B | решение | ключа B нет | ключ B, null | решение |

**Пропуск отличим от пропажи по журналу**, если карточка роли B по B различается статусом и действием, а проверенное чтение `trial._read` это подтверждает.

**«Ключа нет» отличимо от None**, если сохранённый `response_json` различается. Ожидаю, что карточки совпадут во всём, кроме собственного `id`, и различие есть только в исходном ответе.

**Пропажа попала в добровольные отказы**, если карточка получила `pass`, если допуск счёл её решением либо если окно или список назвали её отказом. Отдельно проверю подпись `_intent_lines`: по коду она называет отказом всё, что не `idea`. Ожидаю, что до неё такая карточка не доходит.

**Причина видна пользователю**, если окно или список называют роль, инструмент и отсутствие решения. Общего текста недостаточно.

**Чтение неизменно**, если состав, байты и время изменения файлов до и после совпали.
