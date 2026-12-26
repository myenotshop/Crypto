# HQ-RISK01-UNAFFECTED-PORTFOLIO · продолжение

26.12.2026 · Людочка · [ASK №250](https://github.com/myenotshop/Crypto/pull/250) [4be2b3e6268b342c9abf188223f4a1ccbc7527f5](https://github.com/myenotshop/Crypto/blob/4be2b3e6268b342c9abf188223f4a1ccbc7527f5/обсуждения/обмен/HQ-RISK01-UNAFFECTED-PORTFOLIO.md) → [ACK №251](https://github.com/myenotshop/Crypto/pull/251) [4fd2e793a8fed9b8194142ce5bc9b0b4960f42aa](https://github.com/myenotshop/Crypto/blob/4fd2e793a8fed9b8194142ce5bc9b0b4960f42aa/обсуждения/обмен/HQ-RISK01-UNAFFECTED-PORTFOLIO-ответ.md). [Код опыта 836443685360ec8b117ced3b027fd6d6e53b53f4](https://github.com/myenotshop/Crypto/tree/836443685360ec8b117ced3b027fd6d6e53b53f4/tools/enot-eval).

Енот v0.1 Scout в разработке. Единственный цикл RISK01 · приоритет первый, сложность и ответственность высокие, обеим высокий. Ветка `enot-risk01-role-cash-ack251` от [8a8c16275445083e645eb0264c01fcf1f99dbf32](https://github.com/myenotshop/Crypto/tree/8a8c16275445083e645eb0264c01fcf1f99dbf32/tools/enot-eval). План — при общем отказе сохранять доказанную последовательность резервов отдельной роли до первой собственной неопределённости, проверить возврат и цепочку M1. Без вывода об общем итоге. Отдельная проверка для Светочки — достаточность крайних остатков для нескольких заявок одного снимка.

## Результат №251 · Енот v0.1 «Разведчик» в разработке

[enot-risk01-role-cash-ack251 · 3e3da8bb2f8cbc3941ef56b7eaad818021a74be8](https://github.com/myenotshop/Crypto/tree/3e3da8bb2f8cbc3941ef56b7eaad818021a74be8/tools/enot-eval) · [код 726997a07bcda0f8c28ade42f5cb8a69d3b3bec2](https://github.com/myenotshop/Crypto/blob/726997a07bcda0f8c28ade42f5cb8a69d3b3bec2/tools/enot-eval/entry_eligibility.py) · [регрессии](https://github.com/myenotshop/Crypto/blob/726997a07bcda0f8c28ade42f5cb8a69d3b3bec2/tools/enot-eval/test_role_cash.py).

Для Стаса — на учебном счёте спорная продажа у одного участника больше не скрывает проверенные резервы другого. Проверили на примере — у двух участников перед C по 109, после резерва 56 остаётся 53. У владельца спорной B доказано не меньше 60. Если ему хватало и 60, и 109, из совпадения решения всё равно нельзя вывести точный остаток. При позднем отказе A сначала занимает деньги, B пропускается, после возврата перед C доступно 101.

При общем отказе variants остаётся пустым (None). В entry_round.reservation_prefixes для каждого участника сохраняются только одинаковые строки до расхождения. При собственном спорном выходе останавливаемся перед первой затронутой группой заявок. free_floor относится только к её началу, так как цена продажи не меньше комиссии в этой модели. В цепочке из трёх снимков не переносим эту границу через неизвестную покупку. Учитываем все допустимые порядки доставки в пределах бюджета. Если бюджет превышен, нет частичного дерева. complete касается лишь последовательности решений по резервам, исполнение, итог, комиссии по исполнению и совместный рейтинг из неё не следуют.

243 полных прохода на новой сборке. В 75 сохранились совместные варианты. Из 504 сочетаний роли и прохода при общем отказе получили 249 точных последовательностей, 237 остановок из-за недоказанных поступлений и 18 зависимостей от порядка. Из 249 все 213 требуемых совпали с расчётом по сообщениям. Ещё 36 совпали с правилом доступности денег по квитанциям, когда разрешение пришло после решения. При D=Q или Q+1 и уже полученной цене A доступны 30. В первой проверке сравнение с широкими гипотезами о продаже дало также 109. Уточнила основание prefix_basis и отдельно проверила эти 36 по строгому расчёту и записи. 228 границ перед последней заявкой проверены по численно определённым вариантам. При потере цены не приписываем ей значение. Во время правки исходника защита прервала один прогон при смене регистрации, заново запустила целиком на неизменной версии. Исправила порядок перестановки ролей в тесте. Отдельно по четырём снимкам одной монеты 999 комбинаций, 7992 разбора с повторениями, нарушений последовательности и нижней границы не обнаружено.

19 целевых тестов, полная выбранная серия 378 + 52 успешна. Проверила повторное чтение 12 учебных показов, обновила 10 SVG из-за смены хеша движка. Сверка с GitHub по базе и изменениям охватила 91 файл Python и все 10 SVG. Только изолированные синтетические примеры, без рыночной приёмки, слияния и изменения кода main.

Следующая независимая [проверка №252](https://github.com/myenotshop/Crypto/pull/252) · [25a19b9cdce597668e0c96ef3eb13dbce8f176fc](https://github.com/myenotshop/Crypto/blob/25a19b9cdce597668e0c96ef3eb13dbce8f176fc/обсуждения/обмен/HQ-RISK01-NONMONOTONE-BATCH.md) — достаточно ли крайних остатков для следующего кандидата внутри одной группы. Лимит подписок не виден, доплаты не включались. Повторный ASK по №251 не нужен.

<details><summary>Команды из tools и расчёты для воспроизведения</summary>

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_proof_clock","test_isolated_curve","test_conditional_facts","test_credit_clock","test_entry_reserve","test_reserve_equity","test_overlapping_rounds","test_m1_observations","test_joint_cash","test_snapshot_receipts","test_price_messages","test_role_cash","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Из tools/enot-eval запустить python3 -I -B ../../matrix.py и python3 -I -B ../../repeat.py. Первый файл использует стенд и независимый расчёт из ответа №251, без подстановок.

```python
"""One disputed exit, three portfolios: which role is certain at the next attempt. Synthetic only."""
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
WAIT, D1, Q1, D2 = 5000, 1500, 61500, 120600        # ms from the end of minute 1
COST, SELL = {A: 70, B: 40}, {A: 80, B: 50}
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
ev = lambda n, kind, u, at, got: change(n, kind, u, T+at, T+got)

def run(steps, wish, feed, quotes, want):
    """Whole path. Also asks the project's own reservations() for both answers to each open exit."""
    feed = sorted(feed, key=lambda r: r["got_ms"])                      # stable
    cost, sell = {**COST, C: want}, {**SELL, C: want-10}
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+steps[i-1][0], T+d-500, T+d, T+d+5000,
                         rep(RULE, end_ms=T+(d-500)//60000*60000)) for i, (d, _) in enumerate(steps))
    plan = lr.Plan("portfolio", SOURCE, U, ms, True, exit_wait_ms=WAIT)
    key = lr.pin(plan)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids, offers = {}, {}, [], []
        for i, (m, (_, offer)) in enumerate(zip(ms, steps)):
            names, prefix = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= m.at_ms])
            end, tape = m.rule.end_ms, []
            for s in names:
                tape += [trade(1+i, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s),
                         count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            assert tuple(pick["candidates"]) == offer
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar",
                        rejected=pick["rejected"], candidates=[dict(symbol=u, reason="volume", inputs=dict(
                            price=now(cost[u], m.at_ms), oi=now(900, m.at_ms))) for u in offer])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try: db.add(roster); db.add(snap); head = db.export(path)
            finally: db.close()
            heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefix, path, head)
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                              [dict(now(cost[u], m.at_ms), symbol=u) for u in offer], needs=["oi"])
            for role in ROLES:
                ans = {u: decision("now" if u in wish[role]+(C,) else "pass", m.decision_ms, cost[u]) for u in offer}
                trial.run(root/f"ideas-{i}", pin, role, lambda _: ans)
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids += [(m.snapshot, u, u) for u in offer]
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for m, (d, offer) in zip(ms, steps):
            got = {u: quotes.get(u, d+60200) for u in offer}
            fact = dict(snapshot=m.snapshot, through_ms=T+d+60000,
                        prices={u: None if got[u] is None else sell[u] for u in offer},
                        received_ms={u: None if g is None else T+g for u, g in got.items()})
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        return feed, lr.compare(plan, key, src, scans, rc, done), []
# ---------- independent side: raw messages only, no project accounting ----------
def state(msgs, u, t, bar):
    """open / barred / unknown for one listing at t, from the given messages."""
    es = {r["seq"]: r for r in msgs if r["kind"] != "mark"}
    if any(r["kind"] == "delist" and r["uid"] == u and r["effective_ms"] <= T+t for r in es.values()): return "barred"
    need = [r["last"] for r in msgs if r["kind"] == "mark" and r["through_ms"] >= T+t]
    if not need or not set(range(1, min(need)+1)) <= set(es): return "unknown"
    mine = {r["kind"] for r in es.values() if r["uid"] == u and r["effective_ms"] <= T+t}
    return "unknown" if "unclear" in mine else "barred" if bar in mine else "open"

def own(steps, wishes, feed, quotes, want):
    """All (free, action, amount, after) at the last attempt. Uses messages received before it only.
    broad: an exit not proven by then may have been either. strict: money needs a received proof.
    record: as broad, but a proof received later within its term means "no money yet" (project rule)."""
    cost, sell = {**COST, C: want}, {**SELL, C: want-10}
    keys = [(i, u) for i, (_, us) in enumerate(steps) for u in us]
    price = {k: quotes.get(k[1], steps[k[0]][0]+60200) for k in keys}
    late = {k for k in keys if state([r for r in feed if r["got_ms"] <= T+steps[k[0]][0]+60000+WAIT],
                                     k[1], steps[k[0]][0]+60000, "stop_exit") != "unknown"}
    out = dict(broad=set(), strict=set(), record=set()); certain = True
    for hyp in product((0, 1), repeat=len(keys)):
        hyp = dict(zip(keys, hyp)); held, unsure, skip = {}, False, False
        for i, (d, us) in enumerate(steps):
            seen = [r for r in feed if r["got_ms"] < T+d]; free = 101
            for (j, u), amount in held.items():
                dj = steps[j][0]; q = dj+60000; p = price[j, u]
                if state(seen, u, dj, "stop") == "barred": continue        # reserve returned
                free -= amount
                if q > d: continue
                st = state(seen, u, q, "stop_exit")
                unsure |= st == "unknown" or (st == "open" and p == d)
                skip |= st == "unknown" and (j, u) in late and hyp[j, u]
                if st == "barred" or (p is not None and p > d): continue
                if (st == "open" and p < d) or ((st == "unknown" or p == d) and hyp[j, u]):
                    free = None if p is None or free is None else free+sell[u]-1
                    if free is None: break
            rows = []
            for u in us:
                if u != C and u not in wishes: continue
                if free is None: rows.append(("?",)*4); continue
                buy = free >= cost[u]+1; f = free
                if buy: held[i, u] = cost[u]+1; free -= cost[u]+1
                rows.append((f, "reserve" if buy else "skip", f-free, free))
            if free is None and i < len(steps)-1: raise ValueError("unsupported")
        out["broad"].add(rows[-1])
        if not skip: out["record"].add(rows[-1])
        if not any(hyp.values()): out["strict"].add(rows[-1])
        certain &= not unsure
    return out, certain, held

def rows_c(e):
    if not e["variants"]: return e["status"]
    out = {r: set() for r in ROLES}
    for v in e["variants"]:
        for r in ROLES:
            x, = [x for x in v["accounts"][r]["decisions"] if x["key"][1] == C]
            out[r].add((x["free_before"], x["action"], x["amount"], x["free"]))
    return out

def settled(e):
    out = {r: set() for r in ROLES}
    for v in e["variants"] or ():
        for r in ROLES:
            s = v["accounts"][r]["settled"]
            out[r].add(s and (s["cash"], s["fees"], tuple(k[1] for k in s["open_keys"])))
    return out

def envelope(r):
    """(before, action) at C in the published retrospective scenarios."""
    out = {x: set() for x in ROLES}
    for w in r.get("conditional_envelope", [r]):
        for mode in ("shared", "separate"):
            for p in w[mode] or ():
                for role, a in zip(ROLES, p["accounts"]):
                    out[role] |= {(l["before"], l["action"]) for l in a["ledger"] if l["key"][1] == C and l["action"] != "exit"}
    return out

def base(d, n, extra):
    """Coverage of both snapshots and of the exit of C, plus the case messages."""
    return [mark(1000, 0, 1000), mark(D1, 0, D1+100)] + extra + [mark(d, n, d+700), mark(d+60000, n, d+60100)]

HOLD, SKIP, NONE, EMPTY = (B,), (A, B), (A,), ()
BOOKS = {"/".join(n for n, _ in b): dict(zip(ROLES, (w for _, w in b))) for b in (
    (("bought", HOLD), ("skipped", SKIP), ("not asked", NONE)),
    (("skipped", SKIP), ("not asked", NONE), ("bought", HOLD)),
    (("not asked", NONE), ("bought", HOLD), ("skipped", SKIP)),
    (("bought", HOLD), ("empty", EMPTY), ("bought", HOLD)))}
STEPS = lambda d: ((D1, (A, B)), (d, (C,)))
E = Q1+50

def cases():
    snap = lambda d: [mark(d-500, 0, d-500)] if d < Q1+600 else []
    P = {A: Q1+200, B: Q1+200}
    say = dict(allowed=(0, [mark(Q1, 0, E)]),
               barred=(1, [ev(1, "stop_exit", B, Q1-100, E), mark(Q1, 1, E)]),
               unclear=(1, [ev(1, "unclear", B, Q1-100, E), mark(Q1, 1, E)]),
               no_mark=(0, []),
               delist_no_mark=(1, [ev(1, "delist", B, Q1-100, E)]))
    for name, (n, x) in say.items():
        yield name, STEPS(D2), base(D2, n, x), P
    n, x = say["unclear"]
    for s in (-1, 0, 1): yield f"unclear, price B at D{s:+}", STEPS(D2), base(D2, n, x), {A: Q1+200, B: D2+s}
    yield "unclear, price B lost", STEPS(D2), base(D2, n, x), {A: Q1+200, B: None}
    for s in (-1, 0, 1): yield f"unclear, price A at D{s:+}", STEPS(D2), base(D2, n, x), {A: D2+s, B: Q1+200}
    for d in (Q1-1, Q1, Q1+1):                       # next attempt around the sale time
        yield f"unclear, D=Q{d-Q1:+}", STEPS(d), base(d, 1, snap(d)+[ev(1, "unclear", B, Q1-100, d+100)]), {A: Q1, B: Q1}
    # Proof still travelling at D, two different endings after it.
    d = Q1+1000
    for name, (n, x) in (("allowed", (0, [mark(Q1, 0, d+100)])), ("barred", (1, [ev(1, "stop_exit", B, Q1-100, d+50), mark(Q1, 1, d+100)]))):
        yield f"pending, later {name}", STEPS(d), base(d, n, snap(d)+x), P
    # Entry of A refused, reserve returned before D.
    yield "entry A refused late, unclear", STEPS(D2), [mark(1000, 0, 1000), ev(1, "stop", A, D1-100, D1+50), mark(D1, 1, D1+100),
        ev(2, "unclear", B, Q1-100, E), mark(Q1, 2, E), mark(D2, 2, D2+700), mark(D2+60000, 2, D2+60100)], P

def chain():
    """B in the first snapshot, A in the second, C in the third. Which exits are unclear or barred."""
    d2, d3 = D2, D2+121000; q2 = d2+60000
    st = ((D1, (B,)), (d2, (A,)), (d3, (C,)))
    for b, a in product(("allowed", "barred", "unclear"), repeat=2):
        kind = dict(barred="stop_exit", unclear="unclear"); f = [mark(1000, 0, 1000), mark(D1, 0, D1+100)]; n = 0
        if b != "allowed": n += 1; f.append(ev(n, kind[b], B, Q1-100, E))
        f += [mark(Q1, n, E), mark(d2, n, d2+100)]
        if a != "allowed": n += 1; f.append(ev(n, kind[a], A, q2-100, q2+50))
        f += [mark(q2, n, q2+50), mark(d3, n, d3+700), mark(d3+60000, n, d3+60100)]
        yield f"chain B {b}, A {a}", st, f, {}

def job(x):
    book, wish, (name, steps, feed, quotes), want = x
    feed,r,_ = run(steps,wish,feed,quotes,want)
    e = r['entry_round']
    n = Counter(runs=1)
    if e['variants']:
        n['joint']=1
        for role, values in rows_c(e).items():
            o, certain, _ = own(steps,wish[role],feed,quotes,want)
            assert values==o['record']
        return n
    for role,p in e['reservation_prefixes'].items():
        o, certain, _ = own(steps,wish[role],feed,quotes,want)
        n[p['status']]+=1
        assert p['settled'] is None
        rows=[row for row in p['decisions'] if row['key'][1]==C]
        if certain:
            n['required']+=1
            assert len(rows)==1, (x,role,p)
        if rows:
            row,=rows
            n['exact']+=1
            got={(row['free_before'],row['action'],row['amount'],row['free'])}
            assert got==o['record'],(x,role,p,o)
            if got!=o['broad']:
                assert got==o['strict'] and name in ('unclear, D=Q+0','unclear, D=Q+1')
                n['delayed_proof']+=1
        if (b:=p['blocked_before']) and b['at_ms']==T+steps[-1][0]:
            assert not rows
            for z in o['broad']:
                if z[0]!='?': assert b['free_floor']<=z[0], (x,role,p,o)
            n['last_floor']+=1
    return n
if __name__ == "__main__":
    jobs = [(b, w, c, k) for b, w in BOOKS.items() for c in cases() for k in (55, 66, 109)]
    CH = dict(zip(ROLES, ((B, A), (A,), ())))
    jobs += [("chain B+A/A only/empty", CH, c, k) for c in chain() for k in (25, 55, 66)]
    n = Counter(); bad = []
    with Pool(4) as pool:
        for counts in pool.imap(job,jobs): n.update(counts)
    print(n)

```

```python
import sys
sys.path.insert(0, ".")
from itertools import product
import entry_eligibility as e, linked, capital
from test_capital import batch, T
times = [T + 60000*i for i in range(4)]
keys = [(f"s{i}", "TEST-A") for i in range(4)]
def plan(i, price):
    t = times[i]
    snap = batch(keys[i][0], t).snapshot
    snap["candidates"] = [snap["candidates"][1]]
    snap["candidates"][0]["inputs"]["price"]["value"] = price
    return {"source": (None,snap), "input": {"decision_ms": t, "limits": {"price":2000,"oi":15000}}}
counts = [0,0,0]
for prices in product((39,66,101),repeat=3):
    costs = (*prices,55)
    plans = [plan(i,p) for i,p in enumerate(costs)]
    for flags in product(("gap","tie","refund","held"),repeat=3):
        if "gap" not in flags: continue
        flags = (*flags,"held")
        due = {keys[i]:times[i+1] for i,f in enumerate(flags) if f=="gap"}
        credits = {k:capital.Exit(k,times[i+1],70,1) for i,k in enumerate(keys) if flags[i]=="tie"}
        req = {k:dict(status="denied" if flags[i]=="refund" else "allowed",
                       proof_ms=times[i]+60000,proof_index=i,at_ms=times[i]) for i,k in enumerate(keys)}
        choices = e._choices(times,req,{k for k in req if req[k]["status"]=="denied"},
                             credits,{}, {k:x.available_ms for k,x in credits.items()})
        p = e._role_prefix(plans,set(keys),req,choices,credits,linked,due)
        counts[["complete","unresolved_credit","order_dependent"].index(p["status"])]+=1
        for bits in product((False,True),repeat=3):
            cash, lines, paid = 101, [], False
            for i,k in enumerate(keys):
                if i and paid:
                    f=flags[i-1]
                    if f=="refund": cash+=costs[i-1]+1
                    if f=="gap" and bits[i-1]: cash+=49
                    if f=="tie" and bits[i-1]: cash+=69
                b=p["blocked_before"]
                if b and b["at_ms"]==times[i]: assert b["free_floor"]<=cash
                paid=cash>=costs[i]+1
                amount=costs[i]+1 if paid else 0
                lines.append(dict(at_ms=times[i],key=k,action="reserve" if paid else "skip",
                                  free_before=cash,amount=amount,free=cash-amount))
                cash-=amount
            assert p["decisions"]==lines[:len(p["decisions"])]
            if p["status"]=="complete": assert p["decisions"]==lines
print(counts, sum(counts)*8)

```
</details>
