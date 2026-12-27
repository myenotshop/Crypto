# HQ-UI01-SCOUT-TURNOVER-LEADER · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №539](https://github.com/myenotshop/Crypto/pull/539), SHA 2c6a78c474ba5bb5410732998f6dc501ae30764d · код [e3681259c1afabd4957e9b42faa6fd66a64738d2](https://github.com/myenotshop/Crypto/tree/e3681259c1afabd4957e9b42faa6fd66a64738d2/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/90c51a745da06ca9ebd76f97957ee07a43c5f8da)

Для Стаса — когда у одного инструмента оборот больше, «Лидер оборота» выбирает его верно. Но если впереди A, окно всё равно пишет «оборот выше у B». При равном обороте пример не открывается, и причина не показана. Данные вымышленные.

## Результат

Оборот B = 287, C = 98 во всех опытах. C всегда отсеян, A и B всегда кандидаты.

| Оборот A | План «Лидера оборота» | Виртуальный вход и чистый итог | Надпись окна «оборот выше у B» |
|---:|---|---|---|
| 230, штатный | B | B по 70, выход 65, −7 | верна |
| 286 | B | B по 70, выход 65, −7 | верна |
| **287** | **в журнале A, экрана нет** | **нет, раскрытие отклонено** | не показана |
| **288** | A | A по 60, выход 68, +6 | **неверна** |

Енот во всех трёх открывшихся примерах купил A и получил +6, полный отказ дал 0. При 288 Енот и «Лидер оборота» совершают одну и ту же сделку, разница между ними 0.

По критерию: выбор единственного лидера, повторное чтение и расчёт после комиссий согласованы. Объяснение при 288 и обработка равенства — нет.

### A впереди на единицу

Выбор, записанная причина «Первое место по обороту M1», план после перезапуска и вход совпали. Ошибается одна постоянная строка окна (`case_desktop.py`, 1069): «Открытый интерес (OI) выше у A, оборот выше у B». Она стоит под карточками с 288 и 287, видна до и после раскрытия. В HTML и SVG её нет, HTML верно пишет «По обороту · вход» у A.

### Равенство

- **Правило человеку не объявлено.** В окне, HTML и SVG сказано только «берёт лидера оборота».
- **Две части кода расходятся.** `_policy` берёт первого в списке. Отдельный вызов с обратным порядком дал B вместо A, значит выбор решает порядок, а не рынок. `case_pairs.validate_choices` требует единственного лидера. Этот отказ намеренный, он закреплён в `test_case_pairs.py` (63–66), но человеку о нём не сообщают.
- **Стадия отказа.** `prepare` завершился полностью. Затем `new → _commit → _desktop_export → view → _restore → validate_choices` остановился с `No unique M1 leader`, до экрана и квитанции плана.
- **Что сохранилось.** Весь журнал: минута, ответы трёх ролей, `frozen`. В нём A записан как «Первое место по обороту M1», а B как «Вне первого места». При равенстве второе неверно. Папка квитанций эпизода пуста.
- **Что видит человек.** Сначала «Создание не подтверждено. Результат скрыт», после перезапуска «Неполная запись». Сводка пишет «остаток возможен», хотя будущее не вызывалось и входа не было.

В отличие от №537, причину здесь можно восстановить: обороты лежат в сохранённой минуте.

## Предложение

Код я не меняла, решать тебе.

1. Строку окна собирать из проверенных оборотов: выше у A, выше у B или равны.
2. При равенстве не выбирать молча первого. Для этого примера предлагаю отказ до ответов ролей: «Оборот A и B равен 287. Единственного лидера нет. План не создан, списания нет». Сохранить его с минутой, чтобы проверить после перезапуска.
3. Если нужен выбор при равенстве, это новое правило. Его надо записать заранее, показать человеку и одинаково применять в `_policy` и `validate_choices`. Одной отмены проверки недостаточно: останется скрытый выбор по порядку списка.

## Способ и границы

- Цена первой сделки A 111, 112 или 113 вместо 55, только на время создания. Последние цены, OI, количество, B, C, порог и риск прежние. Профиль normal, исход demo.
- Чтение, раскрытие и повторное чтение шли в трёх новых процессах без подстановок. Обычное чтение файлы не меняло. При равенстве отклонённое раскрытие тоже ничего не изменило.
- Два полных прогона дали одинаковые строки по всем профилям.
- **Окно проверено на модели Tk**, модуля tkinter в среде нет. Проверены тексты, но не вёрстка и вид в Windows.
- Критерий опубликован до запуска, но после чтения кода. Отказ при 287 и неверную строку при 288 я ожидала заранее.
- Тесты: `test_case_screen`, `test_case_desktop`, `test_case_pairs`, `test_m1_turnover`: 104 из 121 прошли, 17 не выполнились только из-за отсутствия tkinter. Равенство там проверено только подменой строки в `validate_choices`, создание эпизода с равным оборотом не проверялось. Полный набор не запускался.
- Один сюжет с целыми числами. О рынке и пользе правила оборота опыт ничего не говорит.
- Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive e3681259c1afabd4957e9b42faa6fd66a64738d2 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, pathlib, json, tempfile, traceback, subprocess
from unittest.mock import Mock, patch
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; world, calls = c._world, []
def spy(n): calls.append(n); return world(n)
c._world = spy
def tree(*ps): return {str(p): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for q in ps for p in [q, *q.rglob("*")]}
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
KEY = ("Лидер оборота", "оборот ", "виртуальный вход", "не хватило", "До затрат", "Сделок M1", "чистыми", "Неполная", "не подтвержд", "Енот ·")
def show(L): return [x for x in L if any(k in x for k in KEY) or " = " in x]
if op in ("read", "reveal"):          # новый процесс, без подстановок в минуте
    H = pathlib.Path(sys.argv[3]); s = d.Episodes(H); t = tree(H); n, = s.names()
    w, L = window(s, n, "open")
    print(f"  [{op}] прочитан:", bool(w.active), "| статус:", d._episode_status(s, n))
    for x in show(L): print("     ", x)
    print("   чтение не изменило файлы:", tree(H) == t)
    if not w.active:
        try: s.read(n)
        except Exception as e: print("   read:", type(e).__name__, "|", e)
        try: s.reveal(n)
        except Exception as e: print("   reveal:", type(e).__name__, "|", e, "| вызовов будущего", len(calls), "| файлы те же", tree(H) == t)
    elif op == "reveal":
        w, L = window(s, n, "reveal", w); print("   раскрыт:", bool(w.active), "вызовов будущего", len(calls))
    if w.active:
        pin, res, b, r = s.read(n)
        print("   ответы:", [(a["actor"], a["symbol"], a["status"], a["reason"]) for a in b["row"]["answers"]])
        if r: print("   счета:", {k: (v["key"] and v["key"][1], v["net"], v["fees"], [(x["action"], x["before"], x["after"]) for x in v["ledger"]]) for k, v in r["single_case"]["values"].items()}, "leader", r["single_case"]["leader"])
        for f in sorted((s.sessions/n).rglob("*.html")) + sorted((s.sessions/n).rglob("*.svg")):
            x = f.read_text(encoding="utf-8")
            print("   ", f.relative_to(s.sessions/n), {k: k in x for k in ("оборот выше у B", "берёт лидера оборота", "По обороту · вход", "Первое место", "Вне первого места")},
                  [q.split("</small>")[0] for q in x.split("<small>") if q.startswith("По обороту")])
    sys.exit()
real, sel, pol = c.trade, c.volume_scan.select, c._policy
for price in (None, 111, 112, 113):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; s = d.Episodes(H); got, chosen, errs = [], {}, []
    def tr(n, at, p, *a, **k): return real(n, at, price if price and k["symbol"] == c.A and n == 1 else p, *a, **k)
    def rec(*a): got.append(sel(*a)); return got[-1]
    def policy(role, *a): r = pol(role, *a); chosen[role] = {k: (v["action"], v["reason"]) for k, v in r.items()}; return r
    new = s.new
    def traced():
        try: return new()
        except Exception as e: errs.append((type(e).__name__, str(e), [f.name for f in traceback.extract_tb(e.__traceback__)][1:])); raise
    s.new = traced
    with patch.object(c, "trade", tr), patch.object(c.volume_scan, "select", rec), patch.object(c, "_policy", policy):
        w, L = window(s, "", "new")
    print(f"\n## цена A1 {price or 'штатная'} | обороты", {k: v["value"] for k, v in got[0]["measured"].items()}, "кандидаты", got[0]["candidates"], "отсев", list(got[0]["rejected"]))
    print("  _policy A:", chosen["A"])
    print("  создан:", bool(w.active), "ошибка", errs)
    if errs: print("  окно:", L)
    n, = s.names()
    print("  файлы:", [p.relative_to(H).as_posix().replace(n, "<ID>") + ("/" if p.is_dir() else "") for q in (s.sessions/n, s.receipts/n) if q.exists() for p in [q, *sorted(q.rglob("*"))]])
    if errs:
        J = s.sessions/n/"plan"/"journal"; print("  посторонние:", sorted(p.name for p in (s.sessions/n/"plan").iterdir()))
        fz = json.loads((J/"frozen").read_bytes()) if (J/"frozen").exists() else None
        if fz:
            plan = c.trial._plan(J/"trial", fz[2])
            for x in c.trial._read(J/"trial", fz[2], plan): print("  журнал:", x["row"]["actor"], x["row"]["symbol"], x["status"], x["row"]["reason"])
    print("  вызовов будущего при создании", len(calls)); sys.stdout.flush()
    for step in ("read", "reveal", "read"): subprocess.run([sys.executable, "-I", "-B", __file__, R, step, str(H)], check=True)
if op == "make":
    from test_trial import T
    o = lambda *k: {x: 287 for x in k}
    cand = {x: dict(symbol=x, inputs=dict(price=dict(value=60))) for x in (c.A, c.B)}
    for order in ((c.A, c.B), (c.B, c.A)):
        r = pol("A", [cand[x] for x in order], o(*order)); print("\nравенство, порядок", order, "→ вход", [k for k, v in r.items() if v["action"] != "pass"])
```
