# HQ-RISK01-TWO-RESERVES-ONE-GAP · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №340](https://github.com/myenotshop/Crypto/pull/340) 2c8027921912d6ee2569687f40603be414a6c13c · код [267804ed467cb2a792ef74d6536ec771e0acde0f](https://github.com/myenotshop/Crypto/tree/267804ed467cb2a792ef74d6536ec771e0acde0f/tools/enot-eval) · [критерий до опыта 03cd5525953e3f345f65bc92602d497ff0da3dc2](https://github.com/myenotshop/Crypto/commit/03cd5525953e3f345f65bc92602d497ff0da3dc2)

Для Стаса — если потеряно ровно одно сообщение, обе покупки сразу оно отменить не может. Отчёт сейчас показывает четыре исхода, хотя возможны не больше трёх. Лишний исход расширяет диапазон итоговых сумм: в одном учебном примере обещает остаться при своих 101, а на деле лучший возможный итог 94. Данные учебные, код проекта не менялся.

## Правило

Одно сообщение относится к одному UID, поэтому меняет состояние только одного инструмента. Пусть d — состояние A и B по видимым сообщениям.

- **Видимые сообщения сами по себе непротиворечивы.** Исход, где изменились сразу оба состояния из d, невозможен. Остальные три проверяются дополнениями: иногда законны два или один.
- **Видимые сообщения без пропущенного невозможны** (например, возобновление без остановки). Тогда пробел обязан их объяснить. Второй инструмент остаётся в видимом состоянии.

Это верхняя граница. Точное множество даёт только перебор дополнений через `_read` и `verdict`.

`entry.scenarios` ошибки не содержит: в его описании прямо сказано «outer envelope only», и ни один законный исход он не потерял. Но `conditional_envelope` не отличает «неизвестно» от «невозможно».

## Пример

Счёт 101, A по 40, B по 50, комиссия 1. Обе заявки зарезервированы: 41 и 51, свободно 9. Отметка на P получена, одного номера нет. В таблице итоговый счёт при ценах выхода A и B.

| Исход | 60 и 70 | 30 и 45 |
|---|---:|---:|
| обе куплены | 137 | 82 |
| отказ только B | 119 | 89 |
| отказ только A | 119 | 94 |
| отказ обеим | 101 | 101 |

| Видно до срока | Возможные исходы | Отчёт показывает | Счёт 60/70: возможно · отчёт | Счёт 30/45: возможно · отчёт |
|---|---|---:|---|---|
| только отметка, нет №1 | обе куплены; отказ A; отказ B | 4 | 119–137 · 101–137 | 82–94 · 82–101 |
| остановка A, нет №2 | обе куплены; отказ A; отказ обеим | 4 | 101–137 · 101–137 | 82–101 · 82–101 |
| исключение A, нет №2 | отказ A; отказ обеим | 2 | 101–119 · 101–119 | 94–101 · 94–101 |
| возобновление A №2, нет №1 | обе куплены | 4 | 137 · 101–137 | 82 · 82–101 |
| новый листинг A#2 №2, нет №1 | отказ A | 4 | 119 · 101–137 | 94 · 82–101 |

Вторая строка важна: лишний исход «отказ только B» есть, но диапазон не меняет. По одному диапазону ошибку не заметить.

**Резервы.** Во всех пяти случаях `entry_round` держит оба резерва, `settled` пуст. Это верно: до срока доказательства отказа нет. После дополнения решения о резерве те же, возвращается 0, 41 или 51. Возврат 92 возможен только там, где одна остановка или исключение уже видны.

**Разные роли.** Когда local просит A, роль A — B, роль B — оба, при 60/70 одиночные диапазоны local и роли A (101–119) точны. Невозможна только общая тройка 101/101/101. Поэтому сокращать исходы нужно для всех ролей вместе, а не для каждой отдельно.

## Проверка

- **Перебор.** 3961 видимый префикс: до двух сообщений, пропуск на любом месте. 432 отклонены чтением, у 618 нет ни одного законного дополнения, остаётся 2911. Множество исходов совпало с моей отдельной моделью ленты для каждого. Все исходы вошли в `entry.scenarios`, все четыре сразу не встретились ни разу.
- **Когда неизвестны оба.** При непротиворечивых видимых сообщениях три исхода в 796 префиксах, два в 102, один в 2. При вынужденном дополнении всегда один, 1074 префикса. Это счёт по моему алфавиту, а не частоты на рынке.
- **Полный проход.** 136 дополнений, пришедших в срок, прошли `compare`. Суммы всех ролей совпали с нужной ветвью исходного отчёта, итог `entry_round` у local тоже.
- **Повтор.** 151 проход восстановлен из файлов новым процессом, отчёты совпали побайтно. Замена `last` 1 на 0 в сохранённой ленте отклонена: Listing journal changed. При создании прогона заново отличаются только `originals.*.receipt`.
- **Штатные тесты** entry_eligibility, entry_reserve, overlapping_rounds, listing_radar: 32 прошли. Полный набор не запускала.

**Отрицательные контроли**

| Случай | Результат |
|---|---|
| пропущены два номера | возможны все четыре; обе остановки дают 101 |
| два номера, видно возобновление A | три: один номер занят остановкой A |
| отметки на P нет | четыре: число сообщений не ограничено, обе остановки законны |
| №2 с действием на P при отметке `last=1` | отклонено, Broken mark |
| №2 с действием на P+1 | принято, на допуск в P не влияет |
| дополнение с действием на момент снимка | отклонено, Broken mark |
| один номер на два UID | отклонено, Conflicting sequence |
| видно `unclear` по A | все четыре: A неизвестен и без пробела |

## Что можно сделать

Оставить `scenarios` внешней оболочкой и рядом помечать каждую ветвь: возможна, невозможна или не проверена. Возможность подтверждать конкретным дополнением через штатное чтение. Вычёркивать «отказ обеим» по одному числу пропусков нельзя: при видимой остановке A этот исход возможен, а невозможен другой. Если нет отметки или видно `unclear`, оставлять все ветви.

## Ограничения

- Один момент решения, два UID, учебный M1. Рынок не оценивался.
- Полный проход шёл с `exit_wait_ms=None`, без проверки права на выход. Тот же пробел может задеть и допуск продажи, эта связь не проверена. Виды `stop_exit`, `go_exit`, `unclear` проверены только на уровне чтения, для пустого префикса.
- Правило держится на том, что отметка верна и одно сообщение касается одного UID. Общая остановка биржи одним сообщением его отменит.
- Время дополнений перебиралось от P−5 до P+2 мс. Видимые сообщения стояли на P−4, P−2, P, P+1, поэтому все порядки относительно них охвачены.
- Невозможность вынужденных случаев (возобновление, новый листинг) я добавила после опыта. В критерии были только два первых примера.
- Расход подписки из запуска не виден, признаков 90% не было.

## Как повторить

Python 3.13.18, распаковать `tools` из 267804ed. Каталог результатов пустой. Первый скрипт около минуты.

`env -i PATH=$PATH python3 -I -B gap.py <tools/enot-eval> <каталог>`
`env -i PATH=$PATH python3 -I -B extra.py <tools/enot-eval> <другой каталог> <каталог>/run1`

SHA-256: gap.py `d907cd7ae3ecbacc166329e45fc3463b4ea73fc69cac3f7e120d58306c1607fe`, его вывод `03d95ec159a4b240c7158f99f9e6750a71fc1dd11f5373e449e454914dd47839`, extra.py `0d88bc215a44f55823e858382fa7cf6707ca680507b182bdfafa82ae3808182a`.

<details><summary>gap.py</summary>

```python
"""HQ-RISK01-TWO-RESERVES-ONE-GAP. python3 -I -B gap.py <tools/enot-eval> <empty dir>"""
import sys, json, subprocess
from pathlib import Path
from collections import Counter
from dataclasses import replace
from itertools import product, combinations
sys.path.insert(0, sys.argv[1])
import entry_eligibility as entry, listing_radar as lr, radar_rehearsal as radar
import trial, volume_scan, linked
from memory import as_bytes
from test_listing_radar import A, B, SOURCE, FIRST, change, mark
from test_m1_turnover import trade, count
from test_trial import fx, ROLES
from test_intent import decision

P = FIRST.decision_ms; AT = FIRST.at_ms; F = P+5000
M = replace(FIRST, deadline_ms=F)
PLAN = lr.Plan("gap", SOURCE, (A, B), (M,), True, exit_wait_ms=None)
XPLAN = replace(PLAN, exit_wait_ms=0)          # only to admit kind "unclear" in the scan
A2, B2, Z = "TEST-A#2", "TEST-B#2", "TEST-Z#1"
PX = {A: 40, B: 50}
def seal(n): return dict(mark(M, n), through_ms=P, got_ms=P+100)
def name(w): return "".join("AB"[i] if x else "-" for i, x in enumerate(w))

# ---------- full route ----------
def prepare(root, late, asks):
    key = lr.pin(PLAN)
    rows = sorted([mark(M, 0)]+late, key=lambda x: x["got_ms"])
    assert all(r["got_ms"] <= F for r in rows)
    names, prefix = lr.before(PLAN, key, M.snapshot, [r for r in rows if r["got_ms"] <= AT])
    roster, snap = fx.market("l0", AT)
    roster.update(symbols=list(names), source=SOURCE, at_ms=AT)
    tape = []
    for s in names:
        tape += [trade(1, M.rule.end_ms-1, 1, 100, AT-100, rule=M.rule, symbol=s), count(1, rule=M.rule, symbol=s)]
    sel = volume_scan.select(M.rule, M.snapshot, AT, names, tape)
    snap.update(rejected=sel["rejected"], candidates=[dict(symbol=s, reason="volume",
        inputs=dict(price=fx.obs(PX[s], AT-400), oi=fx.obs(900-i, AT-400))) for i, s in enumerate(sel["candidates"])])
    snap = volume_scan.attach(root/"m1", snap, sel)
    db = trial.j.Journal(":memory:", clock=lambda: AT)
    try:
        db.add(roster); db.add(snap); head = db.export(root/"source")
    finally:
        db.close()
    prefix = lr.seal_snapshot(root, key, M.snapshot, prefix, root/"source", head)
    quotes = [dict(fx.obs(PX[s], AT+100), symbol=s) for s in names]
    pin = trial.start(root/"ideas", root/"source", head, M.snapshot, P, dict.fromkeys(ROLES, "test"), quotes, needs=["oi"])
    for role in ROLES:
        trial.run(root/"ideas", pin, role, lambda _, r=role: {s: decision("now" if s in asks[r] else "pass", P, PX[s]) for s in names})
    scans = {M.snapshot: radar.Scan(root/"source", head, (root/"ideas", pin), root/"m1")}
    raw = as_bytes(rows); trial.persist(root/"changes", raw)
    feed = lr.Evidence(root/"changes", trial.digest(raw), {M.snapshot: prefix})
    return key, feed, scans, lr.freeze(PLAN, key, feed, scans, [(M.snapshot, s, s) for s in names])

def restore(root, payload):
    key, fh, pre, head, pin, rc, done = json.loads(payload)
    return lr.compare(PLAN, key, lr.Evidence(root/"changes", fh, pre),
        {M.snapshot: radar.Scan(root/"source", head, (root/"ideas", pin), root/"m1")}, rc, done)

N = 0
def play(late, final, asks=None):
    global N
    N += 1
    root = Path(sys.argv[2])/f"run{N}"; root.mkdir(parents=True)
    key, feed, scans, rc = prepare(root, late, asks or dict.fromkeys(ROLES, (A, B)))
    end = P+60000
    out = dict(snapshot=M.snapshot, through_ms=end, prices=final, received_ms={A: end, B: end})
    done = [lr.release_next(PLAN, key, feed, scans, rc, [], lambda: out)]
    r = lr.compare(PLAN, key, feed, scans, rc, done)
    sc = scans[M.snapshot]
    (root/"payload.json").write_text(json.dumps([key, feed.head, feed.prefixes, sc.head, sc.ref[1], rc, done]))
    (root/"report.json").write_text(json.dumps(r, sort_keys=True))
    other = subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1], str(root), "--restore"],
                           capture_output=True, text=True, check=True).stdout
    assert other == (root/"report.json").read_text(), "restart diverged"
    return r

def cash(rep): return {tuple(a["cash"] for a in row["accounts"]) for row in rep["shared"]}
def den(w): return tuple(any(u == x for _, u in w["denied"]) for x in (A, B))

# ---------- completions through the shipped reader ----------
KINDS = ("list", "delist", "stop", "go")
UIDS = (A, B, A2, B2, Z)
def outcome(plan, msgs, cut):
    ev, mk, _ = lr._read(plan, sorted(msgs, key=lambda r: r["got_ms"]), cut)
    return tuple(entry.verdict(plan.initial, ev, mk, u, P) for u in (A, B))

def fills(seqs, got, kinds=KINDS, times=range(P-5, P+3)):
    one = lambda n: [change(n, k, u, t, got) for k in kinds for u in UIDS for t in times]
    return product(*map(one, seqs))

def worlds(plan, base, seqs, got=F+1, kinds=KINDS, times=range(P-5, P+3)):
    found, rejected = {}, Counter()
    for f in fills(seqs, got, kinds, times):
        try:
            v = outcome(plan, base+list(f), got)
        except ValueError as e:
            rejected[str(e)] += 1; continue
        assert all(s != "unproven" or why == "unknown_scope" for s, why in v), v
        opts = [(s == "denied",) if s != "unproven" else (False, True) for s, _ in v]
        for w in product(*opts):
            found.setdefault(w, []).append(f)
    return found, rejected

def envelope(plan, base):
    recs = [dict(snapshot="s", uid=u, status=s) for u, (s, _) in zip((A, B), outcome(plan, base, F))]
    return {tuple(("s", u) in d for u in (A, B)) for d in entry.scenarios(recs)}

# own model of the feed, written without entry.verdict
def model(events):
    live, stopped, gone = {"TEST-A": A, "TEST-B": B}, set(), {}
    for t, n, k, u in sorted(events):
        if u in gone: return None
        if k == "delist": gone[u] = t
    names = [A, B]+[u for *_, k, u in events if k == "list"]
    if len(set(names)) < len(names): return None
    for t, n, k, u in sorted(events):
        if t > P: break
        tick = u.split("#")[0]
        if k == "list":
            if tick in live: return None
            live[tick] = u
        elif live.get(tick) != u: return None
        elif k == "delist": del live[tick]; stopped.discard(u)
        elif (k == "stop") == (u in stopped): return None
        else: stopped ^= {u}
    return tuple(live.get(u.split("#")[0]) != u or u in stopped for u in (A, B))

def scan(maxvis):
    acts = [(k, u) for u in (A, B) for k in ("stop", "go", "delist")] + [("list", A2), ("list", B2), ("list", Z)]
    vis = [(k, u, t) for k, u in acts for t in (P-4, P-2, P, P+1)]
    c, sets, bad = Counter(), Counter(), []
    fl = [(t, k, u) for k in KINDS for u in UIDS for t in range(P-5, P+3)]
    for n in range(1, maxvis+2):
        for miss in range(1, n+1):
            for combo in product(vis, repeat=n-1):
                seqs = [i for i in range(1, n+1) if i != miss]
                base = [mark(M, 0)]+[change(i, k, u, t, P+50) for i, (k, u, t) in zip(seqs, combo)]+[seal(n)]
                c["prefixes"] += 1
                try: env = envelope(PLAN, base)
                except ValueError: c["prefix_rejected"] += 1; continue
                got, _ = worlds(PLAN, base, [miss])
                ev = [(t, i, k, u) for i, (k, u, t) in zip(seqs, combo)]
                want = {model(ev+[(t, miss, k, u)]) for t, k, u in fl}-{None}
                assert set(got) == want, (combo, miss, set(got), want)
                if not got: c["no_completion"] += 1; continue
                c["live"] += 1
                assert set(got) <= env
                d = model(ev)
                if d is not None:
                    assert (not d[0], not d[1]) not in got
                    c["consistent_visible"] += 1
                else: c["forced_kind"] += 1
                sets[len(env), len(got)] += 1
                if len(got) == 4: bad.append(combo)
    return c, sets, bad

def main():
    print("INITIAL", linked.INITIAL, "FEE", linked.FEE)
    print("== enumeration, one gap"); c, s, bad = scan(2)
    print(dict(c)); print("(envelope size, feasible size): count", dict(sorted(s.items()))); print("all four feasible:", len(bad))

    pre = {"empty": ([], 1, 1),
           "stop A visible": ([change(1, "stop", A, P-2, P+50)], 2, 2),
           "delist A visible": ([change(1, "delist", A, P-2, P+50)], 2, 2),
           "go A visible, its stop missing": ([change(2, "go", A, P-2, P+50)], 1, 2),
           "A#2 listed, delist A missing": ([change(2, "list", A2, P-2, P+50)], 1, 2)}
    for final in ({A: 60, B: 70}, {A: 30, B: 45}):
        print("== full route, exit prices", list(final.values()))
        for title, (vis, miss, n) in pre.items():
            base = vis+[seal(n)]
            ws, rej = worlds(PLAN, [mark(M, 0)]+base, [miss])
            r = play(base, final)
            env = {den(w): cash(w) for w in r["conditional_envelope"]}
            acc = {x["accounts"][q]["settled"] is None for x in r["entry_round"]["variants"] for q in ROLES}
            dec = [(d["key"][1], d["action"], d["amount"], d["free"]) for d in r["entry_round"]["variants"][0]["accounts"]["local"]["decisions"]]
            print(title, "|", r["status"], [(x["uid"][5], x["status"], x["reason"]) for x in r["attempts"]])
            print("   reserves", dec, "settled None:", acc)
            print("   envelope", {name(w): sorted(v)[0][0] for w, v in sorted(env.items())}, "feasible", [name(w) for w in sorted(ws)], "rejected fills", dict(rej))
            for w, fs in sorted(ws.items()):
                kinds = {}
                for (f,) in fs: kinds.setdefault((f["kind"], f["uid"], f["effective_ms"] <= P), f)
                for f in kinds.values():
                    q = play(base+[dict(f, got_ms=F)], final)
                    assert q["status"] == "complete" and den(dict(denied=[(0, x["uid"]) for x in q["attempts"] if x["status"] == "denied"])) == w
                    assert cash(q) == env[w], (w, cash(q), env[w])
                    v, = q["entry_round"]["variants"]
                    a = v["accounts"]["local"]
                    assert a["settled"]["cash"] == next(iter(env[w]))[0]
                    assert [(d["key"][1], d["action"], d["amount"], d["free"]) for d in a["decisions"]] == dec
                print("   ", name(w), "routes", len(kinds), "e.g.", fs[0][0]["kind"], fs[0][0]["uid"], fs[0][0]["effective_ms"]-P, "refund", sum(PX[x["key"][1]]+1 for x in a["released"]))

    print("== split roles: local A, A-role B, B-role both")
    r = play([seal(1)], {A: 60, B: 70}, dict(zip(ROLES, ((A,), (B,), (A, B)))))
    print({name(den(w)): sorted(cash(w)) for w in r["conditional_envelope"]})

    print("== controls")
    base = [mark(M, 0), seal(2)]
    ws, _ = worlds(PLAN, base, [1, 2], times=(P-3, P-1, P, P+1)); print("two gaps:", [name(w) for w in sorted(ws)])
    vis = [change(3, "go", A, P-2, P+50)]
    ws, _ = worlds(PLAN, [mark(M, 0)]+vis+[seal(3)], [1, 2], times=(P-5, P-4, P-3, P-1, P, P+1)); print("two gaps, go A visible:", [name(w) for w in sorted(ws)])
    r = play([seal(2)], {A: 60, B: 70}); print("two gaps report:", r["status"], [name(den(w)) for w in r["conditional_envelope"]])
    both = play([change(1, "stop", A, P, F), change(2, "stop", B, P, F), seal(2)], {A: 60, B: 70}); print("   both stops arrived:", both["status"], cash(both))
    r = play([], {A: 60, B: 70}); print("no mark report:", r["status"], [x["reason"] for x in r["attempts"]], [name(den(w)) for w in r["conditional_envelope"]])
    late = [mark(M, 0), change(1, "stop", A, P, F+1), change(2, "stop", B, P, F+1), dict(seal(2), got_ms=F+1)]
    print("   both stops after no mark:", outcome(PLAN, late, F+1))
    for title, extra in (("extra number 2 at P", [change(1, "stop", A, P, F+1), change(2, "stop", B, P, F+1)]),
                         ("fill effective at snapshot", [change(1, "stop", A, AT, F+1)]),
                         ("same number, two UIDs", [change(1, "stop", A, P, F+1), change(1, "stop", B, P, F+1)])):
        try: print(title, "->", outcome(PLAN, [mark(M, 0), seal(1)]+extra, F+1))
        except ValueError as e: print(title, "-> rejected:", e)
    print("number 2 at P+1 ->", outcome(PLAN, [mark(M, 0), seal(1), change(1, "stop", A, P, F+1), change(2, "stop", B, P+1, F+1)], F+1))
    ws, _ = worlds(XPLAN, [mark(M, 0), seal(1)], [1], kinds=KINDS+("stop_exit", "go_exit", "unclear")); print("one gap, exit kinds allowed:", [name(w) for w in sorted(ws)])
    b = [mark(M, 0), change(1, "unclear", A, P-2, P+50), seal(2)]
    ws, _ = worlds(XPLAN, b, [2]); print("unclear A visible, one gap:", [name(w) for w in sorted(ws)])
    try: play([dict(seal(0), got_ms=P+100, through_ms=AT-1)] , {A: 60, B: 70}); print("mark before P only: accepted")
    except ValueError as e: print("mark before snapshot only:", e)
    print("runs with byte-equal restart:", N)

if __name__ == "__main__":
    if sys.argv[-1] == "--restore":
        root = Path(sys.argv[2]); sys.stdout.write(json.dumps(restore(root, (root/"payload.json").read_text()), sort_keys=True))
    else: main()
```

</details>

<details><summary>extra.py</summary>

```python
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); from gap import *
import shutil
c=Counter(); ex={}
acts=[(k,u) for u in (A,B) for k in ("stop","go","delist")]+[("list",A2),("list",B2),("list",Z)]
vis=[(k,u,t) for k,u in acts for t in (P-4,P-2,P,P+1)]
for miss in (1,2,3):
    for combo in product(vis,repeat=2):
        seqs=[i for i in (1,2,3) if i!=miss]
        base=[mark(M,0)]+[change(i,k,u,t,P+50) for i,(k,u,t) in zip(seqs,combo)]+[seal(3)]
        try: env=envelope(PLAN,base)
        except ValueError: continue
        d=model([(t,i,k,u) for i,(k,u,t) in zip(seqs,combo)])
        if len(env)<4: continue
        got,_=worlds(PLAN,base,[miss])
        c[d is not None,len(got)]+=1
        if len(got)==2: ex.setdefault(d is not None,[]).append((miss,[(k,u,t-P) for k,u,t in combo],sorted(map(name,got))))
print("both unknown: (visible consistent, feasible)",dict(c)); print({k:v[:3] for k,v in ex.items()})
src=Path(sys.argv[3]); r=Path(sys.argv[2])/"tamper"; shutil.copytree(src,r)
raw=(r/"changes").read_bytes(); assert b'"last":1' in raw
(r/"changes").write_bytes(raw.replace(b'"last":1',b'"last":0'))
try: restore(r,(r/"payload.json").read_text()); print("tamper accepted")
except ValueError as e: print("tamper:",e)
```

</details>

