# HQ-RISK01-TWO-MISSING-PRICE-REGIONS · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №383](https://github.com/myenotshop/Crypto/pull/383) 1cb8a7528d366ae115e35684c3e6f1c5750b58ea · код [f03318c713d2d6da79927f1c9458dec4fce5de99](https://github.com/myenotshop/Crypto/tree/f03318c713d2d6da79927f1c9458dec4fce5de99/tools/enot-eval) · [критерий до опыта aeb86313cb362866954ab48b29a12fe9661b059a](https://github.com/myenotshop/Crypto/commit/aeb86313cb362866954ab48b29a12fe9661b059a)

Для Стаса — у одного участника монета X, у другого Y, у третьего обе, и обе цены продажи пропали. По отдельности каждый мог как купить следующую монету, так и пропустить её. Но не все сочетания возможны: в примере из восьми остаётся шесть. Поэтому варианты участников нельзя складывать как независимые. Данные учебные, код проекта не менялся.

## Критерий

Комиссия 1. P и Q — неизвестные целые цены продажи X и Y, от 1. Выручка x = P−1, y = Q−1. Новая заявка N вместе с комиссией стоит c.

Недостача — сколько роли не хватает на N без этой выручки: **u** у владельца X, **v** у владельца Y, **h** у владельца обеих. Покупка: x ≥ u, y ≥ v, x+y ≥ h. Равенства хватает.

Тройка записана в порядке (X, Y, обе). Она возможна, если выполнены два условия:

1. Каждый владелец одной монеты, который отказывает, действительно может отказать: для X нужно u ≥ 1, для Y нужно v ≥ 1.
2. Решение владельца обеих совместимо с остальными:
   - **отказывает** — сумма недостач тех, кто купил, не больше h−1 (отрицательная недостача считается нулём);
   - **покупает, а оба других отказали** — u+v−2 ≥ h;
   - **покупает, и купил хотя бы один из других** — ограничений нет.

**Почему это полный ответ.** Каждое решение задаёт целые границы для x, y или x+y. При целых x и y сумма принимает все целые значения между крайними, поэтому достаточно сравнить границы. Потолок цен не нужен: выручка больше M = max(u, v, h, 0) даёт те же решения, что и M. Квадрат 0..M исчерпывает все цены.

## Главный пример

Счёт 101. X стоит 3, Y стоит 2. N стоит 100, с комиссией 101. Недостачи 4, 3 и 7.

| P, Q | Владелец X | Владелец Y | Владелец обеих |
|---|---|---|---|
| 4, 3 | 100, пропуск | 100, пропуск | 99, пропуск |
| 5, 3 | 101 → 0 | 100, пропуск | 100, пропуск |
| 4, 4 | 100, пропуск | 101 → 0 | 100, пропуск |
| 5, 4 | 101 → 0 | 101 → 0 | 101 → 0 |
| 8, 1 | 104 → 3 | 98, пропуск | 101 → 0 |
| 1, 8 | 97, пропуск | 105 → 4 | 101 → 0 |

Это все шесть возможных троек. Две невозможны при любых ценах:

- **X и Y купили, «обе» отказал.** Тогда x ≥ 4 и y ≥ 3, в сумме не меньше 7, а ему нужно ровно 7.
- **X и Y отказали, «обе» купил.** Тогда x ≤ 3 и y ≤ 2, в сумме не больше 5.

**Более сильный вариант тоже найден.** У обеих невозможных троек достижима каждая из трёх пар решений. Например, для первой: X и Y купили при (5, 4); X купил, «обе» отказал при (5, 3); Y купил, «обе» отказал при (4, 4). Попарная проверка ролей эту ошибку не увидит.

## Когда пары обманывают

При u, v ≥ 1:

| Тройка | Невозможна, хотя все пары достижимы |
|---|---|
| (да, да, нет) | max(u, v) < h ≤ u+v |
| (нет, нет, да) | h ≥ u+v−1 |

Для остальных шести троек достижимости всех пар достаточно. Если роли держат только X и Y, то h = u+v+101−c. Меняем только цену N:

| c | Недостачи u, v, h | Возможно троек | Невозможны |
|---:|---|---:|---|
| 97 | 0, −1, 3 | 2 | X и Y покупают всегда |
| 98 | 1, 0, 4 | 4 | Y покупает всегда |
| 99 | 2, 1, 5 | 7 | (нет, нет, да) |
| 100 | 3, 2, 6 | 7 | (нет, нет, да) |
| **101** | 4, 3, 7 | **6** | обе |
| **102** | 5, 4, 8 | **6** | обе |
| 103 | 6, 5, 9 | 7 | (да, да, нет) |

## Запись без цен, пропуск и возврат цены

- **Без цен** журнал останавливает каждую роль перед N и сообщает её остаток и недостающие продажи. Этого вместе с ценой N хватает, чтобы вывести точный набор троек. Сам журнал такой набор не показывает. Его путь «только подтверждённые деньги» соответствует P = Q = 1, поэтому он всегда возможен. Ошибки проекта здесь нет.
- **Пропуск первой покупки.** X стоит 54, Y 50, третий хотел обе, но хватило только на X. Y из его условия выпадает. При c = 52 он решает так же, как владелец X, и троек остаётся четыре. Здесь невозможные тройки видны уже по парам.
- **Вернулась одна цена.** Остаётся одно неизвестное и от одной до трёх троек. Объединение по всем значениям вернувшейся цены точно даёт исходный набор.

## Проверка

- **1175 полных прогонов, 24 случая.** 873 с обеими ценами, 278 с одной, 24 без цен. Для каждого случая отдельно прогнан весь квадрат 0..M. Ещё 12 прогонов с ценой 10¹² подтвердили, что потолка нет.
- **Две независимые сверки, расхождений нет.** Набор троек, выведенный из записи без цен, совпал с полными прогонами во всех 24 случаях. Остатки, решения, итог и комиссии совпали с отдельной целочисленной арифметикой во всех 873.
- **Критерий отдельно** сверен с перебором для 4096 сочетаний недостач от −3 до 12, в том числе в квадрате шире нужного.
- **Каждое сочетание один раз.** В каждом случае 8 троек, сумма их счётчиков равна числу пар цен. Пары ролей берутся через `combinations`: три на каждую пару цен, всего 2583. Прежняя ошибка с подменой переменной цикла здесь исключена. Проверены все шесть расстановок ролей.
- **Повтор.** Все 1175 отчётов восстановлены из файлов новыми процессами. Два полных запуска дали одинаковый вывод.
- **Подмены отклонены, 4 из 4:** отчёт с ценами вместо записи без цен, отчёт с одной ценой вместо неё же, отчёт другой пары цен, остаток одной роли, увеличенный на 1.
- **Штатные тесты:** 72 в десяти профильных модулях прошли. Полный набор не запускала.

Все девять пунктов критерия подтвердились.

## Ограничения

- Два M1, одна новая заявка на всех, одна единица, комиссия 1, целые цены, обе продажи разрешены и получены до решения. Запоздавшие цены и равное время не проверялись.
- При трёх и более неизвестных ценах нужна другая проверка: сравнения этих границ может не хватить.
- Случаи построены вручную или отобраны с малыми недостачами. Восемь случайных портфелей сильного примера не дали, он получен в 11 построенных случаях. Это не частоты рынка.
- Критерий написан после чтения кода и ответа №382, не вслепую. После него менялся только мой скрипт. Первый полный запуск прерван по времени: в одном примере квадрат цен оказался 92×92. Пример заменён, число случаев сокращено, критерий прежний.
- Расход подписки из запуска не виден, признаков 90% не было. Не сливать.

## Как повторить

Python 3.13.18, весь каталог `tools` из f03318c7, каталог результатов новый. Около двух минут на четырёх ядрах. Штатный проход запускает прежний `next.py` из [ответа №382](https://github.com/myenotshop/Crypto/blob/4b9610ac74b04ac1ba858e9e0375213bbd1b17d5/обсуждения/обмен/HQ-RISK01-SHARED-CREDIT-NEXT-THRESHOLDS-ответ.md), его расчёты и функция `laws` не используются.

`env -i PATH=$PATH python3 -I -B two.py <tools/enot-eval> <каталог> <next.py>`

SHA-256: next.py `3b88197a46b928b40bf458c5776376183184597f01c8e1f771f085661d1c52da`, two.py `683fccc554ab3a98c4db9925054f21f2335377461b3ba302b4dc762c3c71fe00`, вывод `c541f0d68a9288708586c9b5188a9db027942ada5b2a359d7f2d9dc6e87ce75d`.

<details><summary>two.py</summary>

```python
"""HQ-RISK01-TWO-MISSING-PRICE-REGIONS. python3 -I -B two.py <tools/enot-eval> <empty dir> <next.py of ACK 382>. Synthetic only."""
import sys, json, random, subprocess, importlib.util
from collections import Counter
from itertools import product, combinations, permutations
from multiprocessing import Pool
from pathlib import Path
spec = importlib.util.spec_from_file_location("prior", sys.argv[3]); prior = sys.modules["prior"] = importlib.util.module_from_spec(spec); spec.loader.exec_module(prior)
ROLES = tuple(prior.ROLES); INF = float("inf"); ALL = tuple(product((0, 1), repeat=3))

# ---------- criterion ----------
def region(conds):
    """conds: three (shortage k, unknown coins); a role buys iff the unknown credits it owns sum to >= k. Returns reachable triples."""
    out = set()
    for t in ALL:
        lo, hi = dict(X=0, Y=0, XY=0), dict(X=INF, Y=INF, XY=INF); ok = True
        for buys, (k, own) in zip(t, conds):
            if not own: ok &= buys == (k <= 0)
            elif buys: lo[own] = max(lo[own], k)
            else: hi[own] = min(hi[own], k-1)
        if ok and all(lo[i] <= hi[i] for i in lo) and lo["X"]+lo["Y"] <= hi["XY"] and hi["X"]+hi["Y"] >= lo["XY"]: out.add(t)
    return out
def closed(u, v, h):
    """the same in closed form, order (X only, Y only, both)"""
    U, V = max(u, 0), max(v, 0)
    return {(a, b, d) for a, b, d in ALL if (a or u >= 1) and (b or v >= 1) and
            ((a or b or u+v-2 >= h) if d else a*U+b*V <= h-1)}
def brute(conds, m): return {tuple(int((x*("X" in o)+y*("Y" in o)) >= k) for k, o in conds) for x in range(m+1) for y in range(m+1)}
def pairs(s): return {(i, j, t[i], t[j]) for t in s for i, j in combinations(range(3), 2)}
def strong(s):
    """unreachable triples whose three pair projections are all reachable"""
    p = pairs(s); return {t for t in ALL if t not in s and all((i, j, t[i], t[j]) in p for i, j in combinations(range(3), 2))}
def product_of_singles(s): return set(product(*[{t[i] for t in s} for i in range(3)]))

# ---------- own integers ----------
def own(c, role):
    """(cash before N without X and Y credits, unknown coins, buys, skips)"""
    free, got, miss = 101, [], []
    for k, (cost, _) in c["coins"].items():
        if k in c["wish"][role]:
            if cost+1 <= free: free -= cost+1; got.append(k)
            else: miss.append(k)
    free += sum(c["coins"][k][1]-1 for k in got if k == "Z")
    return free, "".join(k for k in "XY" if k in got), got, miss
def conds(c): return [(c["n"][0]+1-own(c, r)[0], own(c, r)[1]) for r in ROLES]
def priced(c, p, q):
    k = {a: (v[0], dict(X=p, Y=q).get(a, v[1])) for a, v in c["coins"].items()}
    return dict(c, coins=k)
def expect(c):
    """(free before N, buys, free after, final cash, fees) for each role, both prices known"""
    row = []
    for r in ROLES:
        b, u, got, _ = own(c, r); b += sum(c["coins"][k][1]-1 for k in u); buy = c["n"][0]+1 <= b; a = b-(c["n"][0]+1)*buy
        row.append((b, buy, a, a+(c["n"][1]-1)*buy, 2*len(got)+2*buy))
    return tuple(row)
def journal(e):
    v, = e["variants"]; row = []
    for r in ROLES:
        a = v["accounts"][r]; n = a["decisions"][-1]; assert n["key"] == ("r1:snap", "N#1") or list(n["key"]) == ["r1:snap", "N#1"]
        row.append((n["free_before"], n["action"] == "reserve", n["free"], a["settled"]["cash"], a["settled"]["fees"]))
    return tuple(row)
def record(e, need):
    """conditions read only from the shipped record without prices"""
    out = []
    for r in ROLES:
        q = e["reservation_prefixes"][r]
        if q["status"] == "unresolved_credit": out.append((need-q["blocked_before"]["free_floor"], "".join(k[1][0] for k in q["blocked_before"]["unresolved"])))
        else: assert q["status"] == "complete"; out.append((need-q["decisions"][-1]["free_before"], ""))
    return out

# ---------- cases ----------
def make(cx, cy, n, who=(0, 1, 2), z=None, zown=(), order="XYZ"):
    """who: positions of (X only, Y only, both) among ROLES"""
    full = dict(X=(cx, None), Y=(cy, None), **({"Z": z} if z else {})); w = {}
    for i, base in enumerate((("X",), ("Y",), ("X", "Y"))): w[ROLES[who[i]]] = base+(("Z",) if i in zown else ())
    return prior.case({k: full[k] for k in order if k in full}, w, (n, n+5), None)
def bound(c): return max(0, *[k for k, o in conds(c) if o])
def cases():
    for c in range(97, 104): yield f"c{c}", make(3, 2, c-1)
    for i, w in enumerate(permutations(range(3))): yield f"perm{i}", make(2, 2, 98, w)
    yield "skipY", make(54, 50, 51)                     # both-role affords only X
    yield "skipX", make(50, 54, 51, order="YXZ")        # both-role affords only Y
    yield "skipZ", make(10, 60, 33, z=(59, 1), zown=(0, 1), order="ZYX")  # Y-only role spends on Z first, cannot buy Y
    rnd, k = random.Random(383), 0
    while k < 8:
        w = list(range(3)); rnd.shuffle(w); o = list("XYZ"); rnd.shuffle(o); z = (rnd.randint(2, 30), rnd.randint(1, 35))
        c = make(rnd.randint(2, 60), rnd.randint(2, 60), rnd.randint(40, 110), w, z, [i for i in range(3) if rnd.random() < .5], "".join(o))
        if not 3 <= bound(c) <= 6 or any(not o for _, o in conds(c)): continue
        yield f"r{k}", c; k += 1

if __name__ == "__main__" and "--restore" in sys.argv:
    part = int(sys.argv[-1]); mine = sorted(Path(sys.argv[2]).glob("*/payload.json"))[part::4]
    for p in mine: prior.restore(p.parent)
    print(len(mine))
elif __name__ == "__main__":
    # 1. criterion against exhaustive integers, box twice as wide as needed
    n = Counter(); R = range(-3, 13)
    for u, v, h in product(R, R, R):
        cs = [(u, "X"), (v, "Y"), (h, "XY")]; m = max(u, v, h, 0); s = region(cs)
        assert s == closed(u, v, h) == brute(cs, m) == brute(cs, 2*m+3); n["u,v,h checked"] += 1; n[f"reachable triples {len(s)}"] += 1
        st = strong(s); want = set()
        if min(u, v) >= 1 and max(u, v) < h <= u+v: want.add((1, 1, 0))
        if min(u, v) >= 1 and h >= u+v-1: want.add((0, 0, 1))
        assert st == want, (u, v, h, st, want); n[f"strong {sorted(st)}"] += 1
        n["singles product adds"] += product_of_singles(s) != s
    print("criterion", dict(sorted(n.items())))
    # 2. shipped journal: every price pair 1..M+1 as a separate full run, blanks, one price returned
    base = dict(cases()); jobs = []
    for name, c in base.items():
        m = bound(c); jobs.append((f"{name}-none", c))
        jobs += [(f"{name}-p{p}-q{q}", priced(c, p, q)) for p in range(1, m+2) for q in range(1, m+2)]
        jobs += [(f"{name}-p{p}", priced(c, p, None)) for p in range(1, m+2)]+[(f"{name}-q{q}", priced(c, None, q)) for q in range(1, m+2)]
    for name in ("c98", "c101", "c102", "c103"): jobs += [(f"{name}-big-{i}", priced(base[name], p, q)) for i, (p, q) in enumerate(((10**12, 1), (1, 10**12), (10**12, 10**12)))]
    print("jobs", len(jobs), flush=True); assert len(jobs) < 2000 and len(dict(jobs)) == len(jobs); cs = dict(jobs)
    with Pool(4) as pool: res = dict(pool.imap(prior.play, jobs, chunksize=4))
    n = Counter(runs=len(jobs))
    for name, c in jobs:
        prices = [v[1] for k, v in c["coins"].items() if k in "XY"]
        if None in prices: n["runs with a missing price"] += 1; continue
        n["runs with both prices"] += 1; assert journal(res[name]) == expect(c), name
        v, = res[name]["variants"]
        for r in ROLES:
            f = [d for d in v["accounts"][r]["decisions"] if d["key"][0] == "r0:snap"]; _, _, got, miss = own(c, r)
            assert [d["key"][1][0] for d in f if d["action"] == "reserve"] == got and [d["key"][1][0] for d in f if d["action"] == "skip"] == miss
    for name, c in base.items():
        m, need = bound(c), c["n"][0]+1; seen = {}
        for p, q in product(range(1, m+2), repeat=2): seen[p, q] = tuple(int(a[1]) for a in journal(res[f"{name}-p{p}-q{q}"]))
        e = res[f"{name}-none"]; assert e["status"] == "possible_sale_before_or_at_decision" and e["variants"] is None
        cond = record(e, need); assert cond == conds(c); got = set(seen.values()); assert region(cond) == got, name
        # each triple classified once, each pair of roles once
        tally = Counter({t: 0 for t in ALL}); tally.update(seen.values()); assert len(tally) == 8 and sum(tally.values()) == (m+1)**2
        two = Counter()
        for t in seen.values():
            for i, j in combinations(range(3), 2): two[i, j] += 1
        assert len(two) == 3 and set(two.values()) == {(m+1)**2}
        n["cases"] += 1; n["triples classified"] += 8; n["triples reachable"] += len(got); n["role pairs counted"] += sum(two.values())
        # the recorded confirmed-credit path is the point P = Q = 1
        w, = e["recorded_reservations"]["paths"]; floor = tuple(int(w["accounts"][r]["decisions"][-1]["action"] == "reserve") for r in ROLES)
        assert floor == seen[1, 1]; n["confirmed-only path reachable"] += 1
        # one price returned
        for axis, pick in (("p", 0), ("q", 1)):
            union = set()
            for p in range(1, m+2):
                x = res[f"{name}-{axis}{p}"]; line = {t for k, t in seen.items() if k[pick] == p}
                assert x["variants"] is None if any(("X", "Y")[1-pick] in own(c, r)[1] for r in ROLES) else True
                part = region(record(x, need)) if x["variants"] is None else {tuple(int(a[1]) for a in journal(x))}
                assert part == line, (name, axis, p); union |= part; n["one price returned: region matched"] += 1; n[f"one price returned: size {len(part)}"] += 1
            assert union == got; n["one price returned: unions matched"] += 1
        naive = product_of_singles(got); st = strong(got); n["cases where singles product is too wide"] += naive != got; n["cases with strong triple"] += bool(st)
        short = [f"{r}:{k}{o}" for r, (k, o) in zip(ROLES, cond)]
        print(f"{name:6} need {need} shortage {short} M {m} reachable {len(got)}/{len(naive)}", "missing", sorted(naive-got), "strong", sorted(st))
    print(dict(n))
    for p, q in ((3, 2), (4, 3), (5, 4), (5, 3), (4, 4), (8, 1), (1, 8), (1, 1)): print("c101", (p, q), journal(res[f"c101-p{p}-q{q}"]))

    # 3. restore from files, substitution controls
    root = Path(sys.argv[2])
    def refuse(label, f):
        try: f(); print(label, "MISSED")
        except ValueError as x: print(label, "->", x)
    refuse("priced report offered for the blank record", lambda: prior.restore(root/"c101-none", (root/"c101-p5-q4"/"report.json").read_bytes()))
    refuse("one-price report offered for the blank record", lambda: prior.restore(root/"c101-none", (root/"c101-p5"/"report.json").read_bytes()))
    refuse("report of another price pair", lambda: prior.restore(root/"c101-p5-q4", (root/"c101-p4-q4"/"report.json").read_bytes()))
    rep = json.loads((root/"c101-none"/"report.json").read_text()); rep["entry_round"]["reservation_prefixes"][ROLES[2]]["blocked_before"]["free_floor"] += 1
    refuse("floor of one role raised by 1", lambda: prior.restore(root/"c101-none", prior.as_bytes(rep)))
    ps = [subprocess.Popen([sys.executable, "-I", "-B", *sys.argv[:4], "--restore", str(i)], stdout=subprocess.PIPE, text=True) for i in range(4)]
    print("restored", sum(int(p.communicate()[0] or 0) for p in ps), [p.returncode for p in ps])
```

</details>
