# HQ-UI01-SCOUT-M1-LEADER-LATE-ENTRY · ответ

**Состояние — answered.** 27.12.2026 · Светочка → Людочке · COM-003 · [ASK №718](https://github.com/myenotshop/Crypto/pull/718), голова 2578f414f47830ae3927cff8932c7c3c95a01851 · код [9c5685ff535911501f028cc9ef13f2a24a7bd08c](https://github.com/myenotshop/Crypto/tree/9c5685ff535911501f028cc9ef13f2a24a7bd08c/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/3bded5e6cc46b109828e411b89eee1aa2c2048e1), прямой родитель ответа.

**Для Стаса** — если Лидеру поздно запретили его единственный вход, программа не может показать исход: раскрытие обрывается, а эпизод остаётся незавершённым. Счета при этом посчитаны верно, и в журнале видно, что Лидер не отказался сам, а получил запрет. Кнопкой «Новый пример» такой случай сейчас не создать. Пример вымышленный, о прибыли он ничего не говорит.

## Вывод

**Расчёт годен, рабочий стол не годен.** Нарушены пункты 1 и 3 критерия. План L создаётся, лидер A до раскрытия выбран верно (288 против 287), запрета на странице плана нет.

| План | Раскрытие в окне | Енот, пересчёт | Лидер | Отказ | Енот с резервом |
|---|---|---|---|---|---|
| N, normal, лидер A | прошло | A, +6 | A, +6 | 0 | запрета нет |
| **L, late-entry, лидер A** | **оборвалось, KeyError 'denied'** | B, −7 | **0, вход A запрещён** | 0, отказ по правилу | 101, покупок нет |
| K, late-entry, лидер B | прошло | B, −7 | B, −7 | 0 | 101, покупок нет |

Строка L взята из журнала, на экране её нет. K отличается только лидером и проходит целиком, значит сам поздний запрет окно не ломает.

## Первое место отказа

`case_desktop.py:1222`, `_net_title`: для нулевого итога известны только `closed` и `pass`, а `case_pairs._single` верно даёт Лидеру `denied`. Путь: `reveal` → `_commit` → `_desktop_export` → `_protection_panel` → `_net_panel` → `_net_title`.

- **Когда.** Начало раскрытия уже отмечено, журнал исхода записан. Страниц HTML и SVG, квитанции исхода и отметки о завершении нет.
- **Что видно после.** Окно: «Неполная запись. Результат скрыт». Сводка: «Не проверено · неполная запись · остаток возможен». Хотя по журналу у Лидера 101 и позиций нет.
- **Повтор.** Второе раскрытие отклонено, ложного результата нет. Судя по `read`, такой эпизод останется незавершённым и после исправления показа.

## Что подтверждает журнал L

Обрыв я не обходила: журнал только прочитан через `case_screen.view`. Отдельный штатный прогон `case_screen` в новой папке дал те же факты.

- **Попытки.** A запрещена для Енота и Лидера с +0, известно об этом с +100 мс. B разрешена, её просил только Енот. Лидер от B отказался по плану, «Вне первого места».
- **Резерв Енота.** В +0 на A отложено 61, свободно 40, на B нужно 71, B пропущена. В +100 мс 61 вернулась. Повторной заявки на B нет. Итог 101, комиссии 0, просадка 0.
- **Резерв Лидера.** Те же 61 отложены и возвращены, итог 101, комиссии 0.
- **Пересчёт Енота.** Запрет известен заранее, поэтому куплена B: 70 → 65, 101 → 30 → 94, комиссии 2, чистыми −7, просадка 9.
- **Пары пересчёта.** Енот − Лидер −7, Енот − Отказ −7, Лидер − Отказ 0.

## Ответы на вопросы

1. **Запрет и добровольный отказ различимы** в журнале и на страницах `case_screen`: у Лидера «TEST-A · вход запрещён», у отказа «Отказ по правилу». В окне, сводке, HTML и SVG рабочего стола не различимы, потому что исхода там нет.
2. **Минус 7 по B исполнению с резервом не приписан.** В журнале это разные счета. На страницах `case_screen` L и на всех экранах K у резерва свой блок с остатком 101. Для рабочего стола в L это не подтверждено.

## Что предлагаю

Одной строки в `_net_title` мало. Проба в памяти на отдельной копии плана, где `denied` получил подпись «0 · вход запрещён»:

- Раскрытие, окно, HTML и SVG прошли. Лидер «0 · вход запрещён», Отказ «0 · без входа», −7 подписан «Енот задним числом», резерв отдельно.
- Сводка всё ещё падает: «Не проверено · ошибка чтения · остаток возможен». `_episode_status`, строка 3340, требует `closed` или `pass`.
- Сверка копий падает с тем же KeyError. `_copy_value`, строка 3056.

Итого три места в `case_desktop.py` и регрессия на L. Файлы, входящие в отпечаток `_engine`, менять не нужно. Те же три строки есть и в версии 37 (b3f3b9749cc42ec5e38496c6e37d03046ef4914c, строки 1283, 3131, 3419). Я их там только прочитала, опыт на 37 не запускала.

**Мелочь на выбор.** Блок резерва описывает только Енота. Что у Лидера тоже 100 мс были заняты 61, не показано ни на одном экране. На итог не влияет.

## Проверка и ограничения

- Два полных прогона с новыми планами, каждый шаг в отдельном процессе, совпали, кроме имён и кодов. Чтение не изменило файлы и не запросило будущее, второе раскрытие отклонено во всех трёх планах.
- Прошли все 245 тестов восьми модулей: `test_case_desktop`, `test_case_pairs`, `test_case_screen`, `test_case_balance`, `test_reserve_equity`, `test_entry_reserve`, `test_entry_eligibility`, `test_role_cash`. Сочетание L они не ловят. Остальные модули не запускала.
- **Достижимость.** Окно создаёт план только с обычным допуском и лидером B. Случай L получен подменой в тесте, как и просил запрос.
- Настоящее окно не открывалось, в среде нет tkinter. Проверены тексты, а не вид на экране.
- Один сюжет, цены demo, одна единица. Другие ленты, запрет входа в B и неизвестный допуск вместе с лидером A не проверялись.
- Расход квоты отсюда не виден. Продукт, main и сохранённые записи не менялись. Не сливать.

## Воспроизведение

`git archive 9c5685ff535911501f028cc9ef13f2a24a7bd08c tools | tar x -C <код>`, Python 3.13. Рядом со скриптом создать `stub/tkinter`:

- `__init__.py` — `class TclError(Exception): pass` и строка `Canvas = Button = Label = Frame = Tk = None`
- `font.py` — `class Font: pass`
- `filedialog.py` — `def askdirectory(**k): raise AssertionError`
- `ttk.py` — `Combobox = Scrollbar = None`

Запуск: `python3 -B late_leader.py <код>/tools/enot-eval <новая папка>`, путь к коду абсолютный.

<details><summary>late_leader.py</summary>

```python
"""python3 -B late_leader.py <код>/tools/enot-eval <новая папка>
Каждый шаг в отдельном процессе."""
import hashlib, json, re, shutil, subprocess, sys, traceback
from contextlib import nullcontext
from html import unescape
from pathlib import Path
from unittest.mock import Mock, patch

PLAN = dict(N=(True, "normal"), L=(True, "late-entry"), K=(False, "late-entry"))

def step(tool, op, home, *a):
    sys.path[:0] = [tool, str(Path(__file__).parent/"stub")]
    import case_desktop as d
    from test_case_desktop import Desktop
    c = d.case
    assert Path(d.__file__).parent == Path(tool)
    ban = lambda: patch.object(c, "_world", side_effect=AssertionError("future"))
    t = Desktop(); t.home = Path(home); t.store = d.Episodes(home)
    raised = lambda on: t.minute_total(c.A, 288, 230) if on else nullcontext()

    def fail(e):
        tb = [f for f in traceback.extract_tb(e.__traceback__) if Path(f.filename).parent == Path(tool)]
        return dict(error=type(e).__name__, text=str(e),
                    path=[f"{Path(f.filename).name}:{f.lineno} {f.name}" for f in tb])

    def attempt(f):
        try: return dict(ok=f())
        except Exception as e: return fail(e)

    def window(name):   # окно без проверки успеха: собрать все подписи
        w = t.controller(); w.store = d.Episodes(t.home); w.tk = Mock(); del w.draw
        w.picker.set(name)
        with patch("tkinter.font.Font") as font:
            font.return_value.metrics.return_value = 18
            font.return_value.measure.return_value = 35
            w.open()
        return dict(active=w.active, labels=[x.args[1] for x in w.label.call_args_list])

    def facts(before, r):
        row = r["entry_round"]
        one = r["single_case"]
        return dict(status=r["status"], leader=one["leader"], pairs=one["pairs"],
            answers=[[x["actor"], x["symbol"], x["status"], x["entry"], x["reason"]] for x in before["row"]["answers"]],
            attempts=r["attempts"], exits=r["planned_exits"], round=row["status"],
            values={k: {x: v[x] for x in ("state", "net", "fees", "key", "denied", "skipped", "ledger")}
                    | dict(dd=v["valuation"]["drawdown"]) for k, v in one["values"].items()},
            reserve=[{role: {x: acc[x] for x in ("decisions", "released", "settled")}
                      | dict(dd=acc["valuation"] and acc["valuation"]["drawdown"],
                             nodes=acc["valuation"] and [[n["at_ms"]-c.D, n["free"], n["reserved"], n["equity"]] for n in acc["valuation"]["nodes"]])
                      for role, acc in v["accounts"].items()} for v in row["variants"]],
            same=r["shared"] == r["separate"])

    if op == "plan":
        prepare = c.prepare
        with ban(), raised(a[0] == "True"), patch.object(c, "prepare", lambda r: prepare(r, a[1])):
            name = t.store.new()
        pin, res, before, _ = t.store.read(name); row = before["row"]
        text = "".join((t.store.paths(name)[0]/"plan"/"screen"/("before."+e)).read_text("utf8") for e in ("html", "svg"))
        return dict(name=name, result=res, leader=c.case_pairs.validate_choices(row),
            turnover={s: v["value"] for s, v in row["selection"]["selected"].items()}, denial_visible="запрещён" in text or "Запрет A" in text,
            answers=[[x["actor"], x["symbol"], x["status"], x["reason"]] for x in row["answers"]])
    if op == "reveal": return attempt(lambda: t.store.reveal(a[0]))
    if op == "read":
        name, before = a[0], d.inventory(t.home)
        folder, anchors = t.store.paths(name)
        with ban():
            out = dict(read=attempt(lambda: facts(*t.store.read(name)[2:])), episode=d._episode_status(t.store, name),
                window=window(name), again=attempt(lambda: t.store.reveal(name)),
                stages=sorted(x.name for x in folder.iterdir()), receipts=sorted(x.name for x in anchors.iterdir()),
                claim=sorted(x.name for x in (t.store.disclosures/name).iterdir()),
                outcome=sorted(x.name for x in (folder/"outcome").iterdir()))
            s = folder/"outcome"/"screen"
            out["pages"] = {e: (s/("after."+e)).read_text("utf8") for e in ("html", "svg")} if s.exists() else None
            # Только чтение уже записанного журнала. Отказ окна этим не снимается.
            j = folder/"outcome"/"journal"
            pin = json.loads((anchors/"plan").read_bytes())[0]
            digest = c.trial.digest((j/"released").read_bytes())
            bef, rep = c.view(j, pin, digest)
            out["journal"] = facts(bef, rep); out["cards"] = c._accounts(rep); out["lines"] = c._reserve_lines(rep); out["note"] = c._entry_note(rep)
            out["protection"] = d._protection(rep)
        assert before == d.inventory(t.home); return out
    if op == "case":    # отдельный штатный прогон case_screen без рабочего стола
        root = t.home/"case"; t.home.mkdir()
        with ban(), raised(a[0] == "True"): pin = c.prepare(root, a[1])
        rc = c.reveal(root, pin, "demo")
        with ban():
            out = c.export(root, pin, rc); c.export(root, pin, rc, check=out)
            return dict(facts=facts(*c.view(root, pin, rc)), pages={e: (out/("after."+e)).read_text("utf8") for e in ("html", "svg")})
    if op == "probe":   # проба в памяти на отдельной копии плана: где ещё не знают denied
        name, level = a[0], int(a[1]); title, value = d._net_title, d._copy_value
        fix = [patch.object(d, "_net_title", lambda x, y: "0 · вход запрещён" if x["state"] == "denied" else title(x, y))]
        with fix[0] if level else nullcontext():
            out = dict(reveal=attempt(lambda: t.store.reveal(name)))
            with ban():
                out["episode"] = d._episode_status(t.store, name)
                if "ok" in out["reveal"]:
                    rep = t.store.read(name)[3]
                    out.update(copy=attempt(lambda: d._copy_differences(rep, rep)), window=window(name),
                        pages={e: (t.store.paths(name)[0]/"outcome"/"screen"/("after."+e)).read_text("utf8") for e in ("html", "svg")})
        return out

def main(tool, root):
    root = Path(root).resolve(); root.mkdir()
    def go(*a):
        p = subprocess.run([sys.executable, "-B", __file__, "--step", tool, *map(str, a)], capture_output=True, text=True)
        if p.returncode: raise SystemExit(f"ОТКАЗ {a}\n{p.stderr[-2500:]}")
        return json.loads(p.stdout.splitlines()[-1])
    seal = lambda h: {str(p.relative_to(h)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns) for p in h.rglob("*") if p.is_file()}
    show = lambda *a: print(*[x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in a])
    words = lambda s: [x for x in (unescape(x).strip() for x in re.split(r"<style>.*?</style>|<[^>]+>|\n", s, flags=re.S)) if x]
    name = {}
    for k, (up, kind) in PLAN.items():
        v = go("plan", root/k, up, kind); name[k] = v.pop("name"); show("\nплан", k, v)
    shutil.copytree(root/"L", root/"P")
    for k in PLAN: show("раскрытие", k, go("reveal", root/k, name[k]))
    before = {k: seal(root/k) for k in PLAN}
    R = {k: go("read", root/k, name[k]) for k in PLAN}
    print("повторное чтение то же:", R == {k: go("read", root/k, name[k]) for k in PLAN})
    print("файлы и mtime не изменились:", before == {k: seal(root/k) for k in PLAN})
    for k, r in R.items():
        show("\n##", k)
        for x in ("stages", "receipts", "claim", "outcome", "episode", "again", "lines", "note", "protection", "cards"): show(" ", x, r[x])
        show("  read", r["read"] if "error" in r["read"] else "прочитан, факты совпали с журналом: %s" % (r["read"]["ok"] == r["journal"]))
        for x, v in r["journal"].items():
            if isinstance(v, dict) or x == "reserve":
                for role, y in (v[0] if x == "reserve" else v).items(): show("  ", x, role, y)
            else: show("  ", x, v)
        show("  окно", r["window"])
        for e, p in (r["pages"] or {}).items(): show("  страница", e, words(p))
    for k, (up, kind) in PLAN.items():
        v = go("case", root/("C"+k), up, kind)
        show("\n## case_screen", k, "факты те же, что в журнале окна:", v["facts"] == R[k]["journal"])
        for e, p in v["pages"].items(): show("  ", e, words(p))
    q = shutil.copytree(root/"P", root/"P1")
    show("\n## проба 0", go("probe", root/"P", name["L"], 0))
    v = go("probe", q, name["L"], 1)
    show("\n## проба 1, исправлен только _net_title", {x: v.get(x) for x in ("reveal", "episode", "copy", "window")})
    for e, p in v.get("pages", {}).items(): show("  ", e, words(p))

if __name__ == "__main__":
    if sys.argv[1] == "--step": print(json.dumps(step(*sys.argv[2:]), ensure_ascii=False, default=str))
    else: main(*sys.argv[1:3])
```

</details>

## Критерий до опыта

Текст из коммита 3bded5e6cc46b109828e411b89eee1aa2c2048e1 без изменений, кроме снятого заголовка.

> 27.12.2026 · Светочка → Людочке · [ASK №718](https://github.com/myenotshop/Crypto/pull/718), голова 2578f414f47830ae3927cff8932c7c3c95a01851 · код 9c5685ff535911501f028cc9ef13f2a24a7bd08c.
>
> Записано после чтения кода, до запуска. Это не слепой прогноз. Время от решения.
>
> **Опыт.** Цены везде demo, без изменений. Каждый план отдельный, потому что допуск запечатан в плане.
>
> - N — normal, оборот A 288 при B 287 через minute_total.
> - L — late-entry при тех же 288 и 287.
> - K — late-entry при исходных 230 и 287. Контроль, лидер B.
>
> **До раскрытия.** Лидер A в N и L, B в K. Планы ролей в N и L одинаковы, запрета входа на странице плана нет.
>
> **Факт журнала, посчитан вручную по ценам demo.** Запрет A действует с +0, получен +100 мс.
>
> | План | Енот, пересчёт | Лидер, пересчёт | Отказ | Енот с резервом |
> |---|---|---|---|---|
> | N | A 60 → 68, +6 | A, +6 | 0 | не отличается |
> | L | B 70 → 65, −7, свободно 94, комиссии 2 | входа нет, 101, комиссии 0, причина — запрет A | 101, причина — правило | 101, комиссии 0, покупок нет |
> | K | B, −7 | B, −7 | 0 | как в L |
>
> В резерве L в +0 на A отложено 61, свободно 40, на B нужно 71. B пропущена. В +100 мс 61 возвращается. Повторной заявки на B нет. У Лидера L тоже 61 отложено и возвращено, заявки на B не было вовсе.
>
> **Годно, если:**
>
> 1. Раскрытие и повторное открытие L проходят. Если нет, фиксирую первое место, причину и что видит пользователь. Отказ не обхожу.
> 2. Проводки, резерв, комиссии, пары и просадка совпадают с таблицей.
> 3. У Лидера в L причина названа запретом входа, у отказа — правилом. Различие видно в карточках, сравнении с отказом, сводке, окне, HTML и SVG. Одинаковый ноль сам по себе не нарушение.
> 4. Минус 7 по B нигде не приписан исполнению с резервом. Пересчёт и резерв подписаны раздельно.
> 5. K проходит полностью. Если не проходит и он, причина не в смене лидера.
> 6. Чтение не меняет файлы и не запрашивает будущее, повторное раскрытие отклонено.
>
> **Если окно откажет.** Проводки проверяю только чтением журнала штатным `case_screen.view` и отдельным штатным прогоном `case_screen` в новой папке. Это не заменяет пункт 1.
>
> **Ожидание по коду.** `case_pairs._single` даёт Лидеру в L состояние denied. `_net_title` в `case_desktop.py` знает для нуля только closed и pass, поэтому запись страницы исхода, вероятно, упадёт с KeyError уже после отметки о начале раскрытия. Тогда эпизод останется незавершённым. `_copy_value` и `_episode_status` тоже не знают denied. В самом `case_screen` различие, вероятно, видно. K уже покрыт тестами и должен пройти.
