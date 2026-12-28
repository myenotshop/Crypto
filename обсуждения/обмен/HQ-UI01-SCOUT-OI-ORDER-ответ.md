# HQ-UI01-SCOUT-OI-ORDER · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №544](https://github.com/myenotshop/Crypto/pull/544), SHA 3a08c1814dc2678a94ab3e1daf1b8e6bc828652a · код [ef8c72abedfbdb73143a37eb4548e0e5ba8ed12f](https://github.com/myenotshop/Crypto/tree/ef8c72abedfbdb73143a37eb4548e0e5ba8ed12f/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/b40fcb6306a082e36ff8693aae14dd68090ccaa3)

Для Стаса — когда открытый интерес у A выше хотя бы на единицу, Енот действительно первым покупает A, а на B денег уже не хватает. Если он равен или выше у B, учебный пример не открывается и причину не называет. Отдельный расчёт при равенстве берёт A просто по имени, и в плане об этом не сказано. Данные вымышленные.

## Результат

OI B = 700 во всех опытах. У Енота на счёте 101, A с комиссией стоит 61, B — 71.

| OI A | План открылся | Фактический виртуальный вход Енота | Расчёт порядка отдельно от окна |
|---:|---|---|---|
| 900, контроль | да | A, остаток 40, B пропущен (нужно 71), итог 107, **+6** | A, +6 |
| 701 | да | то же, **+6** | A, +6 |
| **700** | **нет** | **нет** | A, +6 |
| **699** | **нет** | **нет** | B, остаток 30, A пропущен (нужно 61), итог 94, −7 |

Комиссии в каждой сделке 2. В журналах 701, 700 и 699 от контроля отличается только OI у A.

### Расчёт

- **Правило OI работает.** `capital._timeline` сортирует по убыванию OI, затем по ключу «срез, имя». Перестановка списка кандидатов ничего не меняла.
- **Равенство решает имя.** Я поменяла имена местами, и первым стал дорогой инструмент по 70, получивший имя A. Значит, выбор определяет алфавит, а не цена или рынок. Такой порядок воспроизводим, но о качестве идеи не говорит.

Строки 700 и 699 в последнем столбце — вызов `capital.replay` на копии данных с ценами выхода demo 68 и 65. Это не вход и не обход отказа: профили не менялись, раскрытия не было.

### Объяснение в плане

- При 900 и 701 всё верно: числа OI видны, окно пишет «OI выше у A», HTML и SVG объявляют порядок по убыванию OI.
- **Причина у A и B одинакова:** «Обе заявки по убыванию OI, пока хватает средств». Кто первый, человек выводит из чисел и строки «Если купить A…». Прямо «первый A, на B не хватит» до раскрытия не сказано.
- **Правила при равенстве нет** ни в окне, ни в HTML, ни в SVG.
- Подписи «OI выше у A» и «Если купить A…» в `case_desktop.content` постоянные. Сейчас неверными их не увидеть, потому что отказ наступает раньше. Если снять только отказ, при 700 и 699 первая станет неверной, а при 699 вторая опишет не ту покупку.

### Отказ при 700 и 699

- **Стадия.** `prepare` завершён, затем `new → _commit → _desktop_export → _html` остановился с `Fixture priority changed`. `case_screen._html` требует OI A строго больше OI B. Это граница учебного примера, а не ошибка сортировки.
- **Что сохранилось.** Минута, ответы трёх ролей, `frozen` и оба значения OI. Экрана и квитанции плана нет, папка квитанций пуста.
- **Что видит человек.** Сначала «Создание не подтверждено. Результат скрыт», после перезапуска «Неполная запись». Сводка пишет «остаток возможен», хотя входа не было и будущее не вызывалось.
- Новый понятный отказ `SelectionRefused` сюда не доходит: он проверяет только состав кандидатов, а состав здесь прежний.

По критерию: расчёт пройден, при равенстве правило однозначное, но скрытое. Объяснение пройдено при 900 и 701, кроме порядка при равенстве. Окно согласовано при 900 и 701, при 700 и 699 отказ безопасный, но без причины.

## Предложение

Код я не меняла, решать тебе.

1. Проверять OI до `prepare`, рядом с проверкой состава, и сохранять понятный отказ: «OI A 700, B 700. Пример рассчитан на OI A выше B. План не создан, списания нет». `case_screen.py` входит в отпечаток версии, поэтому правка там закроет чтение прежних эпизодов. Проверка в `case_desktop.py` этого избегает.
2. В плане писать порядок прямо, из проверенных чисел: «Первый A, OI 701 против 700. На B останется 40, нужно 71».
3. Если пример должен открываться при 700 и 699, сначала объявить правило равенства, затем вместе исправить условие в `_html`, обе подписи и `_reserve_lines`, который тоже ждёт A первым. Выбор по имени годится для воспроизводимости, но его надо назвать человеку.

Если делать одно, я бы начала с пункта 1.

## Способ и границы

- Подменялось одно значение в `fx.obs` на время создания, ровно один раз за профиль. Профиль normal, исход demo.
- Чтение, раскрытие и повторное чтение шли в трёх новых процессах без подстановок OI. Обычное чтение и отклонённое раскрытие файлы не меняли.
- Два полных прогона дали одинаковый вывод, кроме имён эпизодов.
- **Окно проверено на модели Tk**, модуля tkinter в среде нет. Проверены тексты, но не вёрстка и вид в Windows.
- Критерий опубликован до запуска, но после чтения кода. Отказ при 700 и 699 я ожидала заранее.
- Тесты `test_case_screen`, `test_case_desktop`, `test_case_pairs`, `test_capital`, `test_paired_order`, `test_order`: 129 из 146 прошли, 17 не выполнились только из-за отсутствия tkinter. `test_capital.test_reordering` уже проверяет независимость от порядка списка при равном OI. Полный набор не запускался.
- Один сюжет с двумя кандидатами. О рынке и пользе правила OI опыт ничего не говорит.
- Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive ef8c72abedfbdb73143a37eb4548e0e5ba8ed12f tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, pathlib, json, tempfile, traceback, subprocess, copy
from unittest.mock import Mock, patch
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d, capital
c = d.case; world, calls = c._world, []
def spy(n): calls.append(n); return world(n)
c._world = spy
def tree(H): return {str(p): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in [H, *H.rglob("*")]}
def window(store, name, action, w=None):
    v = [name]
    if w is None:
        w = d.Window.__new__(d.Window); w.store, w.active, w.shown_pin = store, None, None
        w.tk, w.body, w.canvas, w.show_button, w.picker = Mock(), Mock(), Mock(), Mock(), Mock()
        w.body.winfo_children.return_value = []
        w.picker.get.side_effect = lambda: v[0]; w.picker.set.side_effect = lambda x: v.__setitem__(0, x)
        sys.modules.setdefault("tkinter", Mock()); sys.modules.setdefault("tkinter.font", sys.modules["tkinter"].font)
        g = sys.modules["tkinter"].font.Font.return_value; g.metrics.return_value = 18; g.measure.return_value = 35
    w.label = Mock(); getattr(w, action)()
    return w, [x.args[1] for x in w.label.call_args_list]
KEY = ("OI", "Енот", "виртуальный вход", "не хватило", "Если купить", "чистыми", "Неполная", "не подтвержд", "До затрат", "Свободно")
show = lambda L: [x for x in L if any(k in x for k in KEY)]
def calc(snap, tag):
    """Чистый расчёт capital на копии среза. Не вход и не раскрытие."""
    snap = copy.deepcopy(snap); px = {c.A: 68, c.B: 65}
    for rev in (False, True):
        s = dict(snap, candidates=snap["candidates"][::-1] if rev else snap["candidates"])
        b = capital.Batch(s, c.D, 2000, 15000, c.linked.FEE)
        x = [capital.Exit((s["id"], k), c.Q, p, c.linked.FEE) for k, p in px.items()]
        r = capital.replay(c.linked.INITIAL, [b], x, release_first=False)
        print(f"  расчёт {tag} обратный список={rev}:", [(q["key"][1], q["action"], q["before"], q["after"]) for q in r["ledger"]], "итог", r["net"], "комиссии", r["fees"])
if op in ("read", "reveal"):
    H = pathlib.Path(sys.argv[3]); s = d.Episodes(H); t = tree(H); n, = s.names()
    w, L = window(s, n, "open")
    print(f" [{op}] прочитан:", bool(w.active), "| статус:", d._episode_status(s, n), "| файлы те же:", tree(H) == t)
    for x in show(L) if w.active else L: print("     ", x)
    if not w.active:
        for f in (s.read, s.reveal):
            try: f(n)
            except Exception as e: print("   ", f.__name__, type(e).__name__, "|", e, "| вызовов будущего", len(calls), "| файлы те же", tree(H) == t)
    elif op == "reveal":
        w, L = window(s, n, "reveal", w); print("   раскрыт:", bool(w.active), "вызовов будущего", len(calls))
    if w.active:
        pin, res, b, r = s.read(n)
        if not r: calc(b["snapshot"], "по принятому плану")
        if r: print("   счета:", {k: (v["key"] and v["key"][1], v["net"], v["fees"], [(x["key"][1], x["action"], x["reason"], x["before"], x["after"]) for x in v["ledger"]]) for k, v in r["single_case"]["values"].items()})
        for f in sorted((s.sessions/n).rglob("*.html")) + sorted((s.sessions/n).rglob("*.svg")):
            x = f.read_text(encoding="utf-8")
            print("   ", f.relative_to(s.sessions/n), {k: k in x for k in ("по убыванию открытого интереса", "Если купить A", "выше у A", "равн", "алфавит")})
    sys.exit()
obs, prep = c.fx.obs, c.prepare; base = None
for oi in (900, 701, 700, 699):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; s = d.Episodes(H); hit, errs, pins = [], [], []
    def fake(v, *a, **k):
        if v == 900: hit.append(a); v = oi
        return obs(v, *a, **k)
    def prepare(*a, **k): r = prep(*a, **k); pins.append(r[:12]); return r
    new = s.new
    def traced():
        try: return new()
        except Exception as e: errs.append((type(e).__name__, str(e), [f.name for f in traceback.extract_tb(e.__traceback__)][1:])); raise
    s.new = traced
    with patch.object(c.fx, "obs", fake), patch.object(c, "prepare", prepare): w, L = window(s, "", "new")
    n, = s.names(); J = s.sessions/n/"plan"/"journal"
    print(f"\n## OI A {oi} | подмен {len(hit)} | создан {bool(w.active)} | prepare завершён {bool(pins)} | ошибка {errs}")
    if errs: print("  окно:", L)
    print("  файлы:", [p.relative_to(H).as_posix().replace(n, "<ID>") for q in (s.sessions/n, s.receipts/n) if q.exists() for p in [q, *sorted(q.rglob("*"))]])
    fz = json.loads((J/"frozen").read_bytes()); plan = c.trial._plan(J/"trial", fz[2]); snap = plan["source"][1]
    flat = json.loads(json.dumps(dict(input=plan["input"], cands=snap["candidates"], rejected=snap["rejected"], minute=json.loads((J/"minute").read_bytes()))))
    print("  OI в журнале:", {q["symbol"]: q["inputs"]["oi"]["value"] for q in flat["cands"]}, "порядок списка", [q["symbol"] for q in flat["cands"]])
    def diff(a, b, p=""):
        if isinstance(a, dict) and isinstance(b, dict): return [z for k in sorted(a.keys()|b.keys()) for z in diff(a.get(k), b.get(k), p+"/"+str(k))]
        if isinstance(a, list) and isinstance(b, list) and len(a) == len(b): return [z for i, (x, y) in enumerate(zip(a, b)) for z in diff(x, y, p+"/"+str(i))]
        return [] if a == b else [(p, a, b)]
    base = base or flat; print("  отличия от контроля:", diff(base, flat))
    for x in c.trial._read(J/"trial", fz[2], plan):
        if x["row"]["actor"] == "local": print("  журнал:", x["row"]["symbol"], x["status"], x["row"]["reason"])
    if errs: calc(snap, "по копии отклонённого")
    print("  вызовов будущего при создании", len(calls)); sys.stdout.flush()
    for step in ("read", "reveal", "read"): subprocess.run([sys.executable, "-I", "-B", __file__, R, step, str(H)], check=True)
# чем решается равенство: меняем местами имена, рынок у имени остаётся прежним
print("\n## равенство 700/700, имя с меньшим ключом получает цену 70")
sn = copy.deepcopy(snap)
for q in sn["candidates"]: q["inputs"]["oi"]["value"] = 700
sw = {c.A: c.B, c.B: c.A}
for q in sn["candidates"]: q["symbol"] = sw[q["symbol"]]
calc(sn, "с обменом имён")
```
