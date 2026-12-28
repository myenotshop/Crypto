# HQ-RISK01-JOINT-CASH-ORDER · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №244](https://github.com/myenotshop/Crypto/pull/244) `87a81af241cc877f0721d6bb25cc8f2920f2c192` · код [9996bd8f603640bf6c84af9ceec63dffaaed5be1](https://github.com/myenotshop/Crypto/tree/9996bd8f603640bf6c84af9ceec63dffaaed5be1/tools/enot-eval) · [критерий до опыта 18eec27656659694cb02be9a11ccb9f7696f5eba](https://github.com/myenotshop/Crypto/commit/18eec27656659694cb02be9a11ccb9f7696f5eba)

Для Стаса — если продажа и возврат резерва приходят в одну миллисекунду с третьей попыткой, на неё может быть доступно 19, 60, 68 или 109. Отчёт показывает только 60 и 109, поэтому виртуальный вход по нему засчитывать нельзя. Проверено на учебном примере.

## Ответ

**Комбинация достижима** в полном проходе `listing_radar`, на штатном счёте 101 и трёх разных минутах M1.

- Раздельные источники дают до четырёх остатков. Одно общее сообщение оставляет два: 19 или 109.
- `entry_round` не ошибается, а отказывает: `possible_sale_before_or_at_decision`, вариантов нет.
- `shared` и `separate` одинаковы и считают B отклонённой с самого начала. Они помечены `retrospective`, но статус отчёта `complete`.

## Пример

A и B покупаются по 40, A продаётся по 50, комиссия 1 на сторону. Время в мс от конца первой минуты.

| Время | Событие | Свободно |
|---:|---|---:|
| 1500 | D1, покупка A, списано 41 | 60 |
| 61500 | Q1, срок продажи A | 60 |
| 61700 | D2, попытка B, отложен 41. С этого момента B запрещена | 19 |
| **120600** | **R, получена цена продажи A, +49** | ? |
| **120600** | **G, получено доказательство запрета B, +41, комиссия 0** | ? |
| **120600** | **D3, попытка C** | ? |

В вариантах с общим сообщением D2 = 60700. Цена A тогда получена раньше, в 61700, а продажу задерживает разрешение из ленты.

## Достижимые остатки перед C

C стоит 56, 61 или 91 вместе с комиссией. ✓ вход, – пропуск.

| Что успело прийти | Свободно | 56 | 61 | 91 |
|---|---:|:-:|:-:|:-:|
| Ничего | 19 | – | – | – |
| Только возврат | 60 | ✓ | – | – |
| Только продажа | 68 | ✓ | ✓ | – |
| Оба | 109 | ✓ | ✓ | ✓ |

Итог после всех закрытий: 109 и комиссии 2 при пропуске C, 97 и комиссии 4 при входе.

| Источник, всё получено в D3 | Допустимо | Отчёт |
|---|---|---|
| Цена и лента отдельно, D2 > Q1 | 19, 60, 68, 109 | 60, 109 |
| Одно сообщение ленты подтверждает оба | **19, 109** | 60, 109 |
| Лента: сначала запрет, потом разрешение | 19, 60, 109 | 60, 109 |
| Лента: сначала разрешение, потом запрет, D2 > Q1 | 19, 68, 109 | 60, 109 |
| Одно сообщение, и цена тоже в D3 | 19, 60, 109 | 60, 109 |
| D2 = Q1, одно сообщение | 19, 109 | 60, 109 |

В случае одного сообщения остатка 60 не бывает, но отчёт по нему покупает C за 56.

## Почему общий источник сужает набор

Отметка полноты на поздний момент подтверждает и всё более раннее. Поэтому порядок двух доказательств задают моменты событий.

- **D2 ≤ Q1:** запрет B доказан не позже продажи A. Остаток 68 недостижим при любом времени цены.
- **D2 > Q1:** разрешение A доказано не позже запрета B. Если продажу задерживает разрешение, недостижим 60. Если цена, возможны все четыре.

Правило проверено перебором всех порядков до шести сообщений через штатные `_read` и `verdict`, для D2 − Q1 = −800, 0 и 200 мс. Обратного порядка не нашлось.

Исключение по коду — делистинг B, он доказан сразу, без отметки. В этом примере проход его не принимает: сообщение после третьего снимка даёт `Unverified listing coverage`.

## Контроль со сдвигом

Раздельные источники, D2 > Q1, сдвиг от D3 в мс.

| Цена | Запрет | Допустимо | Отчёт | `entry_round` |
|---:|---:|---|---|---|
| −1 | −1 | 109 | 109 | отказ, хотя порядок однозначен |
| −1 | 0 | 68, 109 | 109 | отказ |
| **−1** | **+1** | **68** | **109** | отказ |
| 0 | −1 | 60, 109 | 60, 109 | отказ |
| 0 | +1 | 19, 68 | 60, 109 | отказ |
| +1 | −1 | 60 | 60 | совпал |
| +1 | 0 | 19, 60 | 60 | совпал |
| +1 | +1 | 19 | 60 | совпал |

- В выделенной строке совпадения времён нет. Отчёт всё равно покупает C за 91 при доступных 68: итог 97 вместо 109.
- Общее сообщение на 1 мс раньше даёт 109, на 1 мс позже 19. Отчёт показывает 109 и 60.
- Если B разрешена, возврата нет. Отчёт совпал с расчётом: 19 и 68.

## Чего не хватает коду

1. **Порядок сообщений теряется для продажи.** `exit_eligibility.decisions` берёт из `_proof` только время и отбрасывает номер сообщения. По одному отчёту нельзя отличить одно сообщение от двух в ту же миллисекунду.
2. **У цены нет места в общем порядке.** Есть только `received_ms`. При равенстве с лентой нужны оба порядка.
3. **`reservations` не зачисляет продажи.** Он отказывает и там, где продажа пришла строго раньше D3.

## Предлагаю

Код не менялся, решение за владельцем блока.

1. Сохранять номер подтверждающего сообщения и для продажи.
2. На каждой попытке перебирать одну границу в ленте, общую для запрета и разрешения, и отдельно «цена до или после». Продажу зачислять, когда есть и цена, и разрешение.
3. Не перемножать «продажа да/нет» на «возврат да/нет»: появятся невозможные 60 и 68.
4. До этого сохранить нынешний отказ. Вход C не засчитывать по `shared` и `separate`.

Приёмка: шесть строк источников и восемь строк сдвига.

## Проверки и ограничения

- 58 полных проходов `before → freeze → release_next → compare`. Два запуска дали одинаковый вывод. У трёх ролей решения, итоги и комиссии одинаковы.
- Свободная сумма перед C посчитана отдельным кодом по самим сообщениям. В 15 проходах, где `entry_round` дал варианты, они совпали. Набор решений отчёта отличался в 14 из 58.
- Штатные тесты: прошли 64 в восьми модулях, `test_overlapping_rounds`, `test_credit_clock`, `test_entry_eligibility`, `test_exit_eligibility`, `test_entry_reserve`, `test_listing_radar`, `test_capital`, `test_joint_capacity`. Полный набор не запускался.
- Критерий написан после чтения кода, не вслепую. Все шесть ожиданий подтвердились.
- Поздние доказательства возможны только при большом сроке ожидания выхода: здесь `exit_wait_ms` = 65000, нужно не меньше 59100. При штатных в тестах 5000 общее сообщение в D3 было бы просрочено. Случай раздельных источников от этого срока не зависит, разрешение там приходит в 61600.
- Один проход сделан без проверки выхода (`exit_wait_ms=None`), тогда продажу определяет только цена. При D2 < Q1 допустимы все четыре остатка, правило о 68 там не действует.
- Одна позиция на снимок. Несколько продаж сразу, частичные продажи, запрет самой C и кривая капитала не проверялись.
- Только синтетика. Частоту таких совпадений на рынке опыт не измеряет.
- Файлы проекта не менялись. Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 ab56d9d6b5f3ed21684577a17f9b1eeb83f98f5b2445890504cd026c349f254a</summary>

Сохранить как `joint.py`. Запуск из `tools/enot-eval` указанной версии, рядом нужна `tools/brain02`: `python3 -I -B /путь/joint.py`. Python 3.13.18, около 7 секунд на 4 ядрах. Часы в выводе: цена, разрешение, запрет, относительно D3.

~~~python
"""Sale of A and refusal of B both reach the third attempt C. Synthetic only."""
import sys
from collections import Counter
from itertools import permutations
from multiprocessing import Pool
from dataclasses import replace as rep
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, ".")
import entry_eligibility as entry, listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C = "AAA#1", "BBB#1", "CCC#1"
D1, Q1, D3 = 1500, 61500, 120600          # relative to T, the end of minute 1
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
stop = lambda d2, got: change(1, "stop", B, T+d2, T+got)

def feed_of(special, d2, deny, wait):
    n = int(deny)
    base = [mark(1000, 0, 1000), mark(D1, 0, D1+100), mark(d2-500, 0, d2-500)]
    tail = [mark(D3, n, D3+700)]
    if wait is not None:
        tail.append(mark(D3+60000, n, D3+60100))
    return sorted(base+special+tail, key=lambda r: r["got_ms"])       # stable

def run(special, price_ms, d2=60700, want=90, deny=True, wait=65000):
    feed = feed_of(special, d2, deny, wait)
    ds, cost = (D1, d2, D3), (40, 40, want)
    sell = (50, 45, want-10)
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+ds[i-1], T+d-500, T+d,
                         T+d+(59999 if i < 2 else 5000), rep(RULE, end_ms=T+60000*i))
               for i, d in enumerate(ds))
    plan = lr.Plan("joint", SOURCE, U, ms, True, exit_wait_ms=wait)
    key = lr.pin(plan)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, m in enumerate(ms):
            names, heads[m.snapshot] = lr.before(plan, key, m.snapshot,
                                                 [r for r in feed if r["got_ms"] <= m.at_ms])
            end, tape = m.rule.end_ms, []
            for s in names:
                tape += [trade(1+i, end-1, 1, 100 if s == U[i] else 80, end, rule=m.rule, symbol=s),
                         count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            assert pick["candidates"] == [U[i]]
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"],
                        source="synthetic-radar", rejected=pick["rejected"],
                        candidates=[dict(symbol=U[i], reason="volume", inputs=dict(
                            price=now(cost[i], m.at_ms), oi=now(900, m.at_ms)))])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try:
                db.add(roster); db.add(snap); head = db.export(path)
            finally:
                db.close()
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms,
                              dict.fromkeys(ROLES, "test"),
                              [dict(now(cost[i], m.at_ms), symbol=U[i])], needs=["oi"])
            for role in ROLES:
                trial.run(root/f"ideas-{i}", pin, role,
                          lambda _: {U[i]: decision("now", m.decision_ms, cost[i])})
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids.append((m.snapshot, U[i], U[i]))
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for i, m in enumerate(ms):
            q = m.decision_ms+60000
            fact = dict(snapshot=m.snapshot, through_ms=q, prices={U[i]: sell[i]},
                        received_ms={U[i]: T+price_ms if i == 0 else q+200})
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        return feed, lr.compare(plan, key, src, scans, rc, done)

def causal(feed, price_ms, d2, want, wait=65000):
    """Own ledger. Feed order is kept, the price may land anywhere on a tie."""
    def known(prefix, t):
        need = [r["last"] for r in prefix if r["kind"] == "mark" and r["through_ms"] >= T+t]
        seen = {r["seq"] for r in prefix if r["kind"] != "mark"}
        return bool(need) and set(range(1, min(need)+1)) <= seen
    lo = sum(r["got_ms"] < T+D3 for r in feed); hi = sum(r["got_ms"] <= T+D3 for r in feed)
    out = {}
    for k in range(lo, hi+1):
        for paid in {price_ms < D3, price_ms <= D3}:
            head = feed[:k]
            sale = paid and (wait is None or known(head, Q1))
            back = known(head, d2) and any(r["kind"] == "stop" for r in head)
            free = 101-41-41+49*sale+41*back
            out[free] = buy = "enter" if free >= want+1 else "skip"
    deny = any(r["kind"] == "stop" for r in feed)
    # Everything settles in the end: A +8, B 0 or +3, C -12 if bought.
    return {f: (a, 101+8+(0 if deny else 3)-12*(a == "enter"),
                2+2*(not deny)+2*(a == "enter")) for f, a in sorted(out.items())}

def shown(r):
    out = {}
    for mode in ("shared", "separate"):
        for path in r[mode]:
            for a in path["accounts"]:
                x, = [v for v in a["ledger"] if v["key"][1] == C and v["action"] != "exit"]
                out.setdefault(mode, {})[x["before"]] = (x["action"], a["cash"], a["fees"])
    assert out["shared"] == out["separate"]
    return dict(sorted(out["shared"].items()))

def rounds(r):
    e = r["entry_round"]
    if not e["variants"]:
        return e["status"]
    return e["status"], sorted({(x["free_before"], x["action"]) for v in e["variants"]
            for a in v["accounts"].values() for x in a["decisions"] if x["key"][1] == C})

E_, L_ = 60700, 61700                      # B before or after the sale is due
one = lambda d2, w, g: [stop(d2, g), mark(w, 1, g)]
early = mark(Q1, 0, Q1+100)                # permission for A, proved before B is tried
def cases():
    t = D3
    # name, D2, special messages, price receipt, B refused
    yield "1 separate: price | refusal", L_, [early]+one(L_, L_, t), t, True
    yield "2 one message proves both", E_, [stop(E_, t-50), mark(Q1, 1, t)], Q1+200, True
    yield "2a same, stop also at D3", E_, one(E_, Q1, t), Q1+200, True
    yield "3 feed: refusal, permission", E_, one(E_, E_, t)+[mark(Q1, 1, t)], Q1+200, True
    yield "4 feed: permission, refusal", L_, [mark(Q1, 0, t)]+one(L_, L_, t), Q1+200, True
    yield "5 one message and price tie", E_, one(E_, Q1, t), t, True
    yield "6 D2=Q1, one message", Q1, one(Q1, Q1, t), Q1+200, True
    yield "7 refusal known, price tie", E_, one(E_, Q1, t-1), t, True
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            if a or b:
                yield f"shift price {a:+} refusal {b:+}", L_, [early]+one(L_, L_, t+b), t+a, True
    for b in (-1, 1):
        yield f"shift one message {b:+}", E_, one(E_, Q1, t+b), Q1+200, True
    yield "B allowed, price tie", L_, [early, mark(L_, 0, t)], t, False

def job(x):
    name, d2, sp, price, deny, want, wait = x
    feed, r = run(sp, price, d2, want, deny, wait)
    at = {y["uid"]: y for y in r["attempts"]}[B]["proof_ms"]
    ck = (r.get("credit_checks") or [dict(price_ms=T+price, permission_ms=None)])[0]
    clock = [None if v is None else v-T-D3 for v in (ck["price_ms"], ck["permission_ms"], at)]
    return name, want, clock, causal(feed, price, d2, want, wait), shown(r), rounds(r), r["status"]

def proofs():
    """Every order of small feeds in one millisecond, through the project's reader."""
    seen = {}
    for d2 in (E_, Q1, L_):
        plan = lr.Plan("p", SOURCE, U, (), True, exit_wait_ms=65000)
        other = change(2, "stop", C, T+D3-1, T+D3)
        pool = [stop(d2, D3), other, mark(E_, int(d2 <= E_), D3), mark(Q1, int(d2 <= Q1), D3),
                mark(L_, 1, D3), mark(D3, 2, D3)]
        for n in range(1, 7):
            for msgs in permutations(pool, n):
                first = [None, None]
                for k in range(1, n+1):
                    ev, marks, _ = lr._read(plan, msgs[:k], T+D3)
                    for i, (u, t, close) in enumerate(((A, Q1, True), (B, d2, False))):
                        if first[i] is None and entry.verdict(U, ev, marks, u, T+t, closing=close)[0] != "unproven":
                            first[i] = k
                a, b = (x or 99 for x in first)
                if min(a, b) < 99:
                    rel = "same" if a == b else "permission first" if a < b else "refusal first"
                    seen.setdefault(d2-Q1, Counter())[rel] += 1
    return seen

if __name__ == "__main__":
    jobs = [(*c, w, 65000) for c in cases() for w in (55, 60, 90)]
    jobs.append(("no exit check, price | refusal", E_, one(E_, E_, D3), D3, True, 60, None))
    bad = 0
    with Pool() as pool:
        for name, want, clock, own, rep_, rnd, st in pool.map(job, jobs):
            acts = lambda x: sorted({v[0] for v in x.values()})
            if isinstance(rnd, tuple):         # the causal block must equal the own ledger
                assert rnd[1] == sorted((f, "reserve" if v[0] == "enter" else "skip") for f, v in own.items()), name
                rnd = "variants = own"
            assert all(rep_[f] == own[f] for f in own.keys() & rep_.keys())
            wrong = acts(own) != acts(rep_); bad += wrong
            print(name, want+1, clock, "own", {f: v[0] for f, v in own.items()}, "report",
                  {f: v[0] for f, v in rep_.items()}, st, rnd, "ACTIONS DIFFER" if wrong else "", sep=" ; ")
    print(len(jobs), "runs,", bad, "with different action sets")
    try:
        run([early, change(1, "delist", B, T+L_, T+D3), mark(L_, 1, D3)], D3, L_, 60)
    except ValueError as e:
        print("late delisting of B:", e)
    print("proof order by D2-Q1:", {k: dict(v) for k, v in proofs().items()})
~~~

</details>
