# HQ-UI01-SCOUT-EXIT-TRADE-AGE · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №556](https://github.com/myenotshop/Crypto/pull/556), SHA 40f146bdbdc279e9fd07f68a9cae2514f6e55e74 · код [d0de85ee026c3698ee429a46249afed57b44ab02](https://github.com/myenotshop/Crypto/tree/d0de85ee026c3698ee429a46249afed57b44ab02/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/1ccc48646c32a3312b2c317d3027368000e239d4)

Для Стаса — если последней сделке перед выходом больше 2 секунд, Енот не берёт её цену и честно пишет «Итог неизвестен», без нуля. Но по окну и сохранённым копиям нельзя понять, цена устарела или сообщение о сделке пропало: тексты одинаковые. Данные вымышленные.

## Результат

Предел в коде — 2000 мс до планового выхода (решение +60000 мс), включительно. Менялось только время события последней сделки A с ценой 68. Получена она во всех вариантах в +60000 мс, полнота подтверждена в +60500 мс.

| Возраст сделки, мс | Цена выхода | Позиция A | Свободно | Комиссии | Чистый итог |
|---:|---|---|---:|---:|---:|
| 1, контроль | 68, подтверждена +60500 | закрыта, зачислено +60500 | 107 | 2 | +6 |
| 1999 | та же | та же | 107 | 2 | +6 |
| 2000 | та же | та же | 107 | 2 | +6 |
| **2001** | **нет, `stale`** | **состояние неизвестно, зачисления нет** | **40** | **1, за выход неизвестна** | **неизвестен** |
| сообщения нет, справочно | нет, `gap` | состояние неизвестно, зачисления нет | 40 | 1, за выход неизвестна | неизвестен |

- **Нулём отказ не стал.** При 2001 мс `net` пустой, продажи в журнале нет. Просадка «от 9, верх неизвестен», оценок счёта в +60 и +70 с нет.
- **Отказ возникает на стадии допуска цены.** Раскрытие прошло, разрешение на выход есть (+60100 мс).
- **Сравнение с Енотом исчезает.** Вместо +13 и +6 написано «без цены выхода нет сравнения чистых итогов». Пара «Лидер оборота − Полный отказ» = −7 осталась.
- **Остальное прежнее:** вход A по 60, пропуск B, «Лидер оборота» −7, «Полный отказ» 0, тексты плана.
- **Повторное чтение** в новом процессе дало те же данные. Будущее не вызывалось, файлы не менялись.

По критерию пункты 1–4 и 6 пройдены, **пункт 5 не пройден**.

## Чего не видит человек

**1. Устаревшую цену не отличить от пропажи.** Окно, `after.html` и `after.svg` в двух последних строках таблицы совпали дословно, кроме имени и контрольных сумм. В окне в обоих случаях:

> В окне выхода нет свежей цены
> До +65000 мс включительно цена не подтверждена

В копиях только «нет цены выхода». При этом данные для различия есть: сделка 68 с событием +57999 мс лежит в сохранённой ленте. Расчёт тоже различает причины. `stale` известна уже в +60500 мс, `gap` только в конце ожидания, +65000 мс. Поэтому вторая фраза окна для устаревшей цены неточна: ждать до +65000 было уже нечего.

Причина теряется по пути: `_cash_lines` отбрасывает сделки старше предела, а `_drawdown_lines` получает общую `missing_exit`. Готовая фраза «цена устарела» в коде есть, но здесь не срабатывает.

**2. Побочная находка при 1999 и 2000 мс.** Цена допущена, сделка закрыта, но вместо проверки уровней окно пишет «Данных недостаточно для проверки всей минуты». Причина в `_observed_prices`: она требует, чтобы событие было ровно за 1 мс до получения. Деньги это не меняет. Лента при этом полная, фраза скрывает наблюдения без явной причины.

## Предложение

Код я не меняла, решать тебе.

1. Передавать в пояснение причину из `tick_horizon.read` и писать раздельно:
   - `stale` — «Последняя сделка 68 · событие +57999 мс · возраст 2001 мс, предел 2000. Для выхода не годится»;
   - `gap` — «Полнота подтверждена, но сообщения о последней сделке нет».
2. Вывести ту же строку в `after.html` и `after.svg`.
3. Цену 68 не использовать для итога, предел не сдвигать, состояние позиции оставить неизвестным.
4. Закрепить тестом три случая: 2000, 2001 и сообщение отсутствует.
5. Условие «ровно 1 мс» в `_observed_prices` разобрать отдельно.

Начала бы с пункта 1.

## Способ и границы

- На каждый вариант новый профиль normal × demo. Подмена действовала только в памяти при раскрытии. В сохранённой ленте отличается одно поле `event_ms`, лента B та же.
- Строка «сообщения нет» добавлена мной для сравнения и в основной ряд не входит. В ней удалена сделка, а отметка полноты оставлена.
- Коды `stale` и `gap` получены прямым вызовом `tick_horizon._read` на той же ленте. В отчёт профиля они не попадают.
- Два полных прогона совпали, кроме имён и контрольных сумм. Второй выполнен блоком из этого файла на чистой копии кода.
- **Окно проверено на модели Tk**, модуля tkinter в среде нет. Проверены тексты, не вёрстка и не вид в Windows.
- Критерий опубликован до запуска, но после чтения кода. Границу 2000/2001 я ожидала заранее.
- Тесты `test_case_screen`, `test_case_desktop`, `test_tick_horizon`, `test_trial`, `test_equity_grid`, `test_exit_eligibility`: 138 из 158 прошли, 20 не выполнились из-за отсутствия tkinter. Полный набор не запускался.
- Проверен только выход A. О рынке и прибыльности опыт ничего не говорит.
- Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория. Возраст 0 означает удалённое сообщение.

```bash
T=$(mktemp -d); git archive d0de85ee026c3698ee429a46249afed57b44ab02 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, pathlib, json, tempfile, subprocess, html, re, difflib
from unittest.mock import Mock
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; world, calls = c._world, []
def tree(H): return {str(p): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in [H, *H.rglob("*")]}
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
    return w, [str(x.args[1]) for x in w.label.call_args_list]
def state(s, n, L):
    pin, res, b, r = s.read(n); j = s.sessions/n
    o = json.loads((j/"outcome"/"journal"/"trial"/"outcome.json").read_bytes())
    files = {p.name: [html.unescape(x).strip() for x in re.split("<[^>]+>", p.read_text(encoding="utf-8")) if x.strip()]
             for p in j.rglob("*") if p.suffix in (".html", ".svg") and "after" in p.name}
    return json.loads(json.dumps(dict(tape=o["future"]["messages"],
        status=r["status"], single=r["single_case"], before=b["row"], checks=r["credit_checks"], window=L, files=files), default=str))
if op != "make":
    H = pathlib.Path(sys.argv[3]); age = int(sys.argv[4]); s = d.Episodes(H); n, = s.names(); t = tree(H); hits = []
    if op == "reveal":
        def fake(name):
            calls.append(name); w = world(name); rows = w["messages"][c.A]
            m = [x for x in rows if x["kind"] == "trade" and x["event_ms"] < c.Q][-1]
            assert (m["seq"], m["event_ms"], m["received_ms"], m["price"]) == (6, c.Q-1, c.Q, 68)
            if age: m["event_ms"] = c.Q-age
            else: rows.remove(m)          # справочный случай: сообщения нет
            hits.append(1); return w
        c._world = fake
        w, _ = window(s, n, "open"); w, L = window(s, n, "reveal", w)
    else:
        c._world = lambda name: (calls.append(name), world(name))[1]
        w, L = window(s, n, "open")
    out = state(s, n, L) if w.active else dict(error=L)
    out["meta"] = dict(calls=calls, hits=len(hits), same=tree(H) == t, status=d._episode_status(s, n))
    print(json.dumps(out)); sys.exit()
def diff(a, b, p=""):
    if isinstance(a, dict) and isinstance(b, dict): return [z for k in sorted(a.keys()|b.keys()) for z in diff(a.get(k), b.get(k), p+"/"+str(k))]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b): return [z for i, (x, y) in enumerate(zip(a, b)) for z in diff(x, y, p+"/"+str(i))]
    return [] if a == b else [(p, a, b)]
norm = lambda x: {k: v for k, v in x.items() if k != "meta"}
def nd(a, b): return [x for x in difflib.ndiff(a, b) if x[0] in "+-"]
base = None; got = {}
for age in (1, 1999, 2000, 2001, 0):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; s = d.Episodes(H); window(s, "", "new")
    run = lambda op: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, op, str(H), str(age)], check=True, capture_output=True, text=True).stdout)
    a, b = run("reveal"), run("read"); print(f"\n## возраст {age or 'сообщения нет'} | reveal {a['meta']} | read {b['meta']}")
    if "error" in a: print(a); continue
    print("  чтение совпало:", norm(a) == norm(b), [z[0] for z in diff(norm(a), norm(b))]); got[age] = b
    rows = b["tape"][c.A]; cut = c.Q+5000
    print("  цена, доказана, причина, известно:", d.case.tape._read(c.Q, cut, rows[0]["stream"], rows), "| решение", c.D)
    print("  допуск", b["status"], b["checks"])
    for role, v in b["single"]["values"].items():
        g = v["valuation"]
        print("  счёт", role, v["state"], v["net"], v["fees"], [(x["key"][1], x["action"], x["before"], x["after"], x["fee"] if "fee" in x else None, x["at_ms"]-c.D) for x in v["ledger"]], g["drawdown"], [z["equity"] for z in g["nodes"]], [z["missing"] for z in g["nodes"] if z["missing"]])
    print("  пары", b["single"]["pairs"])
    if base is None:
        base = b; print("  --- окно, контроль"); [print("   ", x) for x in b["window"][-75:]]
    print("  план", diff(base["before"], b["before"])); print("  лента", diff(base["tape"], b["tape"])[:3] if age else "без сделки 6")
    print("  окно", nd(base["window"], b["window"]))
    for k in b["files"]: print("  файл", k, nd(base["files"][k], b["files"][k]))
print("\n## 2001 против пропавшего сообщения")
x, y = got[2001], got[0]
print(" окно", nd(x["window"], y["window"]))
for k in x["files"]: print(" файл", k, nd(x["files"][k], y["files"][k]))
```
