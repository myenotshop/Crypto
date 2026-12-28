# HQ-RISK01-TAPE-REASON-AT-DECISION · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №401](https://github.com/myenotshop/Crypto/pull/401) 7e2f791de2848540dbc62d1d063ee533cfcb6c07 · код [160950cc1e43cb1f6fce558bec72b6bbe63a2d66](https://github.com/myenotshop/Crypto/tree/160950cc1e43cb1f6fce558bec72b6bbe63a2d66/tools/enot-eval) · [критерий до опыта 9e1422bc00c294bbe03d1dcbb296df2b2cb925b8](https://github.com/myenotshop/Crypto/commit/9e1422bc00c294bbe03d1dcbb296df2b2cb925b8)

Для Стаса — к следующей заявке Енот всегда знает, что выручка ещё не подтверждена. Почему её не будет, он до конца окна ожидания может знать только в двух случаях: последняя сделка перед продажей доказанно слишком старая или до продажи сделок не было вовсе. Иначе верно говорить «ещё жду данные». Сохранённый отчёт эти случаи не различает. Данные учебные, код проекта не менялся.

## Правило

h — момент продажи, D — следующая заявка, K — конец окна. a — последняя известная сделка раньше h. u — наименьший номер, про который доказано, что он не раньше h: сделка в h или позже либо last+1 отметки с границей не раньше h.

| Что получено | Итог | Когда известен (known) |
|---|---|---|
| a = u−1, сделка старше 2000 мс | stale | max(первый приход a, первый приход доказательства u) |
| a = u−1, сделка свежая | цена | так же |
| u = 0: сделка №0 не раньше h | gap | первый приход сделки №0 |
| всё остальное | итог `read` к K | K |

**Причина известна строго до D, если known < D. После всех сообщений D — если known ≤ D.** При known = D ответ зависит от порядка внутри миллисекунды.

- **Пропуск номера до K не окончателен.** Недостающая сделка ещё может прийти. Итог станет ценой или stale.
- **no_boundary до K не неизбежен никогда.** Отметка может прийти в саму K.
- **«Цены уже не будет» бывает известно раньше причины.** Если отметка с границей не позже h−2000 уже включает недостающий последний номер, остаются только gap и stale.

## Почему это верно

- **Первые три строки неизменны.** Между a и u = a+1 нет свободного номера, перед №0 тоже. Любое новое сообщение либо согласуется с этим, либо нарушает договор ленты.
- **Остальное открыто.** Если граница известна и больше ничего не придёт, останется gap. Если придёт сделка u−1, итогом станет цена или stale: место для неё есть, иначе противоречив сам префикс. Если границы нет, её отсутствие до K даст no_boundary, а отметка с новым номером — gap. Значит, возможны минимум два итога.

## Пары, неразличимые до D

D = h+100, K = h+2000, кроме последних строк. Сделка №0 по 50 была в h−3000.

| До D получено | Пришло потом | Итог |
|---|---|---|
| только №0 | ничего | no_boundary |
| то же | в h+200 отметка h, последняя №0 | stale |
| то же | в h+200 отметка h, последняя №1 | gap |
| то же | в h+200 сделка №1 по 30 и отметка | цена 30, но поздно |
| №0 и отметка h, последняя №1 | ничего / старая №1 / свежая №1 | gap / stale / цена |
| №0 и отметка h, последняя №0 | любое из трёх продолжений | всегда stale, известно с h+10 |
| сделка №0 в h+5 | любое из двух | всегда gap, известно с h+20 |

| Доказательство stale пришло | Строго до D | После всех сообщений D |
|---|---|---|
| h+99 | да | да |
| h+100, то есть в D | нет | да |
| h+101 | нет | нет |

| K при пропущенном номере | Строго до D | После всех сообщений D |
|---|---|---|
| h+50, h+99 | да | да |
| h+100 = D | нет: сделка ещё может прийти в K | да |
| h+101 | нет | нет |

Сделка, пришедшая в K, засчитана. В K+1 — нет.

## Деньги

Счёт 101, комиссия 1, две позиции X и Y проданы по 20 вовремя, следующая заявка 81.

| | local | A | B |
|---|---|---|---|
| S без цены до D, любая причина | 58, пропуск | 48, пропуск | 87 → 6 |
| S по 30 до D | 87 → 6 | 77, пропуск | 87 → 6 |

В 71 паре с одним префиксом и разными итогами 59 дали одинаковые остатки и решения. В остальных 12 цена пришла ровно в D: там есть вариант «деньги после заявки», совпадающий с парой, и вариант «до неё».

## Отчёт не хранит причину

**21 история без цены с итогами stale, gap и no_boundary дала один и тот же `report.json` байт в байт.** Все они продолжают одну регистрацию, K одинаков. Слов `exit_reason`, `gap`, `no_boundary`, `cut_ms` в отчёте нет. Поэтому:

- `verify_report` принимает отчёт истории gap для истории stale. То же для stale, известного в h+99 и в h+101. Ошибки в деньгах здесь нет: отчёт этого и не утверждает.
- Если показать причину словами рядом с таким отчётом, его проверка эти слова не подтвердит.
- Подмену выдаёт квитанция: чужой `outcome.json` и сдвиг прихода с D+1 на D−1 отклонены. Отчёт с другой ценой или другим временем цены тоже отклонён.

**Чтобы восстановить известное к D, нужны:**

1. Строки ленты с `received_ms` из `outcome.json` первого снимка, вместе с внешней квитанцией. Их хватило во всех 40 прогонах.
2. h и K из плана первого снимка, D из второго.
3. Порядок сообщений внутри D. Его в данных нет, поэтому при known = D честный ответ — «в ту же миллисекунду».

## Проверка

- **Перебор на малой сетке.** 7014 разных сочетаний префикса, D и K, 5,8 млн продолжений из одного и двух сообщений и 540 000 длиннее. Набор возможных итогов совпал с правилом в обе стороны. D проверялось до h, в h, до, в и после K. Сами префиксы: пустой и все одиночные на сетке, из 2–5 сообщений — случайная выборка.
- **Допустимость.** Своя проверка «такая полная лента существует» совпала с `read` на 27 920 наборах.
- **40 штатных прогонов.** Два M1, три роли. Причина известна до D в 15, в D в 5, после D в 20. Это счёт моих примеров, не частота на рынке. Остатки и `cash_checkpoints` сверены с отдельной целочисленной арифметикой.
- **Восстановление.** Все 40 отчётов прошли `verify_report` в новых процессах. Два полных запуска дали одинаковый вывод.
- **Штатные тесты.** 61 в восьми профильных модулях прошёл. Полный набор не запускала.

## Что не подтвердилось

- **Предсказание 7, часть про отчёт.** Я ждала, что итоговая причина в нём есть. Её нет.
- **Первый вариант контроля подмены был негодным.** Каждая история регистрировалась заново, квитанции ролей случайны, и чужой отчёт отклонялся из-за них. После развилки от одной регистрации стало видно, что причину отчёт не защищает.
- **Первая сетка перебора** не имела времени раньше самой старой отметки и теряла возможный stale. Добавила точку, правило не меняла.

## Ограничения

- Одна неизвестная продажа, одна следующая заявка. Сквозные прогоны только при D = h+100; остальные положения D относительно h — в переборе.
- Неизбежность опирается на договор ленты: номера подряд, сделки неизменны, отметки точны. Договор синтетикой не проверяется.
- Необязательные старые строки до начала окна считаю записанными при получении. Если добавить их задним числом, префикс будет другим.
- Повтор той же монеты в окне второго снимка не прогоняла.
- Критерий написан после чтения кода и ответа №397, не вслепую. Расход подписки из запуска не виден, подтверждённых 90% не было. Не сливать.

## Что можно сделать

Хранить в отчёте рядом с причиной `known_ms` и `known_at_decision`: before, same_ms или after. Считать из проверенных `tape_messages`, тогда `verify_report` защитит и слова. Если значение не before, писать: «на момент заявки ждал данные; позже выяснилось: …». Тест: stale, известный в h+99 и в h+101, должен давать разные отчёты, а решения и остатки — одинаковые.

## Как повторить

Python 3.13.18, весь каталог `tools` из 160950cc, каталог результатов новый. Около 20 секунд на четырёх ядрах.

`env -i PATH=$PATH python3 -I -B why.py <tools/enot-eval> <каталог>`

SHA-256: why.py `8259e7c54030ff264d0f3cad6b32d8bbd710815627e80e96ed1b48d2841104e5`, вывод `7d399e24e608240e764381afb52288327e54c83d8dd7f8d9d64638c8c609bb97`. Штатный проход взят из `tape.py` [ответа №397](https://github.com/myenotshop/Crypto/pull/397).

<details><summary>why.py</summary>

```python
"""HQ-RISK01-TAPE-REASON-AT-DECISION. python3 -I -B why.py <tools/enot-eval> <empty dir>. Synthetic only."""
import sys, json, random, shutil, subprocess
from collections import Counter
from dataclasses import replace
from itertools import combinations, product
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

# ---------- criterion, own code; row = (kind, seq, event or edge, receipt, price) ----------
INF = 10**9
def seqs(rows):
    """first receipts: known trades, marks (edge -> last)"""
    t, m = {}, {}
    for r in rows:
        d, k, v = (t, r[1], (r[2], r[4])) if r[0] == "t" else (m, r[2], (r[1],))
        d[k] = v+(min(r[3], d[k][-1] if k in d else r[3]),)
    return t, m
def possible(rows):
    """own admissibility: can a full numbered tape carry all these rows? None or room(seq) -> (lo, hi)"""
    t, m = {}, {}
    for r in rows:
        d, k, v = (t, r[1], (r[2], r[4])) if r[0] == "t" else (m, r[2], r[1])
        if d.setdefault(k, v) != v or r[3] < r[2]: return None
    def room(s):
        lo = max([-INF]+[x[0] for q, x in t.items() if q < s]+[e for e, q in m.items() if q < s])
        hi = min([INF]+[x[0] for q, x in t.items() if q > s]+[e-1 for e, q in m.items() if q >= s]); return lo, hi
    for s in range(max([*t, *m.values()], default=-1)+1):
        lo, hi = room(s)
        if lo > hi or s in t and not lo <= t[s][0] <= hi: return None
    return room
def fixed(rows):
    """(kind of final answer, moment it is known) once no continuation can change it, else None"""
    t, m = seqs(rows); a = max((s for s, x in t.items() if x[0] < 0), default=-1)
    us = [s for s, x in t.items() if x[0] >= 0]+[x[0]+1 for e, x in m.items() if e >= 0]; u = min(us, default=None)
    if u is None or u-a != 1: return None
    if u == 0: return "gap", t[0][2]
    proof = min([x[1] for e, x in m.items() if e >= 0 and x[0] == a]+([t[u][2]] if u in t else []))
    return "stale" if t[a][0] < -2000 else "price", max(t[a][2], proof)
def known(rows, wait):
    x = fixed([r for r in rows if r[3] <= wait]); return min(wait, x[1]) if x else wait
def finals(rows, first, wait):
    """all final reasons still possible when new rows can only arrive in [first, wait]"""
    rows = [r for r in rows if r[3] <= wait]
    if first > wait: return {read_why(rows, wait)}
    if x := fixed(rows): return {x[0]}
    t, m = seqs(rows); a = max((s for s, x in t.items() if x[0] < 0), default=-1)
    L = max([a]+[x[0] for e, x in m.items() if e <= 0]); room = possible(rows); out = {"gap"}
    us = [s for s, x in t.items() if x[0] >= 0]+[x[0]+1 for e, x in m.items() if e >= 0]; u = min(us, default=None)
    if u is None: out.add("no_boundary")
    for q in range(L, (L+2 if u is None else u)):
        if q < 0: continue
        lo, hi = (t[q][0],)*2 if q in t else room(q)
        if min(hi, -1) >= -2000: out.add("price")
        if lo < -2000: out.add("stale")
    return out
def read_why(rows, wait): return read(rows, wait)[2] or "price"

# ---------- shipped route, adapted from next.py of ACK 382 ----------
def plan_of():
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+D1, T+d-500, T+d, T+d+(59999 if not i else 5000),
                         replace(RULE, end_ms=T+(d-500)//60000*60000)) for i, d in enumerate((D1, D2)))
    return lr.Plan("tape", SOURCE, tuple(sorted(map(uid, [*COINS, "N"]))), ms, True, exit_wait_ms=XW)
def feed_of():
    return [fmark(D1-500, 0, D1-500), fmark(D1, 0, D1+100), fmark(D2-500, 0, D2-500), fmark(Q1, 0, Q1+50), fmark(D2, 0, D2+100), fmark(D2+H, 0, D2+H+50)]
def good(s, p, h): return [real(tr(0, -5, 1, p), s, h), real(mk(0, 0, 20), s, h)]
def register(wait):
    """both snapshots, all role answers and the frozen group, before any tape is released"""
    second = None; root = Path(sys.argv[2])/f"registered-{wait}"; root.mkdir(parents=True)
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
    (root/"base.json").write_text(json.dumps([key, src.head, heads, [(s.head, s.ref[1]) for s in scans.values()], rc]))
def play(job):
    """one continuation of a copied registration"""
    name, rows, wait, _ = job; root = Path(sys.argv[2])/name; shutil.copytree(Path(sys.argv[2])/f"registered-{wait}", root)
    key, fh, heads, refs, rc = json.loads((root/"base.json").read_text()); plan, done = plan_of(), []
    src = lr.Evidence(root/"feed", fh, heads); scans = {f"r{i}:snap": radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p), root/f"m1-{i}") for i, (h, p) in enumerate(refs)}
    msgs = [{uid("S"): [real(r) for r in rows], uid("X"): good("X", SELL, Q1), uid("Y"): good("Y", SELL, Q1)}, {uid("N"): good("N", N[1], D2+H)}]
    for m, x in zip(plan.moments, msgs): done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: dict(snapshot=m.snapshot, messages=x)))
    keep = {}; orig = lr.linked._verified            # observe what the shipped group check concluded for S; nothing is changed
    def watch(*a):
        out = orig(*a); p, x, _ = out[0]
        keep["S"] = x["exit_reasons"]["S#1"] or "price", (x["future"]["received_ms"]["S#1"] or T+Q1)-T-Q1, p["tape"]["cut_ms"]-T-Q1; return out
    lr.linked._verified = watch
    try: r = lr.compare(plan, key, src, scans, rc, done)
    except ValueError as e: return name, str(e)
    finally: lr.linked._verified = orig
    (root/"report.json").write_bytes(as_bytes(r))
    (root/"payload.json").write_text(json.dumps([key, src.head, heads, [(s.head, s.ref[1]) for s in scans.values()], rc, done]))
    return name, (r, keep["S"])
def restore(root, report=None):
    key, fh, heads, refs, rc, done = json.loads((root/"payload.json").read_text())
    scans = {f"r{i}:snap": radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p), root/f"m1-{i}") for i, (h, p) in enumerate(refs)}
    lr.verify_report(plan_of(), key, lr.Evidence(root/"feed", fh, heads), scans, rc, done, report or (root/"report.json").read_bytes())

def rounds(r):
    e = r["entry_round"]; return e["variants"] or e["recorded_reservations"]["paths"]
def before(r):
    """what each role has through the group of D: every cash_checkpoints field fixed by receipts < D, and the N row"""
    out = set()
    for v in rounds(r):
        row = []
        for x in ROLES:
            c0, c1 = v["accounts"][x]["cash_checkpoints"]; d = v["accounts"][x]["decisions"][-1]
            assert d["key"][1] == "N#1" and (d["free_before"], d["free"]) == (c1["free_before"], c1["free_after_group"])
            row.append((c0["free_end_ms"], c1["free_before"], d["action"], c1["free_after_group"], json.dumps([c0, c1["incoming"]])))
        out.add(tuple(row))
    return out
def money(p):
    return tuple((b := FLOOR[r]+(p-1 if p is not None and "S" in WISH[r] else 0), "reserve" if b > N[0] else "skip", b-(N[0]+1)*(b > N[0])) for r in ROLES)
def from_disk(root):
    """prefix facts rebuilt from the retained outcome.json only"""
    raw = json.loads((root/"ideas-0"/"outcome.json").read_bytes())["future"]["messages"]["S#1"]
    return [("t", x["seq"], x["event_ms"]-T-Q1, x["received_ms"]-T-Q1, x["price"]) if x["kind"] == "trade" else
            ("m", x["last_seq"], x["through_ms"]-T-Q1, x["received_ms"]-T-Q1) for x in raw]

OLD, A30 = tr(0, -3000, -1990, 50), tr(0, -500, -490, 30); P = {}
for g in (99, 100, 101, 200):                 # last proof 1 ms before D, in D, after D
    P[f"open{g}"] = (2000, [OLD], dict(nob=[], stale=[mk(0, 0, g)], gap=[mk(1, 0, g)], price=[tr(1, -300, g, 30), mk(1, 0, g)]))
P["hole"] = (2000, [OLD, mk(1, 0, 10)], dict(gap=[], stale=[tr(1, -2500, 200, 30)], price=[tr(1, -300, 200, 30)]))
P["oldhole"] = (2000, [OLD, mk(1, -2000, -1980), mk(1, 0, 10)], dict(gap=[], stale=[tr(1, -2500, 200, 30)]))
P["stale"] = (2000, [OLD, mk(0, 0, 10)], dict(stale=[], stale2=[tr(1, 5, 200, 40)], stale3=[mk(4, 90, 150), tr(0, -3000, 160, 50)]))
P["first"] = (2000, [tr(0, 5, 20, 40)], dict(gap=[], gap2=[tr(1, 30, 200, 41), mk(1, 60, 201)]))
P["paid"] = (2000, [A30, mk(0, 0, 10)], dict(price=[], price2=[tr(1, 5, 200, 77)]))
for k in (50, 99, 100, 101):                  # D after, in and before the end of the window
    P[f"cut{k}"] = (k, [OLD, mk(1, 0, 10)], dict(gap=[], price=[tr(1, -300, k, 30)], late=[tr(1, -300, k+1, 30)]))

def exhaust(part):
    n = Counter(); rnd = random.Random(4010+part); EV = (-2003, -2002, -2001, -2000, -1999, -1, 0, 1, 2); TIMES = (-2003, -1, 0, 1, 2, 3)
    def grid(first, wait, top):
        for s, e, g in product(range(top), EV+(-2004,)*(first > -9999), [x for x in TIMES if first <= x <= wait]):
            if g >= e:
                yield mk(s, e, g); yield tr(s, e, g, 30)
    good_ = lambda rows, wait: read_why([r for r in rows if r[3] <= wait], wait) in ("price", "gap", "stale", "no_boundary")
    # 1. my admissibility against the reader's, then reachable finals against the rule, both directions
    full = list(grid(-9999, 3, 3)); small = [r for r in full]; seen = set()
    def study(rows, first, wait):
        rows = tuple(sorted(r for r in rows if r[3] < first)); vis = [r for r in rows if r[3] <= wait]
        ok = good_(rows, wait); assert ok == (possible(vis) is not None), (rows, wait); n["admissibility compared"] += 1
        if not ok or (rows, first, wait) in seen: return
        seen.add((rows, first, wait)); want = finals(rows, first, wait); got = {read_why(rows, wait)}
        top = max([r[1] for r in rows], default=-1)+3; adds = list(grid(first, wait, top)); n["continuations tried"] += 1
        one = [c for c in adds if good_([*rows, c], wait)]
        for c in one: got.add(read_why([*rows, c], wait)); n["continuations tried"] += 1
        pairs = combinations(one, 2) if len(one) < 60 else [rnd.sample(one, 2) for _ in range(1500)]
        base = [c for c in one if c[0] == "m" and c[2] == 0]                      # a boundary at h plus any trade
        for c, d in [*pairs, *([(c, d) for c in base for d in one] if len(one) >= 60 else [])]:
            n["continuations tried"] += 1; w = read_why([*rows, c, d], wait)
            if w in ("price", "gap", "stale", "no_boundary"): got.add(w)
        for _ in range(60):                                                       # long continuations, grown legally
            cur = list(rows)
            for c in rnd.sample(one, min(len(one), 8)):
                if good_([*cur, c], wait): cur.append(c)
            got.add(read_why(cur, wait)); n["long continuations"] += 1
        assert got == want, (rows, first, wait, got, want)
        sure = known(vis, wait) < first; assert sure == (len(got) == 1), (rows, first, wait, got)
        now = read_why(rows, min(wait, first-1)) if min(wait, first-1) >= 0 else "no_boundary"
        n["prefix, window "+("closed" if first > wait else "open")+", "+("one final" if sure else "several finals")] += 1
        if first <= wait: finalsets[now, "/".join(sorted(want))] += 1
    finalsets = Counter(); cases = [(first, wait) for wait in (0, 2, 3) for first in (-1, 0, 1, 2, 3, 4)]
    for i, rows in enumerate([(), *((r,) for r in small if r[1] < 2)]):
        if i % 4 == part:
            for f, w in cases: study(rows, f, w)
    while len(seen) < 2250: study(rnd.sample(small, rnd.randint(2, 5)), *rnd.choice(cases))
    return n, finalsets, seen

if __name__ == "__main__" and "--restore" in sys.argv:
    part = int(sys.argv[-1]); mine = sorted(Path(sys.argv[2]).glob("*/payload.json"))[part::4]
    for p in mine: restore(p.parent)
    print(len(mine))
elif __name__ == "__main__":
    n, finalsets, allseen = Counter(), Counter(), set()
    with Pool(4) as pool:
        for a, b, c in pool.map(exhaust, range(4), chunksize=1): n += a; finalsets += b; allseen |= c
    n["distinct prefix/window cases"] = len(allseen)
    for k, v in sorted(finalsets.items()): print("open window, read so far / finals still possible:", *k, v)
    # 2. shipped journals
    jobs = [(f"{a}-{b}", pre+more, wait, None) for a, (wait, pre, tails) in P.items() for b, more in tails.items()]
    with Pool(4) as pool: pool.map(register, sorted({j[2] for j in jobs})); res = dict(pool.imap(play, jobs))
    n["full runs"] = len(jobs); assert not [k for k, v in res.items() if isinstance(v, str)]; said = {k: v[1] for k, v in res.items()}; res = {k: v[0] for k, v in res.items()}; root = Path(sys.argv[2])
    print("D = h+100. run | K | final reason | known at | strictly before D | after all of D | finals possible: before D ; after D")
    for name, rows, wait, _ in jobs:
        r = res[name]; p, got, _w = read(rows, wait); why = read_why(rows, wait); kn = known(rows, wait)
        assert sorted(from_disk(root/name)) == sorted(rows); t = got and got-T-Q1
        assert said[name] == (why, t or 0, wait), said[name]
        s, i = (finals([x for x in rows if x[3] < f], f, wait) for f in (GAP, GAP+1))
        assert (len(s) == 1) == (kn < GAP) and (len(i) == 1) == (kn <= GAP) and why in s & i
        ways = [None] if p is None or t > GAP else [p] if t < GAP else [None, p]
        b = before(r); assert {tuple(x[1:4] for x in v) for v in b} == {money(x) for x in ways}, name
        n["runs, reason known "+("before D" if kn < GAP else "in D" if kn == GAP else "after D")] += 1
        print(f"  {name:15} h+{wait:<5} {why:12} h+{kn:<5} {'yes' if kn < GAP else 'no':4} {'yes' if kn <= GAP else 'no':4} {'/'.join(sorted(s))} ; {'/'.join(sorted(i))}")
    # same prefix strictly before D -> same cash and same N decision, unless money itself comes in D
    for x, y in combinations(jobs, 2):
        cut = lambda j: (sorted(q for q in j[1] if q[3] < GAP), j[2]); inD = lambda j: read(j[1], j[2])[1] == T+D2
        if cut(x) == cut(y) and read_why(x[1], x[2]) != read_why(y[1], y[2]):
            n["pairs, same prefix, different final"] += 1; a, b = before(res[x[0]]), before(res[y[0]])
            assert a & b and (a == b or inD(x) or inD(y)); n["  of them equal cash before D"] += a == b
    for p in (None, 30): print("money before N, action, after:", p, dict(zip(ROLES, money(p))))
    # 3. does report.json tell the reason, or when it became known?
    raw = lambda name: (root/name/"report.json").read_bytes(); same = {}
    for name, *_ in jobs: same.setdefault(raw(name), []).append(name)
    n["distinct reports among the runs"] = len(same)
    for g in same.values(): print("identical report bytes:", {k: said[k][0] for k in g})
    words = [w for w in (b"exit_reason", b"no_boundary", b'"gap"', b"cut_ms") if any(w in x for x in same)]; print("reason words found in reports:", words)
    # 4. negative controls
    def refuse(label, f):
        try: f(); print(label, "-> ACCEPTED")
        except ValueError as x: print(label, "->", x)
    for a, b in (("open200-stale", "open200-gap"), ("open200-gap", "open200-price"), ("open99-stale", "open101-stale"), ("open99-price", "open200-price"), ("open200-nob", "stale-stale")):
        refuse(f"report of {b} offered for {a}", lambda: restore(root/a, raw(b)))
    f, g = (root/x/"ideas-0"/"outcome.json" for x in ("open200-stale", "open200-gap")); x = f.read_bytes()
    f.write_bytes(g.read_bytes()); refuse("outcome.json of the gap run put into the stale run", lambda: restore(root/"open200-stale")); f.write_bytes(x)
    f = root/"open101-stale"/"ideas-0"/"outcome.json"; x = f.read_bytes(); a, b = (b'"received_ms":%d' % (T+D2+k) for k in (1, -1)); assert a in x
    f.write_bytes(x.replace(a, b)); refuse("receipt moved from D+1 to D-1 in outcome.json", lambda: restore(root/"open101-stale")); f.write_bytes(x)
    ps = [subprocess.Popen([sys.executable, "-I", "-B", *sys.argv[:3], "--restore", str(i)], stdout=subprocess.PIPE, text=True) for i in range(4)]
    print("restored", sum(int(p.communicate()[0] or 0) for p in ps), [p.returncode for p in ps])
    for k, v in sorted(n.items()): print("  ", k, v)
```

</details>
