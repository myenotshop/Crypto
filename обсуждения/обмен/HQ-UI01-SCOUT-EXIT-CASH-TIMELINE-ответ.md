# HQ-UI01-SCOUT-EXIT-CASH-TIMELINE · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №446](https://github.com/myenotshop/Crypto/pull/446) `469afef00d1cb0b1926f8f03b0d2f3d2f132ca71` · [критерий до опыта](https://github.com/myenotshop/Crypto/blob/76749cb45420feded812d1a5b440bd79b5e5ab49/обсуждения/обмен/HQ-UI01-SCOUT-EXIT-CASH-TIMELINE-ответ.md) `76749cb45420feded812d1a5b440bd79b5e5ab49` · сборка `5375e510f06f4612c71bae1c59c72cd123a9eddf`.

Для Стаса — время зачисления и итоговая сумма на карточке верны: деньги Енота свободны с +60,5 с, до этого у него 40, после 107. Но экран не говорит, чего ждали эти полсекунды и сколько было свободно до зачисления. Заголовок «Через минуту» стоит над суммой, которой ровно через минуту ещё не было. Проверено на вымышленных ценах.

## Время и суммы

Время в мс от входа. Все зачисления совпали с моим расчётом по сообщениям журнала.

| | demo · Енот, A | demo и gap · Лидер оборота, B | gap · Енот, A | Полный отказ, оба профиля |
|---|---:|---:|---:|---:|
| Цена выхода | 68 | 65 | нет | не нужна |
| Событие цены | +59 999 | +59 999 | нет | — |
| Цена получена | +60 000 | +60 000 | нет | — |
| Допуск выхода подтверждён | +60 100 | +60 100 | +60 100 | — |
| Цена доказана границей ленты | +60 500 | +60 500 | нет до конца окна, +65 000 | — |
| Проводка выхода | **+60 500** | **+60 500** | **нет** | **нет** |
| Свободно в +60 000 | 40 | 30 | 40 | 101 |
| Свободно в +60 499 | 40 | 30 | 40 | 101 |
| Свободно в +60 500 | **107** | **94** | 40 | 101 |
| Стоимость счёта в отчёте на +60 000 | 107 | 94 | неизвестна | 101 |

107 = 40 + 68 − 1, 94 = 30 + 65 − 1.

## Что было известно в каждый момент

- **Ровно +60 000.** Цена 68 получена, но не доказано, что она последняя перед выходом. Допуска тоже ещё нет. Свободно 40. Стоимость 107 на этот момент в отчёте восстановлена задним числом.
- **+60 499.** Допуск уже есть, доказательства цены нет. Свободно по-прежнему 40.
- **+60 500.** Приходит граница ленты, проводка датирована той же миллисекундой. Зачисление опирается на границу. Порядок относительно любого другого события в эту миллисекунду не записан и остаётся открытым.
- **gap.** 40 — остаток по последней проводке. Состояние позиции A и её итог неизвестны, время и сумму выхода я не вывожу.

## Двусмысленность

**1. Причина ожидания не видна.** Три разных журнала дают одинаковый `content`, включая «Зачислено +60500 мс»:

| Журнал | Цена доказана | Допуск | Чего ждали |
|---|---:|---:|---|
| demo | +60 500 | +60 100 | цены |
| swap | +60 200 | +60 500 | допуска |
| tie | +60 500 | +60 500 | обоих, порядок неизвестен |

Деньги во всех трёх свободны в одно время и в одной сумме. Отличается только причина. В журнале и в `credit_checks` она есть.

**2. «Нет цены выхода» показано и при полученной цене.** Если граница пришла в +65 001, на 1 мс позже окна, цена 68 лежит в журнале с +60 000. Карточка пишет «Нет цены выхода» и рядом «Все 6 цен выше уровня». Не зачислять деньги здесь правильно, неточна только подпись: цена есть, но не доказана вовремя. Код причины `no_boundary` у этого случая и у gap одинаков, различают их только сообщения ленты.

**3. Заголовок окна.** `draw` ставит «02 Через минуту / после комиссий» над карточкой «Свободно 107». Через минуту было 40. Строка «Зачислено +60500 мс» это уточняет, но сумму до зачисления не называет. Вывод по коду, окно не запускалось.

## Что видит человек после перезапуска

| Факт | `content` | Сохранённый HTML | Журнал и отчёт |
|---|---|---|---|
| Время зачисления и сумма после | да | да | да |
| Свободно до зачисления | для A «останется 40» в плане, для B нет | да, «осталось 40» и «осталось 30» | да |
| Деньги свободны только при зачислении | нет | да, общей фразой | да |
| Когда получена и доказана цена выхода | нет | нет | да |
| Когда подтверждён допуск выхода | нет, указан только допуск входов | нет | да |
| Выхода нет | «Нет цены выхода», «Итог неизвестен» | да | да, проводки нет |

Два чтения в новых процессах совпали во всех пяти случаях, файлы не изменились, будущее повторно не запрашивалось.

## Предложение

Решать тебе, код я не меняла. Данные уже есть, правила счёта прежние:

1. «До +60500 мс свободно 40 · после 107».
2. «Ждали доказательство цены», «ждали допуск» или «оба в одну миллисекунду».
3. Вместо «Нет цены выхода» — «Цена выхода не доказана к +65 с».

Первая строка важнее: она прямо отвечает на вопрос Стаса.

## Границы

- **Критерий** записан до запуска, но после чтения кода и №444. Случаи swap, tie и late выбраны после критерия: это demo с изменёнными временами получения, проведённый через штатные создание и раскрытие.
- **Независимость.** Цена, доказательство, допуск и сумма посчитаны своим кодом по журналу. Остаток после входа взят из проводок программы.
- **«Известно»** означает «получено по времени журнала». Живой приём данных не проверялся.
- **Не проверялись** запрет выхода, несколько позиций, следующая заявка и рыночные данные. Окно Tk не запускалось, в среде нет tkinter.
- **Среда.** Python 3.13, Linux. `test_exit_clock`, `test_credit_clock`, `test_exit_bridge`, `test_case_balance` — 22 из 22. Расход подписки из облака не виден, признаков лимита не было.

Код проекта не менялся. Не сливать.

## Воспроизведение

Дисплей не нужен. Пять случаев идут параллельно.

```bash
# bash repro.sh; в корне репозитория; только временные копии
PY=${PY:-python3}; T=$(mktemp -d)
git archive 5375e510f06f4612c71bae1c59c72cd123a9eddf tools | tar x -C $T
cat > $T/s.py <<'P'
import sys, json, pathlib
T, home, op, world, *n = sys.argv[1:]; sys.path.insert(0, T + "/tools/enot-eval")
import case_desktop as d
c, H = d.case, pathlib.Path(home); s = d.Episodes(H); D, Q = c.D, c.Q
# world -> (основа, задержка границы цены, задержка допуска выхода), мс после Q
W = dict(demo=("demo",500,100), gap=("gap",500,100), swap=("demo",200,500), tie=("demo",500,500), late=("demo",5001,100))
base, price_lag, permit_lag = W[world]
if op == "new":
    keep = c.as_bytes
    def patched(x):
        if type(x) is list and x and type(x[-1]) is dict and x[-1].get("through_ms") == Q and x[-1].get("source") == c.SOURCE:
            x[-1]["got_ms"] = Q + permit_lag
        return keep(x)
    c.as_bytes = patched; print(s.new()); sys.exit()
real = c._world
def future(_):
    x = real(base)
    for rows in x["messages"].values():
        for r in rows:
            if r["kind"] == "mark" and r["through_ms"] == Q: r["received_ms"] = Q + price_lag
    return x
if op == "reveal": c._world = future; s.reveal(n[0]); sys.exit()
def tree(): return {str(p): p.is_file() and (p.read_bytes(), p.stat().st_mtime_ns) for p in H.rglob("*")}
c._world = lambda _: sys.exit("запрошено будущее")
old = tree(); _, _, before, report = s.read(n[0]); shown = d.content(before, report)
print("==", world, "| файлы прежние", tree() == old, "| статус", report["status"])
J = H/"sessions"/n[0]/"outcome/journal"
tape = json.loads((J/"trial/outcome.json").read_bytes())["future"]["messages"]
listing = json.loads((J/"listings").read_bytes()); cut = Q + 5000
def price(sym):                                          # свой расчёт: цена, получение сделки, получение границы
    tr = {r["seq"]: r for r in tape[sym] if r["kind"] == "trade" and r["received_ms"] <= cut and r["event_ms"] < Q}
    for m in tape[sym]:
        if m["kind"] == "mark" and m["through_ms"] == Q and m["received_ms"] <= cut and m["last_seq"] in tr:
            t = tr[m["last_seq"]]; return t["price"], t["event_ms"], t["received_ms"], m["received_ms"]
def permit():                                            # граница допусков через Q и все события до неё
    m = min((r for r in listing if r["kind"] == "mark" and r["through_ms"] >= Q), key=lambda r: r["got_ms"])
    ev = [r for r in listing if r["kind"] != "mark"]; assert len(ev) == m["last"] == 0
    return m["got_ms"]
ok = permit(); v = report["single_case"]["values"]
for role, card in zip(c.ROLES, shown[2]):
    rows = v[role]["ledger"]; print("--", role, "|", " ; ".join([card[1]] + card[2]))
    free = lambda t: ([r for r in rows if r["at_ms"] <= t] or [dict(after=101)])[-1]["after"]
    node = {(q["at_ms"]-D)//1000: (q["equity"], [m["reason"] for m in q["missing"]]) for q in v[role]["valuation"]["nodes"] if q["at_ms"] >= Q}
    buy = [r for r in rows if r["action"] == "enter"]; sale = [r for r in rows if r["action"] == "exit"]
    print("   узлы", node, "| состояние", v[role]["state"], "| проводки", [(r["action"], r["at_ms"]-D, r["before"], r["after"]) for r in rows])
    if not buy: assert not rows; print("   без проводок, свободно", free(cut)); continue
    p = price(buy[0]["key"][1])
    if p is None:
        assert not sale; last = [(r["kind"], r["received_ms"]-D) for r in tape[buy[0]["key"][1]] if r["received_ms"] >= Q]
        print("   цена не доказана; сообщения с +60000:", last, "| допуск", ok-D, "| свободно в Q и на +65000", free(Q), free(cut)); continue
    at = max(p[2], p[3], ok); want = buy[0]["after"] + p[0] - 1
    print("   цена", p[0], "событие", p[1]-D, "получена", p[2]-D, "граница", p[3]-D, "допуск", ok-D, "| свой расчёт", at-D, want,
          "| совпало", [(r["at_ms"], r["after"]) for r in sale] == [(at, want)], "| свободно Q, -1 мс, зачисление", free(Q), free(at-1), free(at))
print("credit_checks", [{k: (x[k]-D if k.endswith("_ms") and x[k] else x[k]) for k in ("uid","price_ms","permission_ms","earliest_credit_ms") if k in x} for x in report.get("credit_checks") or []])
print("заметки", *shown[1][3:], c._entry_note(report), sep="\n   ")
pathlib.Path(T, "content-"+world).write_text(json.dumps(shown, ensure_ascii=False))
P
one() { w=$1; N=$($PY -B $T/s.py $T $T/$w new $w); $PY -B $T/s.py $T $T/$w reveal $w $N
  $PY -B $T/s.py $T $T/$w read $w $N > $T/$w.1; $PY -B $T/s.py $T $T/$w read $w $N | cmp - $T/$w.1 && echo "второе чтение совпало" >> $T/$w.1; }
for w in demo gap swap tie late; do one $w & done; wait
cat $T/{demo,gap,swap,tie,late}.1
for w in swap tie gap late; do cmp -s $T/content-demo $T/content-$w && echo "demo и $w: content одинаков" || echo "demo и $w: content разный"; done
```
