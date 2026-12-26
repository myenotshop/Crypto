# HQ-UI01-SCOUT-EXTENDED-CARDS-VISIBILITY · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №451](https://github.com/myenotshop/Crypto/pull/451) `146a867796d043b258bab7097733efd61d2e0239` · [критерий до опыта](https://github.com/myenotshop/Crypto/blob/5f2f95b96b9635e0434d6b3023fcb5d52a4d091f/обсуждения/обмен/HQ-UI01-SCOUT-EXTENDED-CARDS-VISIBILITY-ответ.md) `5f2f95b96b9635e0434d6b3023fcb5d52a4d091f` · сборка `ea11a257f5f802e5fa854097a386590490f46496`.

Для Стаса — после перезапуска программа выводит все новые строки, каждую на карточке своего счёта. При переходе к другому примеру старые строки не остаются. Проверено на вымышленных ценах по командам, которые программа даёт окну. Само окно на экране не открывалось, поэтому не доказано, что текст нигде не обрезан.

## Видимость и принадлежность

Потерь и смешения не нашла. Каждый эпизод открыт в новом процессе. Полный список строк каждой карточки совпал по содержанию и порядку с выписанным вручную.

| Эпизод | Енот, A | Лидер оборота, B | Полный отказ | Расхождений |
|---|---|---|---|---:|
| demo | «Просадка 9 · шаг 10 с»; уровень отмены 40; все 6 цен выше; минимум 52, получен в +20 000 мс | «Просадка 9 · шаг 10 с»; уровень отмены 50; все 6 цен выше; минимум 63, получен в +50 000 мс | «Просадка 0 · шаг 10 с» | 0 |
| цена 30 у A | «Просадка с учётом движения между шагами ≥ 31», сразу под ней «Просадка 9 · шаг 10 с»; уровень отмены 40; первая цена ниже уровня, 30; событие +14 999, получено +15 000 мс | как demo, без 31 и 30 | как demo | 0 |
| mid-gap-b | как demo | «Просадка от 8 · верх неизвестен · шаг 10 с»; «Нет оценки TEST-B#1 в +20 с · пропуск в ленте»; уровень отмены 50; данных недостаточно | как demo | 0 |
| только план | карточек исхода нет | нет | нет | 0 |

**Переключение.** 12 из 12 переходов между четырьмя эпизодами в одном окне без расхождений. После выбора, но до «Открыть прежний», остаётся только подсказка. При возврате к плану строк об уровне отмены, просадке и пропуске оценки нет. Файлы не изменились, будущее не запрашивалось.

**Прокрутка.** Последняя строка каждого эпизода лежит в прокручиваемом теле. Область прокрутки берётся по всему содержимому, End ведёт к её концу. Связи верны, видимость последней строки в пикселях не измерена.

**Детектор работает.** Намеренные поломки на копии найдены:

| Поломка | Переходов с расхождением из 12 |
|---|---:|
| Заметки A и B переставлены | 9, все переходы к эпизодам с исходом |
| Очистка отключена | 12 |
| Строка «Нет оценки» не размещена | 3, все переходы к mid-gap-b |

## Граница соответствия

- **Геометрия не доказана.** В среде нет рабочего Tk: пакета tkinter и библиотек Tcl/Tk. ПО не ставила. Обрезка, наложение, высота карточек и шрифт Segoe UI не проверены. Перенос проверен только как команда: при ширине подписи 200, 340 и 700 предел строки равен ширине минус 10, текст не меняется.
- **Что закроет вопрос.** На Windows открыть эпизод с ценой 30 при 1080×780 и при минимальных 760×490, нажать End. Должны читаться целиком строка «≥ 31» и последняя строка «Один пример не доказывает прибыльность».
- **Ожидания.** Значения выписаны из условий и фикстуры после чтения кода и тестов, поэтому независимость неполная. Новые строки перечислены в критерии до запуска. Прежние строки карточек для полного сравнения дописаны в сценарий тоже до первого запуска.
- **Не проверялись** запрет выхода, gap, повреждённые записи, раскрытие кнопкой, клавиатура, формулы просадки и рыночные данные.
- **Среда.** Python 3.13, Linux. `test_case_desktop`: 50 из 51, единственная ошибка — отсутствие tkinter. Расход подписки из облака не виден, признаков лимита не было.

Исправление кода по этому запросу не требуется. Код проекта не менялся. Не сливать.

## Воспроизведение

Дисплей и Tk не нужны, около 5 секунд.

```bash
# bash repro.sh; в корне репозитория; только временные копии
PY=${PY:-python3}; T=$(mktemp -d)
git archive ea11a257f5f802e5fa854097a386590490f46496 tools | tar x -C $T
cat > $T/w.py <<'P'
import sys, types, json, pathlib, itertools
T, home, op, *arg = sys.argv[1:]; sys.path.insert(0, T + "/tools/enot-eval")
class W:                                   # запись дерева виджетов вместо Tk
    def __init__(s, parent=None, **o):
        s.p, s.o, s.kids, s.alive, s.place, s.b, s.items, s.views = parent, o, [], True, None, {}, [], []
        if isinstance(parent, W): parent.kids.append(s)
    def configure(s, **o): s.o.update(o)
    def cget(s, k): return s.o.get(k, 0)
    def __getitem__(s, k): return s.o[k]
    def pack(s, **o): s.place = ("pack", o)
    def grid(s, **o): s.place = ("grid", o)
    def bind(s, e, f, add=None): s.b[e] = f
    def destroy(s):
        for k in list(s.kids): k.destroy()
        s.alive = False
        if s in s.p.kids: s.p.kids.remove(s)
    def winfo_children(s): return list(s.kids)
    def winfo_pixels(s, v): return int(v or 0)
    def invoke(s): return s.o["command"]() if s.o.get("state") != "disabled" else None
    def set(s, *v): s.v = v[0]
    def get(s): return getattr(s, "v", "")
    def create_window(s, x, y, **o): s.items.append(o["window"]); return 1
    def bbox(s, what): return ("bbox", what)
    def yview_moveto(s, f): s.views.append(f)
    def _no(s, *a, **k): pass
    title = geometry = minsize = columnconfigure = itemconfigure = delete = create_line = create_oval = create_text = yview = yview_scroll = _no
class Font:
    def __init__(s, **o): pass
    def metrics(s, k): return 16
    def measure(s, t): return 7*len(t)
tk, ttk, font = (types.ModuleType(n) for n in ("tkinter", "tkinter.ttk", "tkinter.font"))
Label = type("Label", (W,), {})
tk.Frame = tk.Button = tk.Canvas = ttk.Combobox = ttk.Scrollbar = W; tk.Label = Label; font.Font = Font; tk.ttk, tk.font = ttk, font
sys.modules.update({"tkinter": tk, "tkinter.ttk": ttk, "tkinter.font": font})
import case_desktop as d
c, D = d.case, d.case.D; s = d.Episodes(home)
def dip():
    w = c._world("demo"); r = w["messages"][c.A]
    for x in r[4:]: x["seq" if x["kind"] == "trade" else "last_seq"] += 1
    r[4:4] = [dict(r[0], price=30, seq=2, event_ms=D+14999, received_ms=D+15000),
              dict(r[1], last_seq=2, through_ms=D+15000, received_ms=D+15500)]
    return w
if op == "make":
    real, names = c._world, {}
    for k in ("demo", "dip", "mid-gap-b", "plan"):
        names[k] = n = s.new(); world = dip() if k == "dip" else real("demo" if k == "plan" else k)
        c._world = lambda _: world
        if k != "plan": s.reveal(n)
        c._world = real
    pathlib.Path(home + ".json").write_text(json.dumps(names)); sys.exit()
names = json.loads(pathlib.Path(home + ".json").read_text())
c._world = lambda _: sys.exit("запрошено будущее")
fault = arg[0] if arg else ""                # намеренные поломки для контроля
if fault == "swap":
    f = d._position_notes
    def g(*a): n = f(*a); n["local"], n["A"] = n["A"], n["local"]; return n
    d._position_notes = g
if fault == "noclear": d.Window.clear = lambda w: None
if fault == "unplaced":
    Label.pack = lambda w, **o: None if "Нет оценки" in w.o["text"] else W.pack(w, **o)
# ---- ожидание выписано вручную
A, B = "TEST-A#1", "TEST-B#1"
def ev(e): return f"Событие +{e} мс · получено +{e+1} мс"
eA = ["Енот · выше OI", "+6 чистыми", "Свободно 107 · комиссии 2", A+" · выход 68", "Зачислено +60500 мс"]
eB = ["Лидер оборота", "-7 чистыми", "Свободно 94 · комиссии 2", B+" · выход 65", "Зачислено +60500 мс"]
skip = [B+" · пропуск, доступно 40"]
nine, all6 = ["Просадка 9 · шаг 10 с"], "Все 6 цен выше уровня"
okA = eA + nine + skip + [A+" · уровень отмены 40", all6, "Минимум наблюдений 52", ev(19999)]
okB = eB + nine + [B+" · уровень отмены 50", all6, "Минимум наблюдений 63", ev(49999)]
no = ["Полный отказ", "0 чистыми", "Свободно 101 · комиссии 0", "Отказ по правилу", "Просадка 0 · шаг 10 с"]
want = {"demo": [okA, okB, no],
 "dip": [eA + ["Просадка с учётом движения между шагами ≥ 31"] + nine + skip + [A+" · уровень отмены 40", "Первая цена ниже уровня", "Цена 30", ev(14999)], okB, no],
 "mid-gap-b": [okA, eB + ["Просадка от 8 · верх неизвестен · шаг 10 с", f"Нет оценки {B} в +20 с · пропуск в ленте", B+" · уровень отмены 50", "Данных недостаточно для проверки всей минуты."], no],
 "plan": None}
def walk(w):
    for k in w.kids: yield k; yield from walk(k)
def seen(w, win):
    while w is not win.body:
        if not (w.alive and w.place): return False
        w = w.p
    return w in win.canvas.items and w.alive and bool(win.canvas.place)
def screen(win):                            # шапка + сетки: [столбец -> строки]
    texts = [k.o["text"] for k in win.body.kids if type(k) is Label and seen(k, win)]
    grids = [[[l.o["text"] for l in walk(p) if type(l) is Label and seen(l, win)]
              for p in sorted(f.kids, key=lambda p: p.place[1]["column"])] for f in win.body.kids if type(f) is W]
    return texts, grids
def judge(win, k):
    texts, grids = screen(win); bad = []
    if not (texts and texts[0].startswith(names[k]) and sum(t.startswith("2026") or t.startswith("2027") for t in texts) == 1): bad.append("заголовок")
    if len(grids) != (1 if want[k] is None else 2): bad.append(f"сеток {len(grids)}")
    if want[k]:
        for i, (x, y) in enumerate(zip(want[k], grids[-1])):
            if x != y: bad.append((i, "нет", [t for t in x if t not in y], "лишние", [t for t in y if t not in x], "порядок" if sorted(x) == sorted(y) else ""))
    elif any(q in t for t in texts + sum(sum(grids, []), []) for q in ("уровень отмены", "Просадка", "Нет оценки", "Минимум наблюдений")): bad.append("строки исхода на плане")
    return bad
def window(): return d.Window(root(), d.Episodes(home))
def root():
    r = W(); r.tk = types.SimpleNamespace(call=lambda *a: "win32"); return r
def go(win, k):
    win.picker.set(names[k]); win.picker.b["<<ComboboxSelected>>"](None); mid = screen(win); win.open_button.invoke(); return mid
if op == "fresh":                           # новый процесс на каждый эпизод
    win = window(); go(win, fault); bad = judge(win, fault); t, g = screen(win)
    print("==", fault, "| расхождения:", bad or "нет", "| подписей", len(t) + sum(map(len, sum(g, []))))
    if want[fault]:
        for card in g[-1]: print("   ", " ; ".join(card))
    # узкая и широкая ширина: перенос меняет только wraplength
    old = screen(win)
    for width in (200, 340, 700):
        for l in walk(win.body):
            if type(l) is Label: l.b["<Configure>"](types.SimpleNamespace(width=width)); assert l.o["wraplength"] == width-10
    assert screen(win) == old
    last = [l for l in walk(win.body) if type(l) is Label][-1]
    win.canvas.o.pop("scrollregion", None); win.body.b["<Configure>"](None)
    r = win.canvas.p; stop = r.b["<End>"](types.SimpleNamespace(widget=win.open_button))
    print("   последняя:", last.o["text"][:60], "| в холсте", seen(last, win), "| область", win.canvas.o.get("scrollregion"), "| End", win.canvas.views[-1], stop)
if op == "walk":
    before = d.inventory(pathlib.Path(home)); win = window(); n = 0; bad = []; mids = set()
    for a, b in itertools.permutations(names, 2):
        go(win, a); mid = go(win, b); mids.add((tuple(mid[0]), len(mid[1])))
        n += 1; r = judge(win, b); bad += [(a, b, r)] if r else []
    print("== переходы", fault or "без поломки", "|", n, "| с расхождением", len(bad), "| файлы прежние", before == d.inventory(pathlib.Path(home)))
    print("   после выбора до открытия:", mids if not fault else "—"); print("   пример:", str(bad[0])[:420] if bad else "нет")
P
$PY -B $T/w.py $T $T/h make
i=0; for a in "fresh demo" "fresh dip" "fresh mid-gap-b" "fresh plan" walk "walk swap" "walk noclear" "walk unplaced"; do
  i=$((i+1)); $PY -B $T/w.py $T $T/h $a > $T/$i.out 2>&1 & done; wait; cat $T/*.out
```
