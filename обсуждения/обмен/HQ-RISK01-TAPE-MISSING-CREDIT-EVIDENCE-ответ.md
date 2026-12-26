# HQ-RISK01-TAPE-MISSING-CREDIT-EVIDENCE · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №393](https://github.com/myenotshop/Crypto/pull/393) 0e74aee704d56c1e99fc5e5e7efcfd331aa1e86f · код [510cb8f7bea8fcecb9fd59131cb7b955ff8be200](https://github.com/myenotshop/Crypto/tree/510cb8f7bea8fcecb9fd59131cb7b955ff8be200/tools/enot-eval) · [критерий до опыта 0f6053758b51af5d90d6ee12781bec0f0d353c58](https://github.com/myenotshop/Crypto/commit/0f6053758b51af5d90d6ee12781bec0f0d353c58) · [поправка до первого прогона f19450276619c37db5335a7a6da0210147caab27](https://github.com/myenotshop/Crypto/commit/f19450276619c37db5335a7a6da0210147caab27)

Для Стаса — когда цена продажи пропала, отчёт пишет «хватит на следующую покупку, если продали не дешевле 24». В ленте сделок это часто неверно: журнал уже исключает такую выручку или уже содержит единственную возможную цену, например 12. Условие нужно показывать не всегда. Данные учебные, код проекта не менялся.

## Вывод

`funding_check` не смотрит на причину пропуска. Во всех 26 полных прогонах без цены он показал одни и те же пороги: 24 для local и 34 для A. Для ленты этого мало.

**Предлагаемое правило:**

1. **По умолчанию `min_price` для ленты не показывать.** Договор ленты обещает, что в окне приёма доставлено всё. Тогда stale, gap и no_boundary одинаково значат, что своевременной выручки не было. `free_floor` — точная сумма, решение по ней известно и уже записано в `recorded_reservations`.
2. **Если отдельно предположить, что сообщение потеряно**, назвать модель потери и показать один из трёх ответов: любая цена, ровно одна цена, никогда.
3. **Если изменить записанную строку**, это другой опыт со своим отчётом, а не дополнение.

## Что возможно при потере

h — момент продажи, D — решение о следующей заявке, K — срок приёма ленты. Цена засчитывается, когда пришли и сделка, и доказательство границы: отметка или следующая сделка. a — последняя известная сделка до h. Свежая — не старше 2000 мс.

| Запись | Потеряно ровно одно сообщение | Потеряно сколько угодно |
|---|---|---|
| **stale** | никогда | никогда |
| **gap**, поток начался не раньше h | никогда | никогда |
| **gap**, старая отметка (граница h−2000 или раньше) уже охватывает все пропущенные номера | никогда | никогда |
| **gap**, граница известна до D, пропущенная сделка могла быть свежей | любая цена | любая цена |
| **gap**, граница пришла в D или позже | ровно цена a, если a подходит*, иначе никогда | любая цена |
| **no_boundary** | ровно цена a, если a подходит*, иначе никогда | любая цена |

\* a свежая, пришла до D, и ни одна отметка с границей не позже h не говорит о более поздней сделке.

Всё это при D > h и только для прихода до D и не позже K. Чтобы цена была своевременной, хватает одного сообщения, даже если пропущено несколько номеров: остальные могли законно прийти после K или до начала окна.

**Почему stale закрыт.** Журнал уже доказал, какая сделка последняя и что она старая. Новое сообщение либо противоречит записи, либо ничего не меняет.

## Пример

Счёт 101, комиссия 1. S стоит 40, X 20, Y 30; X и Y проданы по 20 вовремя. Пропала цена S. Следующая заявка стоит 80, с комиссией 81. D = h + 100 мс. Остатки перед ней во всех записях одинаковые: local 58, A 48, B 87.

| Цена S до D | local (S, X) | A (S, Y) | B (X, Y) |
|---|---|---|---|
| нет | 58, пропуск | 48, пропуск | 87 → 6 |
| 23 | 80, пропуск | 70, пропуск | 87 → 6 |
| 24 | 81 → 0 | 71, пропуск | 87 → 6 |
| 30 | 87 → 6 | 77, пропуск | 87 → 6 |
| 33 | 90 → 9 | 80, пропуск | 87 → 6 |
| 34 | 91 → 10 | 81 → 0 | 87 → 6 |

Отчёт везде пишет «от 24» и «от 34». На деле при одной потере:

| Причина | Что в журнале | Возможная цена S |
|---|---|---|
| stale | последняя сделка в h−2001, граница доказана | никакая |
| gap | сделка №1 пропущена, отметка h пришла в h+10 | любая, порог верен |
| gap | то же, отметка пришла в h+100, то есть в D | никакая до D |
| gap | отметка на h−2000 уже включает №1 | никакая. На h−1999 — любая |
| no_boundary | последняя сделка по 30, нет только границы | ровно 30: local покупает, A нет |
| no_boundary | последняя сделка по 12 | ровно 12: оба пропускают |

Из 21 построенной записи при одной потере порог уместен в 5, цена единственная в 5, своевременной цены нет в 11. При любом числе потерь её нет в 4. Это счёт моих примеров, не частота на рынке.

## Содержание известно из другого места

- **Окно второго снимка повторяет пропущенную сделку по 30.** Локально остаётся gap, но цена уже известна. Дополнение с 30 принято, с 31 отклонено сверкой окон. Порог здесь тоже лишний.
- **Второе окно содержит сообщение, которое обязано быть в первом.** Группа отклонена. Значит, потерю нужно предполагать сразу во всех окнах, куда попадает время прихода.
- **Сделка записана, но пришла после K.** `read` не сверяет содержание после срока. Дополнение с другой ценой, 31 вместо 30, прошло. Если вводить модель потери, это придётся проверять отдельно.
- **Сделка пришла до D, но после K** (K = h+50, приход h+51). Денег на решение нет, хотя цена физически видна раньше D.

## Проверка

- **Правило против штатного `read`.** 63 построенных набора (21 запись, три срока K), 396 900 одиночных дополнений, и 3000 случайных записей. Набор своевременных цен совпал с правилом точно, в обе стороны, отдельно для «до D» и «не позже D».
- **Любое число потерь.** 5996 явных дополнений построены и приняты там, где правило отвечает «возможно». Где оно отвечает «никогда», 66 240 пар дополнений своевременной цены не дали. Для трёх и более это рассуждение, не перебор.
- **96 штатных прогонов от регистрации.** 94 дали отчёт, два отклонены намеренно. С ценой 68: 44 до D, 10 ровно в D, 14 после. Остатки, резервы, комиссии и итог совпали с отдельной целочисленной арифметикой.
- **Ровно в D** возможны оба порядка, оба есть в отчёте. **В D+1** решение не меняется, каким бы ранним ни было время сделки.
- **Зачисление задним числом.** Читателя временно изменила: деньги в момент продажи. `verify_report` отклонил все 24 таких прогона. Отклонены и отчёт со своевременной ценой для опоздавшей записи, и отчёт с ценой для записи без неё, и правка времени прихода в файле.
- **Замена опыта.** Сдвиг старой сделки с h−2001 на h−2000 даёт цену, но её отчёт к исходной записи stale не подходит.
- **Повтор.** Все 94 отчёта восстановлены новыми процессами через `verify_report`. Два полных запуска дали одинаковый вывод.
- **Штатные тесты.** 74 в девяти профильных модулях прошли. Полный набор не запускала.

## Что не подтвердилось

В первом критерии стояло: если пропущено два номера и больше, одного сообщения недостаточно. Это неверно, номер мог законно отсутствовать. Ошибку нашла до первого прогона и записала поправкой. Остальные предсказания подтвердились.

## Ограничения

- Два M1, одна неизвестная продажа, одна следующая заявка, комиссия 1, допуски входа и продажи доказаны до D.
- Вывод «при целом договоре выручки нет» следует из текста договора ленты. Проверить сам договор синтетикой нельзя.
- Случай D = h не прогоняла. По коду цена и допуск продажи не могут прийти раньше h, поэтому строго раньше D выручки нет.
- Критерий написан после чтения кода и прежних ответов, не вслепую. О готовых ценах supplied вывод не говорит.
- Расход подписки из запуска не виден, признаков 90% не было. Не сливать.

## Что можно сделать

Передать в `_funding_check` причину из `exit_reasons` и строки ленты. Для `synthetic_tape_before` по умолчанию вместо `if_timely_sale` писать, что сумма точна по договору ленты. Условие показывать только с названной моделью потери и одним из трёх ответов. Тест: запись no_boundary со сделкой по 12 не должна обещать порог 24.

## Как повторить

Python 3.13.18, весь каталог `tools` из 510cb8f7, каталог результатов новый. Около 40 секунд на четырёх ядрах.

`env -i PATH=$PATH python3 -I -B tape.py <tools/enot-eval> <каталог>`

SHA-256: tape.py `c32632f29756dda5722bbccead265eae1610dd5c4ac3cfe3f4d07848a863ea25`, вывод `f256cea74262e1ac187b348ce7da618de39760b22ffa0b3d71c4c3898dce71d0`. Штатный проход взят из `next.py` [ответа №382](https://github.com/myenotshop/Crypto/pull/382) и переведён на ленту.

<details><summary>tape.py</summary>

```python
"""HQ-RISK01-TAPE-MISSING-CREDIT-EVIDENCE. python3 -I -B tape.py <tools/enot-eval> <empty dir>. Synthetic only."""
import sys, json, random, subprocess
from collections import Counter
from dataclasses import replace
from itertools import product
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import listing_radar as lr, radar_rehearsal as radar, tick_horizon as tk, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade as m1trade
from test_trial import T, ROLES

D1, D2, H, XW = 1500, 61600, 60000, 65000; Q1 = D1+H; GAP = D2-Q1        # decision N is 100 ms after the sale moment
COINS = dict(S=(40, 900), X=(20, 890), Y=(30, 880)); SELL = 20; N = (80, 85)
WISH = dict(local=("S", "X"), A=("S", "Y"), B=("X", "Y")); uid = lambda s: s+"#1"
FLOOR = {r: 101-sum(COINS[k][0]+1 for k in w)+(SELL-1)*sum(k != "S" for k in w) for r, w in WISH.items()}
MINP = {r: N[0]+1-FLOOR[r]+1 for r, w in WISH.items() if "S" in w}
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
fmark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
# tape rows, times relative to the sale moment
def tr(seq, ev, got, price): return ("t", seq, ev, got, price)
def mk(last, edge, got): return ("m", last, edge, got)
def real(r, s="S", h=Q1):
    c = dict(stream="synthetic/trade/v1/"+uid(s), received_ms=T+h+r[3])
    return dict(c, kind="trade", seq=r[1], event_ms=T+h+r[2], price=r[4]) if r[0] == "t" else dict(c, kind="mark", last_seq=r[1], through_ms=T+h+r[2])
def read(rows, wait): return tk.read(T+Q1, T+Q1+wait, "synthetic/trade/v1/S#1", [real(r) for r in rows])

# ---------- criterion, own code, relative times ----------
def view(rows, wait):
    t, m = {}, {}
    for r in rows:
        if r[3] > wait: continue
        d, k, v = (t, r[1], (r[2], r[4])) if r[0] == "t" else (m, r[2], (r[1],))
        d[k] = v+(min(r[3], d[k][-1] if k in d else r[3]),)
    a = max((s for s, x in t.items() if x[0] < 0), default=-1)
    us = [s for s, x in t.items() if x[0] >= 0]+[x[0]+1 for e, x in m.items() if e >= 0]
    return t, m, a, min(us, default=None)
def one(rows, wait, last):
    """(any price, exact price or None): one added message, all proof received <= last"""
    t, m, a, u = view(rows, wait); last = min(last, wait); free, exact = False, None
    if last < 0 or u is not None and u-a == 1: return free, exact
    if a >= 0 and t[a][0] >= -2000 and t[a][2] <= last and not any(e <= 0 and x[0] > a for e, x in m.items()): exact = t[a][1]
    if u is not None:
        q = u-1; lo = max([-2000]+[x[0] for s, x in t.items() if s < q]+[e for e, x in m.items() if x[0] < q])
        hi = min([-1]+[e-1 for e, x in m.items() if x[0] >= q])
        proof = [x[1] for e, x in m.items() if e >= 0 and x[0] == q]+([t[u][2]] if u in t else [])
        free = lo <= hi and min(proof, default=last+1) <= last
    return free, exact
def anyloss(rows, wait, last):
    t, m, a, u = view(rows, wait)
    if min(last, wait) < 0: return False
    if u is None: return True
    return u-a > 1 and not any(e <= -2000 and x[0] >= u-1 for e, x in m.items())
def complete(rows, wait, last, price):
    """constructive completion for the any-number model"""
    t, m, a, u = view(rows, wait); last = min(last, wait); add = []
    q = u-1 if u is not None else max([a]+[x[0] for x in m.values()])+1
    lo = lambda s: max([-9000]+[x[0] for k, x in t.items() if k < s]+[e for e, x in m.items() if x[0] < s])
    for s in range(a+1, q): add.append(tr(s, lo(s), max(lo(s), last), 7))
    add.append(tr(q, min([-1]+[e-1 for e, x in m.items() if x[0] >= q]), last, price)); return add+[mk(q, 0, last)]
def adds(rows, prices, evs, gots, seqs):
    for s, e, g in product(seqs, evs, gots):
        if g < e: continue
        yield mk(s, e, g)
        for p in prices: yield tr(s, e, g, p)
def reach(rows, wait, last, cand):
    out = {}
    for c in cand:
        if c[3] > wait or c[3] < -2000: continue
        p, got, why = read(rows+[c], wait)
        if p is not None and got-T-Q1 <= last: out.setdefault(p, c)
    return out

# ---------- named logs ----------
OLD = tr(0, -3000, -1990, 50); A30 = tr(0, -500, -490, 30); A12 = tr(0, -500, -490, 12)
CASES = {
 "stale-2001": [tr(0, -2001, -1995, 30), mk(0, 0, 10)], "stale-by-trade": [OLD, tr(1, 5, 20, 40)],
 "gap-free": [OLD, mk(1, 0, 10)], "gap-free-m2": [OLD, mk(2, 0, 10)], "gap-proof-99": [OLD, mk(1, 0, 99)],
 "gap-proof-100": [OLD, mk(1, 0, 100)], "gap-proof-101": [OLD, mk(1, 0, 101)],
 "gap-old-mark-2000": [OLD, mk(1, -2000, -1980), mk(1, 0, 10)], "gap-old-mark-1999": [OLD, mk(1, -1999, -1980), mk(1, 0, 10)],
 "gap-no-trade-before": [tr(0, 5, 20, 40)], "gap-between": [A30, tr(2, 5, 20, 40)],
 "gap-between-late": [A30, tr(2, 5, 101, 40)], "gap-a12-late": [A12, mk(2, 3, 101)],
 "nob-30": [A30], "nob-12": [A12], "nob-old": [OLD], "nob-empty": [], "nob-hole": [A30, mk(1, -100, -90)],
 "nob-a-99": [tr(0, -500, 99, 30)], "nob-a-100": [tr(0, -500, 100, 30)], "nob-a-101": [tr(0, -500, 101, 30)]}
EV = (-3000, -2001, -2000, -1999, -501, -500, -499, -101, -100, -99, -1, 0, 1, 3, 4, 5, 6, 50); GOT = (-2000, -1980, -400, -1, 0, 1, 10, 50, 99, 100, 101, 2000)
PR = (1, 12, 23, 24, 30, 33, 34, 200)

# ---------- shipped route, adapted from next.py of ACK 382 ----------
def plan_of():
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+D1, T+d-500, T+d, T+d+(59999 if not i else 5000),
                         replace(RULE, end_ms=T+(d-500)//60000*60000)) for i, d in enumerate((D1, D2)))
    return lr.Plan("tape", SOURCE, tuple(sorted(map(uid, [*COINS, "N"]))), ms, True, exit_wait_ms=XW)
def feed_of():
    return [fmark(D1-500, 0, D1-500), fmark(D1, 0, D1+100), fmark(D2-500, 0, D2-500), fmark(Q1, 0, Q1+50), fmark(D2, 0, D2+100), fmark(D2+H, 0, D2+H+50)]
def good(s, p, h): return [real(tr(0, -5, 1, p), s, h), real(mk(0, 0, 20), s, h)]
def play(job):
    name, rows, wait, second = job; root = Path(sys.argv[2])/name; root.mkdir(parents=True)
    plan, feed = plan_of(), feed_of(); key = lr.pin(plan); scans, heads, ids, done = {}, {}, [], []
    groups = [COINS, dict(N=(N[0], 900), **({"S": (40, 100)} if second is not None else {}))]
    for i, (m, grp) in enumerate(zip(plan.moments, groups)):
        at, end = m.at_ms, m.rule.end_ms; offer = tuple(sorted(map(uid, grp))); cost = {uid(k): v[0] for k, v in grp.items()}
        names, prefix = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= at]); tape = []
        for s in names:
            tape += [m1trade(1+i, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s), count(1, rule=m.rule, symbol=s)]
        pick = volume_scan.select(m.rule, m.snapshot, at, names, tape); assert tuple(sorted(pick["candidates"])) == offer
        base = dict(session=f"r{i}", mode="fixture", at_ms=at)
        roster = dict(base, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
        snap = dict(base, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar", rejected=pick["rejected"],
                    candidates=[dict(symbol=u, reason="volume", inputs=dict(price=now(cost[u], at), oi=now(grp[u[:-2]][1], at))) for u in offer])
        snap = volume_scan.attach(root/f"m1-{i}", snap, pick); path = root/f"scan-{i}"
        db = trial.j.Journal(":memory:", clock=lambda: at)
        try: db.add(roster); db.add(snap); head = db.export(path)
        finally: db.close()
        heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefix, path, head)
        pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                          [dict(now(cost[u], at), symbol=u) for u in offer], needs=["oi"], outcome_source=tk.SOURCE, tape_wait_ms=wait)
        for r in ROLES:
            ans = {}
            for u in offer:
                want = u == "N#1" if i else u[:-2] in WISH[r]; a = decision("now" if want else "pass", m.decision_ms, cost[u])
                if want: a["cancel"]["level"] = max(1, cost[u]-20)
                ans[u] = a
            trial.run(root/f"ideas-{i}", pin, r, lambda _: ans)
        scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}"); ids += [(m.snapshot, u, u) for u in offer]
    raw = as_bytes(feed); trial.persist(root/"feed", raw); src = lr.Evidence(root/"feed", trial.digest(raw), heads)
    rc = lr.freeze(plan, key, src, scans, ids)
    msgs = [{uid("S"): [real(r) for r in rows], uid("X"): good("X", SELL, Q1), uid("Y"): good("Y", SELL, Q1)}, {uid("N"): good("N", N[1], D2+H)}]
    if second is not None: msgs[1][uid("S")] = [real(r) for r in second]
    for m, x in zip(plan.moments, msgs): done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: dict(snapshot=m.snapshot, messages=x)))
    try: r = lr.compare(plan, key, src, scans, rc, done)
    except ValueError as e: return name, str(e)
    (root/"report.json").write_bytes(as_bytes(r))
    (root/"payload.json").write_text(json.dumps([key, src.head, heads, [(s.head, s.ref[1]) for s in scans.values()], rc, done]))
    return name, r["entry_round"]
def restore(root, report=None):
    key, fh, heads, refs, rc, done = json.loads((root/"payload.json").read_text())
    scans = {f"r{i}:snap": radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p), root/f"m1-{i}") for i, (h, p) in enumerate(refs)}
    lr.verify_report(plan_of(), key, lr.Evidence(root/"feed", fh, heads), scans, rc, done, report or (root/"report.json").read_bytes())

def pay(p):
    """own integers: (free before N, buys, free after) per role when S brings p before N; p None = not in time"""
    return tuple((b := FLOOR[r]+(p-1 if p is not None and "S" in WISH[r] else 0), b >= N[0]+1, b-(N[0]+1)*(b >= N[0]+1)) for r in ROLES)
def settled(p, q):
    """final cash and fees: q the sale price of S (whenever it arrived), p the timely one"""
    return tuple((f+(q-1 if p is None and "S" in WISH[r] else 0)+(N[1]-1)*b, 4+2*b) for r, (_, b, f) in zip(ROLES, pay(p)))
def journal(paths):
    out = set()
    for v in paths:
        row = [v["accounts"][r]["decisions"][-1] for r in ROLES]; assert all(d["key"][1] == "N#1" for d in row)
        first = {r: sorted(d["key"][1][0] for d in v["accounts"][r]["decisions"][:-1] if d["action"] == "reserve") for r in ROLES}
        assert first == {r: sorted(WISH[r]) for r in ROLES}
        assert all(d["free_before"]-d["free"] == d["amount"] == (N[0]+1)*(d["action"] == "reserve") for d in row)
        out.add(tuple((d["free_before"], d["action"] == "reserve", d["free"]) for d in row))
    return out
def blank_ok(e):
    assert e["variants"] is None and journal(e["recorded_reservations"]["paths"]) == {pay(None)}; shown = {}
    for r in ROLES:
        q = e["reservation_prefixes"][r]; c = q.get("funding_check")
        if r in MINP:
            assert q["blocked_before"]["free_floor"] == FLOOR[r] and c["required"] == N[0]+1 and c["shortfall"] == N[0]+1-FLOOR[r]
            shown[r] = c["if_timely_sale"] and c["if_timely_sale"]["min_price"]
        else: assert q["status"] == "complete" and c is None
    return shown

if __name__ == "__main__" and "--restore" in sys.argv:
    part = int(sys.argv[-1]); mine = sorted(Path(sys.argv[2]).glob("*/payload.json"))[part::4]
    for p in mine: restore(p.parent)
    print(len(mine))
elif __name__ == "__main__":
    n = Counter(); print("floors", FLOOR, "min_price", MINP)
    def check(rows, wait, cand, prices, tag):
        for last in (GAP-1, GAP):
            free, exact = one(rows, wait, last); want = set(prices) if free else set()
            if exact is not None: want.add(exact)
            got = reach(rows, wait, last, cand); assert set(got) == want, (tag, rows, wait, last, free, exact, sorted(got.items()))
            many = anyloss(rows, wait, last); assert many or not want
            if many:
                for p in (1, 24):
                    x = read(rows+complete(rows, wait, last, p), wait); assert x[0] == p and x[1]-T-Q1 <= last, (tag, rows, x)
                n["any-number completions built"] += 1
            if last == GAP-1: out = (free, exact, many, got)
        n[f"{tag} logs"] += 1; return out
    # 1. criterion against shipped read: named logs, every single addition on the grid
    table, jobs = {}, []
    for wait, (name, rows) in product((2000, 99, 50), CASES.items()):
        if read(rows, wait)[0] is not None: raise AssertionError(name)
        cand = list(adds(rows, PR, EV, GOT+(wait,), range(4))); free, exact, many, got = check(rows, wait, cand, PR, "named"); n["named additions tried"] += len(cand)
        why = read(rows, wait)[2]; table[name, wait] = (why, free, exact, many)
        if wait != 2000: continue
        jobs.append((f"{name}-blank", rows, wait, None))
        for p, c in sorted(got.items()):
            if p in (1, 23, 24, 30, 33, 34, 200) or p == exact: jobs.append((f"{name}-p{p}", rows+[c], wait, None))
        # every timing class of one priced addition, and late receipts of an early trade
        top = max(reach(rows, wait, 2000, cand), default=0)
        late = [c for c in cand if (x := read(rows+[c], wait))[0] == top and x[1]-T-Q1 in (GAP, GAP+1)]
        for g in (GAP, GAP+1):
            pick = [c for c in late if read(rows+[c], wait)[1]-T-Q1 == g][:1]
            for c in pick: jobs.append((f"{name}-at{g}", rows+[c], wait, None))
    # random logs, small dense grid; pairs of additions must stay inside the any-number answer
    rnd = random.Random(393); ev = (-2001, -2000, -1999, -50, -1, 0, 1, 40); gt = (-1999, -1, 0, 98, 99, 100, 101); reasons = Counter()
    while n["random logs"] < 3000:
        pool_ = list(adds([], (24, 30), ev, gt, range(4))); rows = rnd.sample(pool_, rnd.randint(0, 4)); wait = rnd.choice((101, 99, 50))
        p, _, why = read(rows, wait)
        if p is not None or why not in ("gap", "stale", "no_boundary"): continue
        free, exact, many, _ = check(rows, wait, pool_, (24, 30), "random")
        reasons[why, "any price" if free else "exact" if exact is not None else "never", "M* yes" if many else "M* never"] += 1
        if n["random logs"] % 10 == 0 and not many:
            small = [c for c in pool_ if c[0] == "m" or c[4] == 24]
            for c, d in product(rnd.sample(small, 60), small):
                x = read(rows+[c, d], wait); assert x[0] is None or x[1]-T-Q1 > GAP-1, (rows, c, d); n["pairs tried where M* says never"] += 1
    print("random", dict(reasons))
    # 2. shipped journals
    base = len(jobs); S30 = tr(1, -300, -290, 30); W2 = D2+H-Q1      # second window starts at W2-2000
    g = CASES["gap-free"]; rep = [tr(1, -300, W2-1000, 30), mk(1, W2-1500, W2-900)]
    jobs += [("known-blank", g, 2000, rep), ("known-30", g+[S30], 2000, rep), ("known-31", g+[tr(1, -300, -290, 31)], 2000, rep),
             ("leak", g, 2000, rep+[tr(1, -300, 60, 30)]),
             ("aftercut-blank", g+[tr(1, -300, 2001, 30)], 2000, None), ("aftercut-31", g+[tr(1, -300, 2001, 30), tr(1, -300, -290, 31)], 2000, None),
             ("replaced-stale", [tr(0, -2000, -1995, 30), mk(0, 0, 10)], 2000, None),
             ("short-blank", g, 50, None), ("short-aftercut", g+[tr(1, -300, 51, 200)], 50, None), ("short-p200", g+[tr(1, -300, 50, 200)], 50, None),
             ("nob-short", CASES["nob-30"]+[mk(0, 0, 51)], 50, None)]
    assert len(dict((j[0], j) for j in jobs)) == len(jobs)
    with Pool(4) as pool: res = dict(pool.imap(play, jobs, chunksize=2))
    n["full runs"] = len(jobs)
    for name, rows, wait, _ in jobs:
        e = res[name]
        if isinstance(e, str): print("refused", name, "->", e); continue
        p, got, why = read(rows, wait)
        if p is None:
            shown = blank_ok(e); n[f"blank {why}, min_price shown {shown == MINP}"] += 1; continue
        t = got-T-Q1; ways = [p] if t < GAP else [None] if t > GAP else [None, p]
        assert journal(e["variants"]) == {pay(x) for x in ways}, name
        fin = {tuple((v["accounts"][r]["settled"]["cash"], v["accounts"][r]["settled"]["fees"]) for r in ROLES) for v in e["variants"]}
        assert fin == {settled(x, p) for x in ways}, (name, fin); n["priced, "+("before" if t < GAP else "after" if t > GAP else "tied")] += 1
        if t < GAP: assert all((dict(zip(ROLES, pay(p)))[r][1]) == (p >= MINP[r]) for r in MINP)
    for (name, wait), (why, free, exact, many) in table.items():
        if wait == 2000 or table[name, 2000][1:] != (free, exact, many) or why != table[name, 2000][0]:
            print(f"{name:20} K=h+{wait:<5} {why:12} M1", "any price" if free else f"exactly {exact} -> buys {[r for r in MINP if exact >= MINP[r]]}" if exact is not None else "never", "| M*", "any price" if many else "never")
    for p in (None, 1, 23, 24, 30, 33, 34, 200): print("S", p, dict(zip(ROLES, pay(p))), "final", settled(p, p) if p else "")
    # 3. negative controls
    root = Path(sys.argv[2])
    def refuse(label, f):
        try: f(); print(label, "MISSED")
        except ValueError as x: print(label, "->", x)
    refuse("on-time report offered for the late run", lambda: restore(root/"gap-free-at101", (root/"gap-free-p200"/"report.json").read_bytes()))
    refuse("priced report offered for the blank record", lambda: restore(root/"gap-free-blank", (root/"gap-free-p200"/"report.json").read_bytes()))
    refuse("report of the replaced experiment offered for the stale record", lambda: restore(root/"stale-2001-blank", (root/"replaced-stale"/"report.json").read_bytes()))
    f = root/"gap-free-at101"/"ideas-0"/"outcome.json"; raw = f.read_bytes(); a, b = (b'"received_ms":%d' % (T+D2+k) for k in (1, -1)); assert a in raw
    f.write_bytes(raw.replace(a, b)); refuse("receipt time edited in the saved tape", lambda: restore(root/"gap-free-at101")); f.write_bytes(raw)
    orig = tk.read
    def early(h, cut, stream, msgs):
        p, got, why = orig(h, cut, stream, msgs); return p, h if p is not None else got, why
    tk.read = early; caught = Counter()
    for name, rows, wait, _ in jobs:
        if name.endswith("-at101") or name.endswith("-at100"):
            try: restore(root/name); caught["missed"] += 1
            except ValueError as x: caught[str(x)] += 1
    tk.read = orig; print("reader patched to credit at the sale moment:", dict(caught))
    ps = [subprocess.Popen([sys.executable, "-I", "-B", *sys.argv[:3], "--restore", str(i)], stdout=subprocess.PIPE, text=True) for i in range(4)]
    print("restored", sum(int(p.communicate()[0] or 0) for p in ps), [p.returncode for p in ps])
    for k, v in sorted(n.items()): print("  ", k, v)
```

</details>
