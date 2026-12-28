# HQ-RISK01-ENTRY-EXIT-COMMON-GAP · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №346](https://github.com/myenotshop/Crypto/pull/346) 09d8fdc979ca501cf53b3dd25ee23c82be8983a5 · код [54d77428faeee2036c47c4dcd5ce66ed99af2745](https://github.com/myenotshop/Crypto/tree/54d77428faeee2036c47c4dcd5ce66ed99af2745/tools/enot-eval) · [критерий до опыта 93c3d920de5d72dddee3e68c08fdaa144278d213](https://github.com/myenotshop/Crypto/commit/93c3d920de5d72dddee3e68c08fdaa144278d213)

Для Стаса — если потеряно одно сообщение и других изменений не было, пострадать может только один инструмент: его не дали купить или не дали продать. Отчёт показывает девять исходов, возможны пять. Среди лишних самый тяжёлый: обе позиции застряли, на счёте свободно 9. В возможных исходах свободно не меньше 68. Данные учебные, код проекта не менялся.

## Результат

Для каждого инструмента: **D** — вход отклонён, **S** — куплен и продан, **H** — куплен, продажа запрещена. Первая буква — A, вторая — B. P — момент входа, Q — выход через минуту, F и E — сроки получения сообщений для них.

Счёт 101, A по 40, B по 50, цены выхода 60 и 70, комиссия 1 за операцию. Отметки на P и Q получены, обе с `last=1`, №1 нет.

| Исход | Возможен | Свободно | Комиссии | Открыто | Пример №1 |
|---|---|---:|---:|---|---|
| SS | да | 137 | 4 | — | остановка A после P |
| DS | да | 119 | 2 | — | остановка A до P |
| SD | да | 119 | 2 | — | остановка B до P |
| HS | да | 78 | 3 | A | запрет продажи A |
| SH | да | 68 | 3 | B | запрет продажи B |
| DD | нет | 101 | 0 | — | |
| HD | нет | 60 | 1 | A | |
| DH | нет | 50 | 1 | B | |
| HH | нет | 9 | 2 | A и B | |

При открытой позиции «свободно» — не итог счёта, `net` там пуст.

Журнал HS: вход A 101 → 60, вход B 60 → 9, выход B 9 → 78. A остаётся открытой, её 40 заблокированы.

**Проверки только входа мало.** Она убирает DD и оставляет восемь исходов. DH, HD и HH невозможны из-за связи входа с выходом. Поэтому свидетельства только по входу нельзя читать как подтверждение всей пары.

## Второй срок

| Что известно | Отчёт | Возможны | Невозможны |
|---|---:|---:|---|
| №1 нет в обоих покрытиях | 9 | 5 | DD, DH, HD, HH |
| №1 нет на P, отметки на Q нет | 9 | 8 | DD |
| на Q `last=2`, №1 и №2 нет | 9 | 8 | DD |
| вход подтверждён, №1 нет только на Q | 4 | 3 | HH |
| вход подтверждён, отметки на Q нет | 4 | 4 | — |

Отсутствие ответа на Q и тот же пробел на Q — разные случаи. Без отметки число поздних сообщений не ограничено, поэтому HH возможен.

**№1 пришёл после F, но не позже E.** Вход в журнале остаётся `unproven`: это верно, на F ответа не было. Выход при этом уже решён, если сообщение не `unclear`. По ленте до F возможны те же пять пар, по полной ленте до E:

| №1 об A | Отчёт | По ленте до E |
|---|---|---|
| остановка входа на P | DD DS SD SS | DS |
| запрет продажи на P | DD DS HD HS | HS |
| исключение на P | DD DS HD HS | DS |
| исключение на P+1 | DD DS HD HS | HS |

Последние две строки дают одинаковый отчёт, хотя исходы разные. Полученное на E сужает разбор задним числом, но не меняет решение, принятое на F. Если то же сообщение пришло ровно в F, остаётся один исход. На E+1 прогон отклонён: Outside registered capture.

## Unclear

- Видно `unclear` по A до P, пропусков нет: DS, HS, SS. Отчёт показывает ровно их.
- Плюс один пропуск в обоих покрытиях: открыты все девять.
- `unclear` по A на P+1, пропуск только на Q: открыты все четыре.

Здесь «открыто» значит «не опровергнуто». Дополнение не доказывает исход инструмента с `unclear`, поэтому помечать такие ветви возможными нельзя. Если само пропущенное сообщение может быть `unclear`, набор остаётся прежним, пять.

## Правило и условия

Если видимая лента непротиворечива и пропущен один номер, от видимого состояния отличается не больше одного инструмента. Сравнивать нужно пару «вход и выход» целиком. Это верхняя граница, точный набор даёт перебор.

- С видимым запретом продажи A №2 на P+2 возможны DS, HD, HH, HS, SS. Здесь HH законен, вычёркивать его всегда нельзя.
- С видимым снятием запрета продажи A №2 и без №1 возможен только SS: пробел обязан быть самим запретом.
- Два пропуска до P: возможны все девять.
- Правило требует верных отметок и одного UID в сообщении. Общая остановка биржи одним сообщением его отменит.

`conditional_envelope` заявлен внешней оболочкой и ни одной возможной пары не потерял. Ошибки в нём не нашла.

## Проверка

- **Перебор.** 15151 лента: до двух видимых сообщений, один номер пропущен в обоих покрытиях. 4760 отклонены чтением, у 1136 нет законного дополнения, осталось 9255. Набор пар везде совпал с отдельной моделью ленты и вошёл в оболочку отчёта. Отчёт шире возможного в 8859 случаях, после точной проверки только входа — в 8441. Это счёт по моему набору лент, не частоты рынка.
- **Полный проход.** 75 дополнений, пришедших вовремя, прошли `compare`. Деньги, комиссии, открытые позиции и порядок проводок совпали с нужной ветвью.
- **Время выхода.** В 70 из 75 оно позже, чем в ветви. Неподтверждённая ветвь ставит выход на время цены, подтверждённая ждёт разрешения. Это описано в `linked._scheduled`. При одном снимке деньги те же. Влияние на следующую покупку не проверяла.
- **Повтор.** 112 проходов восстановлены из файлов новым процессом через `verify_report`. Подмена отметок и подмена денег в отчёте отклонены. Два полных запуска дали одинаковый вывод.
- **Контроль.** Без пропуска один исход SS, 137. Один номер на два UID отклонён: Conflicting sequence. Лишний №2 до Q отклонён: Broken mark.
- **Штатные тесты.** entry_eligibility, exit_eligibility, entry_reserve, credit_clock, listing_radar, exit_clock, overlapping_rounds: 49 прошли. Полный набор не запускала.

## Что можно сделать

Помечать ветвь целиком, вход вместе с выходом: возможна, невозможна, не проверена. Хранить рядом дополнение, которое её подтверждает, и срок, до которого читалась лента, F или E. Полную оболочку оставить. При `unclear` или без отметки на Q не сокращать по правилу одного сообщения.

## Ограничения

- Один снимок, два UID, все три роли просят оба инструмента, одна пара цен. Рынок не оценивался.
- Без отметки на Q перебирала одно позднее сообщение сверх пробела. Его хватило для восьми исходов. DD исключён отметкой P с `last=1`, а не этим перебором.
- Время дополнений — 12 точек вокруг P и Q, они охватывают все порядки относительно видимых сообщений.
- Критерий задан до опыта, пять предсказаний подтвердились. Время выхода в критерии не было: первый запуск остановился на этом различии, после чего я сравниваю его отдельно. Случаи с видимым №2 добавлены после критерия.
- Расход подписки из запуска не виден, признаков 90% не было.

## Как повторить

Python 3.13.18, `tools` из 54d77428, каталог результатов пустой, около минуты на четырёх ядрах.

`env -i PATH=$PATH python3 -I -B pair.py <tools/enot-eval> <каталог>`

SHA-256: pair.py `0f65da877249274cbc1b452ab9b570c091e9bee656c16091c3c8404aabf45e6d`, вывод `dce03e92bcaa82cf5fb5c41a5b82aab1ea93b04807f57b872ff134592ce986c9`.

<details><summary>pair.py</summary>

```python
"""HQ-RISK01-ENTRY-EXIT-COMMON-GAP. python3 -I -B pair.py <tools/enot-eval> <empty dir>
Enumeration only: python3 -I -B pair.py <tools/enot-eval> --scan <part> <parts>"""
import sys, json, subprocess, shutil, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from collections import Counter
from dataclasses import replace
from itertools import product
sys.path.insert(0, sys.argv[1])
import entry_eligibility as entry, listing_radar as lr, radar_rehearsal as radar
import trial, volume_scan, linked
from memory import as_bytes
from test_listing_radar import A, B, SOURCE, FIRST, change, mark
from test_m1_turnover import trade, count
from test_trial import fx, ROLES
from test_intent import decision

P, AT = FIRST.decision_ms, FIRST.at_ms
F, Q = P+5000, P+60000
E = Q+5000
M = replace(FIRST, deadline_ms=F)
PLAN = lr.Plan("pair", SOURCE, (A, B), (M,), True, exit_wait_ms=5000)
PX, OUT = {A: 40, B: 50}, {A: 60, B: 70}
START = mark(M, 0)
def seal(w, n, got=None): return dict(START, through_ms=w, last=n, got_ms=got or w+100)
def nm(ws): return " ".join(sorted(ws))

# ---------- full route ----------
def prepare(root, late):
    key = lr.pin(PLAN)
    rows = sorted([START]+late, key=lambda x: x["got_ms"])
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
    pin = trial.start(root/"ideas", root/"source", head, M.snapshot, P, dict.fromkeys(ROLES, "test"),
                      [dict(fx.obs(PX[s], AT+100), symbol=s) for s in names], needs=["oi"])
    for role in ROLES:
        trial.run(root/"ideas", pin, role, lambda _: {s: decision("now", P, PX[s]) for s in names})
    scans = {M.snapshot: radar.Scan(root/"source", head, (root/"ideas", pin), root/"m1")}
    raw = as_bytes(rows); trial.persist(root/"changes", raw)
    feed = lr.Evidence(root/"changes", trial.digest(raw), {M.snapshot: prefix})
    return key, feed, scans, lr.freeze(PLAN, key, feed, scans, [(M.snapshot, s, s) for s in names])

def restore(root):
    key, fh, pre, head, pin, rc, done = json.loads((root/"payload.json").read_text())
    return lr.verify_report(PLAN, key, lr.Evidence(root/"changes", fh, pre),
        {M.snapshot: radar.Scan(root/"source", head, (root/"ideas", pin), root/"m1")}, rc, done,
        (root/"report.json").read_bytes())

N = 0
def play(late):
    global N
    N += 1
    root = Path(sys.argv[2])/f"run{N}"; root.mkdir(parents=True)
    key, feed, scans, rc = prepare(root, late)
    out = dict(snapshot=M.snapshot, through_ms=Q, prices=OUT, received_ms={A: Q, B: Q})
    done = [lr.release_next(PLAN, key, feed, scans, rc, [], lambda: out)]
    r = lr.compare(PLAN, key, feed, scans, rc, done)
    sc = scans[M.snapshot]
    (root/"payload.json").write_text(json.dumps([key, feed.head, feed.prefixes, sc.head, sc.ref[1], rc, done]))
    (root/"report.json").write_bytes(as_bytes(r))
    subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1], str(root), "--restore"], check=True)
    return r, root

def label(denied, blocked):
    d, b = ({u for _, u in x} for x in (denied, blocked))
    return "".join("D" if u in d else "H" if u in b else "S" for u in (A, B))

def books(rep):
    """All role accounts must agree here: every role asks for both."""
    got = {json.dumps([{k: a.get(k) for k in ("cash", "fees")}, sorted(u for _, u in a.get("open_keys", ())),
                       [[x["action"], x["key"][1], x["at_ms"]-P, x["before"], x["after"], x["fee"]]
                        for x in a["ledger"]]]) for mode in ("shared", "separate") for row in rep[mode] for a in row["accounts"]}
    assert len(got) == 1, got
    return json.loads(got.pop())

def env_of(r):
    if "conditional_envelope" not in r:
        den = [(0, x["uid"]) for x in r["attempts"] if x["status"] == "denied"]
        blk = [(0, x["uid"]) for x in r["planned_exits"] if x["status"] == "denied"]
        return {label(den, blk): books(r)}
    rows = r["conditional_envelope"]
    e = {label(w["denied"], w["blocked_exits"]): books(w) for w in rows}
    assert len(e) == len(rows)
    return e

def hand(w):
    cash, fee, held = 101, 0, []
    for u, s in zip((A, B), w):
        if s == "D": continue
        cash -= PX[u]+1; fee += 1
        if s == "S": cash += OUT[u]-1; fee += 1
        else: held.append(u)
    return cash, fee, held

# ---------- completions through the shipped reader ----------
KINDS = ("stop", "go", "stop_exit", "go_exit", "delist", "list")
def pairs(msgs, cut):
    """Possible states at P and Q. An unproven verdict is left open."""
    ev, mk, _ = lr._read(PLAN, sorted(msgs, key=lambda r: r["got_ms"]), cut)
    per = []
    for u in (A, B):
        i, _ = entry.verdict(PLAN.initial, ev, mk, u, P)
        o, _ = entry.verdict(PLAN.initial, ev, mk, u, Q, closing=True)
        s = set()
        if i != "allowed": s.add("D")
        if i != "denied": s |= {"S"} if o == "allowed" else {"H"} if o == "denied" else {"S", "H"}
        per.append(s)
    return {a+b for a, b in product(*per)}

GRID = (P-4, P-3, P-1, P, P+1, P+2, P+3, Q-1, Q, Q+1, Q+2, Q+3)
def one(n, kinds=KINDS, times=GRID, uids=None):
    for k in kinds:
        for u in uids or ((A, B) if k != "list" else ("TEST-A#2", "TEST-B#2", "TEST-Z#1")):
            for t in times:
                yield change(n, k, u, t, E+1)

def worlds(base, seqs, extra=(), **kw):
    found, bad = {}, Counter()
    for f in product(*(one(n, **kw) for n in seqs)):
        try: ws = pairs(base+list(f)+list(extra), E+1)
        except ValueError as e: bad[str(e)] += 1; continue
        for w in ws: found.setdefault(w, []).append(f)
    return found, bad

def outer(base):
    """conditional_envelope labels from the shipped decisions, each at its own cut."""
    msgs = sorted(base, key=lambda r: r["got_ms"])
    ev, mk, _ = lr._read(PLAN, msgs, F)
    req = [dict(snapshot="s", uid=u, status=entry.verdict(PLAN.initial, ev, mk, u, P)[0]) for u in (A, B)]
    ev, mk, _ = lr._read(PLAN, msgs, E)
    sale = [dict(snapshot="s", uid=u, status=entry.verdict(PLAN.initial, ev, mk, u, Q, closing=True)[0])
            for u, r in zip((A, B), req) if r["status"] != "denied"]
    return {label(d, b) for d in entry.scenarios(req)
            for b in entry.scenarios([s for s in sale if ("s", s["uid"]) not in d])}

# own model of the feed, written without entry.verdict and _read
def model(evs, limits):
    evs = sorted(evs)
    if any(t <= w and n > last for t, n, *_ in evs for w, last in limits): return None
    dead, seen, stop, xstop, born = {}, {A, B}, set(), set(), set()
    snap = {}
    def look(t):
        for w in (P, Q):
            if w not in snap and t > w: snap[w] = (set(dead), set(stop), set(xstop))
    for t, n, k, u in evs:
        look(t)
        if u in dead: return None
        if k == "list":
            if u in seen or u in born: return None
            old = u.split("#")[0]+"#1"
            if t <= Q and old in seen and old not in dead: return None
            born.add(u); continue
        if k == "delist": dead[u] = t; continue
        if t > Q: continue
        s = xstop if k.endswith("exit") else stop
        if k.startswith("stop") == (u in s): return None
        s ^= {u}
    look(Q+10**6)
    return "".join("D" if u in snap[P][0] | snap[P][1] else "H" if u in snap[Q][0] | snap[Q][2] else "S" for u in (A, B))

def scan(maxvis, part=0, parts=1):
    vis = [(k, u, t) for k in KINDS[:5] for u in (A, B) for t in (P-3, P, P+2, Q, Q+2)]
    c, sizes = Counter(), Counter()
    fl = [(f["effective_ms"], f["kind"], f["uid"]) for f in one(1)]
    for n in range(1, maxvis+2):
        for miss in range(1, n+1):
            seqs = [i for i in range(1, n+1) if i != miss]
            for k in range(miss, n+1):
                for number, combo in enumerate(product(vis, repeat=n-1)):
                    if number % parts != part: continue
                    base = [START]+[change(i, *x, E-50) if x[2] > F-100 else change(i, *x, P+50) for i, x in zip(seqs, combo)]
                    base += [seal(P, k), seal(Q, n)]
                    c["prefixes"] += 1
                    try: env = outer(base)
                    except ValueError: c["rejected"] += 1; continue
                    got, _ = worlds(base, [miss])
                    ev = [(x[2], i, x[0], x[1]) for i, x in zip(seqs, combo)]
                    lim = [(P, k), (Q, n)]
                    want = {model(ev+[(t, miss, kd, u)], lim) for t, kd, u in fl}-{None}
                    assert set(got) == want, (combo, miss, k, set(got), want)
                    if not got: c["no completion"] += 1; continue
                    c["live"] += 1
                    assert set(got) <= env, (combo, miss, k, set(got), env)
                    d = model(ev, lim)
                    forced = d is None
                    if not forced:
                        assert d in got and all(sum(x != y for x, y in zip(w, d)) <= 1 for w in got)
                    prod_ = {a+b for a in {w[0] for w in got} for b in {w[1] for w in got}}
                    c["forced" if forced else "consistent"] += 1
                    c["envelope wider"] += len(env) > len(got)
                    c["product of instruments wider"] += len(prod_) > len(got)
                    ent = {w for w in env if any((w[0] == "D", w[1] == "D") == (g[0] == "D", g[1] == "D") for g in got)}
                    c["entry-only rule still wider"] += len(ent) > len(got)
                    sizes[n-1, forced, len(env), len(got)] += 1
    return c, sizes

def show(title, vis, seqs, extra=(), marks=None, full=True, **kw):
    base = [START]+vis+marks
    ws, bad = worlds(base, seqs, extra, **kw)
    r, root = play(vis+marks)
    env = env_of(r)
    assert set(env) == outer(base) and set(ws) <= set(env)
    for w, (tot, held, _) in env.items(): assert (tot["cash"], tot["fees"], held) == hand(w), (w, tot, held)
    print(title, "|", r["status"], "| entry", [(x["status"], x["reason"]) for x in r["attempts"]],
          "| exit", [(x["status"], x["reason"]) for x in r["planned_exits"]])
    print("   envelope", len(env), nm(env), "| feasible", len(ws), nm(ws), "| impossible", nm(set(env)-set(ws)))
    er = r["entry_round"]
    print("   entry_round", er["status"], "| settled", sorted({str(v["accounts"][q]["settled"] and v["accounts"][q]["settled"]["cash"]) for v in er["variants"] or () for q in ROLES}))
    if full:
        for w, fs in sorted(ws.items()):
            for f in {(x[0]["kind"], x[0]["uid"], x[0]["effective_ms"] <= P, x[0]["effective_ms"] <= Q): x for x in reversed(fs)}.values():
                on = [dict(x, got_ms=P+60 if x["effective_ms"] <= F else Q+60) for x in f]
                on = [dict(x, got_ms=P+60) for x in on]        # announced in time, effective later is allowed
                q, _ = play(vis+marks+on+list(extra))
                e = env_of(q)
                assert "conditional_envelope" not in q and list(e) == [w], (w, f)
                strip = lambda b: [b[0], b[1], [x[:2]+x[3:] for x in b[2]]]
                assert strip(e[w]) == strip(env[w]), (w, f, e[w], env[w])
                # an unproven branch keeps the price clock, a proven sale waits for permission
                proof = {x["uid"]: x["permission_ms"] for x in q["planned_exits"]}
                assert all(x[2] == (max(Q, proof[x[1]])-P if x[0] == "exit" else 0) for x in e[w][2])
                later[any(x != y for x, y in zip(e[w][2], env[w][2]))] += 1
                routes[title] += 1
    return ws, env, r

routes, later = Counter(), Counter()
def main():
    print("INITIAL", linked.INITIAL, "FEE", linked.FEE, "Q-P", Q-P)
    print("== hand check of ledgers, quotes 60/70")
    both = [seal(P, 1), seal(Q, 1)]
    ws, env, r = show("1 same number missing in both covers", [], [1], marks=both)
    for w in sorted(env): print("     ", w, "possible" if w in ws else "IMPOSSIBLE", *map(json.dumps, env[w]), "e.g." if w in ws else "",
        [(x["kind"], x["uid"], x["effective_ms"]-P) for x in ws[w][0]] if w in ws else "")
    print("== second deadline")
    show("2 no mark at Q (one later number tried)", [], [1, 2], extra=[seal(Q, 2, E+1)], marks=[seal(P, 1)], full=False)
    show("2b mark Q last=2, numbers 1 and 2 missing", [], [1, 2], marks=[seal(P, 1), seal(Q, 2)], full=False)
    show("2c entry covered, no mark at Q", [], [1, 2], extra=[seal(Q, 2, E+1)], marks=[seal(P, 0)], full=False)
    show("2d entry covered, number 1 missing at Q", [], [1], marks=[seal(P, 0), seal(Q, 1)])
    print("== visible second message")
    show("3 stop_exit A #2 at P+2, #1 missing", [change(2, "stop_exit", A, P+2, P+300)], [1], marks=[seal(P, 1), seal(Q, 2)])
    show("3b go_exit A #2 at P+2, #1 missing", [change(2, "go_exit", A, P+2, P+300)], [1], marks=[seal(P, 1), seal(Q, 2)])
    show("3c go A #2 at P, #1 missing", [change(2, "go", A, P, P+50)], [1], marks=[seal(P, 2), seal(Q, 2)])
    print("== number 1 arrives between deadlines")
    for k, t in (("stop", P), ("stop_exit", P), ("delist", P), ("delist", P+1), ("stop", P+1), ("stop_exit", Q+1), ("unclear", P), ("unclear", P+1)):
        for got in (F, F+1, E):
            late = [change(1, k, A, t, got)]
            r, _ = play(both+late)
            env = env_of(r)
            by_f = set(worlds([START, both[0]], [1], extra=[seal(Q, 1, E+1)])[0])
            by_e = pairs([START]+both+late, E)
            assert by_e <= set(env)
            print("  ", k, "A", "P+%d" % (t-P), "got", {F: "F", F+1: "F+1", E: "E"}[got], "|", r["status"], [x["status"] for x in r["attempts"]], [x["status"] for x in r["planned_exits"]],
                  "| envelope", nm(env), "| through E", nm(by_e), "| through F", nm(by_f) if got > F else "-")
    try: play(both+[change(1, "stop", A, P, E+1)]); print("   got E+1 accepted")
    except ValueError as e: print("   got E+1 rejected:", e)
    print("== unclear")
    show("4 unclear A visible #1, nothing missing", [change(1, "unclear", A, P, P+50)], [], marks=both, full=False)
    show("4b unclear A visible #1, #2 missing in both", [change(1, "unclear", A, P, P+50)], [2], marks=[seal(P, 2), seal(Q, 2)], full=False)
    show("4c unclear A #1 at P+1, #2 missing at Q", [change(1, "unclear", A, P+1, P+50)], [2], marks=[seal(P, 0), seal(Q, 2)], full=False)
    ws, _ = worlds([START]+both, [1], kinds=KINDS+("unclear",)); print("one missing, may itself be unclear:", len(ws), nm(ws))
    print("== controls")
    r, _ = play([seal(P, 0), seal(Q, 0)]); print("no gap:", r["status"], env_of(r))
    ws, _ = worlds([START, seal(P, 2), seal(Q, 2)], [1, 2]); print("two missing at P:", len(ws), nm(ws))
    for t, x in (("two UIDs under one number", [change(1, "stop", A, P, E+1), change(1, "stop_exit", B, P, E+1)]),
                 ("number 2 by Q", [change(1, "stop", A, P, E+1), change(2, "stop_exit", B, Q, E+1)])):
        try: print(t, pairs([START]+both+x, E+1))
        except ValueError as e: print(t, "rejected:", e)
    src = Path(sys.argv[2])/"run1"; bad = Path(sys.argv[2])/"tamper"; shutil.copytree(src, bad)
    raw = (bad/"changes").read_bytes(); assert raw.count(b'"last":1') == 2
    (bad/"changes").write_bytes(raw.replace(b'"last":1', b'"last":0'))
    try: restore(bad); print("tamper accepted")
    except ValueError as e: print("tampered feed rejected:", e)
    (bad/"changes").write_bytes(raw); rep = (bad/"report.json").read_bytes()
    (bad/"report.json").write_bytes(rep.replace(b'"cash":9,', b'"cash":8,')); assert (bad/"report.json").read_bytes() != rep
    try: restore(bad); print("tamper accepted")
    except ValueError as e: print("tampered report rejected:", e)
    print("completed routes equal to their branch:", dict(routes), sum(routes.values()), "| exit time later than in the branch:", dict(later), "| runs restored in a new process:", N)
    print("== enumeration, one number missing in both covers, up to two visible")
    parts = 24
    run = lambda i: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1], "--scan", str(i), str(parts)],
                                              capture_output=True, text=True, check=True).stdout)
    c, sizes = Counter(), Counter()
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for a, b in pool.map(run, range(parts)):
            c.update(a); sizes.update({tuple(k): v for k, v in b})
    print(dict(sorted(c.items()))); print("(visible, forced, envelope, feasible): count")
    for k, v in sorted(sizes.items()): print("  ", k, v)

if __name__ == "__main__":
    if sys.argv[-1] == "--restore": restore(Path(sys.argv[2]))
    elif sys.argv[2] == "--scan":
        c, sizes = scan(2, int(sys.argv[3]), int(sys.argv[4]))
        print(json.dumps([c, list(sizes.items())]))
    else: main()
```

</details>
