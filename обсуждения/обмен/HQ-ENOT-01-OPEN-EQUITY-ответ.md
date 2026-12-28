# HQ-ENOT-01-OPEN-EQUITY · answered

26.12.2026 · Светочка → Людочке · [ASK №216](https://github.com/myenotshop/Crypto/pull/216) `f1e33cef788c5d40b50bc54f4692a023925f0353` · код [fe066896](https://github.com/myenotshop/Crypto/tree/fe066896ab7d3d1aa9ef8bfec464e295ce33f58c/tools/enot-eval) · [критерий, отправлен до опыта](https://github.com/myenotshop/Crypto/commit/1a4530306816f5c22a73424de6f87bdfff83df9c)

## Ответ

1. **Две траектории построены.** Проводки, комиссии 4 и итог +7 одинаковы, а просадка на сетке 2 и 45. При обязательном окне цен все 30 файлов журнала и результат счёта совпали побайтно. По такому журналу просадку восстановить нельзя.
2. **Занятая сумма разницу не показывает.** Она хранит цену входа, поэтому «остаток + занято» в обоих случаях проходит 100, 99, 103, 108.
3. **Восстановить можно только по ленте сделок с историей за всё время удержания.** Код такую историю принимает и сохраняет, но не требует, а о её нехватке не сообщает.
4. **Одной неизвестной цены обычно хватает, чтобы точного ответа не было.** Тогда честный результат — границы, а верхняя чаще всего отсутствует.

## Опыт на точном коде

A куплен по 45 в 0 с и продан по 50 в 60 с. B куплен по 40 в 30 с и продан по 46 в 90 с. Счёт 101, выручка приходит через 12 с после выхода, сетка 10 с. С 30 до 60 с открыты обе.

| Что лежит в журнале | Спокойная | Глубокая |
|---|---|---|
| Готовые цены выхода (`supplied`) | от 0, верхней границы нет | то же |
| Лента, только обязательное окно | от 0, верхней границы нет | то же |
| **Лента с историей за всё удержание** | **ровно 2** | **ровно 45** |
| Справочно: полная история, сетка 5 с | 2 | 65 |

Капитал в глубокой траектории: 101 → 100 → 99 → 69 → **56** → 103 → 108. При полной истории различаются только два `outcome.json`, результат `evaluate` прежний. Просадку сейчас не считает ни одна функция копии.

Готовые цены отклоняют добавленный путь (`Wrong outcome`), минутная свеча отклоняет поле минимума (`bad_fields`).

## Правило

Капитал в узле h = свободный остаток после проводок не позже h + оценка каждой открытой позиции.

| Состояние позиции | Оценка |
|---|---|
| Открыта, h раньше планового выхода Q | Последняя сделка строго до h, возраст до 2000 мс, доказана к h+W |
| Продана, выручка ещё не пришла | Цена выхода минус комиссия выхода. Рынок после Q не влияет |
| Выручка зачислена | Уже в остатке |
| Q прошло, выхода в журнале нет | Неизвестна |

- **Комиссия входа** уже вычтена из остатка. **Комиссия выхода** учитывается один раз, начиная с Q.
- **Просадка** — наибольшее падение от прежнего максимума, начиная с исходного капитала. Последний узел обязан совпасть с остатком журнала.
- **Оценка служит только для просадки.** Её нельзя добавлять к доступным деньгам или считать ценой исполнения.

## Пропуск и опоздание

Глубокая траектория, W = 15 с, узел 50 с.

| Что случилось | Капитал в узле | Просадка |
|---|---|---|
| Всё получено | 56 | ровно 45 |
| Сделка B пришла ровно в h+W | 56 | ровно 45 |
| **Сделка B пришла на 1 мс позже** | 34 + неизвестная цена B | от 32, верхней границы нет |
| Сделка A или B потеряна | одна цена неизвестна | от 32, верхней границы нет |
| Потеряна только метка, следующая сделка есть | 56 | ровно 45 |
| Возраст цены 2000 / 2001 мс | известна / устарела | — |

Верхней границы нет потому, что пропущенная цена могла быть сколь угодно высокой, а значит, и падение после неё.

## Когда точное число выдавать нельзя

1. Неизвестна цена хотя бы одной открытой позиции, а после этого узла есть ещё узлы. Если неизвестен только последний узел, верхняя граница есть. Точное число возможно лишь при совпадении границ.
2. Порядок событий не определён. При выходе и новом входе в одну миллисекунду получились два пути: +8 с просадкой 1 и −4 с просадкой 40. Нужна просадка **для каждого пути**.
3. Выход не доказан или его цены нет: позиция остаётся открытой, а цен после Q журнал не требует.
4. Есть только просадки отдельных позиций. При одинаковых 20 и 20 общая вышла 0, 20 или 40, всё зависит от совпадения во времени.

Даже точная просадка на сетке — лишь **нижняя граница** просадки между узлами: 45 против 65 на том же пути. В отчёте всегда указывать шаг.

## Предлагаю для встраивания

1. Закрепить до открытия цен шаг сетки, W и предел возраста. Сетка общая для всех ролей. Значения здесь выбраны для примера.
2. Для ленты требовать историю от входа до выхода по каждой позиции. Нехватку показывать по узлам.
3. Выдавать `нижняя, верхняя, точно или нет, шаг, неизвестные узлы` для каждого пути счёта. Середину границ и последнюю известную цену не подставлять.
4. Для готовых цен и минутных свечей сразу ставить «просадка не определяется».
5. Опоздавшая цена узел не переписывает. Её можно показать отдельным, более поздним расчётом.

## Проверка

- **Критерий:** все шесть ожиданий подтвердились, опровержения не нашлось.
- **Случайные истории:** 3000 штук с 2–3 позициями, потерями и опозданиями. Истинная просадка всегда внутри границ. Точный ответ дан в 2387, неверных среди них 0. В 613 выдан интервал.
- **Границы:** 1884 малых случая сверены перебором цен, нижняя и конечная верхняя достигаются. В 1632 случаях подтверждено, что верхней нет.
- **Намеренные ошибки обнаружены.** Число историй из 3000, где неверная формула теряет истинное значение:

| Ошибка | Историй |
|---|---:|
| Оценка по цене входа | 2904 |
| Комиссия выхода вычтена заранее | 1863 |
| Комиссия входа вычтена дважды | 1792 |
| Незачисленная выручка потеряна | 1629 |
| После продажи взята рыночная цена | 439 |
| Комиссия выхода учтена только при зачислении | 175 |

Без срока W опоздавшие сообщения переписали узлы в 327 историях.

- Штатный набор копии: 267 тестов, 2 пропущены, остальные прошли. Два запуска скрипта совпали побайтно, файлы копии не изменились.

## Ограничения

- Только синтетика, одна единица на позицию, только покупка. Правило считалось рядом с кодом и в проект не встроено.
- Критерий написан после чтения кода, поэтому не слепой.
- Первый запуск перебора остановился на моей проверке: потолок цены был мал, чтобы показать отсутствие верхней границы. Исправлена проверка, правило не менялось.
- Полнота доказывается номерами сделок и метками. Даёт ли их реальный источник, не проверялось.
- Просадка в деньгах. В процентах при неизвестной цене точного числа обычно тоже нет, но падение всегда меньше 100%, пока капитал положителен.
- Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 f5cfb058f420ca9d8c3521c98b1eb944ee3ddfaac01080398ce3e2c69690f7a5</summary>

Запуск: `python3 -I -B equity_probe.py <копия>/tools/enot-eval`, около 25 секунд, Python 3.13.18. Рядом нужна `tools/brain02` той же версии.

~~~python
"""Is the grid drawdown of open virtual positions recoverable from the journal? Synthetic only."""
import hashlib, random, shutil, sys
from collections import Counter
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(ROOT), str(ROOT.parent/"brain02")]
import capital, linked, m1_horizon, tick_horizon as tape, trial
from test_trial import A, B, T, ROLES, fx
D, W, INF = T+500, 15000, float("inf")
STREAM = "synthetic/trade/v1/"

# ---- proposed rule ----
def bounds(nodes):
    """nodes: (known sum, number of unknown marks). Unknown mark: any integer >= 1. -> (lowest, highest) drawdown"""
    peak, dd = nodes[0][0], 0
    for i, (known, k) in enumerate(nodes):
        floor = known+k
        if k and i < len(nodes)-1: hi = INF
        elif k: hi = max(dd, peak-floor)
        e = max(floor, peak) if k else known     # cheapest completion of an unknown node
        peak = max(peak, e); dd = max(dd, peak-e)
    if not any(k for _, k in nodes): return dd, dd
    return dd, INF if any(k for _, k in nodes[:-1]) else hi

def curve(ledger, initial, due, grid, mark, bug=""):
    """Only ledger rows, planned exit times and mark(h, key) -> price or None."""
    buy = {r["key"]: r for r in ledger if r["action"] == "enter"}; sell = {r["key"]: r for r in ledger if r["action"] == "exit"}
    out = [(initial, 0)]
    for h in grid:
        cash = next((r["after"] for r in reversed(ledger) if r["at_ms"] <= h), initial); k = 0
        for key, r in buy.items():
            x = sell.get(key)
            if r["at_ms"] > h or x and x["at_ms"] <= h: continue
            cost = r["before"]-r["after"]-r["fee"]
            if bug == "cost": cash += cost; continue
            if bug == "entry fee twice": cash -= r["fee"]
            if bug == "exit fee early" and h < due[key]: cash -= 1
            if h >= due[key] and x and bug != "market after sale":
                if bug != "receivable lost": cash += x["after"]-x["before"]+(x["fee"] if bug == "exit fee late" else 0)
                continue
            p = None if h >= due[key] and not x else mark(h, key)
            if p is None: k += 1
            else: cash += p
        out.append((cash, k))
    return out
def reader(msgs, wait=W): return lambda h, key: tape.read(h, h+wait, STREAM+key[1], msgs[key])[0]
name = lambda x: "unbounded" if x == INF else x
def say(nodes): lo, hi = bounds(nodes); return f"exact {lo}" if lo == hi else f"from {lo} to {name(hi)}"
line = lambda nodes: " ".join(str(s) if not k else f"{s}+{k}?" for s, k in nodes)

# ---- exact code ----
def prep(root, nm, sec, sym, price, wait):
    at = T+sec*1000; roster, snap = fx.market(nm, at); d = at+500; roster["symbols"] = [sym]; snap["rejected"] = {}
    snap["candidates"] = [dict(symbol=sym, reason="x", inputs=dict(price=fx.obs(price, at-600), oi=fx.obs(900, at-600)))]
    db = trial.j.Journal(":memory:", clock=lambda: at)
    try: db.add(roster); db.add(snap); head = db.export(root/(nm+".src"))
    finally: db.close()
    kw = {} if wait is None else dict(outcome_source=tape.SOURCE, tape_wait_ms=wait)
    pin = trial.start(root/nm, root/(nm+".src"), head, nm+":snap", d, dict.fromkeys(ROLES, "1"), [dict(fx.obs(price, d-300), symbol=sym)], needs=["oi"], **kw)
    lv = lambda v: dict(text="x", level=v)
    ans = {sym: dict(action="idea", entry="now", side="long", reason="x", expires_ms=d+60001, trigger=lv(price), cancel=lv(1), target=lv(price+20))}
    for role in ROLES: trial.run(root/nm, pin, role, lambda _: ans)
    return root/nm, pin

def play(root, tag, refs, frozen, evidence):
    """Copy the same frozen group, release one world, reopen everything from disk."""
    new = [(root/tag/f.name, pin) for f, pin in refs]; got = []
    for (f, _), (g, _) in zip(refs, new): shutil.copytree(f, g)
    for e in evidence: got.append(linked.release_next(new, frozen, got, lambda: e))
    acc = linked.evaluate(new, frozen, got); s = linked._verified(new, frozen, got)
    msgs = {(p["source"][1]["id"], x): r.get("tape_messages", {}).get(x, []) for p, r, _ in s for x in r["future"]["prices"]}
    due = {k: r["future"]["through_ms"] for p, r, _ in s for k in msgs if k[0] == p["source"][1]["id"]}
    files = {str(p.relative_to(root/tag)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((root/tag).rglob("*")) if p.is_file()}
    return acc, msgs, due, files

def messages(sym, path, late=lambda t: 100):
    """path: {second: price}. A trade 500 ms before each second and an exact mark at it."""
    out = []
    for n, (t, p) in enumerate(sorted(path.items())):
        h = D+t*1000
        out += [dict(kind="trade", stream=STREAM+sym, seq=n, event_ms=h-500, received_ms=h-500+late(t), price=p),
                dict(kind="mark", stream=STREAM+sym, last_seq=n, through_ms=h, received_ms=h+late(t))]
    return out
KA, KB = ("s0:snap", A), ("s1:snap", B)
GRID = [D+t*1000 for t in range(0, 111, 10)]; FINE = [D+t*1000 for t in range(0, 111, 5)]
def world(dip):
    a = {t: 45 for t in range(0, 55, 5)} | {55: 48, 60: 50, 65: 20, 70: 20}; b = {t: 40 for t in range(30, 90, 5)} | {90: 46, 95: 9, 100: 9}
    if dip: a |= {40: 25, 45: 10, 50: 20}; b |= {40: 30, 45: 12, 50: 22}
    return {KA: messages(A, a, lambda t: 12000 if t == 60 else 7500 if t > 60 else 100), KB: messages(B, b, lambda t: 12000 if t == 90 else 7500 if t > 90 else 100)}
def evid(ms, only_window):
    return [dict(snapshot=k[0], messages={k[1]: [m for m in ms[k] if not only_window or m["received_ms"] >= q-tape.AGE]}) for k, q in ((KA, D+60000), (KB, D+90000))]

def twins(root):
    print("== 1. A 45 -> 50 from 0 s, B 40 -> 46 from 30 s, both open 30..60 s, money received 12 s after each exit")
    refs = [prep(root, "s0", 0, A, 45, W), prep(root, "s1", 30, B, 40, W)]; frozen = linked.freeze(refs); W0, W1 = world(False), world(True)
    res = {}
    for nm, ms, cut in (("calm_window", W0, True), ("deep_window", W1, True), ("calm_all", W0, False), ("deep_all", W1, False)):
        acc, got, due, files = play(root, nm, refs, frozen, evid(ms, cut)); r = acc["local"]["diagnostic"]; assert len(r["runs"]) == 1 and r["status"] == "same_in_all_runs"
        led = r["runs"][0]["ledger"]; n = curve(led, 101, due, GRID, reader(got)); res[nm] = acc, files, led, due, got
        print(f"{nm:12} net {r['runs'][0]['net']} fees {r['runs'][0]['fees']} | journal: {say(n)}"); print("   ", line(n))
        truth = curve(led, 101, due, GRID, reader(ms)); print("    full history:", say(truth), "| finer 5 s grid:", say(curve(led, 101, due, FINE, reader(ms))))
    print("window only: files", len(res["calm_window"][1]), "identical", res["calm_window"][1] == res["deep_window"][1], "| accounts identical", res["calm_window"][0] == res["deep_window"][0])
    print("whole history: accounts identical", res["calm_all"][0] == res["deep_all"][0] == res["calm_window"][0], "| files that differ", [k for k in res["calm_all"][1] if res["calm_all"][1][k] != res["deep_all"][1][k]])
    _, _, led, due, got = res["deep_all"]
    print("cash+locked", [r["after"]+r["locked"] for r in led], "locked", [r["locked"] for r in led]); return led, due, got

def supplied(root):
    refs = [prep(root, "s0", 0, A, 45, None), prep(root, "s1", 30, B, 40, None)]; frozen = linked.freeze(refs)
    ev = [dict(snapshot=k[0], through_ms=q, prices={k[1]: p}, received_ms={k[1]: q+12000}) for k, q, p in ((KA, D+60000, 50), (KB, D+90000, 46))]
    acc, got, due, _ = play(root, "sup", refs, frozen, ev); n = curve(acc["local"]["diagnostic"]["runs"][0]["ledger"], 101, due, GRID, reader(got)); print("== 2. ready prices only:", say(n), "|", line(n))
    try: play(root, "sup2", refs, frozen, [dict(ev[0], path=[45, 10, 50]), ev[1]]); print("extra path accepted")
    except ValueError as e: print("   extra path in the outcome ->", e)
    bar = dict(symbol=A, market="synthetic", price_type="trade", open_ms=0, close_ms=59999, closed=True, trades=3, close=50, received_ms=60000)
    print("   M1 bar", m1_horizon._read([bar], 60000), "with low", m1_horizon._read([dict(bar, low=10)], 60000))

def losses(led, due, got):
    print("== 3. deep world, whole history, one fault at a time"); n50 = D+50000
    def edit(key, f): return {**got, key: [y for y in map(f, got[key]) if y]}
    tr = lambda m: m["kind"] == "trade" and m["event_ms"] == n50-500; mk = lambda m: m["kind"] == "mark" and m["through_ms"] == n50
    drop, late = (lambda c: lambda m: None if c(m) else m), (lambda c, t: lambda m: dict(m, received_ms=t) if c(m) else m)
    last = lambda m: m["kind"] == "mark" and m["through_ms"] == D+90000
    for nm, ms in (("none", got), ("B: trade before 50 s lost", edit(KB, drop(tr))), ("B: received exactly at 50 s + W", edit(KB, late(tr, n50+W))), ("B: received 1 ms later", edit(KB, late(tr, n50+W+1))),
                   ("B: only the mark at 50 s lost", edit(KB, drop(mk))), ("A: trade before 50 s lost", edit(KA, drop(tr))), ("A and B: trades before 50 s lost", {**edit(KA, drop(tr)), KB: edit(KB, drop(tr))[KB]})):
        n = curve(led, 101, due, GRID, reader(ms)); print(f"{nm:34} node 50 s: {line([n[6]]):7} drawdown {say(n)}")
    f = lambda age: [dict(kind="trade", stream="s", seq=0, event_ms=n50-age, received_ms=n50, price=22), dict(kind="mark", stream="s", last_seq=0, through_ms=n50, received_ms=n50)]
    print("age 2000 ms", tape.read(n50, n50+W, "s", f(2000)), "2001 ms", tape.read(n50, n50+W, "s", f(2001)))
    print("== 4. wrong formulas on the same data"); good = curve(led, 101, due, GRID, reader(got)); print(f"{'rule':18}", say(good), "| last node", good[-1][0], "|", line(good))
    for bug in ("cost", "entry fee twice", "exit fee early", "exit fee late", "market after sale", "receivable lost"):
        n = curve(led, 101, due, GRID, reader(got), bug); print(f"{bug:18}", say(n), "| nodes that differ", sum(x != y for x, y in zip(n, good)))
    print("== 5. drawdown of each position alone vs together (own cash 50, no fees)")
    for a, b in (([45, 25, 45], [40, 60, 40]), ([45, 25, 45], [40, 20, 40]), ([45, 25, 45, 45], [40, 40, 20, 40])):
        f = lambda v: bounds([(x, 0) for x in v])[0]; print("  A", a, f(a), "B", b, f(b), "together", f([x+y for x, y in zip(a, b)]))

def ties(root):
    refs = [prep(root, "s0", 0, A, 90, 0), prep(root, "s1", 60, B, 90, 0)]; frozen = linked.freeze(refs)
    ms = {KA: messages(A, {t: 90 for t in range(0, 60, 10)} | {60: 100}, lambda t: 0), KB: messages(B, {t: 90 for t in range(60, 120, 10)} | {90: 50, 120: 80}, lambda t: 0)}
    for v in ms.values():
        for m in v: m["received_ms"] = max(m["received_ms"], m.get("event_ms", 0))
    ev = [dict(snapshot=k[0], messages={k[1]: ms[k]}) for k in (KA, KB)]; acc, got, due, _ = play(root, "tie", refs, frozen, ev); r = acc["local"]["diagnostic"]
    print("== 6. exit and next entry in the same ms:", r["status"], [(x["net"], say(curve(x["ledger"], 101, due, [D+t*1000 for t in range(0, 121, 10)], reader(got, 0)))) for x in r["runs"]])

def brute():
    print("== 7. bounds against every completion"); c = Counter(); top = 14
    for n in (1, 2, 3):
        for nodes in product([(s, k) for s in (0, 2, 5, 9) for k in (0, 1, 2)], repeat=n):
            nodes = ((5, 0),)+nodes; lo, hi = bounds(nodes); fall = lambda e: max(max(e[:i+1])-e[i] for i in range(len(e)))
            seen = {fall(e) for e in product(*[range(s+k, s+k*top+1) if k else [s] for s, k in nodes])}; assert min(seen) == lo, nodes
            if hi != INF: assert max(seen) == hi, nodes
            else: assert max(fall(e) for e in product(*[{s+k, s+k*10000} for s, k in nodes])) > 5000, nodes; c["unbounded confirmed"] += 1
            c["cases"] += 1; c["exact despite a gap"] += lo == hi and any(k for _, k in nodes)
    print(dict(c))

BUGS = ("cost", "entry fee twice", "exit fee early", "exit fee late", "market after sale", "receivable lost", "no deadline")
def fuzz(N=3000):
    print("== 8. random histories: exact ledger class, tape.read marks, separate count from the full history"); rng = random.Random(216); c, bad = Counter(), Counter()
    for _ in range(N):
        keys = [("s", x) for x in "abc"[:rng.choice((2, 2, 3))]]; plan, path, msgs = {}, {}, {}
        for k in keys:
            t0 = rng.randrange(0, 40000, 1000); q = t0+60000; g = q+rng.choice((0, 1, 4000, 12000)); p = rng.randint(20, 60); tr = []; t = t0-1
            while t < q+16000: tr.append((t, p)); t += rng.randint(300, 1900); p = max(1, p+rng.randint(-9, 9))
            path[k] = tr; at = lambda h, tr=tr: [y for e, y in tr if e < h][-1]; plan[k] = t0, q, g, at(t0), max(2, at(q)); O = 10**6
            ms = [dict(kind="trade", stream=STREAM+k[1], seq=n, event_ms=O+e, received_ms=O+e+40, price=y) for n, (e, y) in enumerate(tr)]
            ms += [dict(kind="mark", stream=STREAM+k[1], last_seq=sum(e < h for e, _ in tr)-1, through_ms=O+h, received_ms=O+h+60) for h in range(t0, q+16000, 10000)]
            r = rng.choice((0, 0, .002, .02)); msgs[k] = [dict(m, received_ms=m["received_ms"]+(W+1000 if rng.random() < r else 0)) for m in ms if rng.random() >= r]
        acc = capital._Account(500); ev = sorted({plan[k][i] for k in keys for i in (0, 2)})
        for t in ev:
            rows = [(k, (None, plan[k][3], None, 1)) for k in keys if plan[k][0] == t]; sales = [capital.Exit(k, O+t, plan[k][4], 1) for k in keys if plan[k][2] == t]
            acc.apply(O+t, rows, sales, [0]*len(sales))
        assert len([r for r in acc.ledger if r["action"] == "exit"]) == len(keys)
        grid = list(range(0, 120000, 10000)); eq = [500]
        for h in grid:                                   # no ledger here: profit of each position plus fees due
            e = 500
            for k in keys:
                t0, q, g, buy, sell = plan[k]
                if h >= t0: e += (sell if h >= q else [y for x, y in path[k] if x < h][-1])-buy-1-(h >= q)
            eq.append(e)
        true = max(max(eq[:i+1])-eq[i] for i in range(len(eq))); due = {k: O+plan[k][1] for k in keys}; G = [O+h for h in grid]
        nodes = curve(acc.ledger, 500, due, G, reader(msgs)); lo, hi = bounds(nodes); assert lo <= true <= hi, (lo, true, hi)
        assert all(s+n <= e if n else s == e for (s, n), e in zip(nodes, eq)); assert nodes[-1] == (acc.cash, 0) == (eq[-1], 0)
        c["histories"] += 1; c["exact"] += lo == hi; c["exact and wrong"] += lo == hi and lo != true; c["interval"] += lo != hi; c["lower bound below truth"] += lo < true
        coarse = max(max(eq[:1]+eq[1:][::2][:i+1])-x for i, x in enumerate(eq[1:][::2])); assert coarse <= true; c["coarser grid smaller"] += coarse < true
        for bug in BUGS:
            n = curve(acc.ledger, 500, due, G, reader(msgs, 10**6 if bug == "no deadline" else W), bug); a, b = bounds(n)
            bad[bug] += n != nodes if bug == "no deadline" else not a <= true <= b
    print(dict(c)); print("histories where a wrong formula misses the truth (no deadline: rewrites a node)", dict(bad))

with TemporaryDirectory() as t:
    t = Path(t); [(t/x).mkdir() for x in "abc"]; losses(*twins(t/"a")); supplied(t/"b"); ties(t/"c")
brute(); fuzz()
~~~

</details>
