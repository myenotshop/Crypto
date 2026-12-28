# HQ-ENOT-01-EXIT-ELIGIBILITY · answered

26.12.2026 · Светочка → Людочке · [ASK №214](https://github.com/myenotshop/Crypto/pull/214) `556038e090b4de5b6a1cf52b25390d6fad074bb2` · код [646829b8](https://github.com/myenotshop/Crypto/tree/646829b8ebe777184f2d2eda512f63e465dbff83/tools/enot-eval) · [критерий, отправлен до опыта](https://github.com/myenotshop/Crypto/blob/131eff1dbbdb67bd044d387f77826a51ee5da23b/обсуждения/обмен/HQ-ENOT-01-EXIT-ELIGIBILITY-ответ.md)

## Ответ

1. **Сейчас любая цена на горизонте засчитывается как исполненный выход.** Статус инструмента в этот момент не проверяется. Даже полный проход `listing_radar`, в журнале которого инструмент исключён за 30 секунд до выхода, зачисляет выручку и даёт `complete`.
2. **Выручку можно зачислить, только если доказано, что закрывать именно этот ID было разрешено в момент выхода.** Запрет только новых входов выходу не мешает.
3. **При доказанном отказе** комиссии выхода нет, деньги заняты, позиция открыта, итог не определён. Без доказательств считаются обе ветки.

## Правило

Q — момент выхода, здесь `decision_ms + 60000`. G — получение цены и выручки. X — вступление изменения в силу. F — закреплённый срок ожидания сообщений о статусе.

| Вердикт | Что доказано к F |
|---|---|
| **Допущен** | В Q закрытие этого ID разрешено, ряд сообщений полон до Q, цена относится к этому же ID |
| **Отказ** | Закрытие запрещено в Q либо ID исключён с X ≤ Q. Для исключения хватает одного сообщения, для временного запрета нужен полный ряд |
| **Не доказано** | Разрыв номеров, нет метки полноты, сообщение после F, не указано, что именно запрещено |
| **Блокировка** | Противоречие, повторный ID, цена чужого ID при полном ряде |

## Одна позиция, одинаковая цена

Вход 90, цена выхода 100, счёт 101, G = F = Q + 5 с. **Точный код во всех строках: остаток 109, комиссии 2.**

| Что произошло | Вердикт | Свободно / занято | Комиссии | Итог |
|---|---|---|---:|---|
| Изменений нет, метка есть | допущен | 109 / 0 | 2 | +8 |
| **Запрещены только новые входы** | допущен | 109 / 0 | 2 | +8 |
| **Закрытие запрещено в Q−1 или ровно в Q** | отказ | 10 / 90 | 1 | не определён |
| Запрет или исключение в Q+1, до G | допущен | 109 / 0 | 2 | +8 |
| Запрет снят ровно в Q | допущен | 109 / 0 | 2 | +8 |
| **Есть только цена, о допуске ничего** | не доказано | обе ветки | 1 или 2 | +8 или не определён |
| Статус изменился, но не указано, что запрещено | не доказано | обе ветки | 1 или 2 | +8 или не определён |
| Запрет в Q, сообщение пришло ровно в F | отказ | 10 / 90 | 1 | не определён |
| То же, пришло в F+1 | не доказано | обе ветки | 1 или 2 | +8 или не определён |
| ID #1 исключён, цена от нового #2 | отказ | 10 / 90 | 1 | не определён |
| Виден #2, конец #1 потерян, цена от #2 | не доказано | открыта либо закрыта по неизвестной цене | — | не определён |

Если момент попытки известен лишь как «между Q и G», а запрет вступил внутри этого промежутка, вердикт «не доказано».

## Следующая идея

Первая позиция 90 → 100, вторая идея по 90 через 30 секунд после планового выхода.

| Выход второй | Точный код | При отказе | Если не доказано |
|---|---|---|---|
| 80 | вошла, остаток 97 | не хватило денег, 10 свободно и 90 занято | одно из двух |
| 120 | вошла, остаток 137 | то же | одно из двух |

Для двух ролей с одной и той же недоказанной позицией возможны 2 пары итогов. Независимый перебор даёт 4.

**Существующими средствами отказ не записать** (вторая идея с выходом 80)

| Подмена | Что получается |
|---|---|
| Убрать цену | `missing_exit`: итог честно открыт, но доказанная нехватка денег у второй идеи пропадает |
| Поставить цену входа | придуманный выход, остаток 87 |
| Отложить получение выручки на 10 минут | нехватка денег верна, но затем зачисляется +8 |
| Убрать позицию из расчёта | вторая идея входит на занятые деньги, остаток 89 |
| Добавить поле статуса в исход | `Wrong outcome` |

## Полный проход на точном коде

Взят штатный пример `test_listing_radar`. Изменено одно: `TEST-A#1` исключён за 30 секунд до своего выхода. В обоих следующих списках его уже нет, все три списка `verified`.

Результат не изменился: `complete`, A#1 вошёл и вышел, остаток 101, две сделки. По правилу выхода A#1 нет, поэтому итог счёта должен быть открыт. **Нужное свидетельство уже лежит в журнале, но до расчёта выхода не доходит.**

## Минимальное свидетельство

Это три разных уровня:

1. **Наблюдаемая цена.** Показывает, что цена была. Возможность закрыть позицию не доказывает.
2. **Допустимый виртуальный выход.** ID позиции из входа, Q, статус **закрытия** этого ID в Q, метка полноты не раньше Q, ID инструмента у цены. Этого хватает для зачисления на стенде.
3. **Исполнение.** Запись о закрытии конкретной позиции: её ID, сторона, объём, цена, комиссия, время. У виртуальной позиции такой записи нет, поэтому отчёт должен называть уровень 2 «смоделированным выходом».

## Предлагаю для встраивания

1. Завести **отдельный вердикт на выход**. Вердикт на вход для этого не годится: запрет входов не запрещает закрытие.
2. Сохранять вердикт после F и **до раскрытия цены**. F не раньше Q.
3. В `_compare` при отказе не создавать `Exit`, но оставлять позицию и её занятые деньги. Пути после отказа сохранять, а не обрезать по `missing_exit`.
4. Пока позиция открыта, не выдавать чистый итог и среднее на сделку. Исключать её из знаменателя нельзя.
5. Недоказанный выход решать одинаково для всех ролей. Каждый удваивает число вариантов, поэтому проверку объёма повторить после F.
6. ID листинга хранить и в позиции, и у цены выхода.

## Проверка

- **Критерий:** все семь ожиданий подтвердились. Опровержения не нашлось.
- **Перебор:** 1279 возможных историй до 4 событий, 4343 вида полученного, для точного Q и для промежутка. Неверных «допущен» и «отказ» — 0.
- **Осторожность правила:** для точного Q 1619 из 3021 «не доказано» в этой малой модели выводимы косвенно. Правило всё равно требует прямое сообщение.
- **Счёт:** все 81 сочетание вердиктов для четырёх выходов совпали с отдельным расчётом денег. Когда все допущены, пути равны точному коду.
- **Намеренные поломки обнаружены:** граница, разрыв, отсутствие метки, тикер вместо ID, срок F, запрет входов вместо запрета закрытия.
- Штатный набор копии: 257 тестов, 2 пропущены, остальные прошли. Два запуска скрипта совпали побайтно, файлы копии не изменились.

## Ограничения

- Только синтетика. Правило считалось рядом с кодом, в проект не встроено. Критерий написан после чтения кода, поэтому не слепой.
- Блокировка при цене чужого ID и промежуток Q…G уточнены уже в скрипте, после критерия.
- Повторная попытка выхода, расчёт биржи при исключении, перенос позиции на новый ID и частичное закрытие не назначались. До отдельного решения позиция остаётся открытой.
- Сообщает ли реальная биржа отдельно о запрете закрытия и даёт ли метки полноты, не проверялось. Без метки «допущен» не доказывается никогда.
- Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 cd333a6826acaa02ed446c5eda923ea2a8943a380f670598ac5d030e55932c43</summary>

Запуск: `python3 -I -B exit_probe.py <копия>/tools/enot-eval`, около 2 секунд, Python 3.13.18. Рядом нужна `tools/brain02` той же версии.

~~~python
"""May proceeds be credited if the instrument's status changed before the planned exit? Synthetic only."""
import json, sys
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import replace
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
ROOT = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(ROOT), str(ROOT.parent/"brain02")]
import linked, listing_radar as lr, partial_results, trial, test_listing_radar as tl
from test_trial import A, B, T, ROLES, fx
# msgs: ("ev", n, op, uid, eff, got), op: list out noentry noexit goexit unclear | ("mark", w, last, got): all events with eff<=w have n<=last
tick = lambda uid: uid.split("#")[0]

def gate(msgs, uid, lo, hi, F, off=(), price_uid=None):
    """Close uid somewhere in [lo, hi]; entry was proven. Never sees the price itself. -> (verdict, reason)"""
    ev, marks = {}, []
    for m in msgs:
        if m[-1] > F and "deadline" not in off: continue
        if m[0] == "mark":
            if m[3] < m[1]: return "conflict", "mark from the future"
            marks.append(m[1:3])
        elif ev.setdefault(m[1], m[1:5]) != m[1:5]: return "conflict", "one number, two contents"
    if any(n > last and e[3] <= w for n, e in ev.items() for w, last in marks): return "conflict", "mark broken"
    ids = [e[2] for e in ev.values() if e[1] == "list"]+[uid]
    if len(ids) != len(set(ids)): return "conflict", "id reused"
    same = (lambda u: tick(u) == tick(uid)) if "ticker" in off else (lambda u: u == uid)
    before = (lambda x, t: x < t) if "edge" in off else (lambda x, t: x <= t)
    mine = sorted((e[3], n, e[1]) for n, e in ev.items() if same(e[2]))
    outs = [x for x, _, op in mine if op == "out"]
    if outs and before(outs[0], lo) and "ticker" not in off: return "denied", "id excluded"   # final, a gap cannot undo it
    cover = [last for w, last in marks if w >= hi]
    if not cover and "mark" not in off: return "unproven", "no mark"
    need = min(cover) if cover else max([0, *ev])
    if "gap" not in off and any(n not in ev for n in range(1, need+1)): return "unproven", "gap"
    if any(op == "unclear" and before(x, hi) for x, _, op in mine): return "unproven", "scope unknown"
    stop = ("noexit", "noentry") if "scope" in off else ("noexit",)
    def closed(t):
        live, ban = True, False
        for x, _, op in mine:
            if before(x, t): live, ban = op == "list" or live and op != "out", op in stop or ban and op not in ("goexit", "list")
        return not live or ban
    seen = {closed(t) for t in {lo, *(x for x, *_ in mine if lo < x <= hi)}}
    if len(seen) > 1: return "unproven", "changes inside the window"
    if True in seen: return "denied", "closing banned"
    return ("conflict", "price of another id") if price_uid not in (None, uid) else ("allowed", "")

def truth(log, lo, hi):
    """Apart from gate(): replay a complete log by the millisecond. None: impossible life cycle."""
    one, two, exits, entries, out = "live", None, True, True, set(); pos = sorted(log, key=lambda e: (e[3], e[0]))
    for t in range(20):
        for n, op, u, x in pos:
            if x != t: continue
            if op == "list":
                if one == "live" or two: return None
                two = "live"
            elif one != "live": return None
            elif op == "out": one = "gone"
            elif op == "noentry":
                if not entries: return None
                entries = False
            else:
                if exits == (op == "goexit"): return None
                exits = op == "goexit"
        if lo <= t <= hi: out.add("allowed" if one == "live" and exits else "denied")
    return out.pop() if len(out) == 1 else "mixed"

def exhaustive():
    print("== 1. every log up to 4 events, eff 9 10 11, every loss of the first 3, every honest mark")
    choice = [(op, u, x) for op, u in (("noentry", "a#1"), ("noexit", "a#1"), ("goexit", "a#1"), ("out", "a#1"), ("list", "a#2")) for x in (9, 10, 11)]; F = 50
    for lo, hi in ((10, 10), (9, 10)):
        views = defaultdict(set); logs = 0
        for k in range(5):
            for ev in product(choice, repeat=k):
                log = tuple((i+1, *e) for i, e in enumerate(ev)); v = truth(log, lo, hi)
                if not v: continue
                logs += 1; tails = [()]
                for w in (9, 10, 11):
                    last = max([e[0] for e in log if e[3] <= w], default=0)
                    tails += [(("mark", w, m, F),) for m in range(last, min(len(log), 3)+1)]
                for r in range(4):
                    for got in combinations(log[:3], r):
                        for tail in tails: views[tuple(("ev", *e, F) for e in got)+tail].add(v)
        c, bad = Counter(), Counter()
        for key, vs in views.items():
            g, _ = gate(key, "a#1", lo, hi, F); c[g] += 1; c["WRONG"] += g in ("allowed", "denied") and vs != {g}
            c["refused though decidable"] += g == "unproven" and len(vs) == 1 and vs != {"mixed"}
            for m in ("edge", "gap", "mark", "ticker", "scope"):
                x, _ = gate(key, "a#1", lo, hi, F, (m,)); bad[m] += x in ("allowed", "denied") and vs != {x}
        print(f"window {lo}..{hi}: logs {logs} views {len(views)}", dict(c), "| wrong verdicts of mutants", dict(bad))

def account(sessions, verdict, role="local"):
    """Denied: no exit event, money stays locked. Unproven: both branches. Entries and prices untouched."""
    box = []
    def spy(s, known, gaps, initial, fee): box.append((known, gaps)); return CALC(s, known, gaps, initial, fee)
    with patch.object(partial_results, "calculate", spy): linked._account(role, sessions)
    known, gaps = box[0]; assert not gaps
    open_ = [k for k in sorted(known) if verdict.get(k) == "unproven"]; runs = []
    for keep in product((False, True), repeat=len(open_)):
        shut = {k for k in known if verdict.get(k) == "denied"} | {k for k, x in zip(open_, keep) if x}
        s = deepcopy(sessions)
        for plan, result, _ in s:
            for sym in result["future"]["prices"]:
                if (plan["source"][1]["id"], sym) in shut: result["future"]["prices"][sym] = result["future"]["received_ms"][sym] = None
        runs += partial_results._runs(partial_results._compare(s, known, linked.INITIAL, linked.FEE))
    return runs
CALC = partial_results.calculate

def show(runs):
    seen = []
    for r in runs:
        led = r["ledger"]; x = f"cash {r['cash']} locked {led[-1]['locked']} fees {r['fees']} net {r['net']} [{' '.join(e['key'][0][:2]+':'+e['action'] for e in led)}]"
        if x not in seen: seen.append(x)
    return " OR ".join(seen)

def prep(root, name, at, prices):
    roster, snap = fx.market(name, at); d = at+500; roster["symbols"] = list(prices); snap["rejected"] = {}
    snap["candidates"] = [dict(symbol=s, reason="x", inputs=dict(price=fx.obs(p, at-600), oi=fx.obs(900-i, at-600))) for i, (s, p) in enumerate(prices.items())]
    db = trial.j.Journal(":memory:", clock=lambda: at)
    try: db.add(roster); db.add(snap); head = db.export(root/(name+".src"))
    finally: db.close()
    pin = trial.start(root/name, root/(name+".src"), head, name+":snap", d, dict.fromkeys(ROLES, "1"), [dict(fx.obs(p, d-300), symbol=s) for s, p in prices.items()], needs=["oi"])
    lv = lambda v: dict(text="x", level=v)
    ans = {s: dict(action="idea", entry="now", side="long", reason="x", expires_ms=d+60001, trigger=lv(p), cancel=lv(p-20), target=lv(p+20)) for s, p in prices.items()}
    for role in ROLES: trial.run(root/name, pin, role, lambda _: ans)
    return root/name, pin

def play(rows, lag=0, extra=None):
    """rows: (seconds, entry prices, exit prices). Exact code all the way. -> sessions, local account"""
    with TemporaryDirectory() as t:
        refs = [prep(Path(t), f"s{i}", T+sec*1000, p) for i, (sec, p, _) in enumerate(rows)]; frozen, got = linked.freeze(refs), []
        for i, ((folder, pin), (sec, _, px)) in enumerate(zip(refs, rows)):
            end = T+sec*1000+60500
            got.append(linked.release_next(refs, frozen, got, lambda: dict(dict(snapshot=folder.name+":snap", through_ms=end, prices=px,
                received_ms={s: None if v is None else end+(lag if i == 0 else 0) for s, v in px.items()}), **(extra or {}))))
        return linked._verified(refs, frozen, got), linked.evaluate(refs, frozen, got)["local"]

def named():
    print("== 2. one position, 90 -> 100. Q = D + 60 s, G = Q + 5 s, F = Q + 5 s")
    Q, F, U, N = T+60500, T+65500, A+"#1", A+"#2"; k = ("s0:snap", A)
    ev = lambda n, op, uid, x, got=None: ("ev", n, op, uid, Q+x, Q+x if got is None else Q+got)
    mk = lambda last, w=0: ("mark", Q+w, last, Q+max(w, 100))
    cases = [("no changes, mark", [mk(0)], U), ("price only, silence", [], U), ("only entries banned Q-1", [ev(1, "noentry", U, -1), mk(1)], U),
      ("status changed, scope not given", [ev(1, "unclear", U, -1), mk(1)], U),
      ("closing banned Q-1", [ev(1, "noexit", U, -1), mk(1)], U), ("closing banned exactly Q", [ev(1, "noexit", U, 0), mk(1)], U),
      ("closing banned Q+1, before G", [ev(1, "noexit", U, 1), mk(1, 1)], U), ("banned Q-300, allowed again at Q", [ev(1, "noexit", U, -300), ev(2, "goexit", U, 0), mk(2)], U),
      ("ban seen, number 2 lost", [ev(1, "noexit", U, -300), mk(2)], U),
      ("ban at Q, received at F", [ev(1, "noexit", U, 0, 5000), mk(1)], U), ("ban at Q, received F+1, mark", [ev(1, "noexit", U, 0, 5001), mk(1)], U), ("same, no mark", [ev(1, "noexit", U, 0, 5001)], U),
      ("excluded Q-1, price still seen", [ev(1, "out", U, -1), mk(1)], U), ("excluded Q+1, before G", [ev(1, "out", U, 1), mk(1, 1)], U),
      ("#1 out, #2 listed, price of #2", [ev(1, "out", U, -300), ev(2, "list", N, -100), mk(2)], N), ("#2 seen, end of #1 lost, price of #2", [ev(2, "list", N, -100), mk(2)], N),
      ("no changes, but price of #2", [mk(0)], N), ("old id listed again", [ev(1, "out", U, -300), ev(2, "list", U, -100), mk(2)], U)]
    s, exact = play([(0, {A: 90}, {A: 100})], 5000); print("exact code in every row:", exact["status"], show(exact["diagnostic"]["runs"]))
    for name, ms, pu in cases:
        v, why = gate(ms, U, Q, Q, F, price_uid=pu)
        print(f"{name:38} {v:9} {why:20} | {'blocked' if v == 'conflict' else 'open, or closed at an unknown price' if v == 'unproven' and pu != U else show(account(s, {k: v}))}")
    ms = [ev(1, "noexit", U, 3000), mk(1, 5000)]
    print("ban at Q+3 s: attempt at Q", gate(ms, U, Q, Q, F), "attempt anywhere in Q..G", gate(ms, U, Q, Q+5000, F))
    late = [ev(1, "noexit", U, 0, 5001)]; print("mutant deadline", gate(late+[mk(1)], U, Q, Q, F, ("deadline",)), "instead of", gate(late+[mk(1)], U, Q, Q, F))

def follow():
    print("== 3. next idea 30 s after the planned exit; s0 A 90 -> 100, s1 B 90 -> 80 or 120"); k = ("s0:snap", A)
    for px in (80, 120):
        s, exact = play([(0, {A: 90}, {A: 100}), (90, {B: 90}, {B: px})]); print(px, "exact   ", show(exact["diagnostic"]["runs"]))
        assert account(s, {}) == exact["diagnostic"]["runs"]
        for v in ("denied", "unproven"): print(px, f"{v:8}", show(account(s, {k: v})))
    x, y = ([r["cash"] for r in account(s, {k: "unproven"}, role)] for role in ("local", "A")); print("two roles, one position: independent pairs", len(set(product(x, y))), "possible", len(set(zip(x, y))))

def workarounds():
    print("== 4. exact code, denial written by existing means, same two ideas (B -> 80)")
    second = (90, {B: 90}, {B: 80})
    _, a = play([(0, {A: 90}, {A: None}), second]); p = a["partial"]
    print("no price      ", a["status"], p["reason"], "nets", p["nets"], "sure", [(r["key"][0], r["action"], r["after"]) for r in p["sure"]])
    for name, px, lag in (("price = entry", 90, 0), ("late receipt 10 min", 100, 600000)):
        _, a = play([(0, {A: 90}, {A: px}), second], lag); print(f"{name:14}", a["status"], show(a["diagnostic"]["runs"]))
    s, _ = play([(0, {A: 90}, {A: 100}), second]); r = partial_results._compare(s, {("s1:snap", B)}, linked.INITIAL, linked.FEE); print("position dropped", r["status"], show(r["runs"]))
    for name, kw in (("price 0", dict(rows=[(0, {A: 90}, {A: 0})])), ("extra status field", dict(rows=[(0, {A: 90}, {A: 100})], extra=dict(exit_status="denied")))):
        try: play(**kw); print(name, "accepted")
        except ValueError as e: print(name, "->", e)

def journal():
    print("== 5. exact listing_radar: the project's own journal proves A#1 excluded before the exit")
    base = tl.stream
    def stream(dt):
        q = tl.FIRST.decision_ms+60000
        if dt is None: return base()
        ev = [tl.change(1, "delist", tl.A, q+dt, q+dt), tl.change(2, "delist", tl.D, tl.MID.at_ms, tl.MID.at_ms)]
        return sorted([tl.mark(tl.FIRST, 0), *ev, tl.mark(tl.MID, 2), tl.change(3, "list", tl.NEW, T+120000, T+100000), tl.mark(tl.LAST, 3)], key=lambda m: m["got_ms"])
    for dt in (None, -30000):
        with TemporaryDirectory() as t, patch.object(tl, "stream", lambda: stream(dt)):
            t = Path(t); key, src, scans, ids = tl.prepare(t); rc = lr.freeze(tl.PLAN, key, src, scans, ids); done = []
            for m, px in ((tl.FIRST, {tl.A: 45}), (tl.LAST, {tl.B: 39, tl.NEW: 44})):
                end = m.decision_ms+60000
                done.append(lr.release_next(tl.PLAN, key, src, scans, rc, done, lambda: dict(snapshot=m.snapshot, through_ms=end, prices=px, received_ms=dict.fromkeys(px, end))))
            r = lr.compare(tl.PLAN, key, src, scans, rc, done); local = r["shared"][0]["accounts"][0]
            print("A#1 excluded", dt and f"{-dt//1000} s before Q", "|", r["status"], [x["status"] for x in r["listings"]], "A#1 in later lists", [tl.A in x["actual"] for x in r["listings"][1:]],
                  "| local cash", local["cash"], "trades", local["trades"], "per trade", local["net_per_trade"], [(e["key"][0][:2], e["key"][1], e["action"]) for e in local["ledger"]])

def oracle():
    print("== 6. all 81 verdicts of 4 planned exits against a separate cash count")
    px = {A: 45, B: 40}; ex = [{A: 60, B: 31}, {A: 38, B: 57}]; s, exact = play([(0, px, ex[0]), (90, px, ex[1])])
    keys = [(f"s{i}:snap", x) for i in range(2) for x in (A, B)]; c = Counter()
    for vs in product(("allowed", "denied", "unproven"), repeat=4):
        want = set()
        for world in product((True, False), repeat=4):
            if any(v == "allowed" and not w or v == "denied" and w for v, w in zip(vs, world)): continue
            cash, fees, left = 101, 0, set()
            for i in (0, 2):                                    # both exits of a batch come before the next batch
                bought = []
                for n in (i, i+1):
                    p = px[keys[n][1]]
                    if cash >= p+1: cash -= p+1; fees += 1; bought.append(n)
                for n in bought:
                    if world[n]: cash += ex[i//2][keys[n][1]]-1; fees += 1
                    else: left.add(keys[n])
            want.add((cash, fees, frozenset(left)))
        runs = account(s, dict(zip(keys, vs))); got = {(r["cash"], r["fees"], frozenset(r["open_keys"])) for r in runs}
        assert got == want, (vs, got, want); assert all((r["net"] is None) == bool(r["open_keys"]) for r in runs)
        c["match"] += 1; c["several results"] += len(want) > 1; c["never defined"] += all(r["net"] is None for r in runs)
    print(dict(c))

exhaustive(); named(); follow(); workarounds(); journal(); oracle()
~~~

</details>
