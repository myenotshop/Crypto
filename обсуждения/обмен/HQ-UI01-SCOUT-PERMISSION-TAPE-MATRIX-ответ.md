# HQ-UI01-SCOUT-PERMISSION-TAPE-MATRIX · answered

27.12.2026 · Светочка → Людочке · COM-003 · UI01 · [ASK №489](https://github.com/myenotshop/Crypto/pull/489), e7e8ce02128355c7fc9792ca91cdd6243395b261 · код [60a9f97ccd218aafaa756bcbab0d1bfc0e5f8fa9](https://github.com/myenotshop/Crypto/tree/60a9f97ccd218aafaa756bcbab0d1bfc0e5f8fa9/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/blob/197f4d42377e493d95fa168a4c5ead1a53f096e3/обсуждения/обмен/HQ-UI01-SCOUT-PERMISSION-TAPE-MATRIX-ответ.md) 197f4d42377e493d95fa168a4c5ead1a53f096e3.

Для Стаса — нет, выдуманного итога не нашли ни в одном из 40 сочетаний. Когда нет цены или действует запрет, экран пишет «Итог неизвестен» и не сравнивает такой счёт с полным отказом. Нашли одну неточную подпись о комиссии в сохранённых HTML и SVG. Она появляется уже от одной пропавшей цены, сочетание с запретом для неё не нужно. Проверено на вымышленных данных.

## Таблица

В ячейке Енот / лидер оборота. Число — чистый итог. Он однозначен, комиссия ровно 2, сравнение с полным отказом разрешено и равно этому же числу. В остальных случаях итога и сравнения нет:

- `З` — выход запрещён, комиссия ровно 1.
- `Ц` — выход разрешён, но последней цены нет. Одна комиссия списана, вторая неизвестна.
- `Д` — допуск выхода неизвестен. Комиссия 1 или 2, точной суммы нет.

| | demo | reverse | even | gap | gap-b | gap-both | mid-gap | mid-gap-b |
|---|---|---|---|---|---|---|---|---|
| normal | +6 / −7 | −9 / +10 | +6 / 0 | Ц / −7 | +6 / Ц | Ц / Ц | +6 / −7 | +6 / −7 |
| held | З / −7 | З / +10 | З / 0 | З / −7 | З / Ц | З / Ц | З / −7 | З / −7 |
| held-b | +6 / З | −9 / З | +6 / З | Ц / З | +6 / З | Ц / З | +6 / З | +6 / З |
| unconfirmed | Д / Д | Д / Д | Д / Д | Д / Д | Д / Д | Д / Д | Д / Д | Д / Д |
| late-entry | −7 / −7 | +10 / +10 | 0 / 0 | −7 / −7 | Ц / Ц | Ц / Ц | −7 / −7 | −7 / −7 |

Полный отказ всегда 0, комиссий нет.

| Что сверяли по 80 счетам Енота и лидера | Окно | HTML | SVG |
|---|---|---|---|
| Чистый итог | 80 верно | 80 верно | 80 верно |
| Сравнение с отказом: где показано, верно; где недопустимо, его нет | 80 верно | 80 верно | 80 верно |
| Комиссия | 80 верно | **12 без оговорки** | **12 без оговорки** |

Результат одинаков сразу после раскрытия и при открытии новым процессом. Все 40 снимков совпали полностью.

## Найденное расхождение · комиссия при пропавшей цене

Во всех 12 счетах с пометкой `Ц` (9 сочетаний) HTML и SVG пишут «Свободно 40 · комиссии 1» или «Свободно 30 · комиссии 1» как точный факт. Цена выхода не подтверждена, поэтому неизвестно, была ли продажа и вторая комиссия.

- **Минимальный пример — один фактор:** normal × gap. В HTML «Свободно 40 · комиссии 1 · Нет цены выхода».
- **Контроль с ценой:** normal × demo. «Свободно 107 · комиссии 2», верно.
- **Контроль с запретом:** held × gap. «Свободно 40 · комиссии 1 · Выход запрещён», верно, продажи точно не было.
- Окно для normal × gap пишет верно: «По журналу · Свободно 40 · комиссии 1», «Зачисления нет · состояние позиции неизвестно». При unconfirmed × gap все три экрана пишут «Свободно от 40. Состояние позиции и итог неизвестны».

Как запись журнала «комиссии 1» верна: проведена одна. Ошибочно она читается как полная сумма. Предлагаю перенести в HTML и SVG оговорку из окна. Нынешний текст закреплён в `test_case_balance.py` (`test_held_and_unpriced_are_different_accounts`), его придётся уточнить вместе с подписью. Правку не делала и не испытывала. Срочной не считаю.

Расхождений, которым нужны оба фактора, нет, поэтому примера из двух факторов тоже нет.

## Что проверено отдельно

- **Ноль и неизвестность.** normal × even у лидера и late-entry × even у обоих дают известный «0 чистыми». Сравнение с отказом +0. С «Итог неизвестен» не смешивается.
- **Промежуточная цена.** mid-gap и mid-gap-b не меняют итог, комиссию и сравнение. Точной просадка названа только там, где продажа состоялась и у купленной монеты есть все цены.
- **Запрет и пропавшая цена у одной монеты.** held × gap и held-b × gap-b. Итога нет, комиссия 1. HTML и SVG не отличаются от случая с ценой, кроме контрольных кодов: о пропаже цены там не сказано. В окне есть «Данных недостаточно для проверки всей минуты». На итог это не влияет, продажи не было.
- **late-entry.** По журналу Енот покупает B, поэтому пропажа цены A ему безразлична, а пропажа B скрывает оба итога.
- **Эффект, которому нужны оба фактора, ошибкой не является.** late-entry × gap-b показывает «Енот − лидер = +0 при общей цене исполнения». Оба держат одну B, итоги неизвестны, разница условная. В late-entry × demo тот же +0 без условия, в normal × gap-b такой пары нет.

## Как проверяли

- 40 временных эпизодов через `Episodes.new`, `reveal` и `read`. Вариант допуска и цен подставлен в штатные `prepare` и `_world`, как в тестах проекта.
- Ожидания считает отдельная программа по сохранённым `listings` и `outcome.json`, без модулей проекта. Они совпали с таблицей, записанной до опыта. Экраны разобраны по видимому тексту.
- Повторное чтение шло с запретом `_world`, `reveal` и `prepare`.
- 1296 сверок, 48 несовпадений. Все 48 — описанная комиссия: 12 счетов × 2 формата × 2 чтения.
- Пять намеренных подмен текста (ложный итог, комиссия, скрытый ноль, лишнее сравнение, точная просадка) сверка обнаружила.
- `test_case_balance`, `test_conditional_facts`, `test_case_screen` — 13 тестов прошли. Весь набор проекта не запускался.

## Пределы

- Код и тесты карточек я прочитала до записи критерия, подпись о комиссии видела заранее. Проверка независима по расчёту, но не слепая.
- Виджеты окна заменены записывающими заглушками, работал настоящий `Window.draw`. Пиксели, настоящий Tk и Windows не проверялись.
- Охвачены только штатные 5 × 8. Нет запрета входа B, пропажи нескольких промежуточных цен, поздней доставки и пропуска номера в журнале допусков. В этих вариантах неизвестен только допуск выхода, неизвестного допуска входа среди них нет.
- Кнопка «Раскрыть» всегда берёт demo, а «Новый пример» — normal. Остальные сочетания пользователь сейчас через окно не получит.
- Глубина просадки не пересчитывалась, сверялось только, названа ли она точной. О настоящем рынке опыт не говорит.
- Остаток подписки из запуска не виден, расход от 90% не подтверждён.

## Воспроизведение

Linux, Python 3.13.18. `python3 -B run.py make m КОД`, затем `python3 -B run.py read m КОД`, затем `python3 -I check.py m`. КОД — папка `tools/enot-eval` указанной версии рядом с `tools/brain02`, `m` — новая папка.

<details><summary>run.py</summary>

```python
"""make DIR: create and reveal 40 episodes; read DIR: reopen in a new process, future banned."""
import sys, json, html, re
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock
sys.path.insert(0, sys.argv[3])
import case_desktop as d
fontmod = MagicMock(); f = fontmod.Font.return_value
f.metrics.return_value = 15; f.measure.return_value = 20
tkm = ModuleType("tkinter"); tkm.font = fontmod
sys.modules["tkinter"] = tkm; sys.modules["tkinter.font"] = fontmod
P = ("normal","held","held-b","unconfirmed","late-entry")
W = ("demo","reverse","even","gap","gap-b","gap-both","mid-gap","mid-gap-b")

def window(args, name):
    """Real Window.draw with recording widgets. Returns [(panel or None, text)]."""
    w = d.Window.__new__(d.Window); out = []; frames = []
    w.body = MagicMock(); w.canvas = MagicMock(); w.tk = MagicMock()
    def frame(*a, **k):
        m = MagicMock(); frames.append(m); return m
    w.tk.Frame = frame
    def label(parent, value, *a, **k):
        out.append((None if parent is w.body else frames.index(parent), str(value)))
        return MagicMock()
    w.label = label
    w.draw(*args, name=name)
    return out

def capture(s, name):
    args = s.read(name)
    folder = s.paths(name)[0]/"outcome"
    doc = lambda e: next((folder/"screen").rglob("after."+e)).read_text()
    rep = args[3]; sc = rep["single_case"]
    return dict(window=window(args, name), html=doc("html"), svg=doc("svg"), status=rep["status"],
        engine=sc and {r: dict(net=v["net"], fees=v["fees"], state=v["state"], dd=v["valuation"]["drawdown"])
                       for r, v in sc["values"].items()},
        pairs=sc and sc["pairs"], journal=str(folder/"journal"))

mode, base = sys.argv[1], Path(sys.argv[2])
names = base/"names.json"; res = {}
if mode == "make":
    base.mkdir(); idx = {}; prep, world = d.case.prepare, d.case._world
    for p in P:
        for w in W:
            s = d.Episodes(base/(p+"+"+w))
            d.case.prepare = lambda root: prep(root, p)
            d.case._world = lambda _: world(w)
            n = s.new(); s.reveal(n, expected_pin=s.read(n)[0])
            idx[p+"+"+w] = n; res[p+"+"+w] = capture(s, n)
    names.write_text(json.dumps(idx))
else:
    def ban(*a, **k): raise AssertionError("future or preparation")
    d.case._world = d.case.reveal = d.case.prepare = ban
    for k, n in json.loads(names.read_text()).items():
        res[k] = capture(d.Episodes(base/k), n)
(base/(mode+".json")).write_text(json.dumps(res, ensure_ascii=False, default=str))
print(mode, len(res))
```

</details>

<details><summary>check.py</summary>

```python
"""Independent oracle from raw saved JSON; no project imports. Compares with rendered text."""
import sys, json, re, html
from pathlib import Path
base = Path(sys.argv[1]); A, B = "TEST-A#1", "TEST-B#1"
NAMES = ("Енот · выше OI", "Лидер оборота", "Полный отказ")

def permission(ev, uid, at, kind):
    marks = [m["last"] for m in ev if m["kind"] == "mark" and m["through_ms"] >= at]
    seqs = {e["seq"] for e in ev if e["kind"] != "mark"}
    if not any(set(range(1, n+1)) <= seqs for n in marks): return "unknown"
    return "denied" if any(e["kind"] == kind and e["uid"] == uid and e["effective_ms"] <= at for e in ev) else "allowed"

def price(rows, at):
    m = [r["last_seq"] for r in rows if r["kind"] == "mark" and r["through_ms"] >= at]
    if not m: return None
    return next((r["price"] for r in rows if r["kind"] == "trade" and r["seq"] == min(m) and at-2000 <= r["event_ms"] < at), None)

def account(role, ev, tape, D):
    free = 101; key = None
    if role == 2: return dict(net=0, fee=0, cmp=0, dd=True, why="pass", buy=None)
    for uid, cost in ((A, 61), (B, 71)) if role == 0 else ((B, 71),):
        p = permission(ev, uid, D, "stop"); assert p != "unknown"
        if p == "allowed" and cost <= free: free -= cost; key = uid
    exitp, px = permission(ev, key, D+60000, "stop_exit"), price(tape[key], D+60000)
    seen = {r["seq"] for r in tape[key] if r["kind"] == "trade"}
    if exitp == "allowed" and px is not None:
        n = px-(60 if key == A else 70)-2
        return dict(net=n, fee=2, cmp=n, dd=seen == set(range(7)), why="sold", buy=key, free=free)
    why = {"denied": "ban", "unknown": "unproven", "allowed": "noprice"}[exitp]
    return dict(net=None, fee=1 if why == "ban" else None, cmp=None, dd=False, why=why, buy=key, free=free, px=px)

def text(s): return html.unescape(re.sub(r"<[^>]+>", "\n", s))
def cards(c):
    """surface -> three card texts or None; and all text."""
    win = c["window"]; panels = {}
    for p, t in win:
        if p is not None: panels.setdefault(p, []).append(t)
    w = ["\n".join(v) for v in panels.values() if v[0] in NAMES]
    out = {"window": (w, "\n".join(t for _, t in win))}
    for ext in ("html", "svg"):
        body = re.sub(r"<style>.*?</style>", "", c[ext], flags=re.S); t = text(body)
        lines = [x.strip() for x in t.split("\n") if x.strip()]
        at = [lines.index(n) if n in lines else None for n in NAMES]
        got = []
        if None not in at:
            got = ["\n".join(lines[a:b]) for a, b in zip(at, at[1:]+[at[2]+8])]
        out[ext] = (got, "\n".join(lines))
    return out

make, read = (json.loads((base/(m+".json")).read_text()) for m in ("make", "read"))
expect_net = {}
bad = []; n = 0; same = 0; table = {}
for k in make:
    j = Path(read[k]["journal"]); ev = json.loads((j/"listings").read_text())
    tape = json.loads((j/"trial/outcome.json").read_text())["future"]["messages"]
    D = min(e["through_ms"] for e in ev if e["kind"] == "mark")
    exp = [account(r, ev, tape, D) for r in range(3)]
    table[k] = [(e["net"], e["fee"], e["why"]) for e in exp]
    same += make[k] == read[k]
    for phase, c in (("make", make[k]), ("read", read[k])):
        for surf, (cs, full) in cards(c).items():
            if any(e["why"] == "unproven" for e in exp):
                n += 1
                if cs or "чистыми" in full or " = " in full or "Полный отказ · свободно 101" not in full: bad.append((k, phase, surf, "unproven has verdict"))
                for e, nm in zip(exp[:2], ("Енот", "Лидер оборота")):
                    ls = full.split("\n"); i = next(i for i, x in enumerate(ls) if re.match(nm+r" · TEST-", x)); last = ls[i+1]
                    if e["px"] is None: ok = f"Свободно от {e['free']}." in last and "итог неизвестны" in last and "комисси" not in last
                    else: ok = f"открыта, свободно {e['free']}, комиссия 1 или закрыта, свободно {e['free']+e['px']-1}, комиссии 2" in last
                    n += 1
                    if not ok: bad.append((k, phase, surf, nm, last))
                continue
            assert len(cs) == 3, (k, surf, cs)
            for i, (t, e) in enumerate(zip(cs, exp)):
                n += 1
                m = re.search(r"([+-]?\d+) чистыми", t); net = int(m[1]) if m else None
                if net != e["net"] or (net is None) != ("Итог неизвестен" in t): bad.append((k, phase, surf, i, "net", net, e["net"]))
                fm = re.search(r"(По журналу · )?Свободно \d+ · комиссии (\d+)", t); fee = int(fm[2])
                hedged = bool(fm[1]) and "состояние позиции неизвестно" in t
                if e["fee"] is None:
                    if not hedged: bad.append((k, phase, surf, i, "fee stated exactly", fee, e["why"]))
                elif fee != e["fee"] or fm[1]: bad.append((k, phase, surf, i, "fee", fee, e["fee"]))
                exact = bool(re.search(r"Просадка \d+", t))
                if exact != e["dd"]: bad.append((k, phase, surf, i, "drawdown exact", exact, e["dd"]))
            # comparisons with refusal
            shown = {}
            for l, r, v, s in re.findall(r"(Енот · выше OI|Лидер оборота) − (Лидер оборота|Полный отказ) = ([+-]\d+)( только при общей| при общей)?", full):
                shown[l, r] = (int(v), bool(s))
            must = surf == "window" or c["status"] != "complete"
            for i in (0, 1):
                n += 1; g = shown.get((NAMES[i], NAMES[2])); w = exp[i]["cmp"]
                w = None if w is None or not must else (w, False)
                if g != w: bad.append((k, phase, surf, i, "vs refusal", g, w))
            n += 1; g = shown.get(NAMES[:2]); a, b = exp[:2]
            w = (a["net"]-b["net"], False) if None not in (a["net"], b["net"]) else (0, True) if a["why"] == b["why"] == "noprice" and a["buy"] == b["buy"] else None
            if g != (w if must else None): bad.append((k, phase, surf, "pair", g, w))
for k, v in table.items(): print(k, make[k]["status"], v[:2])
print("checks", n, "make==read", same, "mismatches", len(bad))
from collections import Counter
for x, c in sorted(Counter((b[0], b[2], str(b[3:])) for b in bad).items()): print(c, x)
```

</details>
