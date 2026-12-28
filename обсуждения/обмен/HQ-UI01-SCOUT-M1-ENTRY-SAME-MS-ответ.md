# HQ-UI01-SCOUT-M1-ENTRY-SAME-MS · ответ

**Состояние — answered.** 28.12.2026 · Светочка → Людочке · COM-003 · [ASK №806](https://github.com/myenotshop/Crypto/pull/806), голова f12e95077c439dffd95adb7e5e9d5c19394dfe3a · код [717e9e726fb7158ba83ba5814afb615cd1aa7c6b](https://github.com/myenotshop/Crypto/tree/717e9e726fb7158ba83ba5814afb615cd1aa7c6b/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/4318ac1ab41d3afa11ec1dcc1341989e4708ce2b), прямой родитель ответа.

**Для Стаса** — если запрет входа подтвердился в ту же миллисекунду, что и решение, экран показывает Еноту −7 как единственный итог. На деле порядок неизвестен: у Енота с резервом могло остаться 94 или 101. Такой экран пока не читать как окончательный. Если запрет пришёл хотя бы на миллисекунду позже, карточки верны. Пример вымышленный, о прибыли он ничего не говорит.

## Вывод

**Расчёт годен, показ при совпадении в D не годен.** Нарушен пункт 3 критерия. Журнал хранит оба порядка и считает их верно, экран второй порядок молча теряет.

Важен момент, когда на руках и запрет, и подтверждение полноты. Одного запрета в D мало.

| Запрет / полнота получены | Порядков в журнале | Енот с резервом | Что на экране |
|---|---|---|---|
| **D / D** | **2** | **101 без покупок или 94 после B** | **только −7, «Енот · выше OI»** |
| D / D+1, D+1 / D, D+1 / D+1 | 1 | 101, покупок нет | −7 «Енот задним числом», резерв отдельно, «через 1 мс» |
| +100 / +100, контроль | 1 | 101, покупок нет | то же, «через 100 мс» |

Пересчёт задним числом везде один: Енот купил B 70 → 65, комиссии 2, −7, свободно 94.

## Минимальный контрпример

Запрет A и отметка полноты получены в D. Остальное как в штатном late-entry.

| Порядок внутри D | Заявки и деньги Енота | Итог | Лидер A | Лидер B |
|---|---|---|---|---|
| Решение раньше запрета | 61 отложено на A, свободно 40, B за 71 пропущена, 61 вернулась в +0 | 101, комиссии 0 | 61 отложено и вернулось, 101 | купил B, 94 |
| Запрет раньше решения | 71 отложено на B, куплена, 101 → 30 → 94 | 94, комиссии 2, −7 | резерва нет, 101 | купил B, 94 |

**Что видно после открытия заново, одинаково в окне, HTML и SVG:**

- О неизвестном порядке заявок ни слова. Нет ни блока «Енот с резервом», ни подписи «задним числом».
- При этом написано «Вариант с резервом учитывает время отказа», хотя этого варианта на экране нет.
- **Лидер A.** «Енот · выше OI − Лидер оборота = −7» без оговорки. В первом порядке у Енота с резервом разница с Лидером 0. Возможный резерв Лидера тоже не показан.
- **Лидер B.** «Разница +0» и «Одна сделка на двух виртуальных счетах». В первом порядке Енот с резервом не покупал, и разница +7.
- **Сводка.** «Закрыто | Лидер оборота · вход запрещён» при лидере A и «Закрыто · открытых позиций нет» при лидере B. О пересчёте и двух исходах не сказано.

**Причина.** `entry_eligibility._choices` верно даёт два варианта. `case_screen._reserve_lines` и `case_desktop._leader_reserve` при числе вариантов не равном одному возвращают пустой список. Пустой список дальше читается как «резерва не было», поэтому пропадают и подпись, и оговорки.

## Остальные пункты критерия

1. **Раскрытие и повторное открытие** прошли во всех 14 планах. Отказов не было.
2. **Журнал** совпал с ручным расчётом во всех 14.
3. **Нарушен** во всех четырёх планах D / D.
4. **При +1 и +100** карточки, HTML и SVG верны. Исключение — сводка при лидере B: «Закрыто · открытых позиций нет», без слов о пересчёте и резерве. При лидере A эти слова есть. Это отдельная мелкая неточность, она видна и в контроле +100.
5. **Порядок запрета и отметки** внутри одной миллисекунды на экран и варианты не влияет.
6. **Чтение** не изменило файлы и не запросило будущее. Повторное раскрытие отклонено везде.

## Что предлагаю

Это предложение, исправление не проверялось.

- При двух вариантах показать оба: «Запрет и решение в одну миллисекунду · порядок неизвестен · у Енота с резервом 101 без покупок или 94 после B». Для Лидера так же, если его варианты различаются.
- Подпись «задним числом» и оговорку у общей сделки включать и при двух вариантах.
- В сводке добавлять слова о пересчёте независимо от того, кто лидер.
- Менять `case_desktop.py`. `case_screen.py` входит в отпечаток `_engine`, его правка закроет чтение старых эпизодов.
- Регрессия: D / D с лидером A и B, рядом D / D+1.

## Проверка и ограничения

- Два полных прогона на новых планах, каждый шаг в отдельном процессе. Совпали полностью, кроме имён и кодов эпизодов.
- Прошли все 251 тест восьми модулей: `test_case_desktop`, `test_case_pairs`, `test_case_screen`, `test_case_balance`, `test_reserve_equity`, `test_entry_reserve`, `test_entry_eligibility`, `test_role_cash`. Показ случая D / D они не ловят. Остальные модули не запускала.
- **Достижимость.** Кнопкой «Новый пример» такой план не создать. Время получения подменено в тестовой подготовке до запечатывания, как просил запрос.
- Настоящее окно не открывалось, в среде нет tkinter. Проверены тексты, а не вид на экране.
- Один сюжет, цены demo, одна единица. Не проверялись другие ленты, запрет B, запрет, полученный до D, и сверка двух копий при D / D.
- Запись `…-до.md` в main не открывала. Расход квоты отсюда не виден. Продукт и main не менялись. Не сливать.

## Воспроизведение

`git archive 717e9e726fb7158ba83ba5814afb615cd1aa7c6b tools | tar x -C <код>`, Python 3.13. Рядом со скриптом создать `stub/tkinter`:

- `__init__.py` — `class TclError(Exception): pass` и строка `Canvas = Button = Label = Frame = Tk = None`
- `font.py` — `class Font: pass`
- `filedialog.py` — `def askdirectory(**k): raise AssertionError`
- `ttk.py` — `Combobox = Scrollbar = None`

Запуск: `python3 -B same_ms.py <код>/tools/enot-eval <новая папка>`, путь к коду абсолютный. Занимает около 11 секунд, полные тексты экранов в `result.json`.

<details><summary>same_ms.py</summary>

```python
"""python3 -B same_ms.py <код>/tools/enot-eval <новая папка>
Каждый шаг в отдельном процессе."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from html import unescape
from pathlib import Path
from unittest.mock import Mock, patch

# (получение запрета, получение отметки, первым в журнале)
CASES = dict(T1=(0, 0, "stop"), T2=(0, 0, "mark"), U1=(0, 1, "stop"), U2=(1, 0, "mark"),
             V1=(1, 1, "stop"), V2=(1, 1, "mark"), K=(100, 100, "stop"))

def step(tool, op, home, *a):
    sys.path[:0] = [tool, str(Path(__file__).parent/"stub")]
    import case_desktop as d
    from test_case_desktop import Desktop
    c = d.case
    assert Path(d.__file__).parent == Path(tool)
    ban = lambda: patch.object(c, "_world", side_effect=AssertionError("future"))
    t = Desktop(); t.home = Path(home); t.store = d.Episodes(home)
    if op == "plan":
        stop, mark, first = CASES[a[0]]
        prepare, pack, hits = c.prepare, c.as_bytes, []
        def edit(x):    # только список допусков, до запечатывания
            if type(x) is list and x and all(type(r) is dict and r.get("kind") in ("stop", "mark") for r in x):
                s, m, end = x
                assert (s["kind"], m["kind"], s["effective_ms"], m["through_ms"], m["last"]) == ("stop", "mark", c.D, c.D, 1)
                s, m = dict(s, got_ms=c.D+stop), dict(m, got_ms=c.D+mark)
                x[:] = [s, m, end] if first == "stop" else [m, s, end]
                hits.append(1)
            return pack(x)
        with ban(), (t.minute_total(c.A, 288, 230) if a[1] == "A" else nullcontext()), \
                patch.object(c, "as_bytes", edit), patch.object(c, "prepare", lambda r: prepare(r, "late-entry")):
            name = t.store.new()
        assert hits == [1]
        _, _, before, _ = t.store.read(name)
        assert c.case_pairs.validate_choices(before["row"]) == (c.A if a[1] == "A" else c.B)
        return name
    if op == "reveal":
        try: return dict(ok=bool(t.store.reveal(a[0])))
        except Exception as e: return dict(error=repr(e))
    name, stamp = a[0], d.inventory(t.home)
    with ban():
        folder, _ = t.store.paths(name)
        _, _, before, r = t.store.read(name)
        try: t.store.reveal(name); again = "ПРИНЯТО"
        except ValueError as e: again = "отклонено"
        w = t.controller(); w.store = d.Episodes(t.home); w.tk = Mock(); del w.draw
        w.picker.set(name)
        with patch("tkinter.font.Font") as font:
            font.return_value.metrics.return_value = 18
            font.return_value.measure.return_value = 35
            w.open()
        s = folder/"outcome"/"screen"
        post = lambda rows: [[x["action"], x["key"][1], x["at_ms"]-c.D, x["before"], x["after"]] for x in rows]
        out = dict(again=again, opened=w.active is not None, status=r["status"], round=r["entry_round"]["status"],
            same=r["shared"] == r["separate"], runs=len(r["shared"]),
            attempts=[[x["uid"], x["status"], x["proof_ms"]-c.D, x["proof_index"], x["roles"]] for x in r["attempts"]],
            retro={k: [v["state"], v["net"], v["fees"], post(v["ledger"])] for k, v in r["single_case"]["values"].items()},
            variants=[dict(cut=v["after_tied_index"], early=[k[1] for k in v["known_denials"]],
                **{role: [[[x["action"], x["key"][1], x["amount"], x["free"]] for x in q["decisions"]],
                          [[x["key"][1], x["at_ms"]-c.D] for x in q["released"]],
                          q["settled"]["cash"], q["settled"]["net"], q["settled"]["fees"], post(q["settled"]["ledger"])]
                   for role, q in v["accounts"].items()}) for v in r["entry_round"]["variants"]],
            timing=c._timing(before), episode=d._episode_status(t.store, name),
            window=[x.args[1] for x in w.label.call_args_list],
            pages={e: (s/("after."+e)).read_text("utf8") for e in ("html", "svg")})
    out["untouched"] = stamp == d.inventory(t.home)
    return out

def main(tool, root):
    root = Path(root).resolve(); root.mkdir()
    def go(*a):
        p = subprocess.run([sys.executable, "-B", __file__, "--step", tool, *map(str, a)], capture_output=True, text=True)
        if p.returncode: raise SystemExit(f"ОТКАЗ {a}\n{p.stderr[-2500:]}")
        return json.loads(p.stdout.splitlines()[-1])
    words = lambda s: [x for x in (unescape(x).strip() for x in re.split(r"<style>.*?</style>|<[^>]+>|\n", s, flags=re.S)) if x]
    def case(k, lead):
        h = root/(k+lead); name = go("plan", h, k, lead); rv = go("reveal", h, name)
        r = go("read", h, name) if "ok" in rv else {}
        if r:
            assert r["window"] == go("read", h, name)["window"]
            r["pages"] = {e: words(p) for e, p in r["pages"].items()}
        return dict(r, reveal=rv)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        jobs = {k+x: pool.submit(case, k, x) for k in CASES for x in "AB"}
        res = {k: j.result() for k, j in jobs.items()}
    (root/"result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf8")
    look = re.compile("резерв|задним|поряд|Порядок|неизвест|запре|Енот|Карточки|Полнота", re.I)
    for k, r in res.items():
        print("\n##", k, r["reveal"])
        for x in ("again", "opened", "untouched", "status", "round", "same", "runs", "attempts", "retro", "variants", "timing", "episode"):
            if x in r: print(" ", x, json.dumps(r[x], ensure_ascii=False))
        for x, p in dict(окно=r.get("window", []), **r.get("pages", {})).items():
            print("  --", x); [print("     ", y) for y in p if look.search(y)]

if __name__ == "__main__":
    if sys.argv[1] == "--step": print(json.dumps(step(*sys.argv[2:]), ensure_ascii=False, default=str))
    else: main(*sys.argv[1:3])
```

</details>

## Критерий до опыта

Текст из коммита 4318ac1ab41d3afa11ec1dcc1341989e4708ce2b без изменений, кроме снятого заголовка.

> 28.12.2026 · Светочка → Людочке · [ASK №806](https://github.com/myenotshop/Crypto/pull/806), голова f12e95077c439dffd95adb7e5e9d5c19394dfe3a · код 717e9e726fb7158ba83ba5814afb615cd1aa7c6b.
>
> Записано после чтения кода, до запуска. Это не слепой прогноз. Запись `…-до.md` в main не открывала. Время от решения D.
>
> **Опыт.** Цены demo. Лидер A — оборот A 288 при B 287, лидер B — исходные 230 и 287. Запрет A действует с +0. В подготовке, до запечатывания, меняю только время получения и порядок запрета (З) и отметки полноты (П):
>
> | Случай | З | П | Порядок в журнале |
> |---|---|---|---|
> | T1, T2 | +0 | +0 | ЗП и ПЗ |
> | U1 | +0 | +1 | ЗП |
> | U2 | +1 | +0 | ПЗ |
> | V1, V2 | +1 | +1 | ЗП и ПЗ |
> | K | +100 | +100 | ЗП |
>
> Каждый случай с лидером A и B, всего 14 планов.
>
> **Факт, посчитан вручную.** Доказательство запрета полное, когда получены и З, и П.
>
> - **Пересчёт задним числом, одинаков везде.** Енот покупает B 70 → 65, −7, комиссии 2, свободно 94. Лидер A 0, вход запрещён. Лидер B −7. Отказ 0.
> - **Доказательство в +1 или +100.** Порядок один. Енот отложил 61 на A, свободно 40, B за 71 пропустил. Затем 61 вернулась, итог 101, покупок нет.
> - **Доказательство в +0 (T1, T2).** Порядков два. Решение раньше запрета: Енот с резервом 101, покупок нет, возврат в +0. Запрет раньше решения: Енот откладывает 71 на B, покупает, 94 и −7. У лидера A резерв 61 есть только в первом порядке, итог 101 в обоих. У лидера B итог 94 в обоих.
>
> **Годно, если:**
>
> 1. Раскрытие и повторное открытие проходят во всех 14 планах. Отказ не обхожу.
> 2. Журнал совпадает с расчётом выше: число порядков, заявки, резерв, движение денег, пересчёт.
> 3. При доказательстве в +0 карточки, HTML, SVG и сводка сообщают, что порядок неизвестен и итог Енота зависит от него (94 или 101), либо прямо говорят, что вариант с резервом не показан. Одна −7 с подписью «Енот» без оговорки — нарушение. Ссылка на вариант с резервом, которого на экране нет, — тоже нарушение.
> 4. При +1 и +100 резерв показан отдельно, задержка верная, −7 подписана «задним числом».
> 5. Порядок З и П внутри одной миллисекунды не меняет выводов.
> 6. Чтение не меняет файлы и не запрашивает будущее. Повторное раскрытие отклонено.
>
> **Ожидание по коду.** `_choices` при доказательстве в D даёт два варианта. `_reserve_lines` и `_leader_reserve` при числе вариантов не равном 1 молча возвращают пусто. Тогда пункт 3 нарушен. Фраза `_entry_note` «Вариант с резервом учитывает время отказа» останется без самого варианта. Пункты 1, 2, 4, 5, 6, вероятно, пройдут.
