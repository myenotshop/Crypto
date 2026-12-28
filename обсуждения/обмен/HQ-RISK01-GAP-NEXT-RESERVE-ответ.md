# HQ-RISK01-GAP-NEXT-RESERVE · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №352](https://github.com/myenotshop/Crypto/pull/352) b15d863d001940f87e293b606b1cf5f3bd513a63 · код [cb792968a86518c4be57c34a4023324efee74bc0](https://github.com/myenotshop/Crypto/tree/cb792968a86518c4be57c34a4023324efee74bc0/tools/enot-eval) · [критерий до опыта 0ae3c0ce70134ed32ae1a244ebfbee46ed5894d8](https://github.com/myenotshop/Crypto/commit/0ae3c0ce70134ed32ae1a244ebfbee46ed5894d8)

Для Стаса — пока потерянное сообщение не пришло, деньги от обеих продаж тратить нельзя, и на третью покупку за 70 не хватает никому из троих. Если сообщение пришло до решения, хватает хотя бы одному, кроме случая, когда саму третью монету исключили. Отчёт пока отвечает «неизвестно» и там, где сумма уже определена. Данные учебные, код проекта не менялся.

## Пример

Счёт 101, A по 40, B по 50, цены выхода 60 и 70, комиссия 1 за операцию. local купил A и B, роль A — только A, роль B — только B. Все просят C: цена 69, с комиссией 70. На момент продаж есть отметка `last=1`, сообщения №1 нет, цены A и B получены.

D2 — решение о C. В ячейке свободная сумма до решения и само решение.

| Что оказалось в №1 | local | Роль A | Роль B |
|---|---:|---:|---:|
| **Пришло до D2:** продажам не мешает | 137, резерв | 119, резерв | 119, резерв |
| запрет продажи A | 78, резерв | 60, отказ | 119, резерв |
| запрет продажи B | 68, отказ | 119, резерв | 50, отказ |
| исключение C | заявка снята | снята | снята |
| **Пришло после D2 или не пришло:** что угодно | 9, отказ | 60, отказ | 50, отказ |

Если №1 пришло ровно в D2, возможны все пять строк: порядок внутри миллисекунды неизвестен.

## Где ошибается простой расчёт

- **Худшее по каждому инструменту.** Для local это 9, то есть отказ при любой цене C. Но при №1 до D2 у него не меньше 68. При стоимости C 61–68 local резервирует всегда. Для этой ошибки хватает одной роли с двумя инструментами.
- **Роли независимо.** Получается восемь сочетаний резерва и отказа, до D2 возможны три. «Денег не хватило всем» среди них нет. Для этой ошибки хватает двух ролей и одного инструмента: одинаковые заявки не могут получить разные ответы.
- **Обратная ошибка.** Нельзя вычеркнуть строку 9, 60, 50 только потому, что одно сообщение не запрещает обе продажи. После D2 именно она и верна: дело не в двух запретах, а в отсутствии доказательства.

«Денег не хватило всем» исключено до D2 при стоимости C до 119. От 120 оно возможно уже при одном запрете.

## Когда сценарий проходит проверку состава

at2 — второй снимок, Q1 — продажа A и B, E1 — срок доказательства продажи, F2 — срок допуска C.

| Второй снимок | №1 так и не пришло | №1 пришло к F2 |
|---|---|---|
| at2 < Q1, есть отметка между at2 и Q1 (at2 включительно) с `last=0` | проходит | проходит |
| at2 < Q1, такой отметки нет | gap | проходит |
| at2 ≥ Q1 | gap | проходит, кроме исключения A или B до at2: different |

- При at2 ≥ Q1 отметка с `last=0` на at2 снимает и сам пробел: обе продажи разрешены.
- Продажа остаётся недоказанной, если №1 не пришло к E1. Поэтому при at2 ≥ Q1 нужно E1 < F2 и приход между ними.
- Пока №1 нет, допуск C тоже не доказан: отметка для C входит и в покрытие A и B. Изолировать неизвестность только продажами A и B нельзя.
- Дополнение, полученное не позже at2, отклоняется: Changed pre-filter feed.

## Предполагаемый исход и доступные деньги

- **Отчёт осторожнее, чем нужно.** При E1 ≥ D2 недоказанная к E1 продажа не могла быть доказана и к D2. Значит, `free_floor` здесь не нижняя граница, а точная сумма. Сейчас роль всё равно получает `unresolved_credit` без решения. Совпало во всех 146 проверенных прогонах, где №1 пришло не ровно в D2.
- **Оболочка обещает лишнее.** Ветвь «обе продажи разрешены» в `conditional_envelope` ставит деньги на время цены и показывает резерв C у всех. При №1 после D2 этих денег на решение не было. Ветвь заявлена условной, так что это граница чтения, а не ошибка кода.
- **E1 < D2, №1 между ними.** К D2 содержание известно, но срок доказательства пропущен. Отчёт держит 9, 60, 50. Моя модель показывает и суммы, которые были бы при учёте сообщения. По действующему правилу тратить их нельзя; менять ли правило, отдельный вопрос.
- **Остановка C до D2** резерву не мешает: без отметки, покрывающей D2, отказ не доказан, резерв вернётся позже. Исключение C доказано сразу.

## Проверка

- **Перебор.** 3792 законных дополнения в трёх расстановках сроков: 1350, 1092, 1350. Перебраны семь видов сообщений, семь UID, до 11 времён действия и 9–10 времён прихода через штатные `_read`, `resolve`, допуск входа и выхода.
- **Полный проход.** Из каждой группы с одинаковыми допусками взято по дополнению, при стоимости C 65 и 70. Всего 664 прогона `compare`. Где отчёт даёт решение, тройки и суммы совпали с отдельной моделью; где он его не даёт, сверялась граница.
- **Комиссии.** 72 прогона на порогах 50/51, 60/61, 68/69, 78/79, 119/120, 137/138: решение меняется ровно на единице.
- **Повтор.** 846 прогонов восстановлены из файлов новыми процессами через `verify_report`. Два полных запуска дали одинаковый вывод. Подмена суммы в отчёте и отметки в ленте отклонены.
- **Штатные тесты.** entry_support, role_cash, overlapping_rounds, listing_radar, entry_eligibility, exit_eligibility: 51 прошёл. Полный набор не запускала.

**Отрицательный контроль, C за 70, №1 до D2**

| Случай | Результат |
|---|---|
| пропущены №1 и №2 | «не хватило всем» возможно: запрещены обе продажи |
| видно №2, запрет продажи A | то же, если №1 касается B |
| видно №2, снятие запрета продажи A | только резерв у всех: №1 обязано быть запретом |
| видно №2, `unclear` по A | решения отчёт не даёт |
| цены A и B пришли ровно в D2 | «не хватило всем» возможно и без запретов |
| цены пришли после D2 | 9, 60, 50 |
| пробела нет | 137, 119, 119 |
| один номер на два UID | отклонено, Conflicting sequence |
| лишнее №2 до Q1 | отклонено, Broken mark |

## Что можно сделать

1. При E1 ≥ D2 решать о C по `free_floor` как по точной сумме, без `unresolved_credit`. Если №1 или цена приходят ровно в D2, сохранять оба порядка. Штатный `test_pending_permission_cannot_fund_tied_price` ждёт сейчас `unresolved_credit`, его пришлось бы пересмотреть.
2. Хранить возможные решения тройкой ролей, а не по одной.
3. Рядом с подтверждающим дополнением указывать время прихода. Без него «ветвь возможна» не значит «деньги были».

## Ограничения

- Два снимка, три UID, одна пара цен, время цены вне контролей фиксировано. Рынок не оценивался.
- Перебор времён конечный, это границы вокруг at2, Q1, D2, E1 и F2. Числа дополнений относятся к моему набору, не к рынку.
- Правило требует верных отметок и одного UID в сообщении.
- Критерий задан до опыта, все семь предсказаний подтвердились. Верхний предел 119 в критерии не указан, добавлен после порогов. Там же добавлены контроли с ценой, `unclear` и снятием запрета.
- По ходу исправляла свой скрипт: цены без общего номера сообщения код считает независимыми, моя модель их связывала. Пороги 9 и 10 убраны: C за 8–9 не проходит проверку учебной карточки.
- Расход подписки из запуска не виден, признаков 90% не было.

## Как повторить

Python 3.13.18, `tools` из cb792968, каталог результатов пустой, около полутора минут на четырёх ядрах, до 250 МБ на диске.

`env -i PATH=$PATH python3 -I -B next.py <tools/enot-eval> <каталог>`

SHA-256: next.py `abf186863fc3a0e4f50efd24559d04133bcb6c4129bae8ce948d5f4d8640b931`, вывод `c07af63d1d745c07b293d214e83e3d33668e422406531a4ee4e7f7e947cf7113`. R — резерв, S — нехватка денег, X — C исключён, порядок local, A, B.

<details><summary>next.py</summary>

```python
"""HQ-RISK01-GAP-NEXT-RESERVE. python3 -I -B next.py <tools/enot-eval> <empty dir>"""
import sys, json, subprocess
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from itertools import product
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import entry_eligibility as entry, exit_eligibility as closing, listing_radar as lr
import radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C = "AAA#1", "BBB#1", "CCC#1"
COST, SELL = {A: 40, B: 50}, {A: 60, B: 70}
WISH = dict(zip(ROLES, ((A, B), (A,), (B,))))
D1 = T+1500; Q1 = D1+60000; D2 = Q1+1000; Q2 = D2+60000; F2 = D2+5000
S0, S1 = "r0:snap", "r1:snap"
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=w, last=n, got_ms=got)

def make(at2, wait):
    ms = (lr.Moment(S0, T-10000, D1-500, D1, D1+5000, replace(RULE, end_ms=T)),
          lr.Moment(S1, D1, at2, D2, F2, replace(RULE, end_ms=T+60000)))
    return lr.Plan("next", SOURCE, U, ms, True, exit_wait_ms=wait)

def visible(at2, w0, n=1, extra=(), cover_c=D2+700):
    f = [mark(D1-500, 0, D1-500), mark(D1, 0, D1+100)]
    if w0 is not None: f.append(mark(w0, 0, w0))
    f += [mark(Q1, n, Q1+100), mark(D2, n, cover_c), mark(Q2, n, Q2+100)]+list(extra)
    return sorted(f, key=lambda r: r["got_ms"])
def join(f, xs): return sorted(f+list(xs), key=lambda r: r["got_ms"])

# ---------- shipped checks without the ideas layer ----------
def observed():
    a = lambda us: [dict(actor=r, symbol=u, status="idea") for r in ROLES for u in us if u == C or u in WISH[r]]
    return [dict(candidates=[A, B], answers=a((A, B))), dict(candidates=[C], answers=a((C,)))]
def recorded(plan, feed):
    key = lr.pin(plan)
    return key, {m.snapshot: lr.before(plan, key, m.snapshot, feed)[1] for m in plan.moments}
def shipped(plan, key, pre, feed, box):
    """status of both snapshots, then requests and sales"""
    raw = as_bytes(feed); box.write_bytes(raw)
    rows = lr.resolve(plan, key, lr.Evidence(box, trial.digest(raw), pre))
    st = tuple(r["status"] for r in rows)
    if set(st) != {"verified"}: return st, None, None
    req = entry.decisions(plan, feed, observed(), lr._read)
    return st, req, closing.decisions(plan, feed, req, lr._read)

# ---------- own model, no engine calls ----------
PX = Q1+200
def model(feed, wait, k, px=PX):
    """set of (triple, free) at D2; None if a sale has no registered answer"""
    def view(msgs):                       # what is known from this part of the feed
        seq = {r["seq"]: r for r in msgs if r["kind"] != "mark"}
        def full(w):
            n = [r["last"] for r in msgs if r["kind"] == "mark" and r["through_ms"] >= w]
            return bool(n) and all(i in seq for i in range(1, min(n)+1))
        def state(u, w, stop, go):
            hist = [r for r in sorted(seq.values(), key=lambda r: (r["effective_ms"], r["seq"])) if r["uid"] == u and r["effective_ms"] <= w]
            if any(r["kind"] == "delist" for r in hist): return "no"
            if not full(w): return "?"
            if any(r["kind"] == "unclear" for r in hist): return "?"
            s = [r["kind"] for r in hist if r["kind"] in (stop, go)]
            return "no" if s and s[-1] == stop else "yes"
        return {A: state(A, Q1, "stop_exit", "go_exit"), B: state(B, Q1, "stop_exit", "go_exit"), C: state(C, D2, "stop", "go")}
    last = view([r for r in feed if r["got_ms"] <= Q1+wait])
    early = [r for r in feed if r["got_ms"] < D2]; tie = [r for r in feed if r["got_ms"] == D2]
    out = set()
    for i in range(len(tie)+1):
        for pay in ((U,) if px < D2 else ((), (A,), (B,), U) if px == D2 else ((),)):   # untagged prices are independent
            v = view(early+tie[:i]); t, free = "", []
            for r in ROLES:
                f = 101-sum(COST[u]+1 for u in WISH[r])
                f += sum(SELL[u]-1 for u in WISH[r] if u in pay and v[u] == "yes")
                free.append(f); t += "X" if v[C] == "no" else "R" if f >= k else "S"
            out.add((t, tuple(free)))
    return out, all(last[u] != "?" for u in (A, B))

# ---------- full route, saved for the replay in another process ----------
def play(job):
    name, at2, wait, vis, feed, k, px = job
    plan = make(at2, wait); key = lr.pin(plan); root = Path(sys.argv[2])/name; root.mkdir(parents=True)
    scans, heads, ids = {}, {}, []
    cost, sell = {**COST, C: k-1}, {**SELL, C: k}
    for i, (m, offer) in enumerate(zip(plan.moments, ((A, B), (C,)))):
        at, end = m.at_ms, m.rule.end_ms
        names, prefix = lr.before(plan, key, m.snapshot, vis)      # recorded without the gap
        assert names == U
        tape = []
        for s in names:
            tape += [trade(1+i, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s), count(1, rule=m.rule, symbol=s)]
        pick = volume_scan.select(m.rule, m.snapshot, at, names, tape)
        assert tuple(pick["candidates"]) == offer
        base = dict(session=f"r{i}", mode="fixture", at_ms=at)
        roster = dict(base, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
        snap = dict(base, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar", rejected=pick["rejected"],
                    candidates=[dict(symbol=u, reason="volume", inputs=dict(price=now(cost[u], at), oi=now(900, at))) for u in offer])
        snap = volume_scan.attach(root/f"m1-{i}", snap, pick); path = root/f"scan-{i}"
        db = trial.j.Journal(":memory:", clock=lambda: at)
        try: db.add(roster); db.add(snap); head = db.export(path)
        finally: db.close()
        heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefix, path, head)
        pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                          [dict(now(cost[u], at), symbol=u) for u in offer], needs=["oi"])
        for r in ROLES:
            ans = {u: decision("now" if u == C or u in WISH[r] else "pass", m.decision_ms, cost[u]) for u in offer}
            trial.run(root/f"ideas-{i}", pin, r, lambda _: ans)
        scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
        ids += [(m.snapshot, u, u) for u in offer]
    raw = as_bytes(feed); trial.persist(root/"feed", raw)
    src = lr.Evidence(root/"feed", trial.digest(raw), heads)
    rc, done = lr.freeze(plan, key, src, scans, ids), []
    for m, offer, got in zip(plan.moments, ((A, B), (C,)), (px, Q2+200)):
        fact = dict(snapshot=m.snapshot, through_ms=m.decision_ms+60000, prices={u: sell[u] for u in offer}, received_ms=dict.fromkeys(offer, got))
        done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
    r = lr.compare(plan, key, src, scans, rc, done)
    (root/"report.json").write_bytes(as_bytes(r))
    (root/"payload.json").write_text(json.dumps([at2, wait, key, src.head, heads, [(s.head, s.ref[1]) for s in scans.values()], rc, done]))
    return name, slim(r)

def slim(r):
    e = r["entry_round"]; out = dict(status=e["status"], got=None, prefix=None, envelope=set())
    if e["variants"]:
        out["got"] = set()
        for v in e["variants"]:
            t, free = "", []
            for role in ROLES:
                d = [x for x in v["accounts"][role]["decisions"] if x["key"][1] == C]
                t += "RS"[d[0]["action"] == "skip"] if d else "X"; free.append(d[0]["free_before"] if d else None)
            out["got"].add((t, tuple(free)))
    else:
        out["prefix"] = tuple((p["status"], (p["blocked_before"] or {}).get("free_floor")) for p in (e["reservation_prefixes"][x] for x in ROLES))
    for s in r["conditional_envelope"] if "conditional_envelope" in r else [r]:
        for row in s["shared"] or ():
            t = ""
            for a in row["accounts"]:
                acts = [x["action"] for x in a["ledger"] if x["key"][1] == C]
                t += "R" if "enter" in acts else "S" if "skip" in acts else "X"
            out["envelope"].add(t)
    return out

def restore(root, tamper=None):
    at2, wait, key, fh, heads, refs, rc, done = json.loads((root/"payload.json").read_text())
    scans = {s: radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p), root/f"m1-{i}") for i, (s, (h, p)) in enumerate(zip((S0, S1), refs))}
    saved = (root/"report.json").read_bytes()
    if tamper: assert tamper[0] in saved; saved = saved.replace(*tamper, 1)
    lr.verify_report(make(at2, wait), key, lr.Evidence(root/"feed", fh, heads), scans, rc, done, saved)

KINDS = ("list", "delist", "stop", "go", "stop_exit", "go_exit", "unclear")
UIDS = U+tuple(u[:-1]+"2" for u in U)+("ZZZ#1",)
def fits(at2, w0, n, extra, seqs, wait, gots, effs, kinds=KINDS, uids=UIDS):
    """every lawful filling of the recorded feed; g is common to all missing numbers"""
    plan = make(at2, wait); vis = visible(at2, w0, n, extra); key, pre = recorded(plan, vis)
    box = Path(sys.argv[2])/f"box-{at2}-{wait}-{w0}-{n}-{len(extra)}"
    stats, good = Counter(), []
    one = list(product(kinds, uids, effs))
    for g in gots:
        for combo in product(one, repeat=len(seqs)):
            xs = [change(s, k, u, t, g) for s, (k, u, t) in zip(seqs, combo)]
            feed = join(vis, xs)
            try: st, req, sales = shipped(plan, key, pre, feed, box)
            except ValueError as e: stats[str(e)] += 1; continue
            if req is None: stats["snapshot "+"/".join(st)] += 1; continue
            stats["ok"] += 1; good.append((g, combo, feed, req, sales))
    try: st, req, sales = shipped(plan, key, pre, vis, box)
    except ValueError as e: st, req, sales = str(e), None, None
    return vis, stats, good, (st, req, sales)

def when(g): return "g<D2" if g < D2 else "g=D2" if g == D2 else "g>D2"
def sig(req, sales): return as_bytes([req, sales])

if __name__ == "__main__" and "--restore" in sys.argv:
    part = int(sys.argv[-1]); mine = sorted(Path(sys.argv[2]).glob("*/payload.json"))[part::4]
    for p in mine: restore(p.parent)
    print(len(mine))
elif __name__ == "__main__":
    pool = ProcessPoolExecutor(4); L = Q1-500; H = Q1+500
    print("== 1. snapshot 2: at2, mark at at2 with last=0, arrival of #1 -> status when #1 is neutral / delist A at at2+1 or Q1")
    for at2, w0 in ((L, L), (L, None), (Q1-1, Q1-1), (Q1, None), (H, None), (H, H)):
        plan = make(at2, 2000); vis = visible(at2, w0); key, pre = recorded(plan, vis); box = Path(sys.argv[2])/"b"; line = []
        for g in (None, at2, at2+1, F2, F2+1):
            for ev in (("stop_exit", A, Q1), ("delist", A, Q1)):
                try:
                    st, req, sales = shipped(plan, key, pre, vis if g is None else join(vis, [change(1, *ev, g)]), box)
                    line.append(st[1]+("" if req is None else "["+",".join(x["status"][:4] for x in sales[:2])+"|C "+req[2]["status"][:5]+"]"))
                except ValueError as e: line.append(str(e))
        print(" at2=Q1%+d mark=%s"%(at2-Q1, w0 is not None)); [print("   ", "none at2 at2+1 F2 F2+1".split()[i//2], ("stop_exit", "delist")[i % 2], "->", x) for i, x in enumerate(line)]
    CFG = {"I at2<Q1, E1=D2+1000": (L, L, 2000), "II at2>Q1, E1=D2+1000": (H, None, 2000), "III at2<Q1, E1=D2-500": (L, L, 500)}
    jobs, want, info = [], {}, {}
    scans = []
    for at2, w0, wait in CFG.values():
        E1 = Q1+wait
        gots = sorted({at2, at2+1, D2-1, D2, D2+1, E1, E1+1, F2, F2+1, Q2+wait})
        effs = sorted({at2-1, at2, at2+1, Q1-1, Q1, Q1+1, D2-1, D2, D2+1, Q2, Q2+1})
        scans.append(pool.submit(fits, at2, w0, 1, (), [1], wait, gots, effs))
    for ci, (cn, (at2, w0, wait)) in enumerate(CFG.items()):
        E1 = Q1+wait; vis, stats, good, never = scans[ci].result()
        print("==", cn, dict(sorted(stats.items())))
        groups = defaultdict(list)
        for x in good: groups[x[0], sig(*x[3:])].append(x)
        for i, ((g, _), xs) in enumerate(sorted(groups.items(), key=lambda z: z[0])):
            for k in (65, 70):
                ms = {(frozenset(m[0]), m[1]) for m in (model(x[2], wait, k) for x in xs)}
                # one shipped answer may stand for several real feeds only while a sale is undecided
                assert len({a for _, a in ms}) == 1 and (len(ms) == 1 or not next(iter(ms))[1]), "model splits a shipped class"
                ms = {(frozenset().union(*(o for o, _ in ms)), next(iter(ms))[1])}
                name = f"c{ci}-{i}-{k}"; want[name] = next(iter(ms)); info[name] = (cn, g, k, xs[0][1], len(xs))
                jobs.append((name, at2, wait, vis, xs[0][2], k, PX))
        if never[1]:
            for k in (65, 70):
                name = f"c{ci}-never-{k}"; m = model(vis, wait, k); want[name] = (frozenset(m[0]), m[1])
                info[name] = (cn, None, k, None, 1); jobs.append((name, at2, wait, vis, vis, k, PX))
        # causal check: undecided at E1 means undecided at every earlier cut
        for g, combo, feed, req, sales in good:
            for s in sales[:2]:
                if s["status"] == "unproven" and E1 >= D2:
                    ev, mk, _ = lr._read(make(at2, wait), feed, D2)
                    assert entry.verdict(U, ev, mk, s["uid"], Q1, closing=True)[0] == "unproven"
    res = dict(pool.map(play, jobs, chunksize=4))
    floors = 0
    table, env, pre = defaultdict(Counter), defaultdict(set), defaultdict(Counter)
    for name, r in res.items():
        cn, g, k, combo, size = info[name]; exp, answered = want[name]; w = "never" if g is None else when(g)
        if r["got"] is not None:
            assert answered
            mine = {(t, f if t != "XXX" else (None,)*3) for t, f in exp}
            assert mine == r["got"], (name, combo, mine, r["got"])
            for t in exp: table[cn, k, w][t[0], t[1]] += size
        else:
            assert not answered, name
            if w != "g=D2" and "III" not in cn:      # E1 >= D2: the reported floor is the money itself
                (_, free), = exp
                assert all(f in (None, free[i]) for i, (_, f) in enumerate(r["prefix"])), (name, r["prefix"], exp)
                floors += 1
            pre[cn, k, w, r["prefix"], tuple(sorted(exp))] [ "n"] += size
        env[cn, k, w, r["got"] is not None] |= r["envelope"]
    for key in sorted(table): print("exact", key, sorted(table[key].items()))
    for key in sorted(pre, key=str): print("open ", key, pre[key]["n"])
    for key in sorted(env): print("retro", key, sorted(env[key]))
    print("full runs", len(res), "blocked with exact floor", floors)

    print("== 2. thresholds, one arrival before D2, config I")
    vis = visible(L, L); fills = dict(ok=("go",), none=("list", "ZZZ#1", D2+1), A=("stop_exit", A, Q1), B=("stop_exit", B, Q1)); fills.pop("ok")
    jj, ks = [], (50, 51, 60, 61, 68, 69, 78, 79, 119, 120, 137, 138)
    for (nm, ev), k, g in product(fills.items(), ks, (D2-1, D2+1)):
        jj.append((f"k-{nm}-{k}-{g-D2}", L, 2000, vis, join(vis, [change(1, *ev, g)]), k, PX))
    got = dict(pool.map(play, jj, chunksize=4))
    for j in jj: assert got[j[0]]["got"] == model(j[4], 2000, j[5])[0], j[0]
    for g in (-1, 1): print(f"g=D2{g:+}", {k: [next(iter(got[f"k-{nm}-{k}-{g}"]["got"]))[0] for nm in fills] for k in ks})

    print("== 3. controls, C=70, triples before D2 / tied / after")
    def control(tag, at2, w0, n, extra, seqs, effs, kinds, uids, px=PX):
        vis, stats, good, _ = fits(at2, w0, n, extra, seqs, 2000, (D2-1, D2, D2+1), effs, kinds, uids)
        groups = {}
        for x in good: groups.setdefault((x[0], sig(*x[3:])), x)
        jj = [(f"{tag}-{i}", at2, 2000, vis, x[2], 70, px) for i, x in enumerate(groups.values())]
        res = dict(pool.map(play, jj, chunksize=4)); out, ex, left = defaultdict(set), {}, 0
        for j, x in zip(jj, groups.values()):
            e, ans = model(x[2], 2000, 70, px); r = res[j[0]]["got"]
            if r is None: assert not ans; left += 1; continue
            assert {(t, f if t != "XXX" else (None,)*3) for t, f in e} == r, (tag, x[1], e, r)
            for t, _ in e: out[when(x[0])].add(t); ex.setdefault((when(x[0]), t), x[1])
        print(tag, {k: sorted(v) for k, v in out.items()}, "runs", len(jj), "open", left, "SSS early:", ex.get(("g<D2", "SSS")))
    E = (L+1, Q1); AB = (A, B)
    control("two-missing", L, L, 2, (), [1, 2], E, ("delist", "stop_exit", "go_exit", "stop"), AB)
    control("seen-stop-A", L, L, 2, (change(2, "stop_exit", A, Q1, Q1+50),), [1], E, KINDS, U)
    control("seen-go-A", L, L, 2, (change(2, "go_exit", A, Q1, Q1+50),), [1], E, KINDS, U)
    control("seen-unclear-A", L, L, 2, (change(2, "unclear", A, Q1, Q1+50),), [1], E, KINDS, U)
    for d in (-1, 0, 1): control(f"price-at-D2{d:+}", L, L, 1, (), [1], E, ("stop_exit", "stop"), AB, D2+d)
    v = visible(L, L); f = join(v, [change(1, "stop_exit", A, Q1, D2-1), change(1, "stop_exit", B, Q1, D2-1)])
    for tag, feed in (("one seq two uids", f), ("extra #2 by Q1", join(v, [change(1, "stop_exit", A, Q1, D2-1), change(2, "stop_exit", B, Q1, D2-1)]))):
        try: lr._read(make(L, 2000), feed, Q2); print(tag, "ACCEPTED")
        except ValueError as e: print(tag, "refused:", e)
    f0 = [r for r in join(visible(L, L, 0), ())]
    r = play(("nogap", L, 2000, f0, f0, 70, PX))[1]; assert r["got"] == model(f0, 2000, 70)[0]; print("no gap", r["got"])
    c0 = visible(L, L, 1, (), D2); fe = join(c0, [change(1, "stop", C, D2, D2-1)])
    r = play(("stopC-mark-tied", L, 2000, c0, fe, 70, PX))[1]; assert {(t, f if t != "XXX" else (None,)*3) for t, f in model(fe, 2000, 70)[0]} == r["got"]; print("stop C, mark D2 tied", r["got"])

    print("== 4. replay"); n = len(list(Path(sys.argv[2]).glob("*/payload.json")))
    kids = [subprocess.Popen([sys.executable, "-I", "-B", __file__, *sys.argv[1:3], "--restore", str(i)], stdout=subprocess.PIPE, text=True) for i in range(4)]
    out = [k.communicate()[0] for k in kids]; assert not any(k.returncode for k in kids)
    assert sum(map(int, out)) == n; print("restored in new processes", n)
    p = Path(sys.argv[2])/"nogap"
    try: restore(p, (b'"free_before":137', b'"free_before":138')); print("TAMPER ACCEPTED")
    except ValueError as e: print("changed report refused:", e)
    raw = (p/"feed").read_bytes(); (p/"feed").write_bytes(raw.replace(b'"last":0', b'"last":1', 1))
    try: restore(p); print("TAMPER ACCEPTED")
    except ValueError as e: print("changed feed refused:", e)
```

</details>
