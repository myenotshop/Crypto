# HQ-UI01-SCOUT-ROLE-CALL-FAILURE · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №612](https://github.com/myenotshop/Crypto/pull/612), SHA eed7102b658fa4d9c8fcbe0234054598f2dbb4f9 · код [5dc660ca3c242aa766ced667c4fb4848c7b62d71](https://github.com/myenotshop/Crypto/tree/5dc660ca3c242aa766ced667c4fb4848c7b62d71/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/9bc26a049d01ca297c73cd0d109f359c888dc0ca)

**Для Стаса** — после перезапуска сбой участника отличается от двух добровольных пропусков, но только по журналу. Там видно, что сбой один, хотя без решения остались обе монеты, и обращались ли к участнику вообще. Окно пишет лишь «Неполная запись» и не называет ни участника, ни причину. План при сбое не создаётся, это правильно. Данные вымышленные, исправления пока нет.

## Результат

Менялся только вызов роли A («Лидер оборота»). Монеты — TEST-A#1 и TEST-B#1.

| | Контроль | Callback нет | TimeoutError | Обычное исключение |
|---|---|---|---|---|
| Вызовов local / A / B | 1 / 1 / 1 | 1 / **0** / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| `A.started` | есть | **нет** | есть | есть |
| `failure` роли A | пусто | `unavailable` | `timeout` | `error` |
| Решения в ответе A | pass, idea | нет, `{}` | нет, `{}` | нет, `{}` |
| Карточки A по обеим монетам | `pass` и `idea` | `unavailable` / `unknown` | `timeout` / `unknown` | `error` / `unknown` |
| Причина в карточках A | штатная | «Участник недоступен» | «Время ответа истекло» | «Ошибка участника» |
| Пробелы A при допуске | 0 | 2 | 2 | 2 |
| План и квитанция | есть | нет, `incomplete_decisions` | то же | то же |
| Окно при создании | план | «Создание не подтверждено» | то же | то же |
| Список после перезапуска | «План · исход скрыт» | «Не проверено · неполная запись · остаток возможен» | то же | то же |
| Окно после открытия | план | «Неполная запись. Результат скрыт.» | то же | то же |

Роль B после сбоя A всё равно вызывается. Карточки local и B, `plan.json` и вход ролей во всех случаях одинаковы. Раскрытие не проходит, будущее не запрашивалось, чтение не изменило ни одного файла.

## Сбой роли и два пропуска

Образец двух добровольных пропусков есть в том же журнале, это роль B.

| | Сбой роли A | Два пропуска роли B |
|---|---|---|
| `failure` | заполнен | пусто |
| Решения в ответе | ни одного | два `pass` |
| Карточки | две, `unknown` | две, `pass` |
| Допуск | два пробела | пробелов нет |

Различие подтверждает проверенное чтение `trial._read`. В допуске сбой добровольным пропуском не считается.

## Что доказуемо о числе сбоев и вызовов

Всё ниже верно при нетронутой папке и одной пишущей программе. Внешнего отпечатка у отклонённой попытки нет.

| Утверждение | Доказуемо | По чему |
|---|---|---|
| Сбой один, а не два | да | одно поле `failure` на роль. Две карточки и два пробела — его следствие |
| При `timeout` и `error` вызов был | да, один | эти значения ставятся только после входа в callback |
| При `unavailable` и `interrupted=false` вызова не было | да, в этом профиле | callback не передан, следа прежнего начала не было |
| При `unavailable` и `interrupted=true` | **нет** | начало записано раньше, но дошёл ли вызов до участника, неизвестно |
| Повторный вызов роли в том же профиле | запрещён | `trial.run` останавливается и при готовом ответе, и при одном следе начала |
| Повторы внутри самого callback | **нет** | запись видит один вход в callback, а не число запросов внутри |
| Причина сбоя | **нет** | сохраняется только вид. Тип и текст исключения теряются |

- `A.started` пишется **до** вызова. Сам по себе он доказывает намерение, а не вызов.
- `trial._read` этот файл не проверяет, и отпечаток ответа его не покрывает. Поэтому опираться лучше на `failure` и `interrupted` из проверенного ответа, а `.started` считать дополнительным следом.
- `began_ns` и `ended_ns` есть и при отсутствии callback. Наличие времени не доказывает вызов.
- «Новый пример» создаёт отдельный профиль со своим вызовом. Связи с прежней неудачной попыткой в записи нет.

Строки про повторный вызов и `interrupted=true` взяты из кода и готового теста `test_gap.test_interrupted`. Сама я участника повторно не вызывала.

## Где теряется причина

1. `case_desktop._admission_problem` ищет только карточки `invalid`. Карточки сбоя имеют другой статус, поэтому разбор идёт дальше, до сверки котировки, и возвращает `quote-refused` с пустым списком. `Episodes.new` поэтому квитанцию не пишет.
2. **По коду, опытом не проверено:** если одновременно со сбоем A разойдутся цена и котировка, список не будет пуст. Тогда квитанция назовёт только котировку, а сбой роли останется скрыт.
3. `_intent_lines` при прямом вызове подписывает сбой как «Лидер оборота · отказ до движения · причина «Время ответа истекло»», по каждой монете. Сейчас строка недостижима. Это та же слабость, что в №609.

## Предложение

Код я не меняла, решать тебе. Достаточно `case_desktop.py`.

1. В `_admission_problem` проверять `failure` каждой роли раньше `invalid` и раньше сверки котировки. Отдельный вид «сбой роли»: роль и вид сбоя, **одна запись на роль**, без размножения по монетам.
2. Текст: «Лидер оборота · время ответа истекло · решений нет по обеим монетам · план не создан · без входа». Для `unavailable` при `interrupted=false` — «не вызывался», при `interrupted=true` — «прежний вызов не завершён, результат неизвестен».
3. Не писать «отказ», «два сбоя» и число сетевых запросов.
4. `failure=invalid` описывать отдельно: вызов был, но ответ не удалось сохранить.
5. Старые записи без квитанции оставить неполными.

Тестом закрепить три вида сбоя, сбой двух ролей сразу, сбой вместе с расхождением котировки, `interrupted=true` и обрыв до квитанции.

## Проверка и границы

- Новый профиль на каждый случай, создание и чтение в отдельных процессах. Три прогона кода ниже дали побайтно одинаковый вывод. Все ожидания критерия совпали.
- Тесты `test_case_desktop`, `test_case_screen`, `test_trial`, `test_gap`, `test_recovery`: из 176 прошли 147. 29 не выполнились, у всех причина — нет модуля tkinter. Полный набор не запускался.
- Окно проверено по вызовам `Window.new` и `Window.open` с подставными элементами, без отрисовки.
- Сбой проверен у одной роли. Исключения учебные, настоящего ожидания и сети не было. `failure=invalid` и сбой нескольких ролей не проверялись. О рынке опыт не говорит.
- Ветка сначала была создана от коммита запроса, а не от main. Файл запроса убран из неё отдельным коммитом, поэтому в PR только этот ответ. Историю я не переписывала.
- Расход подписки из облака не виден. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `trial.py` 6825c48867e5829d92c9d43d2b7d83a23732572a · `case_desktop.py` 56c029682448a03d0ee285b8b462ae1f0b3da5a1 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `linked.py` e23741780a35eb4f86a93e3a585a44081afe7d75.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 5dc660ca3c242aa766ced667c4fb4848c7b62d71 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval all
```

```python
import sys, pathlib, json, tempfile, subprocess, re
from unittest.mock import Mock
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; CASES = ("control", "none", "timeout", "error")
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
    run, runs, calls, errors, prep = c.trial.run, [], [], [], []
    def tap(folder, pin, role, cb):
        runs.append(role)
        def counted(raw):
            calls.append([role, d.digest(raw)])
            if role == "A" and kind == "timeout": raise TimeoutError("синтетика")
            if role == "A" and kind == "error": raise RuntimeError("синтетика")
            return cb(raw)
        return run(folder, pin, role, None if role == "A" and kind == "none" else counted)
    c.trial.run = tap
    w = window(d.Episodes(H)); spy(c, "prepare", prep); spy(w.store, "new", errors); w.new()
    show(dict(запусков_run=runs, вызовов={r: sum(x[0] == r for x in calls) for r in c.ROLES},
        вход=sorted({x[1] for x in calls}), prepare=prep, new=errors, окно=shown(w), будущее=len(future)))
if op == "read":
    H = pathlib.Path(sys.argv[3]); st = d.Episodes(H); t = tree(H); n, = st.names(); errors, rv = [], []
    status = d._episode_status(st, n); spy(st, "read", errors)
    w = window(st); w.picker.set(n); w.open()
    lines = None
    if errors:
        try: st.reveal(n)
        except Exception as e: rv = [type(e).__name__, str(e)]
    else: lines = [x for q in d.content(st.read(n)[2], None)[0] for x in q[3] if "Лидер" in x or "Полный" in x]
    J = st.sessions/n/"plan"/"journal"; T = J/"trial"
    pin = d.digest((T/"plan.json").read_bytes()); p = c.trial._plan(T, pin); cards = c.trial._read(T, pin, p)
    roles = {}
    for r in c.ROLES:
        b = json.loads((T/(r+".json")).read_bytes())["body"]; s = T/(r+".started")
        m = json.loads(s.read_bytes()) if s.exists() else None
        roles[r] = dict(started=bool(m), began_совпал=m and m == dict(pin=pin, role=r, began_ns=b["began_ns"]),
            failure=b["failure"], interrupted=b["interrupted"], ответ=json.loads(b["response_json"]), поля=sorted(b))
        roles[r]["ответ"] = {k: v["action"] for k, v in roles[r]["ответ"].items()}
    try: problem = d._admission_problem(J.parent)
    except Exception as e: problem = [type(e).__name__, str(e)]
    direct = {}
    for x in p["input"]["candidates"]:  # подпись вызвана напрямую, штатный путь сюда не ведёт
        ans = {y["row"]["actor"]: dict(y["row"], status=y["status"]) for y in cards if y["row"]["symbol"] == x["symbol"]}
        direct[x["symbol"]] = [l for l in d._intent_lines(ans, x["inputs"]) if "Лидер" in l]
    cap = c.linked.capacity([(T, pin)])
    show(dict(список=status, ошибки=errors, окно=shown(w), раскрытие=rv, строки_окна=lines, те_же_файлы=tree(H) == t, будущее=len(future),
        квитанции=sorted(x.name for x in (st.receipts/n).iterdir()), файлы_trial=sorted(x.name for x in T.iterdir()), роли=roles,
        карточки=[[x["row"]["actor"], x["row"]["symbol"], x["status"], x["row"]["action"], x["row"]["reason"]] for x in cards],
        пробелы={r: cap[r]["gaps"] for r in cap}, диагноз=problem, подпись_напрямую=direct,
        план=pin, прочие={r: d.digest(d.as_bytes([x for x in cards if x["row"]["actor"] == r])) for r in ("local", "B")}))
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
v = [x[1] for x in out.values()]
print("\nplan.json одинаков:", len({x["план"] for x in v}) == 1, "| local и B одинаковы:", len({json.dumps(x["прочие"]) for x in v}) == 1,
      "| вход ролей одинаков:", len({json.dumps(x[0]["вход"]) for x in out.values()}) == 1)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 9bc26a049d01ca297c73cd0d109f359c888dc0ca, ниже без изменений.

Записано по чтению кода 5dc660ca3c242aa766ced667c4fb4848c7b62d71, до запуска, поэтому это не слепой прогноз.

**Случаи.** Новый профиль normal на каждый. Обёртка `trial.run` меняет только callback роли A («Лидер оборота»): штатный; None; поднимает TimeoutError; поднимает RuntimeError. `_policy` и вход прежние. Создание через `Window.new`, чтение в новом процессе через список и `Window.open`. Обёртка считает фактические вызовы. Запрос будущего (`_world`) считается ошибкой. Образец двух добровольных пропусков — роль B в том же журнале.

| Ожидание | контроль | None | TimeoutError | RuntimeError |
|---|---|---|---|---|
| Вызовов local / A / B | 1 / 1 / 1 | 1 / 0 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| `trial/A.started` | есть | нет | есть | есть |
| `failure` роли A | пусто | unavailable | timeout | error |
| `response_json` роли A | два решения | `{}` | `{}` | `{}` |
| Карточки A по двум монетам | pass и idea | обе unavailable / unknown | обе timeout / unknown | обе error / unknown |
| Карточки local и B | штатные | прежние | прежние | прежние |
| Пробелы A при допуске | 0 | 2 | 2 | 2 |
| План и квитанция | есть | нет, `incomplete_decisions` | то же | то же |
| Окно при создании | план | «Создание не подтверждено» | то же | то же |
| Список и открытие | план | неполная запись | то же | то же |

**Сбой роли отличим от двух пропусков по журналу**, если проверенное чтение `trial._read` даёт у A `failure` и две карточки unknown, а у B пустой `failure`, два решения pass в ответе и две карточки pass.

**Число сбоев** считается по записи роли, а не по карточкам. Критерий: один сбой даёт две карточки, но одно поле `failure`.

**Число вызовов доказуемо**, только если его задаёт сама запись. Отдельно отмечу, проверяет ли чтение файл `.started` и что запись не может сообщить о повторах внутри callback. Повторного вызова участника не делаю, запрет повтора оцениваю по коду и готовым тестам.

**Сбой попал в добровольные отказы**, если карточка получила pass, допуск счёл её решением либо окно или список назвали её отказом.

**Причина видна пользователю**, если окно или список называют роль и сбой вызова. Общего текста недостаточно.

**Чтение неизменно**, если состав, байты и время изменения файлов до и после совпали.
