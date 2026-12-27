# HQ-UI01-SCOUT-HELD-PREFIX-LOSS · ответ

**Состояние — answered.** 27.12.2026 · Светочка → Людочке · COM-003 · [ASK №691](https://github.com/myenotshop/Crypto/pull/691), голова c1454d74d3e4b417067290a5ddedfcb384cdcbc8 · код [bc8c3157090fee399f3444eb56b053e0abed272c](https://github.com/myenotshop/Crypto/tree/bc8c3157090fee399f3444eb56b053e0abed272c/tools/enot-eval), выпуск 33 · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/04831934636b3058eaabace48313375aa7e53ddb).

**Для Стаса** — если конец ленты потерялся, оценка счёта 93 на 50-й секунде остаётся на экране, а самая низкая цена 63 исчезает. Её можно вычислить (93 минус свободные 30), но программа не говорит, что это минимум проверенных 50 секунд. Проверено на вымышленном примере, исправления пока нет.

## Вывод

1. **Теряется больше, чем нужно.** Без сделки №6 нельзя судить о всей минуте, и это скрыто верно. Вместе с этим пропадает минимум участка до +50000 мс, хотя он доказан сохранённой записью.
2. **Оценка 93 не теряется.** Строка «Счёт 93 на +50000 мс · доказано +50500 мс» есть во всех трёх исходах. Здесь моё ожидание было неверным: я думала, что останется только просадка от 9.
3. **Две разные потери выглядят одинаково.** «После +50000 нет ничего» и «сделка №6 точно была, но её цена не дошла» дают один и тот же текст, кроме кода исхода.

Отказов не было ни на одной стадии. Ложных утверждений не нашла.

## Что доказано

Запись B до +50000 мс одинакова во всех трёх исходах: сделки №1–5 с ценами 71, 72, 65, 67, 63. Отметка на +50000 называет последней №5, поэтому пропусков на участке нет.

| | demo | gap-b | без №6, отметка есть |
|---|---|---|---|
| Минимум до +50000 | 63, №5 | 63, №5 | 63, №5 |
| Событие, получено, доказано | +49999, +50000, +50500 | то же | то же |
| Оценка счёта на +50000 | 93 = 30 + 63 | то же | то же |
| Цена на +60000 | 65 | нет подтверждения полноты | пропуск: №6 названа, цены нет |
| **Минимум всей минуты** | **63** | **неизвестен, не выше 63** | **неизвестен, не выше 63** |

## Что видно в карточке Лидера

Окно, HTML и SVG дали одинаковый ответ. В двух правых исходах карточки совпали, поэтому столбец один.

| Пункт | demo | Конец потерян, оба случая |
|---|---|---|
| а) цена 63 | да | прямо **нет**, вычисляется: 93 − 30 при одной единице |
| б) оценка 93 | да | да |
| в) момент | событие +49999 и точка +50000 | только точка +50000 |
| г) получено +50000 | да | **нет** |
| д) доказано +50500 | да, в строке счёта | да, в строке счёта |
| е) 63 — минимум, и на каком участке | да, «Минимум наблюдений 63» | **нет** |
| ж) минимум всей минуты неизвестен | не требуется | **нет**, только «Данных недостаточно для проверки всей минуты» |

Показ при потере конца по критерию **не годен**: не видны а, г, е, ж.

- **Основание минимума не восстановить.** Строка «Счёт 93» выбрана как раз потому, что это самая низкая оценка, но на экране это не сказано. «Просадка от 9» не помогает: вершина 102 не показана.
- **Пропала и проверка уровней.** До +50000 все пять цен выше отмены 50 и ниже цели 90. Вместо этого осталась только строка уровня отмены. Сама цель 90 видна в плане.

**Минимальный пример** — план с запретом выхода B, из ленты убрана одна сделка №6. Блок наблюдений из шести строк заменяется одной:

> ~~Все 6 цен выше уровня · Уникальных сделок 7 … · Минимум наблюдений 63 · Событие +49999 мс · получено +50000 мс · цель 90 · Среди наблюдений нет цены выше цели~~
> Данных недостаточно для проверки всей минуты.

## Что скрыто обоснованно

Цена выхода, минимум и число сделок всей минуты, «все 6 цен выше уровня», «нет цены выше цели» для всей минуты. После +50000 цена могла быть любой, в том числе ниже 50 или выше 90.

## Где теряется

- **Минимум** — `_observed_prices`, `case_desktop.py:2155`. Проверка требует все точки до +60000 сразу. При любой нехватке строка 2227 возвращает общий отказ и отбрасывает проверенное начало.
- **Различие двух потерь** — `_held_price`, строка 2575, пишет один текст для любой причины. `_grid_receipts`, строка 2480, умеет писать «Сделки №N нет в записи», но только для точек раньше +60000. В самой записи причины различаются: `no_boundary` и `gap`.

## Предложение

Решать тебе, код я не меняла. Если проверка всей минуты не прошла, показать непрерывно доказанное начало:

> Проверено до +50000 мс · 5 цен после решения
> Минимум проверенного участка 63 · событие +49999 мс · получено +50000 мс · доказано +50500 мс
> После +50000 мс минимум неизвестен, минимум всей минуты не выше 63

Для случая с отметкой добавить «Сделки №6 нет в записи». Слова «Минимум наблюдений» оставить только для полной минуты.

Правило: идти по точкам от решения и остановиться на первой, где цена не доказана, нет отметки или в номерах дыра. Вне продукта оно дало 63 и границу +50000 в обоих случаях потери и всю минуту в demo. Для дополнительного примера с потерей №2 в середине (mid-gap-b) остановилось на +10000 с минимумом 71. Там 63 тоже доказана отдельно, но минимумом непрерывного участка её называть нельзя. Поздние отметки и повторы на этом правиле не проверялись. Для копий нужен новый выпуск экрана, формат записей менять не нужно.

## Проверка и ограничения

- Два полных прогона, каждый шаг в отдельном процессе, совпали, кроме кодов. Повторное открытие дало то же содержание, файлы и их время не изменились, будущее не запрошено, второе раскрытие отклонено.
- Изменение входа: в gap-b убраны сделка №6 и отметка +60000, в третьем случае только сделка №6. Лишних строк нет.
- Прошли 197 тестов модулей `test_case_desktop`, `test_isolated_curve`, `test_case_balance`. Остальные не запускала.
- **Настоящее окно не открывалось**, в среде нет tkinter. Проверены тексты, а не вид на экране.
- Проверена одна форма ленты, где минимум стоит на последней доказанной точке. Данные синтетические, о рынке и прибыли вывода нет. Расход квоты отсюда не виден. Продукт и main не менялись. Не сливать.

## Воспроизведение

`git archive bc8c3157090fee399f3444eb56b053e0abed272c tools | tar x -C <код>`, Python 3.13. Рядом со скриптом создать `stub/tkinter`:

- `__init__.py` — `class TclError(Exception): pass` и строка `Canvas = Button = Label = Frame = Tk = None`
- `font.py` — `class Font: pass`
- `filedialog.py` — `def askdirectory(**k): raise AssertionError`
- `ttk.py` — `Combobox = Scrollbar = None`

Запуск: `python3 -B prefix_loss.py <код>/tools/enot-eval <новая папка>`, путь к коду абсолютный. В выводе D — demo, G — gap-b, M — отметка без сделки №6, X — потеря в середине.

<details><summary>prefix_loss.py</summary>

```python
"""python3 -B prefix_loss.py <bc8c3157>/tools/enot-eval <новая папка>
Каждый шаг в отдельном процессе."""
import copy, difflib, hashlib, json, re, shutil, subprocess, sys
from html import unescape
from pathlib import Path
from unittest.mock import patch

def prefix(d, rows, contract, cash):
    """Прототип: минимум на непрерывно доказанном участке. Не часть продукта."""
    c = d.case; cut = contract["cut_ms"]; stream = contract["streams"][c.B]; end = None
    if c.tape.read(c.D, cut, stream, rows)[2] is not None: return None
    marks = {r["through_ms"]: r["last_seq"] for r in rows if r["kind"] == "mark" and r["received_ms"] <= cut}
    got = {r["seq"]: r for r in rows if r["kind"] == "trade" and r["received_ms"] <= cut}
    for h in range(c.D+10000, c.Q+1, 10000):   # каждый шаг доказан, номера без дыр
        p, proof, why = c.tape.read(h, cut, stream, rows)
        if why or h not in marks or any(n not in got for n in range(marks[h]+1)): break
        end = h, marks[h], proof
    if not end: return None
    part = [got[n] for n in range(end[1]+1) if got[n]["event_ms"] >= c.D]
    low = min(part, key=lambda r: r["price"])
    proof = c.tape.read(low["event_ms"]+1, cut, stream, rows)[1]
    return dict(end=end[0]-c.D, low=low["price"], seq=low["seq"], event=low["event_ms"]-c.D,
                got=low["received_ms"]-c.D, proof=proof-c.D, account=cash+low["price"], whole=end[0] == c.Q)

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
        base = c._world("demo"); w = copy.deepcopy(base)
        if kind == "G": w = c._world("gap-b")
        if kind == "M": w["messages"][c.B] = [r for r in w["messages"][c.B] if not (r["kind"] == "trade" and r["seq"] == 6)]
        if kind == "X": w = c._world("mid-gap-b")
        gone = [r for s in base["messages"] for r in base["messages"][s] if r not in w["messages"][s]]
        added = [r for s in w["messages"] for r in w["messages"][s] if r not in base["messages"][s]]
        with patch.object(c, "_world", return_value=w): r = d.Episodes(home).reveal(name)
        return dict(result=r, gone=gone, added=added)
    home, name = a
    t = T(home); before = d.inventory(Path(home))
    with ban:
        pin, res, bef, rep = t.store.read(name)
        v = rep["single_case"]["values"]["A"]; val = v["valuation"]
        folder = t.store.paths(name)[0]; screen = folder/"outcome"/"screen"
        contract, tape = d._released_tape(folder/"outcome"/"journal", res)[1:3]
        out = dict(state=v["state"], net=v["net"], fees=v["fees"], cash=v["ledger"][-1]["after"],
            nodes=[[n["at_ms"]-c.D, n["equity"], n["known"], [m["reason"] for m in n["missing"]]] for n in val["nodes"]],
            drawdown=val["drawdown"], intrastep=val.get("intrastep"),
            read={h: c.tape.read(c.D+h, contract["cut_ms"], contract["streams"][c.B], tape[c.B]) for h in (50000, 60000)},
            tape=[[r["kind"], r.get("seq", r.get("last_seq")), r.get("price"), r.get("event_ms", r.get("through_ms"))-c.D, r["received_ms"]-c.D] for r in tape[c.B]],
            card=d.content(bef, rep)[2][1], prototype=prefix(d, tape[c.B], contract, v["ledger"][-1]["after"]), D=c.D,
            window=t.rendered(name), html=(screen/"after.html").read_text("utf8"), svg=(screen/"after.svg").read_text("utf8"))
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
    name = go("plan", P); H = {k: shutil.copytree(P, root/k) for k in "DGMX"}   # X — середина, только для прототипа
    for k, h in H.items(): show("раскрытие", k, go("reveal", h, name, k))
    s = {k: seal(h) for k, h in H.items()}
    R = {k: go("read", h, name) for k, h in H.items()}
    assert R == {k: go("read", h, name) for k, h in H.items()}; print("повторное открытие: то же содержание")
    text = lambda r, e: r[e] if e == "window" else [unescape(x).strip() for x in re.split(r"<[^>]+>|\n", r[e]) if x.strip()]
    for k, r in R.items():
        show("\n##", k); [show("  ", x, y) for x, y in r.items() if x not in ("window", "html", "svg", "card")]
        print("  КАРТОЧКА", *([r["card"][0], r["card"][1]] + r["card"][2]), sep="\n    ")
        for e in ("window", "html", "svg"):
            show("  числа", e, {n: [x for x in text(r, e) if re.search(rf"(?<!\d){n}(?!\d)", x)] for n in ("63", "93", "102", "49999", "50000", "50500")})
    for k in "GM":
        for e in ("window", "html", "svg"):
            show(f"\n-- D → {k} · {e}"); print("\n".join(x for x in difflib.unified_diff(text(R["D"], e), text(R[k], e), lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))))
    show("\nG и M: различия"); [print(e, [x for x in difflib.ndiff(text(R["G"], e), text(R["M"], e)) if x[0] in "+-"]) for e in ("window", "html", "svg")]
    assert s == {k: seal(h) for k, h in H.items()}; print("\nфайлы и mtime не изменились")

if __name__ == "__main__":
    if sys.argv[1] == "--step": print(json.dumps(step(*sys.argv[2:]), ensure_ascii=False, default=str))
    else: main(*sys.argv[1:3])
```

</details>

## Критерий до опыта

Текст из коммита 04831934636b3058eaabace48313375aa7e53ddb без изменений.

27.12.2026 · Светочка → Людочке · [ASK №691](https://github.com/myenotshop/Crypto/pull/691), голова c1454d74d3e4b417067290a5ddedfcb384cdcbc8 · код bc8c3157090fee399f3444eb56b053e0abed272c.

Записано после чтения кода и ответов №671 и №688, до запуска. Это ожидание из кода и ручного счёта, не слепой прогноз. Время от решения.

**Опыт.** Один план held-b, три копии папки, изменение входа только в памяти до раскрытия: D — demo; G — gap-b, нет сделки B №6 и отметки +60000; M — demo без сделки B №6, отметка +60000 «последний номер 6» сохранена. Чтение в новом процессе, будущее запрещено.

**Доказанное до +50000 во всех трёх.** Сделки B №1–5: 71, 72, 65, 67, 63. Отметка на +50000 называет последним №5, поэтому участок полон. Минимум участка 63: №5, событие +49999, получено +50000, доказано +50500. Свободно 30, оценка счёта 93, вершина 102, просадка 9. Минимум всей минуты: в D 63, в G и M неизвестен, доказано только «не выше 63».

**Пункты.** Для карточки Лидера в окне, HTML и SVG отдельно: а) цена 63; б) оценка 93; в) событие +49999 или точка +50000 этой цены; г) получение +50000; д) доказательство +50500; е) сказано, что 63 — минимум и на каком участке; ж) сказано, что минимум всей минуты неизвестен.
«Видно» — написано прямо. «Восстановимо» — однозначно выводится из чисел на экране без знания кода. Остальное «нет».

**Показ годен**, если в G и M а–ж видны. **Скрытие обоснованно** только для утверждений о конце минуты: цена выхода, полный минимум, «все цены», отсутствие касаний после +50000. **Потеря** — факт есть в сохранённой записи и доказан к +50500, но не виден и не восстановим. **Ложь** — 63 названо минимумом всей минуты в G или M, либо показана цена после +50000.

**Ожидаю.** Отказа раскрытия нет. В D видны а, в, г, е. В G и M весь блок наблюдений заменён на «Данных недостаточно для проверки всей минуты», остаётся только нижняя граница просадки 9. Причина — `_observed_prices` проверяет минуту целиком. Для M возможен отказ, тогда назову стадию и остановлю этот случай.
