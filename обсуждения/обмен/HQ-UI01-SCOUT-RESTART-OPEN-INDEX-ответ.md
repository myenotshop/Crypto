# HQ-UI01-SCOUT-RESTART-OPEN-INDEX · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №519](https://github.com/myenotshop/Crypto/pull/519), SHA 80d35bb0232b673c8bc1b377411aee80319ffa99 · код [a8c96ade4702537a7a39f50caede4b6274ca602d](https://github.com/myenotshop/Crypto/tree/a8c96ade4702537a7a39f50caede4b6274ca602d/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/f46de23b2ad90fdd237b6cc4395232184f5baf4d).

Для Стаса — нет. После перезапуска программа показывает только список имён с датой и временем. Где остался открытый остаток, из него не видно, приходится открывать каждую карточку. Пример вымышленный, это не вывод о реальной торговле.

## Результат

Критерий обнаружения не выполнен ни по одному из четырёх пунктов. На первом экране девять надписей, все общие. Имён эпизодов в них нет, поле выбора пустое. В списке четыре строки, каждая совпадает с именем. Если имя убрать, не остаётся ничего.

| Эпизод | Видно при запуске и в списке | Проверенное состояние: Енот / Лидер оборота | Что показывает открытая карточка |
|---|---|---|---|
| held × demo | только имя | **открыт** / закрыт | «Позиция открыта, выход запрещён», 1 TEST-A#1 по 60 |
| held-b × demo | только имя | закрыт / **открыт** | «Позиция открыта, выход запрещён», 1 TEST-B#1 по 70 |
| normal × gap | только имя | **неизвестно** / закрыт | «Состояние позиции неизвестно» |
| normal × demo, последний | только имя | закрыт / закрыт | «Позиция закрыта» |
| held с повреждённым исходом, копия | только имя | проверка не пройдена | «Проверка не пройдена. Результат скрыт» |

Третий счёт, «Полный отказ», везде без позиции.

- **Карточек открыть: 4 из 4.** Список не исключает ни одного эпизода, поэтому в общем случае открывать надо все.
- **Просмотр не помогает списку.** После открытия всех карточек строки те же, новое окно тоже начинает с тех же надписей. Какие эпизоды уже проверены, надо помнить самому.
- **Внутри карточек случаи различимы.** Пробел только в списке и на первом экране.
- **Профиль не изменился.** Сверены содержимое, состав и время изменения всех 252 файлов и папок.
- **Будущее не запрошено.** Поставщик исхода был заменён остановкой. Контроль: на нераскрытом плане эта остановка срабатывает.

## Повреждение

Дополнительно я по очереди повредила исход каждого из четырёх эпизодов в отдельных копиях, а в пятой копии удалила квитанцию исхода held.

| Что сделано | Список | Карточка | Остальные три эпизода |
|---|---|---|---|
| В `released` добавлен один пробел | без изменений | «Проверка не пройдена» | читаются как раньше |
| Удалена квитанция исхода held | без изменений | «Неполная запись» | читаются как раньше |

При повреждённом held карточка верно скрывает результат, но не говорит, что под ним мог быть открытый остаток. Повреждённые held и normal выглядят одинаково.

## Предложение

Решать тебе, код я не меняла.

1. Показывать состояние рядом с именем в списке и сводку на первом экране: сколько открытых, неизвестных и непроверенных.
2. Состояние брать из `read()` при запуске, а не из отдельного сохранённого файла: он может разойтись с журналом. На этих эпизодах чтение одного заняло 0,10–0,15 с, четырёх около 0,5 с. При сотне это примерно 10–15 с по пересчёту, поэтому понадобится постепенная загрузка с пометкой «ещё не проверено».
3. В эпизоде несколько счетов, поэтому нужен порядок: открыт, затем неизвестно, затем закрыт. Иначе held можно показать закрытым по второму счёту.
4. Повреждённый и неполный эпизод показывать как «не проверено, остаток возможен» и никогда как закрытый.

## Границы

- **Это модель окна, а не настоящее окно.** В среде нет tkinter. Запускался настоящий класс `Window` из кода проекта, но вместо виджетов Tk — заглушки, которые запоминают надписи. Проверены тексты и строки списка. Вид, обрезка имён и работа мышью в Windows не проверены.
- Критерий опубликован до запуска, но после чтения кода окна, поэтому результат был ожидаем.
- Эпизоды созданы на временном профиле. Программа сама создаёт только normal × demo, остальные варианты подставлены при создании.
- Эпизод с нераскрытым планом в общий профиль не входил.
- Тесты `test_case_desktop`, `test_case_balance`, `test_exit_eligibility`: из 106 прошли 93, остальные 13 остановились на «No module named 'tkinter'». Полный набор не запускался.
- Расход подписки из облака не виден.

Код и main не менялись. Не сливать.

## Как повторить

Из корня репозитория, меньше минуты, всё во временной папке:

```bash
T=$(mktemp -d); git archive a8c96ade4702537a7a39f50caede4b6274ca602d tools | tar x -C $T
# сохранить два блока ниже как $T/s.py и $T/run.sh
bash $T/run.sh $T/tools/enot-eval $T/s.py
```

```python
import sys, json, types, pathlib, time
ROOT, home, op, *n = sys.argv[1:]; sys.path.insert(0, ROOT)
# Модель виджетов: хранит надписи и значения, ничего не рисует.
class W:
    def __init__(s, parent=None, **k): s.p, s.k, s.kids, s.v = parent, k, [], ""; isinstance(parent, W) and parent.kids.append(s)
    def cget(s, x): return s.k.get(x, 0)
    def configure(s, **k): s.k.update(k)
    def set(s, v): s.v = v
    def get(s): return s.v
    def winfo_children(s): return list(s.kids)
    def destroy(s): s.p.kids.remove(s)
    def title(s, t): s.k["title"] = t
    def call(s, *a): return "x11"
    def measure(s, t): return 8 * len(t)
    def metrics(s, _): return 15
    def winfo_pixels(s, v): return v
    @property
    def tk(s): return s
    def __getattr__(s, x):
        if x.startswith("__"): raise AttributeError(x)
        return lambda *a, **k: None
tk, ttk, font = (types.ModuleType(x) for x in ("tkinter", "tkinter.ttk", "tkinter.font"))
for x in ("Tk", "Frame", "Label", "Button", "Canvas"): setattr(tk, x, type(x, (W,), {}))
ttk.Combobox = type("Combobox", (W,), {}); ttk.Scrollbar = type("Scrollbar", (W,), {}); font.Font = lambda **k: W()
tk.ttk, tk.font = ttk, font; sys.modules.update({"tkinter": tk, "tkinter.ttk": ttk, "tkinter.font": font})
import case_desktop as d
c = d.case; H = pathlib.Path(home); store = d.Episodes(H)
if op == "new":
    perm, world = n; make, show = c.prepare, c.reveal
    c.prepare = lambda r: make(r, perm); c.reveal = lambda r, p, _: show(r, p, world)
    name = store.new()
    if world != "-": store.reveal(name)
    print(name); sys.exit()
def boom(*a): sys.exit("ЗАПРОШЕНО БУДУЩЕЕ")
c._world = boom
def tree(): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in [H, *H.rglob("*")]}
def texts(w): return ([w.k["title"]] if "title" in w.k else []) + ([w.k["text"]] if w.k.get("text") else []) + [t for k in w.kids for t in texts(k)]
label = dict(json.loads(pathlib.Path(n[0]).read_text())); old = tree()
root = tk.Tk(); win = d.Window(root, store); start = texts(root); win.refresh()
rows = list(win.picker.k["values"]); names = store.names()
print("  надписи при запуске:", start); print("  выбрано:", repr(win.picker.get()), "| строк", len(rows), "| строки = имена:", rows == names)
print("  имена эпизодов в надписях:", any(x in t for x in names for t in start), "| строка без имени:", {label[r]: r.replace(x, "") for r, x in zip(rows, names)})
opened = 0
for r in rows:
    t0 = time.perf_counter()
    try:
        rep = store.read(r)[3]; v = rep and rep["single_case"] and rep["single_case"]["values"]
        truth = {k: a["state"] for k, a in v.items()} if v else ("исход скрыт" if rep is None else rep["status"])
    except Exception as e: truth = f"{type(e).__name__}: {e}"
    dt = time.perf_counter() - t0
    win.picker.set(r); win.selected(None); chosen = texts(win.body); win.open(); opened += 1; body = texts(win.body)
    keys = [t for t in body if any(q in t for q in ("ткрыта", "акрыта", "еизвест", "Зачисления нет", "скрыт", "Проверка не", "Неполная", "Нет цены выхода", "Счёт без", "не вход"))]
    print(f"  {label[r]:10} проверено за {dt:.2f} с: {truth}\n      после выбора: {chosen}\n      в карточке: {list(dict.fromkeys(keys))}")
print("  открыто карточек:", opened, "| список после просмотра не изменился:", list(win.picker.k["values"]) == rows)
root = tk.Tk(); print("  новое окно показывает то же:", (d.Window(root, d.Episodes(H)), texts(root) == start)[1])
print("  профиль без изменений:", tree() == old, "| файлов и папок", len(old), "| будущее не запрошено")
```

```bash
# bash run.sh <tools/enot-eval> <s.py>
R=$1; S=$2; T=$(mktemp -d); py() { python3 -I -B $S $R "$@"; }
A=$(py $T/p new held demo); sleep 1; B=$(py $T/p new held-b demo); sleep 1; G=$(py $T/p new normal gap); sleep 1; N=$(py $T/p new normal demo)
echo "[[\"$A\",\"held\"],[\"$B\",\"held-b\"],[\"$G\",\"gap\"],[\"$N\",\"normal\"]]" >$T/l
echo "== общий профиль, новый процесс"; py $T/p look $T/l
for x in held:$A held-b:$B gap:$G normal:$N; do cp -a $T/p $T/c; f=$T/c/sessions/${x#*:}/outcome/journal/released
 printf ' ' >>$f; echo "== копия, повреждён исход ${x%%:*}"; py $T/c look $T/l; rm -r $T/c; done
cp -a $T/p $T/c; rm $T/c/receipts/$A/outcome; echo "== копия, потеряна квитанция исхода held"; py $T/c look $T/l; rm -r $T/c
```
