# HQ-UI01-SCOUT-TWO-ENTRY-BUDGET · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №548](https://github.com/myenotshop/Crypto/pull/548), SHA c85fafa442fcac5050002f6044bd4c467af2f4a2 · код [57d29ce6365f9a6363c8a6a05b614c9e5a199b97](https://github.com/myenotshop/Crypto/tree/57d29ce6365f9a6363c8a6a05b614c9e5a199b97/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/d21a170289755f25598e06d701a95ea65c089ff9)

Для Стаса — денег впервые хватает на обе покупки, когда A стоит 29. Именно тут учебный пример не открывается, хотя ни покупки, ни потери денег не было. Окно пишет «Неполная запись», поэтому границу примера от потерянной записи не отличить. Данные вымышленные.

## Результат

Старт 101, B с комиссией стоит 71. Последняя сделка M1 у A менялась, остальное прежнее.

| Цена A | Обе покупки с комиссиями | План | Что сделал Енот в demo |
|---:|---:|---|---|
| 60, контроль | 132 | открыт | вход A, остаток 40, B пропущена, итог 107, +6 |
| 31 | 103 | открыт | вход A, остаток 69, B пропущена, итог 136, **+35** |
| 30 | 102, не хватает 1 | открыт | вход A, остаток 70, B пропущена, итог 137, **+36** |
| **29** | **101, хватает ровно** | **нет** | **входа нет, будущее не вызвано** |

Комиссии Енота в каждой сделке 2. «Лидер оборота» везде купил B и получил −7, полный отказ дал 0.

- **Срез верный.** Цена среза и котировка A равны подменённой цене. Оборот A стал 201, 200 и 199. Кандидаты A и B, лидер оборота B, OI 900 и 700 не изменились. Других отличий от контроля во входных данных нет.
- **При 31 и 30 план совпал с действиями.** Например, до раскрытия окно пишет «останется 70, на B нужно 71», после — «не хватило средств · нужно 71 с комиссией, доступно 70». После перезапуска записи те же.

## Отказ при 29

- **Стадия.** `prepare` завершён, затем `new → _commit → _desktop_export → _html` остановился с `Fixture priority changed`. `case_screen._html` требует, чтобы на обе покупки денег не хватало. То же условие и тот же текст отвечают за OI из №545, поэтому сообщение не различает эти причины.
- **Что сохранилось.** Минута, ответы трёх ролей и `frozen`. Экрана и квитанции плана нет, папка квитанций пуста. Причину можно восстановить: обе цены лежат в журнале.
- **Что видит человек.** Сначала «Создание не подтверждено», после перезапуска «Неполная запись». Сводка пишет «остаток возможен». Чтение и раскрытие отклонены, файлы не изменились.

**Арифметика отдельно от программы.** `capital.replay` на копии среза покупает обе: 101 → 71 → 0. С ценами выхода demo он даёт 131, комиссии 4, +30. Это расчёт, а не вход.

**Одного условия в `_html` мало.** `case_pairs._single` допускает не больше одной покупки на роль. Этот расчёт с двумя покупками, переданный прямо в функцию, она отклонила: `Expected at most one executed position per role`. На одну позицию рассчитаны также `_value_role` и `_position_notes`.

## Цена входа и будущая лента расходятся

Лента demo у A всегда начинается с 60, эта сделка отмечена за 1 мс до решения. Вход при этом записан по 31 или 30.

- **Прибыль почти вся из разрыва.** +35 = 29 разрыва + 8 движения ленты − 2 комиссии. При 30 разрыв 30, итог +36. Сравнивать эти итоги с +6 как качество решения нельзя.
- **Окно не предупреждает.** Цена 60 в нём не показана, счёт сразу после входа оценён в 129 и 130 вместо 100. Цель 51 или 50 уже ниже первой цены ленты.
- В штатном примере 60 и 60 совпадают. Разрыв создан условиями опыта, это не ошибка штатного сюжета.

По критерию: арифметика и действия при 60, 31 и 30 пройдены. При 29 отказ безопасный, объяснение не пройдено.

## Предложение

Код я не меняла, решать тебе.

1. Добавить границу бюджета в проверку до `prepare`, рядом с твоей проверкой OI, но отдельной причиной: «На обе покупки нужно 101, на счёте 101. Пример рассчитан на случай, когда на вторую не хватает. План не создан, списания нет». Условие отказа — сумма **не больше** старта, равенство тоже. Сохранять с квитанцией и заново считать по срезу при чтении.
2. Две одновременные позиции — отдельная задача: сначала учёт и просадка, потом экран. Не снимать условие в `_html` само по себе.
3. После раскрытия сверять цену входа с последней ценой ленты до решения и показывать разрыв, если он есть. До раскрытия эту цену не читать.

Начала бы с пункта 1.

## Способ и границы

- Профили normal, исход demo. Подмена одной сделки действовала только при создании, в `prepare` и в предварительной проверке окна. Чтение, раскрытие и повторное чтение шли в новых процессах без неё.
- Два полных прогона совпали, кроме имён эпизодов и контрольных сумм.
- **Окно проверено на модели Tk**, модуля tkinter в среде нет. Проверены тексты, но не вёрстка и вид в Windows.
- Критерий опубликован до запуска, но после чтения кода. Отказ при 29 я ожидала заранее.
- Тесты `test_case_screen`, `test_case_desktop`, `test_case_pairs`, `test_capital`, `test_order`, `test_joint_cash`: 131 из 149 прошли, 18 не выполнились только из-за отсутствия tkinter. Полный набор не запускался.
- Один сюжет с целыми ценами. О рынке и прибыльности опыт ничего не говорит.
- Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 57d29ce6365f9a6363c8a6a05b614c9e5a199b97 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, pathlib, json, tempfile, traceback, subprocess, copy
from unittest.mock import Mock, patch
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d, capital
c = d.case; world, calls = c._world, []
def spy(n): calls.append(n); return world(n)
c._world = spy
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
    return w, [x.args[1] for x in w.label.call_args_list]
def calc(snap):
    """capital на копии среза. Не вход и не раскрытие."""
    b = capital.Batch(copy.deepcopy(snap), c.D, 2000, 15000, c.linked.FEE)
    x = [capital.Exit((snap["id"], k), c.Q, p, c.linked.FEE) for k, p in ((c.A, 68), (c.B, 65))]
    r = capital.replay(c.linked.INITIAL, [b], x, release_first=False)
    print("  отдельный расчёт:", [(q["key"][1], q["action"], q["before"], q["after"]) for q in r["ledger"]], "итог", r["net"], "комиссии", r["fees"])
    # примет ли такой счёт форма карточки: готовый счёт подаётся прямо в проверку
    try: c.case_pairs._single(dict(decisions=[], partial=None, diagnostic=dict(runs=[r]), status="x", counts=dict(now=2))); print("  _single: принят")
    except Exception as e: print("  _single:", type(e).__name__, "|", e)
if op in ("read", "reveal"):
    H = pathlib.Path(sys.argv[3]); s = d.Episodes(H); t = tree(H); n, = s.names()
    w, L = window(s, n, "open")
    print(f" [{op}] прочитан:", bool(w.active), "| статус:", d._episode_status(s, n), "| файлы те же:", tree(H) == t)
    if not w.active:
        print("   окно:", L)
        for f in (s.read, s.reveal):
            try: f(n)
            except Exception as e: print("   ", f.__name__, type(e).__name__, "|", e, "| вызовов будущего", len(calls), "| файлы те же", tree(H) == t)
        sys.exit()
    if op == "reveal": w, L = window(s, n, "reveal", w); print("   раскрыт:", bool(w.active), "вызовов будущего", len(calls))
    for x in L: print("     ", x)
    pin, res, b, r = s.read(n)
    if r:
        for k, v in r["single_case"]["values"].items(): print("   счёт", k, v["state"], v["net"], v["fees"], [(x["key"][1], x["action"], x["reason"], x["before"], x["after"]) for x in v["ledger"]], v["valuation"]["drawdown"], [(z["at_ms"]-c.D, z.get("free"), z.get("equity")) for z in v["valuation"]["nodes"]])
        o = json.loads((s.sessions/n/"outcome"/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]
        print("   лента:", {k: [m["price"] for m in v if m["kind"] == "trade"] for k, v in o.items()}, "первая сделка", o[c.A][0]["event_ms"]-c.D, "мс от решения")
    for f in sorted((s.sessions/n).rglob("*.html")):
        x = f.read_text(encoding="utf-8"); i = x.find("Если купить A"); print("   ", f.relative_to(s.sessions/n), x[i:i+60])
    sys.exit()
tr, prep = c.trade, c.prepare; base = None
for px in (60, 31, 30, 29):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; s = d.Episodes(H); hit, errs, pins = [], [], []
    def fake(seq, at, price, *a, **k):
        if k.get("symbol") == c.A and seq == 4: assert price == 60; hit.append(at); price = px
        return tr(seq, at, price, *a, **k)
    def prepare(*a, **k): r = prep(*a, **k); pins.append(r[:12]); return r
    new = s.new
    def traced():
        try: return new()
        except Exception as e: errs.append((type(e).__name__, str(e), [f.name for f in traceback.extract_tb(e.__traceback__)][1:])); raise
    s.new = traced
    with patch.object(c, "trade", fake), patch.object(c, "prepare", prepare): w, L = window(s, "", "new")
    n, = s.names(); J = s.sessions/n/"plan"/"journal"
    print(f"\n## A {px} | подмен {len(hit)} | создан {bool(w.active)} | prepare завершён {bool(pins)} | ошибка {errs}")
    if errs: print("  окно:", L)
    print("  файлы:", [p.relative_to(H).as_posix().replace(n, "<ID>") for q in (s.sessions/n, s.receipts/n) if q.exists() for p in [q, *sorted(q.rglob("*"))]])
    fz = json.loads((J/"frozen").read_bytes()); plan = c.trial._plan(J/"trial", fz[2]); snap = plan["source"][1]
    minute = json.loads((J/"minute").read_bytes()); sel = d._select_minute(minute["messages"])
    flat = json.loads(json.dumps(dict(input=plan["input"], cands=snap["candidates"], rejected=snap["rejected"], minute=minute)))
    px_ = {q["symbol"]: q["inputs"]["price"]["value"] for q in plan["input"]["candidates"]}
    print("  срез", px_, "котировка", {q["symbol"]: q["confirmation"]["value"] for q in plan["input"]["candidates"]}, "OI", {q["symbol"]: q["inputs"]["oi"]["value"] for q in plan["input"]["candidates"]}, "обороты", {k: v["value"] for k, v in sel["measured"].items()}, "кандидаты", sel["candidates"])
    print("  сумма двух входов", sum(px_.values()) + 2*c.linked.FEE, "при старте", c.linked.INITIAL)
    def diff(a, b, p=""):
        if isinstance(a, dict) and isinstance(b, dict): return [z for k in sorted(a.keys()|b.keys()) for z in diff(a.get(k), b.get(k), p+"/"+str(k))]
        if isinstance(a, list) and isinstance(b, list) and len(a) == len(b): return [z for i, (x, y) in enumerate(zip(a, b)) for z in diff(x, y, p+"/"+str(i))]
        return [] if a == b else [(p, a, b)]
    base = base or flat; print("  отличия от контроля:", [z for z in diff(base, flat)])
    for x in c.trial._read(J/"trial", fz[2], plan):
        if x["status"] == "idea": print("  журнал:", x["row"]["actor"], x["row"]["symbol"], x["row"]["trigger"], x["row"]["reason"])
    calc(snap); print("  вызовов будущего при создании", len(calls)); sys.stdout.flush()
    for step in ("read", "reveal", "read"): subprocess.run([sys.executable, "-I", "-B", __file__, R, step, str(H)], check=True)
```
