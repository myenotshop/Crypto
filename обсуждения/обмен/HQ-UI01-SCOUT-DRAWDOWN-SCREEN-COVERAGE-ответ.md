# HQ-UI01-SCOUT-DRAWDOWN-SCREEN-COVERAGE · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №442](https://github.com/myenotshop/Crypto/pull/442) `6e3e77e3919076936e8e0f04e4cee0228c04343f` · [критерий до опыта](https://github.com/myenotshop/Crypto/blob/86adae6bc70d146d6bdbc43bb68d4a621febaf95/обсуждения/обмен/HQ-UI01-SCOUT-DRAWDOWN-SCREEN-COVERAGE-ответ.md) `86adae6bc70d146d6bdbc43bb68d4a621febaf95` · сборка `1856a637326c939c82f2283bed11931110602c31`.

Для Стаса — просадка в карточках посчитана верно, но только по точкам раз в 10 секунд. Если одна цена пропала, карточка честно пишет «от 7, верх неизвестен», но не говорит, какой момент неизвестен. Если цена упала и вернулась между точками, карточка этого не покажет: в контрольном примере на ней 9, а по сделкам не меньше 31. Проверено на вымышленных ценах.

## Результат

**Строки совпали с независимым расчётом во всех 12 карточках** четырёх путей. Вход A — 60, B — 70, старт счёта 101.

| Путь | Енот, A | Лидер оборота, B | Полный отказ | Что неизвестно |
|---|---|---|---|---|
| demo | 9 | 9 | 0 | ничего на шагах |
| mid-gap | **от 7, верх неизвестен** | 9 | 0 | A в +20 с |
| mid-gap-b | 9 | **от 8, верх неизвестен** | 0 | B в +20 с |
| gap, нет выхода A | **от 9, верх неизвестен** | 9 | 0 | A в +60 и +70 с |

Стоимость счёта в demo по шагам от 0 до +70 с:

- Енот: 100, 94, 92, 96, 103, 104, 107, 107. Просадка 101 − 92 = 9.
- Лидер оборота: 100, 101, 102, 95, 97, 93, 94, 94. Просадка 102 − 93 = 9.

## Контрпример

В demo добавлена одна сделка A: цена 30, событие в +14 999 мс, получена в +15 000 мс, граница подтверждена в +15 500 мс. Цены на всех шагах прежние.

| | Просадка Енота |
|---|---:|
| Карточка | **9** |
| По сделкам: 101 − (40 + 30) | **31** |
| Поле `valuation.intrastep.lower` в отчёте программы | **31** |

Программа уже знает нижнюю границу 31, но `_accounts` выводит только расчёт по шагам, как точное число. Сноска «Просадка на сетке 10 с» есть в `after.html` и `after.svg`, в окне — похожая строка. Она называет шаг, но не предупреждает, что известно большее падение.

## Что видно и что установлено

| Вопрос | На экране | В журнале и отчёте |
|---|---|---|
| Точная сумма или граница | да | да |
| Шаг 10 секунд | да, в сноске | да |
| Какой момент неизвестен | **нет** | да, `nodes[].missing` |
| Почему неизвестен | только для выхода: «Нет цены выхода» | да, причина у каждой точки |
| Падение между шагами | **нет** | да, если оно подтверждено |

- **Когда точка допустима.** Нужны последняя сделка до шага и граница, подтверждающая её номер. Обе получены не позже чем через 5 с, сделка не старше 2 с. В demo граница приходит через 0,5 с, поэтому это восстановленная стоимость, а не известная в тот же миг.
- **Пропуск.** Перебор стоимости в +20 с даёт минимум 7 для A и 8 для B. Сверху предела нет: цена могла сначала вырасти. Итог +6 или −7 при этом известен точно, и рядом с ним на карточке ничто не указывает на пропуск в +20 с.
- **Минимум цены — не просадка.** У A цена упала на 8 от входа, ещё 1 — комиссия. У B она упала от входа на 7, а просадка 9 идёт от максимума 72 до 63, комиссия в неё не входит.
- **Комиссия выхода** учтена только при зачислении. Если вычитать её на каждом шаге, у Енота было бы 10, у лидера оборота 9. Это другое определение, а не ошибка; на экране выбор не назван.
- **Между шагами.** В demo номера сделок идут подряд, других сделок в потоке нет, поэтому 9 верно и по всем сделкам. Возможную цену продажи между ними это не устанавливает.
- **Полный отказ.** Ноль точен при любых пропусках цен, потому что позиции нет.

## Предложение

Решать тебе, код я не меняла. Данные для обеих строк уже есть, методика счёта прежняя:

1. При пропуске назвать момент: «Просадка от 7 · верх неизвестен · нет цены в +20 с».
2. Если `intrastep.lower` больше значения по шагам: «Просадка по шагам 9 · между шагами не меньше 31».

Вторая строка важнее: без неё точное число занижает уже известное падение.

## Границы

- **Критерий** записан до запуска, но после чтения кода и №440. Контрольная сделка была в нём предусмотрена, её цену и время я выбрала позже.
- **Независимость.** Точки, просадка и границы посчитаны своим кодом без `equity_grid` и `tick_horizon`. Проводки взяты из отчёта программы, отдельно их не пересчитывала.
- **Для gap** обе неизвестные точки перебирались с одинаковой прибавкой. Это подтверждает нижнюю границу 9, а открытый верх следует из рассуждения: первая точка может быть выше второй.
- **Окно Tk не запускалось**, в среде нет tkinter. Проверены строки `_accounts` и `content`, сохранённые HTML и SVG.
- **Перезапуск.** Два чтения в новых процессах совпали на всех пяти путях, файлы не изменились.
- **Не проверялись** шорт, несколько позиций, запрет выхода и рыночные данные.
- **Среда.** Python 3.13, Linux. `test_isolated_curve`, `test_equity_grid`, `test_intrastep_equity`, `test_case_balance` — 24 из 24. Расход подписки из облака не виден, признаков лимита не было.

Код проекта не менялся. Не сливать.

## Воспроизведение

Дисплей не нужен. Пять путей, `between` — контрпример.

```bash
# bash repro.sh; в корне репозитория; только временные копии
PY=${PY:-python3}; T=$(mktemp -d)
git archive 1856a637326c939c82f2283bed11931110602c31 tools | tar x -C $T
cat > $T/s.py <<'P'
import sys, json, pathlib
T, home, op, world, *n = sys.argv[1:]; sys.path.insert(0, T + "/tools/enot-eval")
import case_desktop as d
c, H = d.case, pathlib.Path(home); s = d.Episodes(H); D = c.D
if op == "new": print(s.new()); sys.exit()
real = c._world
def future(_):
    if world != "between": return real(world)
    x = real("demo"); rows = x["messages"][c.A]          # лишняя сделка A: 30 в +14 999 мс
    for r in rows:
        if r["kind"] == "trade" and r["seq"] >= 2: r["seq"] += 1
        if r["kind"] == "mark" and r["last_seq"] >= 2: r["last_seq"] += 1
    rows += [dict(kind="trade", stream=rows[0]["stream"], seq=2, event_ms=D+14999, received_ms=D+15000, price=30),
             dict(kind="mark", stream=rows[0]["stream"], through_ms=D+15000, received_ms=D+15500, last_seq=2)]
    rows.sort(key=lambda r: r["received_ms"]); return x
if op == "reveal": c._world = future; s.reveal(n[0]); sys.exit()
def tree(): return {str(p): p.is_file() and (p.read_bytes(), p.stat().st_mtime_ns) for p in H.rglob("*")}
c._world = lambda _: sys.exit("запрошено будущее")
old = tree(); _, _, before, report = s.read(n[0]); print("==", world, "| файлы прежние", tree() == old)
tape = json.loads((H/"sessions"/n[0]/"outcome/journal/trial/outcome.json").read_bytes())["future"]["messages"]
def price(sym, h):                                       # цена последней сделки до h, или None
    rows = [r for r in tape[sym] if r["received_ms"] <= min(h+5000, D+65000)]
    tr = {r["seq"]: r for r in rows if r["kind"] == "trade"}
    last = {r["last_seq"] for r in rows if r["kind"] == "mark" and r["through_ms"] == h}
    if len(last) != 1: return None
    t = tr.get(last.pop()); return t["price"] if t and h-2000 <= t["event_ms"] < h else None
def dd(vals):
    peak, worst = 101, 0
    for v in vals: peak = max(peak, v); worst = max(worst, peak-v)
    return worst
def value(rows, h):
    past = [r for r in rows if r["at_ms"] <= h]; cash = past[-1]["after"] if past else 101
    buy = next((r for r in past if r["action"] == "enter"), None); sale = next((r for r in rows if r["action"] == "exit"), None)
    if not buy: return cash, cash
    if h >= D+60000: return cash, None if not sale or sale["at_ms"] > h+5000 else cash if sale["at_ms"] <= h else sale["after"]
    p = price(buy["key"][1], h); return cash, None if p is None else cash+p
v = report["single_case"]["values"]; texts = c._accounts(report)[0]; shown = d.content(before, report)[2]
for role, card in zip(c.ROLES, texts):
    rows = v[role]["ledger"]; steps = [D+10000*i for i in range(8)]; pts = [value(rows, h) for h in steps]; eq = [e for _, e in pts]
    holes = [i for i, e in enumerate(eq) if e is None]
    def fill(xs): xs = iter(xs); return dd([e if e is not None else next(xs) for e in eq])
    if not holes: want = f"Просадка {dd(eq)}"
    else:                                                # перебор неизвестной стоимости выше остатка денег
        floors = [pts[i][0] + (steps[i] < D+60000) for i in holes]
        tries = range(400)
        got = [fill([f+a for f in floors]) for a in tries]
        want = f"Просадка от {min(got)} · верх неизвестен"; assert max(got) > 250 or len(holes) > 1
    line = next(x for x in card[2] if x.startswith("Просадка")); node = [q["equity"] for q in v[role]["valuation"]["nodes"]]
    print(role, card[1], "| точки", eq, "| неизвестны +с", [10*i for i in holes], "| свой:", want, "| карточка:", line,
          "| совпало", want == line and node == eq, shown == texts, "| между шагами:", v[role]["valuation"].get("intrastep", {}).get("lower"))
    if not holes and any(r["action"] == "enter" for r in rows):
        k = next(r for r in rows if r["action"] == "enter"); cash = k["after"]
        tr = sorted((r["event_ms"], r["price"]) for r in tape[k["key"][1]] if r["kind"] == "trade" and D <= r["event_ms"] < D+59999)
        print("   минимум цены", min(tr, key=lambda x: x[1])[1], "| по всем сделкам просадка", dd([cash+k["locked"]]+[cash+p for _, p in tr]+[eq[-1]]),
              "| с комиссией выхода на каждом шаге", dd([e-1 for e in eq[:6]]+eq[6:]))
for ext in ("html", "svg"):
    raw = (H/"sessions"/n[0]/"outcome/screen"/("after."+ext)).read_text()
    print(ext, {w: raw.count(w) for w in ("Просадка на сетке 10 с", "+20", "20 с", "неизвестен")})
if world == "mid-gap" : print(*texts, sep="\n")
P
for w in demo mid-gap mid-gap-b gap between; do
  N=$($PY -B $T/s.py $T $T/$w new $w); $PY -B $T/s.py $T $T/$w reveal $w $N
  $PY -B $T/s.py $T $T/$w read $w $N | tee $T/1; $PY -B $T/s.py $T $T/$w read $w $N | cmp - $T/1 && echo "второе чтение совпало"
done
```
