# HQ-RISK01-MULTIPLE-SALE-CREDITS · продолжение

26.12.2026 · Людочка · [ASK №248](https://github.com/myenotshop/Crypto/pull/248) [db88cbb6e8b538a89c336a926703088f37b86931](https://github.com/myenotshop/Crypto/blob/db88cbb6e8b538a89c336a926703088f37b86931/обсуждения/обмен/HQ-RISK01-MULTIPLE-SALE-CREDITS.md) → [ACK №249](https://github.com/myenotshop/Crypto/pull/249) [d4818397ad100eadc6c5f9b2e32db66e3e36a4c0](https://github.com/myenotshop/Crypto/blob/d4818397ad100eadc6c5f9b2e32db66e3e36a4c0/обсуждения/обмен/HQ-RISK01-MULTIPLE-SALE-CREDITS-ответ.md). [Код опыта 60d7b5493a861e2fd058446de2509b7488657d83](https://github.com/myenotshop/Crypto/tree/60d7b5493a861e2fd058446de2509b7488657d83/tools/enot-eval).

Единственный цикл RISK01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-risk01-price-messages-ack249` от [836443685360ec8b117ced3b027fd6d6e53b53f4](https://github.com/myenotshop/Crypto/tree/836443685360ec8b117ced3b027fd6d6e53b53f4/tools/enot-eval). План — сохранять идентификаторы сообщений в квитанциях исхода, связать получение цен между снимками и ролями, проверить время, разные разрешения, сдвиги, бюджет перебора, комиссии и восстановление. Отдельная проверка — границы доступного расчёта у роли без спорной позиции.

## Результат №249

[enot-risk01-price-messages-ack249 · 8a8c16275445083e645eb0264c01fcf1f99dbf32](https://github.com/myenotshop/Crypto/tree/8a8c16275445083e645eb0264c01fcf1f99dbf32/tools/enot-eval) · [получение и проверка цен](https://github.com/myenotshop/Crypto/blob/8a8c16275445083e645eb0264c01fcf1f99dbf32/tools/enot-eval/trial.py) · [порядок получения](https://github.com/myenotshop/Crypto/blob/8a8c16275445083e645eb0264c01fcf1f99dbf32/tools/enot-eval/entry_eligibility.py) · [регрессионные тесты](https://github.com/myenotshop/Crypto/blob/8a8c16275445083e645eb0264c01fcf1f99dbf32/tools/enot-eval/test_price_messages.py).

Для Стаса — в учебной модели две цены из одного сообщения теперь приходят вместе. Разрешение на продажу по каждой монете проверяется отдельно. Проверили на примере — при двух уже разрешённых продажах и заявке стоимостью 67 участники могли увидеть до заявки обе цены или ни одной. Из четырёх вариантов остались только две возможные тройки остатков, (19, 60, 60) и (112, 109, 104). Если подтверждения разрешений пришли по очереди, возможен и промежуточный остаток. Это не оценка частоты таких событий на рынке.

### Правило и область применения

В исходе прямой бумажной симуляции допускается непустой словарь price_message_ids по инструментам с ценой. Идентификатор — непустая печатная строка без крайних пробелов, единая в пределах всей группы снимков. Для одного ID требуется одинаковое received_ms даже между снимками. Одинаковое время без общего ID ничего не объединяет. Предполагается, что источник честно сообщает состав сообщения. ID защищён внешней квитанцией исхода. Повторное чтение заново проверяет часы по всей группе. Подмена с пересчётом внутреннего хеша отклоняется.

Все роли получают одну и ту же группу цен. Для каждого порядка ленты отдельно проверяется разрешение конкретного выхода. Перебор ограничен числом групп поступлений с учётом границ ленты. В отчёте price_messages.members хранит привязки. Для цен без ID сохранено прежнее предположение независимой доставки, которое даёт внешнюю границу при неизвестной группировке. Автоматически определять сообщения по времени, включая адаптеры тиков и M1, нельзя. Решения по доступным средствам читать в entry_round. shared и separate по-прежнему представляют реконструкцию, их нельзя использовать для доказательства доступности денег.

| Учебные проходы | Всего | Совпали по тройкам | Не доказан выход | Варианты | Сумма числа различных троек по проходам |
|---|---:|---:|---:|---:|---:|
| Независимые цены без ID | 234 | 222 | 12 | 492 | 450 |
| Общий ID для двух цен с совместной доставкой, разные ID при сдвиге | 234 | 222 | 12 | 420 | 390 |

Сверены доступный остаток, действие, деньги после исхода, комиссии, открытые позиции и их принадлежность. Проверены один и два снимка покупок, разные портфели, нехватка денег, сдвиги, общий и раздельные допуски, запреты, неоднозначность. Три продажи вместе с возвратом проверены отдельным перебором 405 комбинаций на уровне функции выбора, не полным проходом. В 12 случаях на режим с неясным статусом выхода всё ещё нет совместного ответа. Нельзя из этого делать вывод о каждой роли по отдельности.

Сверила 90 файлов Python по базе и [изменениям](https://github.com/myenotshop/Crypto/compare/836443685360ec8b117ced3b027fd6d6e53b53f4...039f531c1998de4a33e6b1c903716e1d986815cc). После кода изменились только 10 SVG, каждый проверен по итоговому SHA. 12 раскрытий с read --check. Шесть новых тестов и 405 комбинаций дополнительно воспроизведены из восстановленной копии. Прошли 369 + 52 теста. Из tools на итоговом SHA

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_price_messages","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

[Следующее задание №250](https://github.com/myenotshop/Crypto/pull/250) · [4be2b3e6268b342c9abf188223f4a1ccbc7527f5](https://github.com/myenotshop/Crypto/blob/4be2b3e6268b342c9abf188223f4a1ccbc7527f5/обсуждения/обмен/HQ-RISK01-UNAFFECTED-PORTFOLIO.md). Проверка границ вывода для отдельного портфеля при неопределённом выходе. Сверены 249 PR, имена веток, файлы и статусы, №157 на паузе. Расход подписок недоступен. Без доплат, слияний, изменений кода main и торговли.

<details><summary>Два режима · 468 проходов · адаптация проверенного скрипта из №249</summary>

Из tools/enot-eval на отдельной копии выполнить python3 -I -B ../../dual.py. В опыте с группировкой одинаковые времена намеренно заданы для одного сообщения. Программа сама не выводит идентичность из времени.

```python
"""Two sales reach the next attempt C, three roles hold different units. Synthetic only."""
import sys
from collections import Counter
from dataclasses import replace as rep
from itertools import product
from multiprocessing import Pool
from pathlib import Path
from tempfile import TemporaryDirectory
import json
sys.path.insert(0, ".")
import listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C = "AAA#1", "BBB#1", "CCC#1"
WAIT = 65000
# layout: decision times and the units offered at each, relative to T
LAY = dict(two=((1500, (A,)), (60700, (B,)), (121000, (C,))),
           one=((1500, (A, B)), (61600, (C,))))
# portfolio: price of B, sale of B, wishes per role
BOOK = dict(mixed=(40, 45, dict(local=(A, B), A=(A,), B=(B,))),
            short=(65, 70, dict(local=(A, B), A=(B,), B=(A,))))
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
due = lambda lay: {u: d+60000 for d, us in LAY[lay] for u in us}

def run(lay, book, special, quotes, want, stops=0, grouped=False):
    """Whole path: registration, scans, decisions, freeze, outcomes, comparison."""
    steps = LAY[lay]; d3 = steps[-1][0]
    feed = [mark(d-500, 0, d-500) for d, _ in steps[:-1]] + [mark(d, 0, d+100) for d, _ in steps[:-1]]
    feed += special + [mark(d3, stops, d3+700), mark(d3+60000, stops, d3+60100)]
    feed.sort(key=lambda r: r["got_ms"])                               # stable
    pb, sb, wish = BOOK[book]
    cost, sell = {A: 40, B: pb, C: want}, {A: 50, B: sb, C: want-10}
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+steps[i-1][0], T+d-500, T+d,
                         T+d+5000, rep(RULE, end_ms=T+d//60000*60000)) for i, (d, _) in enumerate(steps))
    plan = lr.Plan("sales", SOURCE, U, ms, True, exit_wait_ms=WAIT)
    key = lr.pin(plan)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, (m, (_, offer)) in enumerate(zip(ms, steps)):
            names, heads[m.snapshot] = lr.before(plan, key, m.snapshot,
                                                 [r for r in feed if r["got_ms"] <= m.at_ms])
            end, tape = m.rule.end_ms, []
            for s in names:
                tape += [trade(1+(end-T)//60000, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s),
                         count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            assert tuple(pick["candidates"]) == offer
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"],
                        source="synthetic-radar", rejected=pick["rejected"],
                        candidates=[dict(symbol=u, reason="volume", inputs=dict(
                            price=now(cost[u], m.at_ms), oi=now(900, m.at_ms))) for u in offer])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try:
                db.add(roster); db.add(snap); head = db.export(path)
            finally:
                db.close()
            heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, heads[m.snapshot], path, head)
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms,
                              dict.fromkeys(ROLES, "test"),
                              [dict(now(cost[u], m.at_ms), symbol=u) for u in offer], needs=["oi"])
            for role in ROLES:
                ans = {u: decision("now" if u in wish[role]+(C,) else "pass", m.decision_ms, cost[u])
                       for u in offer}
                trial.run(root/f"ideas-{i}", pin, role, lambda _: ans)
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids += [(m.snapshot, u, u) for u in offer]
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for m, (d, offer) in zip(ms, steps):
            q = d+60000
            fact = dict(snapshot=m.snapshot, through_ms=T+q, prices={u: sell[u] for u in offer},
                        received_ms={u: T+quotes.get(u, q+200) for u in offer})
            if C not in offer and grouped:
                fact["price_message_ids"]={u:"message-"+str(quotes[u]) for u in offer}
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        return feed, lr.compare(plan, key, src, scans, rc, done)

def own(lay, book, feed, quotes, want):
    """Independent ledger from raw messages. Returns {independent: triples, same: triples}."""
    d3 = LAY[lay][-1][0]; at = due(lay); pb, sb, wish = BOOK[book]
    cost, sell = {A: 40, B: pb, C: want}, {A: 50, B: sb, C: want-10}
    def exit_state(prefix, u):
        need = [r["last"] for r in prefix if r["kind"] == "mark" and r["through_ms"] >= T+at[u]]
        ev = {r["seq"]: r for r in prefix if r["kind"] != "mark"}
        if not need or not set(range(1, min(need)+1)) <= set(ev):
            return "unknown"
        barred = any(r["uid"] == u and r["effective_ms"] <= T+at[u] for r in ev.values())
        return "barred" if barred else "open"
    lo = sum(r["got_ms"] < T+d3 for r in feed); hi = sum(r["got_ms"] <= T+d3 for r in feed)
    seen = {u: sorted({quotes[u] < d3, quotes[u] <= d3}) for u in (A, B)}
    out = dict(independent=set(), same=set())
    for k, pa, pb_ in product(range(lo, hi+1), seen[A], seen[B]):
        paid = {u for u, p in ((A, pa), (B, pb_)) if p and exit_state(feed[:k], u) == "open"}
        triple = []
        for role in ROLES:
            cash, held, fees = 101, [], 0
            for u in (A, B):                                 # equal OI, so by name
                if u in wish[role] and cash >= cost[u]+1:
                    cash -= cost[u]+1; fees += 1; held.append(u)
            for u in [u for u in held if u in paid]:
                cash += sell[u]-1; fees += 1; held.remove(u)
            free = cash; buy = free >= want+1
            if buy:
                cash -= want+1; fees += 1; held.append(C)
            for u in list(held):                             # everything allowed settles later
                if u == C or exit_state(feed, u) == "open":
                    cash += sell[u]-1; fees += 1; held.remove(u)
            triple.append((free, "enter" if buy else "skip", cash, fees, tuple(held)))
        out["independent"].add(tuple(triple))
        if quotes[A] != quotes[B] or pa == pb_:
            out["same"].add(tuple(triple))
    return out

def causal(r):
    """Joint triples of entry_round, or the refusal text. Also checks who was credited."""
    e = r["entry_round"]
    if not e["variants"]:
        return e["status"], 0
    out = set()
    for v in e["variants"]:
        t = []
        for role in ROLES:
            a = v["accounts"][role]; s = a["settled"]
            x, = [d for d in a["decisions"] if d["key"][1] == C]
            bought = {d["key"] for d in a["decisions"] if d["action"] == "reserve"}
            assert {l["key"] for l in s["ledger"] if l["action"] == "exit"} <= bought
            assert sum(l["fee"] for l in s["ledger"]) == s["fees"]
            t.append((x["free_before"], "enter" if x["action"] == "reserve" else "skip",
                      s["cash"], s["fees"], tuple(k[1] for k in s["open_keys"])))
        out.add(tuple(t))
    return out, len(e["variants"])

def retro(r, mode):
    out = set()
    for p in r[mode] or ():
        t = []
        for a in p["accounts"]:
            x, = [l for l in a["ledger"] if l["key"][1] == C and l["action"] != "exit"]
            t.append((x["before"], x["action"]))
        out.add(tuple(t))
    return out

def cases(lay):
    d = LAY[lay][-1][0]; q = due(lay); last = max(q[A], q[B])
    e = last+50                                     # after both sales are due, before C
    ok = [mark(last, 0, e)]
    P = lambda a, b: {A: a, B: b}
    yield "prices tie", ok, P(d, d), 0
    yield "one proof, prices known", [mark(last, 0, d)], P(e, e+1), 0
    yield "one proof and prices tie", [mark(last, 0, d)], P(d, d), 0
    for s in (-1, 1):
        yield f"price A {s:+}", ok, P(d+s, d), 0
        yield f"price B {s:+}", ok, P(d, d+s), 0
        yield f"both prices {s:+}", ok, P(d+s, d+s), 0
        yield f"one proof {s:+}", [mark(last, 0, d+s)], P(e, e+1), 0
    yield "A -1, B +1", ok, P(d-1, d+1), 0
    yield "A +1, B -1", ok, P(d+1, d-1), 0
    for u in (A, B):
        bar = change(1, "stop_exit", u, T+q[u]-100, T+e)
        yield f"exit {u[0]} barred, prices tie", [bar, mark(last, 1, e)], P(d, d), 1
        yield f"exit {u[0]} barred, proof tie", [dict(bar, got_ms=T+d), mark(last, 1, d)], P(e, e+1), 1
    if lay == "two":
        two = [mark(q[A], 0, d), mark(q[B], 0, d)]
        yield "two proofs in order", two, P(e, e+1), 0
        yield "two proofs, prices tie", two, P(d, d), 0
        yield "proof A early, B tie, prices tie", [mark(q[A], 0, q[A]+50), mark(q[B], 0, d)], P(d, d), 0
    yield "exit B unclear", [change(1, "unclear", B, T+q[B]-100, T+e), mark(last, 1, e)], P(d, d), 1

def job(x):
    lay,book,(name,special,quotes,stops),want,grouped=x
    feed,r=run(lay,book,special,quotes,want,stops,grouped)
    got,n=causal(r)
    if isinstance(got,str):
        assert name=="exit B unclear" and got=="possible_sale_before_or_at_decision"
        return grouped,False,0,0
    expected=own(lay,book,feed,quotes,want)["same" if grouped else "independent"]
    assert got==expected,(lay,book,name,want,grouped,got,expected)
    return grouped,True,len(got),n
if __name__=="__main__":
    jobs=[(l,b,c,w,g) for l in LAY for b in BOOK for c in cases(l) for w in (60,66,107) for g in (False,True)]
    with Pool(4) as pool:
        results=pool.map(job,jobs)
    for g in (False,True):
        rows=[row for row in results if row[0]==g]
        print(g,len(rows),sum(r[1] for r in rows),sum(r[2] for r in rows),sum(r[3] for r in rows))
```
</details>

<details><summary>Полный перебор взаимного порядка трёх цен, трёх разрешений и возврата</summary>

Из tools/enot-eval выполнить python3 -I -B ../../three.py.

```python
import sys
sys.path.insert(0,".")
from itertools import permutations,product
import entry_eligibility as e
import capital as c
t=200
n=0
for group in ("aaa","aab","aba","abb","abc"):
    stream=tuple(sorted(set(group)))
    feed=(0,1,2)
    observed=set()
    for order in permutations((*feed,*stream,"decision")):
        if tuple(x for x in order if type(x) is int)!=feed:continue
        observed.add(frozenset(order[:order.index("decision")]))
    for a,b,d,r in product(feed,repeat=4):
        req={3:dict(proof_index=r,proof_ms=t,at_ms=100)}
        gates=(a,b,d)
        permissions={k:dict(permission_ms=t,permission_index=g) for k,g in enumerate(gates)}
        receipts=dict.fromkeys(range(3),t)
        credits={k:c.Exit(k,t,50,1) for k in receipts}
        opts,=e._choices([t],req,{3},credits,permissions,receipts,dict(enumerate(group)))
        actual={(idx is not None and idx>=r,tuple(sorted(keys))) for idx,keys in opts}
        expected={(r in visible,tuple(k for k,g in enumerate(gates) if g in visible and group[k] in visible))
                  for visible in observed}
        assert actual==expected,(group,gates,r,actual,expected)
        n+=1
print(n,"complete joint cuts: three sales and one refusal")
```
</details>
