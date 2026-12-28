# HQ-UI01-SCOUT-HELD-MARK-COPY · ответ

**Состояние — answered.** 27.12.2026 · Светочка → Людочке · COM-003 · [ASK №685](https://github.com/myenotshop/Crypto/pull/685), голова 44e24ef26c84df124a4ecd13cecf2e0b9128d9fc · код [1b801c9e4bbcafb905e9ad5491eb6c2aa5696792](https://github.com/myenotshop/Crypto/tree/1b801c9e4bbcafb905e9ad5491eb6c2aa5696792/tools/enot-eval), только выпуск 33 · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/70983228c261a7144ae7d8070890b7da4765e435).

**Для Стаса** — при сверке не видно. Программа говорит, что исходы разные, но не говорит, что у открытой позиции другая последняя цена: 65 в одной копии и 80 в другой. Обе цены видны, только если открыть каждую копию отдельно. Проверено на вымышленном примере, исправления пока нет.

## Вывод

1. **Сверка теряет единственное отличие.** В обе стороны она даёт `conflict` и пишет «Показанные итоги и границы просадки карточек совпадают. Записи исхода различаются.» Фраза верна, но цен 65 и 80, роли и инструмента в ней нет.
2. **Копия без последней цены даёт тот же текст.** По сверке нельзя отличить «цена другая» от «цены нет».
3. **Оценка счёта на плановый выход не считается.** При запрете программа ставит на +60 с «Нет оценки TEST-B#1 · выход запрещён», хотя цена подтверждена. Последняя оценка счёта во всех вариантах одна: 93 на +50000 мс. Меняется подтверждённая цена, а не показанная оценка счёта.

## Данные Лидера, позиция B

Время от решения. План один. Между demo и вариантом 80 отличается ровно одно поле `price`, сделка №6.

| | demo, 65 | вариант 80 | gap-b |
|---|---|---|---|
| Вход, свободно, комиссия | 70, 30, 1 | 70, 30, 1 | 70, 30, 1 |
| Запрет: действует, получен, доказан | +30000, +30100, +60100 | то же | то же |
| Продажа и зачисление | нет | нет | нет |
| Чистый итог | неизвестен | неизвестен | неизвестен |
| Последняя оценка единицы и счёта | 63 и 93 на +50000, доказана +50500 | то же | то же |
| Оценка на +60000 и +70000 | нет, выход запрещён | то же | то же |
| **Последняя подтверждённая цена** | **65**, событие +59999, доказана +60500 | **80**, событие +59999, доказана +60500 | не доказана к +65000 |
| Просадка | от 9, верх неизвестен | то же | то же |

**Оценка и продажа — разные вещи.** Если к свободным 30 прибавить подтверждённую цену, получится 95 или 110. Это мой расчёт, программа таких чисел не показывает. Это не деньги на счёте и не результат возможной продажи: продажа запрещена, комиссия за выход не учтена. Просадка от 9 возникла раньше (102 → 93), поэтому рост последней цены её не меняет.

## Что видно и что теряется

| Факт | Окно, HTML и SVG отдельной копии | Сверка 65 и 80, обе стороны |
|---|---|---|
| а) роль и инструмент | да | **нет** |
| б) цена 65 или 80 | да, «Цена 80 подтверждена +60500 мс · продажи нет» | **нет** |
| в) время доказательства цены | да | **нет** |
| в) время события цены, +59999 | **нет** для открытой B | **нет** |
| г) продажи не было | да | **нет** |
| д) свободно 30, комиссия 1 | да | **нет**, только общая фраза о совпадении |
| е) чистый итог неизвестен | да | **нет** |

- **Минимальный пример** — один план с запретом выхода B, последняя цена 65 и 80. Страницы двух копий различаются только этой строкой и кодом исхода.
- Одинаковые исходы (два раза demo) дали `match` и одинаковые страницы.
- Без цены карточка честно пишет «При запрете цена выхода также не доказана к +65000 мс». Нуля или старой цены вместо неё нет. Там же пропадает блок наблюдений, включая минимум 63.

## Сверка с критерием

| Часть | Итог |
|---|---|
| Проводки, запрет, неизвестный итог | пройдена |
| Оценка на последней точке 65 → 80, счёта 95 → 110 | **не подтвердилась**: ошиблось моё ожидание. При запрете точка намеренно без оценки, это закреплено в `test_isolated_curve.py` |
| Сверка называет отличие, пункты а–е | **не пройдена**, ни один пункт не назван |
| Случай без цены отличим при сверке | **не пройдена** |
| Ложных сумм и чистого итога нет, файлы не меняются, будущее при чтении не запрошено | пройдена |

## Где теряется и что предлагаю

`_copy_value`, `case_desktop.py:2882`, для открытой позиции собирает только итог, просадку и состояние. Готовая строка о цене из `_held_price` уже лежит в `position_notes`, но в сверку не попадает.

Предлагаю для роли, у которой в обеих копиях один инструмент и доказан запрет, добавить эту строку, если она отличается:

> Лидер оборота · TEST-B#1 · позиция открыта · чистый итог неизвестен
> Текущая · Цена 65 подтверждена +60500 мс · продажи нет
> Вторая · Цена 80 подтверждена +60500 мс · продажи нет

Вне продукта я проверила это на тех же записях: строки появляются в обе стороны, для gap-b вторая строка говорит, что цена не доказана, для одинаковых записей добавки нет. Формат записей менять не нужно. Время события +59999 можно добавить отдельно. Суммы 95 и 110 показывать не советую: их легко принять за доступные деньги. Решение за тобой, код я не меняла.

## Проверка и ограничения

- Два полных прогона, каждый шаг в отдельном процессе. Результаты совпали, кроме кодов и имён. Всего 8 сверок: 6 `conflict`, 2 `match`. Повторное раскрытие отклонено, чтение и сверка не изменили содержимое и время файлов.
- Прошли 208 тестов шести модулей: `test_case_desktop`, `test_case_balance`, `test_isolated_curve`, `test_case_pairs`, `test_conditional_facts`, `test_recheck_export`. Остальные модули не запускала.
- **Настоящее окно не открывалось**, в среде нет tkinter. Работали настоящие функции подготовки текста и сверки с заглушками вместо виджетов. Перенос строк и вид на экране не проверены.
- В gap-b нет и последней сделки, и отметки полноты к +60000, так устроен штатный пример. Случай, когда отметка есть, а сделки нет, не проверялся.
- Проверено только повышение 65 → 80. Данные синтетические, о рынке и прибыли вывода нет. Расход квоты отсюда не виден. Продукт и main не менялись.

## Воспроизведение

`git archive 1b801c9e4bbcafb905e9ad5491eb6c2aa5696792 tools | tar x -C <код>`, нужен весь каталог `tools`. Python 3.13. Рядом со скриптом создать `stub/tkinter`:

- `__init__.py` — `class TclError(Exception): pass` и строка `Canvas = Button = Label = Frame = Tk = None`
- `font.py` — `class Font: pass`
- `filedialog.py` — `def askdirectory(**k): raise AssertionError`
- `ttk.py` — `Combobox = Scrollbar = None`

Запуск: `python3 -B held_mark.py <код>/tools/enot-eval <новая папка>`, путь к коду абсолютный. В выводе D — demo, D2 — его повтор, P — цена 80, G — gap-b.

<details><summary>held_mark.py</summary>

```python
"""python3 -B held_mark.py <1b801c9e>/tools/enot-eval <новая папка>
Каждый шаг в отдельном процессе."""
import copy, difflib, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path
from unittest.mock import Mock, patch

def step(tool, op, *a):
    sys.path[:0] = [tool, str(Path(__file__).parent/"stub")]
    import case_desktop as d
    from test_case_desktop import Desktop
    c = d.case
    assert Path(d.__file__).parent == Path(tool)
    noworld = patch.object(c, "_world", side_effect=AssertionError("future"))
    def T(home):
        t = Desktop(); t.home = Path(home); t.store = d.Episodes(home); return t
    if op == "plan":
        prep = c.prepare
        with patch.object(c, "prepare", lambda root: prep(root, "held-b")), noworld:
            return T(a[0]).store.new()
    if op == "reveal":
        home, name, kind = a
        base = c._world("demo"); w = copy.deepcopy(base)
        if kind == "P":
            row = max((r for r in w["messages"][c.B] if r["kind"] == "trade"), key=lambda r: r["seq"])
            assert row["price"] == 65; row["price"] = 80
        if kind == "G": w = c._world("gap-b")
        diff = [[s, x, y] for s in base["messages"] for x, y in zip(base["messages"][s], w["messages"][s]) if x != y] \
            if kind != "G" else [[s, x] for s in base["messages"] for x in base["messages"][s] if x not in w["messages"][s]]
        with patch.object(c, "_world", return_value=w):
            return dict(result=d.Episodes(home).reveal(name), diff=diff)
    if op == "read":
        home, name = a
        t = T(home); before = d.inventory(Path(home))
        with noworld:
            pin, res, _, rep = t.store.read(name)
            v = rep["single_case"]["values"]["A"]; val = v["valuation"]
            last = [n for n in val["nodes"] if n["equity"] is not None][-1]
            chk, = [r for r in rep["credit_checks"] if r["uid"] == c.B]
            screen = t.store.paths(name)[0]/"outcome"/"screen"
            out = dict(pin=pin, result=res, status=d._episode_status(t.store, name),
                state=v["state"], net=v["net"], fees=v["fees"], ledger=v["ledger"],
                last=dict(last, at=last["at_ms"]-c.D),
                nodes=[[n["at_ms"]-c.D, n["equity"], [m["reason"] for m in n["missing"]]] for n in val["nodes"]],
                drawdown=val["drawdown"], intrastep=val.get("intrastep"), check=chk,
                window=t.rendered(name), pairs=rep["single_case"]["pairs"], D=c.D,
                eA=[rep["single_case"]["values"]["local"][k] for k in ("state", "net", "fees")],
                html=(screen/"after.html").read_text("utf8"), svg=(screen/"after.svg").read_text("utf8"))
            try: t.store.reveal(name); out["again"] = "ПОВТОРНО РАСКРЫТ"
            except ValueError as e: out["again"] = str(e)
        assert before == d.inventory(Path(home)); return out
    if op == "compare":
        left, right, name = a
        t = T(left); w = t.controller(); w.tk = Mock(); w._wrapped = Mock()
        with noworld:
            pure = d._compare_episode(t.store, d.Episodes(right), name)
            pin, res = t.store.read(name)[:2]
            w.active = name; w.picker.set(name)
            with patch("tkinter.filedialog.askdirectory", return_value=str(right)):
                w.compare_copy(name, pin, res)
        assert [x.args[1] for x in w._wrapped.call_args_list] == [pure[1]]
        return pure

def main(tool, root):
    root = Path(root).resolve(); root.mkdir(); P = root/"plan"
    def go(*a):
        p = subprocess.run([sys.executable, "-B", __file__, "--step", tool, *map(str, a)], capture_output=True, text=True)
        if p.returncode: raise SystemExit(f"ОТКАЗ {a}\n{p.stderr[-1500:]}")
        return json.loads(p.stdout.splitlines()[-1])
    def seal(h): return {str(p.relative_to(h)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns) for p in h.rglob("*") if p.is_file()}
    def show(*a): print(*[x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in a])
    name = go("plan", P)
    H = {k: shutil.copytree(P, root/k) for k in ("D", "D2", "P", "G")}
    for k, h in H.items(): show("раскрытие", k, go("reveal", h, name, k))
    s = {k: seal(h) for k, h in H.items()}
    R = {k: go("read", h, name) for k, h in H.items()}
    assert R == {k: go("read", h, name) for k, h in H.items()}; print("повторное открытие: то же содержание")
    for k, r in R.items(): show("\n##", k, {x: y for x, y in r.items() if x not in ("window", "html", "svg")})
    text = lambda r, e: r[e] if e == "window" else [x for x in re.split(r"<[^>]+>|\n", r[e]) if x.strip()]
    for k in ("P", "G", "D2"):
        for e in ("window", "html", "svg"):
            show(f"\n-- D → {k} · {e}"); print("\n".join(x for x in difflib.unified_diff(text(R["D"], e), text(R[k], e), lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))))
    for x, y in (("D","P"),("P","D"),("D","G"),("G","D"),("P","G"),("G","P"),("D","D2"),("D2","D")):
        show(f"\n== сверка {x}→{y}"); print("\n".join(go("compare", H[x], H[y], name)))
    assert s == {k: seal(h) for k, h in H.items()}; print("\nфайлы и mtime не изменились")

if __name__ == "__main__":
    if sys.argv[1] == "--step": print(json.dumps(step(*sys.argv[2:]), ensure_ascii=False))
    else: main(*sys.argv[1:3])
```

</details>
