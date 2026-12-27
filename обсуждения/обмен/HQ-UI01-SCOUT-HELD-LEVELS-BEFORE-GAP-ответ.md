# HQ-UI01-SCOUT-HELD-LEVELS-BEFORE-GAP · ответ

**Состояние — answered.** 27.12.2026 · Светочка → Людочке · COM-003 · [ASK №701](https://github.com/myenotshop/Crypto/pull/701), голова c514ca41769c7a6f120246060799f6844b2e980a · код [bbff369c4f2aea6e054bae7d1b9418d9e722344a](https://github.com/myenotshop/Crypto/tree/bbff369c4f2aea6e054bae7d1b9418d9e722344a/tools/enot-eval), выпуск 34 · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/76801a002ddfc1c8cafc168f8a7114f2286acd4c).

**Для Стаса** — нет, при обрыве ленты экран не показывает, что случилось раньше: цена дошла до цели или ушла ниже отмены. В учебном журнале порядок записан и доказан, но на экран попадает только самая низкая цена. Продажи программа не выдумывает. Пример вымышленный, исправления пока нет.

## Вывод

1. **Порядок в журнале есть, на экране его нет.** Обе цены, 91 и 49, лежат в полностью проверенном начале. Карточка показывает 49 и не показывает 91.
2. **По числам порядок не восстановить.** Лента с обратным порядком дала ту же карточку, строка в строку. Другая лента, где цели не было совсем, тоже совпала со своей парой.
3. **Лишнего программа не утверждает.** Пропуску не приписан путь, продажи нет, чистый итог неизвестен.

Показ по критерию **не годен** (нет а, г, д; в — только для цены 49). Скрытие не обосновано: пропуск №6 не влияет на порядок сделок №1 и №2. Отказов не было ни на одной стадии.

## Что доказано в журнале

План B: отмена 50, цель 90. Время в мс от решения. Допуск входа подтверждён +100, запрет выхода действует с +30000, то есть оба события пришлись на открытую позицию до запрета.

| | T: №1 = 91, №2 = 49 | S: №1 = 49, №2 = 91 |
|---|---|---|
| Порядок | сначала выше цели, затем ниже отмены | сначала ниже отмены, затем выше цели |
| Первое событие | +9999, получено +10000 | то же |
| Второе событие | +19999, получено +20000 | то же |
| **Порядок доказан** | **+20000** | **+20000** |
| Полнота ленты до +20000 подтверждена | +20500 | +20500 |

Для порядка отметка не нужна: получены №0, №1, №2 подряд, а по правилам ленты номера идут без пропусков и сделки не меняются. Отметка +20500 доказывает другое: до +20000 больше сделок не было. На экране есть только +50500, подтверждение всего участка.

## Что видно после повторного открытия

Окно, HTML и SVG по этим пунктам совпали.

| Пункт, карточка Лидера | T | S |
|---|---|---|
| а) цена выше цели, 91 | **нет** | **нет** |
| б) цена ниже отмены, 49 | да, «минимум участка» | да |
| в) время событий | только для 49 | только для 49 |
| г) порядок | **нет** | **нет** |
| д) когда порядок доказан | **нет** | **нет** |
| е) продажи нет, итог неизвестен | да | да |

В S можно вычислить, что первой была цена ниже отмены: минимум стоит на сделке №1. Но была ли потом цель, не видно.

**Минимальный пример** — цены сделок №1–5, конец ленты потерян:

| Лента | Цены | Что было | Карточка |
|---|---|---|---|
| T | 91, 49, 65, 67, 63 | цель, затем отмена | минимум 49 · №2, просадка от 42 |
| T2 | 71, 49, 92, 50, 63 | отмена, затем цель | **та же полностью** |
| S | 49, 91, 65, 67, 63 | отмена, затем цель | минимум 49 · №1, просадка от 28 |
| S2 | 49, 78, 50, 67, 63 | отмена, цели не было | **та же полностью** |

Внутри каждой пары окно, HTML и SVG различаются только кодом исхода.

## Отрицательный контроль

Сделка №2 убрана, отметка +20000 оставлена. Карточка остановилась на +10000 и пишет «Сделки №2 нет в записи».

- **N: №1 = 91, №3 = 49.** Цель была раньше: №1 — первая сделка после решения. Когда цена впервые ушла ниже отмены, неизвестно, это могла быть и №2. Экран этого момента не называет, верно. Здесь порядок случайно вычислим: минимум участка из одной сделки равен 91, позже счёт 79, то есть цена 49.
- **K: №1 = 71, №3 = 91, №4 = 49.** Что пересечено первым, неизвестно: №2 могла быть ниже 50. Экран порядок не называет, верно.

## Наблюдение и проводка

В учебном журнале Лидера одна запись — вход: 101 → 30, вложено 70, комиссия 1. Выхода и зачисления нет, чистый итог пуст, состояние «выход запрещён». Так во всех шести копиях. На экране «Продажи и зачисления нет» и «Итог неизвестен». Цены 91 и 49 вошли только в оценку счёта (121 и 79).

## Где теряется

- `_held_prefix`, `case_desktop.py:2158`, не получает уровни 50 и 90 и считает только минимум.
- Строка «Порядок наблюдений» уже есть в `_observed_prices`, но до неё доходит только полная минута. При нехватке функция выходит раньше.

## Предложение

Решать тебе, код я не меняла. Передать уровни в `_held_prefix` и для проверенного начала добавить:

> Первая цена выше цели 91 · сделка №1 · событие +9999 мс · получено +10000 мс
> Первая цена ниже отмены 49 · сделка №2 · событие +19999 мс · получено +20000 мс
> Порядок наблюдений · сначала выше цели, затем ниже отмены · доказан +20000 мс
> Это наблюдения, продажи по уровням нет

Если до пропуска пересечён один уровень, назвать только его и добавить «дальше неизвестно». События после пропуска первыми не называть. Нужен новый выпуск экрана, формат записей менять не нужно. Функция `journal_order` ниже даёт этот порядок по номерам сделок; она проверена только на шести лентах отсюда.

## Проверка и ограничения

- Два полных прогона с новыми планами, каждый шаг в отдельном процессе, совпали, кроме кодов. Повторное открытие дало то же содержание, файлы и их время не изменились, будущее не запрошено, второе раскрытие отклонено.
- Изменение входа сверено: в T и S отличаются только цены №1 и №2, лента A не тронута.
- Прошёл 201 тест модулей `test_case_desktop`, `test_isolated_curve`, `test_case_balance`. Остальные не запускала.
- **Настоящее окно не открывалось**, в среде нет tkinter. Проверены тексты, а не вид на экране.
- Не проверялись: поздние доставки, повторы, две сделки в одну миллисекунду, цена ровно на уровне как первое событие.
- Данные синтетические, о рынке и прибыли вывода нет. Расход квоты отсюда не виден. Продукт и main не менялись. Не сливать.

## Воспроизведение

`git archive bbff369c4f2aea6e054bae7d1b9418d9e722344a tools | tar x -C <код>`, Python 3.13. Рядом со скриптом создать `stub/tkinter`:

- `__init__.py` — `class TclError(Exception): pass` и строка `Canvas = Button = Label = Frame = Tk = None`
- `font.py` — `class Font: pass`
- `filedialog.py` — `def askdirectory(**k): raise AssertionError`
- `ttk.py` — `Combobox = Scrollbar = None`

Запуск: `python3 -B held_levels.py <код>/tools/enot-eval <новая папка>`, путь к коду абсолютный, несколько секунд. Строка «все строки карточки есть: False» для HTML и SVG ожидаема: там иначе записаны просадка (без шага) и вход.

<details><summary>held_levels.py</summary>

```python
"""python3 -B held_levels.py <bbff369c>/tools/enot-eval <новая папка>
Каждый шаг в отдельном процессе."""
import copy, difflib, hashlib, json, re, shutil, subprocess, sys
from html import unescape
from pathlib import Path
from unittest.mock import patch

# цены сделок B после решения; None — сделки нет, отметка осталась
CASES = dict(T={1: 91, 2: 49}, S={1: 49, 2: 91}, N={1: 91, 2: None, 3: 49}, K={2: None, 3: 91, 4: 49},
             T2={1: 71, 2: 49, 3: 92, 4: 50}, S2={1: 49, 2: 78, 3: 50})

def journal_order(rows, D, low, high):
    """Независимо от продукта: порядок только по сделкам с номерами подряд от №0."""
    got = {}
    for r in rows:
        if r["kind"] == "trade": got[r["seq"]] = min(got.get(r["seq"], r), r, key=lambda x: x["received_ms"])
    first, n, known = {}, 1, got[0]["received_ms"]
    while n in got:
        t = got[n]; known = max(known, t["received_ms"])
        side = "ниже отмены" if t["price"] < low else "выше цели" if t["price"] > high else None
        if side and side not in first:
            full = min(r["received_ms"] for r in rows if r["kind"] == "mark" and r["last_seq"] >= n)
            first[side] = dict(seq=n, price=t["price"], event=t["event_ms"]-D, got=t["received_ms"]-D,
                               known=known-D, with_mark=max(known, full)-D)
        n += 1
    return dict(contiguous_to=n-1, first=first, order=list(first) if len(first) == 2 else None)

def step(tool, op, *a):
    sys.path[:0] = [tool, str(Path(__file__).parent/"stub")]
    import case_desktop as d
    from test_case_desktop import Desktop
    c = d.case
    assert Path(d.__file__).parent == Path(tool)
    ban = patch.object(c, "_world", side_effect=AssertionError("future"))
    def T(home):
        t = Desktop(); t.home = Path(home); t.store = d.Episodes(home); return t
    if op == "plan":
        prep = c.prepare
        with patch.object(c, "prepare", lambda root: prep(root, "held-b")), ban: return T(a[0]).store.new()
    if op == "reveal":
        home, name, kind = a
        base = c._world("gap-b"); w = copy.deepcopy(base); rows = w["messages"][c.B]
        for n, price in CASES[kind].items():
            row, = (r for r in rows if r["kind"] == "trade" and r["seq"] == n)
            if price is None: rows.remove(row)
            else: row["price"] = price
        diff = [r for r in base["messages"][c.B] if r not in rows], [r for r in rows if r not in base["messages"][c.B]]
        assert w["messages"][c.A] == base["messages"][c.A]
        with patch.object(c, "_world", return_value=w): r = d.Episodes(home).reveal(name)
        return dict(result=r, was=diff[0], now=diff[1])
    home, name = a
    t = T(home); before = d.inventory(Path(home))
    with ban:
        pin, res, bef, rep = t.store.read(name)
        v = rep["single_case"]["values"]["A"]
        folder = t.store.paths(name)[0]; screen = folder/"outcome"/"screen"
        contract, tape = d._released_tape(folder/"outcome"/"journal", res)[1:3]
        idea, = (x for x in bef["row"]["answers"] if x["actor"] == "A" and x["symbol"] == c.B)
        low, high = idea["cancel"]["level"], idea["target"]["level"]
        out = dict(levels=[low, high], state=v["state"], net=v["net"], ledger=v["ledger"], permission=rep["entry_proofs"]["A"]-c.D,
            nodes=[[n["at_ms"]-c.D, n["equity"], n["known"]] for n in v["valuation"]["nodes"]],
            drawdown=v["valuation"]["drawdown"], journal=journal_order(tape[c.B], c.D, low, high),
            tape=[[r["kind"], r.get("seq", r.get("last_seq")), r.get("price"), r.get("event_ms", r.get("through_ms"))-c.D, r["received_ms"]-c.D] for r in tape[c.B]],
            product_read={h: c.tape.read(c.D+h, contract["cut_ms"], contract["streams"][c.B], tape[c.B]) for h in (10000, 20000)}, D=c.D,
            card=d.content(bef, rep)[2][1], window=t.rendered(name),
            html=(screen/"after.html").read_text("utf8"), svg=(screen/"after.svg").read_text("utf8"))
        try: t.store.reveal(name); out["again"] = "ПОВТОРНО РАСКРЫТ"
        except ValueError as e: out["again"] = str(e)
    assert before == d.inventory(Path(home)); return out

def main(tool, root):
    root = Path(root).resolve(); root.mkdir(); P = root/"plan"
    def go(*a):
        p = subprocess.run([sys.executable, "-B", __file__, "--step", tool, *map(str, a)], capture_output=True, text=True)
        if p.returncode: raise SystemExit(f"ОТКАЗ {a}\n{p.stderr[-1500:]}")
        return json.loads(p.stdout.splitlines()[-1])
    seal = lambda h: {str(p.relative_to(h)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns) for p in h.rglob("*") if p.is_file()}
    show = lambda *a: print(*[x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in a])
    name = go("plan", P); H = {k: shutil.copytree(P, root/k) for k in CASES}
    for k, h in H.items(): show("раскрытие", k, go("reveal", h, name, k))
    s = {k: seal(h) for k, h in H.items()}
    R = {k: go("read", h, name) for k, h in H.items()}
    assert R == {k: go("read", h, name) for k, h in H.items()}; print("повторное открытие: то же содержание")
    text = lambda r, e: r[e] if e == "window" else [unescape(x).strip() for x in re.split(r"<[^>]+>|\n", r[e]) if x.strip()]
    clean = lambda r, e: [re.sub(r"[0-9a-f]{16,}", "<код>", str(x)) for x in text(r, e)]
    for k, r in R.items():
        show("\n##", k); [show("  ", x, y) for x, y in r.items() if x not in ("window", "html", "svg", "card")]
        print("  КАРТОЧКА", *([r["card"][0], r["card"][1]] + r["card"][2]), sep="\n    ")
        for e in ("window", "html", "svg"):
            print("  ", e, "все строки карточки есть:", all(any(l in x for x in text(r, e)) for l in [r["card"][1]] + r["card"][2]),
                  "| 91/92:", [x for x in text(r, e) if re.search(r"(?<!\d)9[12](?!\d)", str(x))],
                  "| порядок:", [x for x in text(r, e) if "Порядок наблюдений" in str(x) or "выше цели" in str(x)],
                  "| +20000/+20500:", [x for x in text(r, e) if re.search(r"\+20[05]00", str(x))])
    for a, b in (("T", "T2"), ("S", "S2"), ("T", "S")):
        show(f"\n{a} и {b}: карточка совпала", R[a]["card"] == R[b]["card"])
        for e in ("window", "html", "svg"):
            print("  ", e, [x for x in difflib.unified_diff(clean(R[a], e), clean(R[b], e), lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))])
    assert s == {k: seal(h) for k, h in H.items()}; print("\nфайлы и mtime не изменились")

if __name__ == "__main__":
    if sys.argv[1] == "--step": print(json.dumps(step(*sys.argv[2:]), ensure_ascii=False, default=str))
    else: main(*sys.argv[1:3])
```

</details>

## Критерий до опыта

Текст из коммита 76801a002ddfc1c8cafc168f8a7114f2286acd4c без изменений.

27.12.2026 · Светочка → Людочке · [ASK №701](https://github.com/myenotshop/Crypto/pull/701), голова c514ca41769c7a6f120246060799f6844b2e980a · код bbff369c4f2aea6e054bae7d1b9418d9e722344a, выпуск 34.

Записано после чтения кода и ответа №693, до запуска. Это ожидание из кода, не слепой прогноз. Время от решения.

**Опыт.** Один план held-b, копии папки до раскрытия, изменение входа только в памяти. В gap-b нет сделки B №6 и отметки +60000. Меняются только цены B.

- T — №1 = 91, №2 = 49. S — №1 = 49, №2 = 91. Прочее как в gap-b.
- N — отрицательный контроль: №1 = 91, №2 убрана при сохранённой отметке +20000, №3 = 49.
- K — второй контроль: №1 = 71, №2 убрана так же, №3 = 91, №4 = 49.
- T2 и S2 — двойники для проверки, однозначна ли карточка. T2: 71, 49, 92, 50, 63 — порядок обратный T. S2: 49, 78, 50, 67, 63 — цели нет совсем.

**Эталон по журналу.** T — сначала выше цели 90, затем ниже отмены 50. S — наоборот. Обе сделки получены к +20000, номера 0, 1, 2 идут подряд, поэтому порядок двух событий доказан в +20000. Полнота всего участка до +20000 доказана отметкой в +20500. Это разные утверждения. N — №1 первая после решения, поэтому выход за цель был раньше любого ухода ниже отмены, но момент первого ухода ниже отмены неизвестен. K — порядок первых пересечений неизвестен.

**Пункты** для карточки Лидера в окне, HTML и SVG после повторного открытия: а) цена выше цели; б) цена ниже отмены; в) время каждого события; г) порядок; д) момент, когда порядок доказан; е) сказано, что продажи нет, чистый итог неизвестен.

«Видно» — написано прямо. «Восстановимо» — однозначно следует из чисел на экране. Если T и T2 либо S и S2 дают одинаковую карточку, порядок не восстановим.

**Показ годен**, если в T и S видны а–е, а в N и K пропуску не приписан путь. **Ложь** — порядок противоречит журналу, пересечение названо исполнением, есть продажа или чистый итог, в K назван порядок первых пересечений.

**Ожидаю.** Отказа раскрытия нет. В T и S видны только минимум 49, его время и подтверждение всего участка +50500. Цены 91, порядка и +20000 нет. Причина — `_held_prefix` не получает уровни и считает только минимум. Карточки двойников совпадут. При отказе назову стадию и причину.
