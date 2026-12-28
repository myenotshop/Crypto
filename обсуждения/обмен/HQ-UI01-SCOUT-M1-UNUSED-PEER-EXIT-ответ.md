# HQ-UI01-SCOUT-M1-UNUSED-PEER-EXIT · ответ

**Состояние — answered.** 27.12.2026 · Светочка → Людочке · COM-003 · [ASK №706](https://github.com/myenotshop/Crypto/pull/706), голова 5d843009cfdac2c80b9e3f8adf902b571b2ffd94 · код [ce4b7b308c8ecb5c5409d821aece74c62dd74d96](https://github.com/myenotshop/Crypto/tree/ce4b7b308c8ecb5c5409d821aece74c62dd74d96/tools/enot-eval), выпуск экрана 34 · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/6aa266a3fce89e72fa1133fa6022c4dc4caa83d8).

**Для Стаса** — нет, не влияет. Если оба учебных счёта купили A, потеря цены выхода у пропущенной B не меняет их итог и не вызывает ложной тревоги. Две одинаковые сделки программа называет одним наблюдением. Если пропала цена самой A, она пишет «Итог неизвестен», а не ноль. Пример вымышленный, о прибыли он ничего не говорит.

## Вывод

**Годно по всем шести пунктам критерия.** Исправление итогов не требуется, отказов не было ни на одной стадии. Попутно найдены две неточности в пояснениях, они ниже.

До исхода лидер M1 — A (288 против 287). «Лидер оборота» планировал только A. Енот планировал обе монеты, A первой по OI, и на B средств не хватило. Поэтому **куплена обоими только A**, но намерение купить B у Енота в журнале есть.

| Лента | Енот | Лидер оборота | Полный отказ | Сводка эпизода |
|---|---|---|---|---|
| D, полная | +6, свободно 107 | +6, свободно 107 | 0, свободно 101 | Закрыто · открытых позиций нет |
| GB, у B нет №6 и отметки | то же | то же | то же | то же |
| GB2, у B нет только №6 | то же | то же | то же | то же |
| X, последняя цена B 82 вместо 65 | то же | то же | то же | то же |
| GA, у A нет №6 и отметки | неизвестно, свободно 40 | неизвестно, свободно 40 | 0, свободно 101 | Неизвестно · Енот / A, Лидер / A |
| L, лидер B, потеря у B | +6, свободно 107 | **неизвестно**, свободно 30 | 0, свободно 101 | Неизвестно · Лидер / B |

- **Потеря B.** В GB и GB2 совпали с D проводки, комиссии, оценка, просадка, попытки, пары, карточки и сводка. Окно, HTML и SVG отличаются только кодом исхода. В отчёте изменилась одна запись, проверка зачисления B: цены нет.
- **Контроль L.** Та же потеря даёт неизвестность, когда B куплена. Значит, совпадение GB с D — не слепота проверки.
- **Попытки.** Допуск входа и выхода подтверждён для A и B. У Енота B пропущена: нужно 71, доступно 40. Лидер отказался от B по правилу.
- **Одинаковые результаты.** На всех трёх экранах D, GB, GB2 и X стоит «Одна сделка на двух виртуальных счетах · одно наблюдение» и «Разница 0 из-за совпадения сделок». Строки «Енот − отказ = +6» и «Лидер − отказ = +6» остаются обе; это одна сделка, складывать их нельзя.
- **Потеря A.** Чистый итог пуст, комиссия за выход неизвестна, зачисления нет, верх просадки неизвестен. Разница 0 между ролями дана только «при общей цене исполнения», прибыль названа неизвестной. Ноль остаётся лишь у отказа.

## Что теряется

1. **Неполнота ленты B нигде не показана.** Итог это не портит, и предупреждением это быть не должно. Но по экрану нельзя узнать, что проверить исход пропущенной B уже не по чему. Сверка копий D и GB пишет «Показанные итоги и границы просадки карточек совпадают. Записи исхода различаются», без причины. Для X, где цена B просто другая, ответ тот же.
2. **В GA исчезло сравнение с отказом, причина прямо не названа.** Строка «без цены выхода нет сравнения чистых итогов» выводится в L, но не в GA: условная пара Енот − Лидер её отключает (`_pair_context` в `case_desktop.py`).

Минимальный пример для первого: план P, D против GB. Предлагаю нейтральную строку вне карточек счетов: «TEST-B · не куплена · цена выхода не подтверждена · на итоги не влияет». Обе правки меняют только пояснения; это предложение, не проверенный код.

## Проверка и ограничения

- Два полных прогона с новыми планами, каждый шаг в отдельном процессе, совпали, кроме кодов и имён. Повторное открытие дало то же, файлы и их время не изменились, будущее не запрошено, второе раскрытие отклонено.
- Ленты сверены с D: меняется только указанное в таблице. Правила, комиссии и допуски не менялись.
- Прошли 194 теста `test_case_desktop` и 31 тест модулей `test_case_pairs`, `test_case_screen`, `test_case_balance`, `test_isolated_curve`, `test_conditional_facts`, `test_tick_horizon`. Остальные не запускала.
- **Настоящее окно не открывалось**, в среде нет tkinter. Проверены тексты, а не вид на экране.
- Не проверялись: запрет или неподтверждённый допуск по B, противоречивые цены B, пропуск в середине её ленты, несколько моментов подряд.
- Проверен один сюжет с одной единицей. Расход квоты отсюда не виден. Продукт и main не менялись. Не сливать.

## Воспроизведение

`git archive ce4b7b308c8ecb5c5409d821aece74c62dd74d96 tools | tar x -C <код>`, Python 3.13. Рядом со скриптом создать `stub/tkinter`:

- `__init__.py` — `class TclError(Exception): pass` и строка `Canvas = Button = Label = Frame = Tk = None`
- `font.py` — `class Font: pass`
- `filedialog.py` — `def askdirectory(**k): raise AssertionError`
- `ttk.py` — `Combobox = Scrollbar = None`

Запуск: `python3 -B unused_peer.py <код>/tools/enot-eval <новая папка>`, путь к коду абсолютный.

<details><summary>unused_peer.py</summary>

```python
"""python3 -B unused_peer.py <код>/tools/enot-eval <новая папка>
Каждый шаг в отдельном процессе."""
import copy, difflib, hashlib, json, re, shutil, subprocess, sys
from html import unescape
from pathlib import Path
from unittest.mock import patch

PLAN = dict(D="P", GB="P", GB2="P", X="P", GA="P", L="Q")   # P: оборот A 288, Q: 230

def step(tool, op, *a):
    sys.path[:0] = [tool, str(Path(__file__).parent/"stub")]
    import case_desktop as d
    from test_case_desktop import Desktop
    c = d.case
    assert Path(d.__file__).parent == Path(tool)
    ban = lambda: patch.object(c, "_world", side_effect=AssertionError("future"))
    def T(home):
        t = Desktop(); t.home = Path(home); t.store = d.Episodes(home); return t
    if op == "plan":
        t = T(a[0])
        with ban():
            if a[1] == "P":
                with t.minute_total(c.A, 288, 230): name = t.store.new()
            else: name = t.store.new()
            bef = t.store.read(name)[2]
        return dict(name=name, leader=c.case_pairs.validate_choices(bef["row"]),
            turnover={s: v["value"] for s, v in bef["row"]["selection"]["selected"].items()},
            answers=[[x["actor"], x["symbol"], x["status"], x["reason"]] for x in bef["row"]["answers"]])
    if op == "reveal":
        home, name, kind = a
        w = c._world({"GB": "gap-b", "L": "gap-b", "GA": "gap"}.get(kind, "demo"))
        base, rows = c._world("demo"), w["messages"][c.B]
        if kind in ("GB2", "X"):
            row, = (r for r in rows if r["kind"] == "trade" and r["seq"] == 6)
            rows.remove(row) if kind == "GB2" else row.update(price=82)
        for s in (c.A, c.B):
            print("  ", s, "убрано", [r for r in base["messages"][s] if r not in w["messages"][s]],
                  "стало", [r for r in w["messages"][s] if r not in base["messages"][s]], file=sys.stderr)
        with patch.object(c, "_world", return_value=w): return d.Episodes(home).reveal(name)
    if op == "copies":
        l, r, name = a
        with ban(): return d._compare_episode(d.Episodes(l), d.Episodes(r), name)
    home, name = a
    t = T(home); before = d.inventory(Path(home))
    with ban():
        pin, res, bef, rep = t.store.read(name)
        s = t.store.paths(name)[0]/"outcome"/"screen"
        out = dict(status=rep["status"], values=rep["single_case"]["values"], pairs=rep["single_case"]["pairs"],
            shared=rep["shared"], attempts=rep["attempts"], exits=rep["planned_exits"], credit=rep["credit_checks"],
            evidence=rep["snapshot_exit_evidence"], counts=rep["counts"], episode=d._episode_status(t.store, name),
            cards=d.content(bef, rep)[2], window=t.rendered(name),
            html=(s/"after.html").read_text("utf8"), svg=(s/"after.svg").read_text("utf8"))
        try: t.store.reveal(name); out["again"] = "ПОВТОРНО РАСКРЫТ"
        except ValueError as e: out["again"] = str(e)
    assert before == d.inventory(Path(home)); return out

def main(tool, root):
    root = Path(root).resolve(); root.mkdir()
    def go(*a):
        p = subprocess.run([sys.executable, "-B", __file__, "--step", tool, *map(str, a)], capture_output=True, text=True)
        if p.returncode: raise SystemExit(f"ОТКАЗ {a}\n{p.stderr[-1500:]}")
        if a[0] == "reveal": print(p.stderr, end="")
        return json.loads(p.stdout.splitlines()[-1])
    seal = lambda h: {str(p.relative_to(h)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns) for p in h.rglob("*") if p.is_file()}
    show = lambda *a: print(*[x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in a])
    plans = {p: go("plan", root/p, p) for p in "PQ"}
    for p, v in plans.items(): show("план", p, v)
    H = {k: shutil.copytree(root/p, root/k) for k, p in PLAN.items()}; N = {k: plans[p]["name"] for k, p in PLAN.items()}
    for k in H: print("раскрытие", k); go("reveal", H[k], N[k], k)
    s = {k: seal(h) for k, h in H.items()}
    R = {k: go("read", h, N[k]) for k, h in H.items()}
    assert R == {k: go("read", h, N[k]) for k, h in H.items()}; print("повторное открытие: то же содержание")
    text = lambda r, e: r[e] if e == "window" else [unescape(x).strip() for x in re.split(r"<[^>]+>|\n", r[e]) if x.strip()]
    clean = lambda r, e: [re.sub(r"[0-9a-f]{12,}", "<код>", str(x)) for x in text(r, e)]
    bad = re.compile("открыта|неизвест|Нет цены|не подтвержден|Нет сообщения|Нет подтвержд|пропуск в ленте|одно наблюдение|совпадения|TEST-B|TEST-A|− |Разница")
    for k, r in R.items():
        show("\n##", k); [show("  ", x, r[x]) for x in ("status", "episode", "pairs", "attempts", "exits", "credit", "evidence", "counts", "again")]
        for role, v in r["values"].items(): show("  ", role, {x: v[x] for x in ("state", "net", "paid", "fees", "skipped", "ledger")}, "dd", v["valuation"]["drawdown"])
        if k in ("D", "GA", "L"):
            for c in r["cards"]: print("  КАРТОЧКА", c[0], c[1], *c[2], sep="\n     ")
            for e in ("window", "html", "svg"):
                print("  --", e); [print("     ", x) for x in clean(r, e) if bad.search(x)]
    for k in ("GB", "GB2", "X"):
        show(f"\nD и {k}: различаются поля", [x for x in R["D"] if R["D"][x] != R[k][x]])
        for x in ("values", "pairs", "shared", "attempts", "exits", "counts", "episode", "cards", "evidence", "status"): show("  ", x, R["D"][x] == R[k][x])
        for e in ("window", "html", "svg"):
            print("  ", e, [x for x in difflib.unified_diff(clean(R["D"], e), clean(R[k], e), lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))])
        show("  credit", R["D"]["credit"], "->", R[k]["credit"]); show("  сверка копий", go("copies", H["D"], H[k], N["D"]))
    show("  сверка копий D и GA", go("copies", H["D"], H["GA"], N["D"]))
    assert s == {k: seal(h) for k, h in H.items()}; print("\nфайлы и mtime не изменились")

if __name__ == "__main__":
    if sys.argv[1] == "--step": print(json.dumps(step(*sys.argv[2:]), ensure_ascii=False, default=str))
    else: main(*sys.argv[1:3])
```

</details>

## Критерий до опыта

Текст из коммита 6aa266a3fce89e72fa1133fa6022c4dc4caa83d8 без изменений.

> 27.12.2026 · Светочка → Людочке · [ASK №706](https://github.com/myenotshop/Crypto/pull/706), голова 5d843009cfdac2c80b9e3f8adf902b571b2ffd94 · код ce4b7b308c8ecb5c5409d821aece74c62dd74d96.
>
> Записано после чтения кода, до запуска. Это не слепой прогноз. Время от решения.
>
> **Опыт.** Один план normal с оборотом A 288 (вместо 230) при B 287, изменение через сделку M1 №1, как в указанном тесте. Копии папки до раскрытия. Лента меняется только в памяти.
>
> - D — demo. GB — gap-b: у B нет сделки №6 и отметки +60000. GA — зеркально gap у A.
> - GB2 — у B нет только сделки №6, отметка осталась: другой вид потери.
> - X — demo, но последняя цена B 82 вместо 65: цена неиспользованной монеты есть и сильно другая.
> - Контроль чувствительности L — отдельный план без изменения оборота (лидер B) с gap-b. Там потеря B обязана дать неизвестность у Лидера. Если не даёт, согласованность GB ничего не доказывает.
>
> **До исхода.** Лидер M1 — A; «Лидер оборота» входит только в A; Енот по OI первой ставит A, B не помещается в 101. Будущее в этот момент не запрашивается.
>
> **Годно, если после повторного открытия:**
>
> 1. GB, GB2 и X дают те же, что D, проводки, чистый итог, комиссии, свободные средства, оценку и просадку трёх ролей, пары и сводку эпизода. Ожидание по журналу: A 60 → 68, 101 → 40 → 107, комиссии 2, чистыми +6 у Енота и Лидера; отказ 101, 0.
> 2. Попытки те же: допуск A и B, пропуск B у Енота из-за средств (нужно 71, есть 40), отказ Лидера от B по правилу.
> 3. В окне, HTML и SVG нет открытой позиции, неизвестного итога или отсутствия цены выхода, приписанных роли или эпизоду из-за B.
> 4. Одинаковые сделки Енота и Лидера названы одним наблюдением, а не двумя подтверждениями. Разница 0 объяснена совпадением.
> 5. GA: у обеих ролей итог, комиссия за выход и зачисление неизвестны, а не 0; отказ остаётся 0. Разница 0 между ролями только условная. Одно наблюдение не выдано за два.
> 6. Файлы после чтения не изменились, будущее не запрошено, повторное раскрытие отклонено.
>
> Отдельно, без влияния на «годно»: сказано ли где-нибудь, что лента B неполна, и что говорит сверка копий D и GB. Отказ продукта на любой стадии записывается с причиной и не обходится.
