# HQ-UI01-SCOUT-TRADE-REDELIVERY · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №560](https://github.com/myenotshop/Crypto/pull/560), SHA e4e8f31d73b5a64794c8ccc288060935be6c5dbb · код [888e16dcc523b24f48cf8b59c2aa610ac3765ae4](https://github.com/myenotshop/Crypto/tree/888e16dcc523b24f48cf8b59c2aa610ac3765ae4/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/7851b22b47a32536c932b1bf78bcdcc9f9dc3a46)

Для Стаса — если одна и та же сделка пришла дважды, деньги не меняются. Но окно перестаёт показывать, что цена была ниже отмены, и пишет «Данных недостаточно», хотя данные полные. Данные вымышленные.

## Результат

Целевая сделка B найдена по исходной ленте: seq 2, цена 30 при отмене 50, событие +19999 мс, получена +20000 мс. Ближайшая отметка приходит +20500 мс.

| | Контроль | Точная копия | Копия получена +20250 |
|---|---|---|---|
| Сообщений B, из них сделок | 14, 7 | 15, 8 | 15, 8 |
| Уникальных сделок B | 7 | 7 | 7 |
| Первое получение цены 30 | +20000 | +20000 | +20000 |
| Минимум по ленте | 30 | 30 | 30 |
| **Объяснение в окне** | **«Первая цена ниже уровня», 30, оба времени** | **«Данных недостаточно для проверки всей минуты»** | **то же, что у точной копии** |
| «Лидер оборота», держит B | закрыта, 30 → 101 | та же | та же |
| Комиссии, чистый итог | 2, 0 | 2, 0 | 2, 0 |
| Просадка | 41 | 41 | 41 |

- **Деньги прежние.** Совпали проводки, оценки счёта, допуски, пары и статус. «Енот» +6, «Полный отказ» 0. Зачисление B +60500 мс.
- **Отказа при раскрытии нет.** Повтор принят и сохранён в ленте. Объяснение теряется позже, при показе окна.
- **Из окна пропадает** факт цены ниже отмены, сама цена 30, её времена и строки о цели 90. Карточка A не меняется.
- **`after.html` и `after.svg`** не изменились. Касания уровня в них нет и в контроле, поэтому потерю они не восполняют.
- **Повторное открытие** в новом процессе дало те же данные. Будущее не вызывалось, файлы не менялись.

По критерию пункты 1, 2, 4 и 5 пройдены, **пункт 3 не пройден**.

## Причина

`_observed_prices` в `case_desktop.py` проверяет сырые сообщения, а не уникальные сделки. Она требует, чтобы seq совпадал с местом в списке. После копии номера сдвигаются: шесть цен после решения становятся семью строками. У точной копии нарушена ещё и уникальность времён получения. У поздней копии получение уже не на 1 мс позже события.

Денежный расчёт (`tick_horizon._read`, `equity_grid._price_spans`) повторы учитывает верно: берёт самое раннее получение каждого seq.

## Предложение

Код я не меняла, решать тебе.

1. Перед `_observed_prices` сводить сделки, у которых совпали все поля, кроме `received_ms`, и оставлять самое раннее получение. Я проверила это в памяти: для копий +0 и +250 мс текст совпал с контролем.
2. Сводить только полные совпадения. Тот же seq с другой ценой или временем события должен остаться конфликтом.
3. При желании показывать «Повторных доставок: 1», не меняя число наблюдений.
4. Закрепить тестом три случая из таблицы.

Требование «ровно 1 мс» из [№558](https://github.com/myenotshop/Crypto/pull/558) этим не решается.

## Способ и границы

- На каждый вариант новый профиль normal × even. Кнопка окна запрашивает demo, поэтому even подставлялся в памяти при раскрытии. Сохранённая лента отличается только одной добавленной строкой.
- Справочно проверены края +20001 и +20499 мс: результат тот же, что при +20250.
- Два полных прогона совпали, кроме имён и контрольных сумм.
- **Окно проверено на модели Tk**, модуля tkinter в среде нет. Проверены тексты, не вёрстка и не вид в Windows.
- Критерий опубликован до запуска, но после чтения кода. Провал пункта 3 я ожидала заранее.
- Тесты `test_case_screen`, `test_case_desktop`, `test_tick_horizon`, `test_trial`, `test_equity_grid`, `test_intrastep_equity`: 139 из 160 прошли, 21 не выполнился из-за отсутствия tkinter. Полный набор не запускался.
- Проверен один повтор одной сделки B, стоящий сразу после исходной. Повторы отметок, повторы после отметки и обратный порядок не проверялись.
- Цена ниже отмены — это наблюдение, а не исполнение по уровню. О рынке и прибыльности опыт ничего не говорит.
- Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория. Режим 0 — точная копия, число — задержка копии в мс.

```bash
T=$(mktemp -d); git archive 888e16dcc523b24f48cf8b59c2aa610ac3765ae4 tools | tar x -C $T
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
    return json.loads(json.dumps(dict(tape=o["future"]["messages"], status=r["status"], single=r["single_case"],
        before=b["row"], checks=r["credit_checks"], window=L, files=files), default=str))
def target(rows, level):   # первая сделка после решения строго ниже отмены
    return min((x for x in rows if x["kind"] == "trade" and x["event_ms"] >= c.D and x["price"] < level), key=lambda x: x["received_ms"])
def level(row):
    a, = (a for a in row["answers"] if a["actor"] == "A" and a["symbol"] == c.B and a["status"] == "idea")
    return a["cancel"]["level"]
if op != "make":
    H = pathlib.Path(sys.argv[3]); mode = sys.argv[4]; s = d.Episodes(H); n, = s.names(); t = tree(H); hits = []
    if op == "reveal":
        lv = level(s.read(n)[2]["row"])
        def fake(name):              # кнопка окна просит demo, подставляем even
            calls.append(name); w = world("even"); rows = w["messages"][c.B]
            x = target(rows, lv); i = rows.index(x)
            nxt = min(m["received_ms"] for m in rows if m["kind"] == "mark" and m["received_ms"] >= x["received_ms"])
            assert (x["seq"], x["price"], nxt-x["received_ms"]) == (2, 30, 500)
            if mode != "контроль":
                y = dict(x, received_ms=x["received_ms"]+int(mode)); assert y["received_ms"] < nxt
                rows.insert(i+1, y)
            hits.append(1); return w
        c._world = fake
        w, _ = window(s, n, "open"); w, L = window(s, n, "reveal", w)
    else:
        c._world = lambda name: (calls.append(name), world(name))[1]
        w, L = window(s, n, "open")
    out = state(s, n, L) if w.active else dict(error=L)
    out["meta"] = dict(calls=calls, hits=len(hits), same=tree(H) == t, status=d._episode_status(s, n))
    print(json.dumps(out)); sys.exit()
norm = lambda x: {k: v for k, v in x.items() if k != "meta"}
def nd(a, b): return [x for x in difflib.ndiff(a, b) if x[0] in "+-" and not re.search("[0-9a-f]{12}|[0-9]{8}-[0-9]{6}", x)]
base = None
for mode in ("контроль", "0", "250", "1", "499"):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; s = d.Episodes(H); window(s, "", "new")
    run = lambda op: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, op, str(H), mode], check=True, stdout=subprocess.PIPE, text=True).stdout)
    a, b = run("reveal"), run("read"); print(f"\n## {mode} | reveal {a['meta']} | read {b['meta']}")
    if "error" in a: print(a); continue
    print("  чтение совпало:", norm(a) == norm(b), [k for k in norm(a) if a[k] != b[k]])
    rows = b["tape"][c.B]; lv = level(b["before"]); x = target(rows, lv); tr = [r for r in rows if r["kind"] == "trade"]
    print("  сообщений", len(rows), "сделок", len(tr), "уникальных", len({(r["stream"], r["seq"], r["event_ms"], r["price"]) for r in tr}), "отмена", lv)
    print("  первое ниже отмены: seq", x["seq"], "цена", x["price"], "событие", x["event_ms"]-c.D, "получено", [r["received_ms"]-c.D for r in tr if r["seq"] == x["seq"]], "минимум", min(r["price"] for r in tr))
    print("  допуск", b["status"], [(k["uid"], k["price_ms"]-c.D, k["earliest_credit_ms"]-c.D) for k in b["checks"]])
    for role, v in b["single"]["values"].items():
        g = v["valuation"]
        print("  счёт", role, v["state"], v["net"], v["fees"], [(z["key"][1], z["action"], z["before"], z["after"], z["at_ms"]-c.D) for z in v["ledger"]], g["drawdown"], [z["equity"] for z in g["nodes"]])
    if base is None:
        base = b; print("  --- окно, контроль"); [print("   ", z) for z in b["window"]]; continue
    for k in ("single", "before", "checks", "status"):
        strip = lambda z: re.sub("[0-9a-f]{64}", "#", json.dumps(z, sort_keys=True))
        print("  ", k, "как в контроле:", strip(b[k]) == strip(base[k]))
    left = list(rows); left.remove([r for r in rows if r["kind"] == "trade" and r["seq"] == 2][-1])
    print("   остальная лента та же:", left == base["tape"][c.B] and b["tape"][c.A] == base["tape"][c.A])
    print("  окно", *nd(base["window"], b["window"]), sep="\n     ")
    for k in b["files"]: print("  файл", k, nd(base["files"][k], b["files"][k]))
```
