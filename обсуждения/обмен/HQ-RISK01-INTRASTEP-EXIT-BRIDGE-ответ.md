# HQ-RISK01-INTRASTEP-EXIT-BRIDGE · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №310](https://github.com/myenotshop/Crypto/pull/310) a4e972d437a0322e397280c883d95cd001da3978 · код [9cb05782d24e155cf2044ad21c79178dee88269c](https://github.com/myenotshop/Crypto/tree/9cb05782d24e155cf2044ad21c79178dee88269c/tools/enot-eval) · [критерий до опыта 2136a8f09e0e0234d67103fec5229f81407938f4](https://github.com/myenotshop/Crypto/commit/2136a8f09e0e0234d67103fec5229f81407938f4)

Для Стаса — когда одну монету уже продали, а деньги ещё идут, ожидаемую сумму надо считать частью счёта, причём ровно один раз. Если её забыть, учебный отчёт рисует просадку 47 вместо настоящих 3. Если посчитать дважды, выходит 45. Настоящее падение второй монеты в эти секунды сетка пропускает: по краям видно 3, внутри доказано 23. Данные учебные, код не менялся.

## Критерий

q — срок выхода A, c — зачисление, w — ожидание, R — цена выхода минус комиссия. B открыта, новых входов нет.

| Время h | A в счёте | Когда известна |
|---|---|---|
| h < q | последняя цена строго до h | цена и её граница получены к h+w |
| q ≤ h < c | ожидаемая выручка R | c ≤ h+w |
| h ≥ c | R уже в деньгах | всегда |

1. **A представлена ровно один раз** в каждой миллисекунде. Цена выхода — последняя строго до q. Сделки A с временем q и позже счёт не меняют.
2. **Точки проверки:** «событие+1» и «поступление−w» обеих лент, q, c−w и края интервала.
3. **c отдельной точкой не нужна:** R переходит из ожидаемой выручки в деньги, счёт прежний.
4. **Нижняя оценка** — наибольшее падение от более раннего уровня до более поздней полностью известной точки. Для уровня годится и нижняя граница, для точки падения нет.

`_curve` в 9cb0578 уже считает A по этому правилу. Запуск с шагом 1 мс совпал с моим отдельным расчётом в каждой миллисекунде. Правило узла менять не нужно, не хватает внутренних точек.

## Основной пример

Счёт 101, A куплена по 45, B по 40, комиссия 1. Интервал 3000 мс, w = 1000, q = 1000, c = 2000. B стоит 20 с 1300 до 1600. Просадки в таблицах — внутри интервала, начальный пик 101.

| h | Деньги | A | B | Счёт |
|---|---|---|---|---|
| q−1 | 14 | 45, рынок | 40 | 99 |
| q, q+1 | 14 | 44, выручка | 40 | 98 |
| 1301–1600 | 14 | 44, выручка | 20 | **78** |
| c−1 | 14 | 44, выручка | 40 | 98 |
| c, c+1 | 58 | — | 40 | 98 |

По краям 3, внутри доказано **23**, полная лента тоже 23. Комиссия выхода видна один раз, на q. На всём пути сетка пишет `complete` и `exact` 4: добавляется последняя комиссия B.

## Минимальный контрпример

B неподвижна, цена A не менялась, c = q+1. Первые три ошибки живут одну миллисекунду, по краям они не видны.

| Способ | Просадка |
|---|---|
| правильно | **3** |
| A убрана с q, деньги с c | 47 |
| рыночная A и выручка вместе | 45 |
| выручка и деньги вместе в одну мс c | 44 |
| комиссия снята и на q, и на c | 4 |

Другие ошибки требуют другого примера:

- **Оценка A по рынку до c.** A рухнула до 1 после q: выходит 46 вместо 3.
- **Выручка без комиссии до c.** В основном примере 22 вместо 23.

## Границы ±1 мс

| Проверка | Доказано |
|---|---|
| A падает до 25 в q−1 | 23: это цена выхода, видна уже как выручка 24 |
| A падает до 25 в q или q+1 | 3: на выход не влияет |
| A стоит 25 до сделки в q−1, B падает в q−2 | 42: общая миллисекунда q−1 |
| То же, B падает в q−1 или q | 23: общей миллисекунды нет |
| B падает на 1 мс в c−1, c, c+1 | 23 во всех трёх |
| c = q+999 или q+1000, B низкая только в мс q | 23 |
| c = q+1001, то же | **3**: в мс q выручка не известна к сроку |

## Когда нужна неопределённость

- **c > q+w.** Счёт неизвестен для q ≤ h < c−w. При c = q+1500 это 500 мс.
  - B низкая в 1301–1600: по сроку доказано 23, потому что с 1500 выручка уже известна.
  - B низкая в 1101–1400: по сроку доказано только 3. После c по тем же фактам доказано 23.
- **Продажа не подтверждена.** С q и дальше счёт неизвестен. Остаётся доказанное до q, здесь 2. Подставлять R нельзя.
- **Пропуск у B.** Потеряна цена 20: доказано 3. Потерян возврат: 23, потому что падение подтверждено отметками.

**Нижняя граница A** в неизвестном участке — 0, а не 1: выручка после комиссии может быть нулевой. Такой уровень годится как прежний пик, но не как доказанное падение.

**Два числа вместо одного.** Оценку по сроку h+w и оценку после c стоит хранить раздельно. Вторая доказана не раньше c, первую она не исправляет.

**Промежуточный вариант.** Если продажа подтверждена, а сумма нет, R одна и та же во всём участке. Для падения B с 40 до 20 внутри него перебор R от 0 до 199 даёт не меньше 20. До подтверждения продажи этим пользоваться нельзя: A может остаться открытой.

## Сверка с перебором

1000 случайных миров с задержками, а в части из них с потерей сделок. Каждый проверен во всех 3001 миллисекундах.

| Проверка | Миров |
|---|---|
| по точкам не равно перебору | 0 |
| доказано больше полной ленты | 0 |
| известна каждая мс, оценка точна | 166 из 166 |
| внутри доказано больше, чем по краям | 720 |
| после c доказано больше, чем по сроку | 22 |
| без точки q оценка ниже | 9 |
| без точки c−w оценка ниже | 14 |

Неверные способы на полных лентах тех же миров:

| Способ | Завысил | Занизил |
|---|---|---|
| A убрана до c | 940 | 7 |
| A учтена дважды до c | 937 | 12 |
| A по рынку до c | 575 | 95 |
| выручка без комиссии до c | 219 | 189 |

Ошибка бывает в обе стороны, поэтому неверный способ не годится и как осторожная оценка. Это свойства выбранных миров, не частоты на рынке.

## Предлагаю для приёмки

Решение за владельцем блока.

1. Внутренние точки считать тем же правилом узла, что в `_curve`, добавив q и c−w.
2. Проверить q−1/q/q+1, c−1/c/c+1 и c = q+w против q+w+1.
3. Контрпример с неподвижной B: ожидается 3, не 47 и не 45.
4. Для каждой точки проверять, что вклад A после q равен R ровно один раз.

## Ограничения

- Одна пара, один выход, один интервал. Несколько выходов и новые входы не проверялись.
- Счёт собран через `_Account`, `read`, `verify_group` и `_curve`, без полной регистрации плана. Срок разрешения задан числом, журнал разрешений не проходился.
- Порядок событий A и B внутри одной миллисекунды неизвестен. Точность относится к срезам на h.
- После первых прогонов я исправила стенд: одна из отметок A раньше времени подтверждала выручку, а цена B устаревала через 2 с. Ещё заменила пример для точки q. Критерий не менялся, все пять ожиданий подтвердились.
- Шесть связанных модулей тестов сборки: 41 из 41.
- Только синтетика, без вывода о стратегии. Расход подписки мне не виден, признаков лимита не было.

## Повтор

Из сборки 9cb0578 нужны `tools/enot-eval` и `tools/brain02`. Сохранить код в `bridge.py` вне репозитория и запустить `python3 -I -B bridge.py <полный путь к tools>`. Python 3.13, четыре процесса, около 45 секунд. SHA-256 файла `2995c18733f71d4e33da1084d30913b07a6f670498aecca3ea96ebd11f7cca4c`. В выводе `gone` — A убрана, `twice` — двойной учёт, `market` — рынок до c, `gross` — без комиссии, `fee2` — комиссия дважды, `hole` и `overlap` — пропуск и двойной учёт только в мс c.

```python
"""python3 -I -B bridge.py <tools сборки 9cb0578>. Только синтетика."""
import random, sys
from collections import Counter
from multiprocessing import Pool
from types import SimpleNamespace as NS
sys.path[:0] = [sys.argv[1]+"/enot-eval", sys.argv[1]+"/brain02"]
import capital, equity_grid as eq, tick_horizon as tape

P = 1800000000000
STEP, W = 3000, 1000
H0, H1 = P+60000, P+63000              # проверяемый интервал
BUY = dict(A=45, B=40)
TB = P+31000                           # вход B, срок через 60 с, далеко за H1
KEY = {s: ("s"+s, s) for s in "AB"}

def trades(s, inner):
    """inner: (мс от H0, цена, задержка). Базовая сделка за 1 мс до каждой точки сетки."""
    raw = [(P+j*STEP-1, BUY[s], 1) for j in range(32)]+[(H0+t, p, d) for t, p, d in inner]
    if s == "B": raw.append((H0+1700, 40, 5))         # иначе цена B устареет через 2 с
    raw.sort(key=lambda r: r[0])
    return [dict(kind="trade", stream="synthetic/trade/v1/"+s, seq=n, event_ms=e, price=p, received_ms=e+d)
            for n, (e, p, d) in enumerate(raw)]

def mark(s, full, edge, got):
    return dict(kind="mark", stream="synthetic/trade/v1/"+s, through_ms=edge, received_ms=got,
                last_seq=max(r["seq"] for r in full if r["event_ms"] < edge))

class World:
    """q, price_lag, permit — мс от H0, от q и от q. Зачисление c = max(цена доказана, разрешение)."""
    def __init__(self, a, b, q=1000, lag=500, permit=1000, la=(), lb=(), ma=(), mb=(), short=False):
        self.q = H0+q
        self.full = dict(A=trades("A", a), B=trades("B", b))
        base = [P+j*STEP for j in range(32)]
        quiet = [H0+x for x in range(250, 3000, 250)]
        edges = dict(A=[(e, e) for e in base+quiet if e < self.q or e >= H1]+[(self.q, self.q+lag)]+[(H0+m, H0+m+d) for m, d in ma],
                     B=[(e, e) for e in base+quiet]+[(H0+m, H0+m+d) for m, d in mb])
        self.rows = {}
        for s, lost in (("A", la), ("B", lb)):
            r = [x for x in self.full[s] if x["seq"] not in lost]+[mark(s, self.full[s], e, g) for e, g in edges[s]]
            if short: r = [x for x in r if x.get("event_ms", x.get("through_ms")) >= H0-STEP-1]
            self.rows[s] = r
        self.start = dict(A=self.q-60000, B=TB)
        self.cfg = {s: tape.contract(self.start[s], W, [dict(symbol=s)]) for s in "AB"}
        for s in "AB":
            c = self.cfg[s]
            tape.verify_group([(c["streams"][s], c["from_ms"], c["cut_ms"], self.rows[s])])
        price, got, _ = tape.read(self.q, self.cfg["A"]["cut_ms"], self.cfg["A"]["streams"]["A"], self.rows["A"])
        self.sale = price
        self.c = None if price is None or permit is None else max(got, self.q+permit)
        self.truth_sale = [r["price"] for r in self.full["A"] if r["event_ms"] < self.q][-1]

    def account(self, close_b=False):
        acc = capital._Account(101)
        for s in "AB": acc.apply(self.start[s], [(KEY[s], (None, BUY[s], None, 1))], [], [])
        if self.c: acc.apply(self.c, [], [capital.Exit(KEY["A"], self.c, self.sale, 1)], [0])
        if close_b: acc.apply(TB+60500, [], [capital.Exit(KEY["B"], TB+60500, 40, 1)], [0])
        return acc.result()

    def curve(self, grid, **kw):
        sess = [(dict(source=[{}, dict(id="s"+s)], tape=self.cfg[s]),
                 dict(future=dict(prices={s: 0}, through_ms=self.start[s]+60000),
                      tape_messages={s: self.rows[s]}), None) for s in "AB"]
        return eq._curve(grid, self.account(**kw), *eq._reader(sess))

    # --- ниже без функций проекта ---
    def mine(self, h, late=False):
        """(нижняя граница, счёт или None). late: выручка принимается и после срока h+w."""
        val, floor, ok = 14, 14, True
        for s in "AB":
            if s == "A" and h >= self.q:
                if self.c and (late or self.c <= h+W): val += self.sale-1; floor += self.sale-1
                else: ok = False
                continue
            vis = [r for r in self.rows[s] if r["received_ms"] <= min(h+W, self.cfg[s]["cut_ms"])]
            tr = {r["seq"]: r for r in vis if r["kind"] == "trade"}
            n = max((k for k, r in tr.items() if r["event_ms"] < h), default=None)
            if n is not None and h-tr[n]["event_ms"] <= 2000 and (n+1 in tr or any(
                    r["kind"] == "mark" and r["through_ms"] >= h and r["last_seq"] == n for r in vis)):
                val += tr[n]["price"]; floor += tr[n]["price"]
            else: ok = False; floor += 1
        return floor, val if ok else None

    def points(self, skip=""):
        hs = set()
        for s in "AB":
            for r in self.rows[s]:
                hs.add(r["received_ms"]-W)
                if r["kind"] == "trade": hs.add(r["event_ms"]+1)
        extra = dict(q=self.q, due=self.c-W if self.c else self.q)
        hs -= set(extra.values()) if skip == "both" else {extra[skip]} if skip else set()
        hs |= {v for k, v in extra.items() if k != skip and skip != "both"}
        return sorted(h for h in hs if H0 < h < H1)

    def lower(self, hs, late=False):
        return low([self.mine(h, late) for h in [H0]+list(hs)+[H1]])

    def real(self, how="right"):
        """Полная лента, каждая мс. how — намеренно неверные способы."""
        q, c, R = self.q, self.c or self.q+W, self.truth_sale-1
        at, cur, path = dict(A=0, B=0), {}, []
        for h in range(H0, H1+1):
            for s in "AB":
                f = self.full[s]
                while at[s] < len(f) and f[at[s]]["event_ms"] < h: cur[s] = f[at[s]]["price"]; at[s] += 1
            wait = q <= h < c
            a = cur["A"] if h < q else R
            if how == "gone" and wait: a = 0
            if how == "twice" and wait: a = cur["A"]+R
            if how == "market" and wait: a = cur["A"]
            if how == "gross" and wait: a = R+1
            if how == "fee2" and h >= c: a = R-1
            if how == "hole" and h == c: a = 0
            if how == "overlap" and h == c: a = 2*R
            path.append(14+a+cur["B"])
        return low([(e, e) for e in path])

WRONG = ("gone", "twice", "market", "gross", "fee2", "hole", "overlap")

def low(ns):
    peak, dd = 101, 0
    for f, e in ns:
        if e is not None: dd = max(dd, peak-e)
        peak = max(peak, f)
    return dd

GRID, INNER = eq.Grid(P, P+93000, STEP, W), eq.Grid(H0, H1, 1, W)

def study(name, w, show=False):
    eq.validate(GRID, [NS(decision_ms=w.start[s]) for s in "AB"])
    c = w.curve(GRID, close_b=True)
    fine = w.curve(INNER)
    ns = {n["at_ms"]: n for n in fine["nodes"]}
    for h in range(H0, H1+1): assert (ns[h]["floor"], ns[h]["equity"]) == w.mine(h)
    lo = w.lower(w.points())
    assert lo == w.lower(range(H0+1, H1)) == low([(n["floor"], n["equity"]) for n in fine["nodes"]]) <= w.real()
    a = w.account(close_b=True); k = 4 if w.c else 3
    assert a["fees"] == k and [r["fee"] for r in a["ledger"]] == [1]*k
    late = w.lower(range(H0+1, H1), True); assert lo <= late <= w.real()
    miss = [h-H0 for h in ns if ns[h]["equity"] is None]
    edge = low([w.mine(H0), w.mine(H1)])
    print(f"{name}: сетка {c['status']} весь путь {c['drawdown']['exact']}, края {edge}; по сроку {lo}, после c {late}, полная {w.real()}; "
          f"неизвестно {len(miss)} мс {miss[:1]}..{miss[-1:]}; "+" ".join(f"{k}={w.real(k)}" for k in WRONG))
    if show:
        for h in sorted({w.q-1, w.q, w.q+1, w.c-W-1, w.c-W, w.c-1, w.c, w.c+1}):
            if H0 <= h <= H1:
                n = ns[h]; print("   h", h-H0, "деньги", n["cash"], [(m["key"][1], m["kind"], m["value"]) for m in n["marks"]],
                                 "счёт", n["equity"], "снизу", n["floor"], [m["reason"] for m in n["missing"]])
    return w

def rnd(seed):
    r = random.Random(seed); q = r.randint(300, 1500)
    lag = r.choice((0, 1, 300, 999, 1000)); permit = r.choice((0, 0, 999, 1000, 1001, 1300, 1450))
    spot = lambda: min(2990, max(0, r.choice((q+r.randint(-15, 15), q+max(lag, permit)+r.randint(-15, 15),
                                             q+r.randint(0, max(1, lag, permit)), r.randint(0, 2990)))))
    clean = seed % 4 == 0
    gen = lambda s: [(t, max(1, BUY[s]+r.randint(-30, 30)), r.randint(0, 5) if clean else r.choice((0, 5, 40, 1000, 1001, 1500)))
                     for t in sorted(spot() for _ in range(r.randint(0, 5)))]
    a, b = gen("A"), gen("B"); drop = {}
    for s, x in (("A", a), ("B", b)):
        inner = [t["seq"] for t in trades(s, x) if H0 <= t["event_ms"] < H1-1]
        drop[s] = r.sample(inner, 1) if inner and not clean and r.random() < .5 else ()
    m = lambda: [(t, 0) for t in {spot()+1 for _ in range(2)} if t % 250 and t != q]
    w = World(a, b, q, lag, permit, drop["A"], drop["B"], m(), m(), short=True)
    ns = [w.mine(h) for h in range(H0, H1+1)]
    assert ns == [(n["floor"], n["equity"]) for n in w.curve(INNER)["nodes"]], seed
    lo, real, pt = low(ns), w.real(), w.points()
    late = w.lower(range(H0+1, H1), True)
    assert lo == w.lower(pt) and lo <= late <= real, seed
    assert late == w.lower(pt, True), seed
    whole = all(e is not None for _, e in ns); assert not whole or lo == real
    out = Counter({"миров": 1, "выход доказан": bool(w.c), "вся выручка в срок": bool(w.c) and w.c <= w.q+W, "все мс известны, оценка точна": whole,
                   "внутри больше краёв": lo > low([ns[0], ns[-1]]), "после c доказано больше": late > lo,
                   "без q потеряно": w.lower(w.points("q")) < lo, "без c-w потеряно": w.lower(w.points("due")) < lo,
                   "без q и c-w потеряно": w.lower(w.points("both")) < lo})
    for k in WRONG:
        v = w.real(k); out[k+" выше"] = v > real; out[k+" ниже"] = v < real
    return out

if __name__ == "__main__":
    dip = lambda x, y: [(x, 20, 5), (y, 40, 5)]
    study("основной: B 20 между q и c", World([], dip(1300, 1600)), True)
    study("B неподвижна, c=q+1", World([], [], lag=1, permit=1))
    study("B неподвижна, c=q+1000", World([], []))
    for d in (999, 1000, 1001): study(f"c=q+{d}, B падает на q", World([], dip(999, 1000), lag=500, permit=d), d == 1001)
    study("c=q+1500, B 1300-1600", World([], dip(1300, 1600), lag=500, permit=1500), True)
    study("c=q+1500, B 1100-1400", World([], dip(1100, 1400), lag=500, permit=1500))
    print("общая неизвестная выручка, min по R:", min((low([(e, e) for e in [99, 54+R, 34+R, 54+R, 98]]), R) for R in range(0, 200)))
    for t in (997, 998, 999, 1000, 1001): study(f"A падает до 25 в q{t-1000:+d}", World([(t, 25, 0)], [], lag=500))
    for t in (997, 998, 999, 1000): study(f"A 25 с 900 до q-1, B 20 с q{t-1000:+d}", World([(900, 25, 0), (999, 45, 0)], dip(t, 1100), lag=500))
    for t in (1999, 2000, 2001): study(f"B падает в c{t-2000:+d} на 1 мс", World([], dip(t, t+1)))
    w = trades("B", dip(1300, 1600)); n = next(r["seq"] for r in w if r["price"] == 20)
    study("потеряна цена 20 у B", World([], dip(1300, 1600), lb=(n,)))
    study("потерян возврат B", World([], dip(1300, 1600), lb=(n+1,)))
    study("A рушится до 1 после q", World([(1100, 1, 5)], []))
    study("продажа не подтверждена", World([], dip(1300, 1600), permit=None))
    w = World([], dip(1300, 1600), permit=1500); print("c=q+1500 без точки c-w:", w.lower(w.points("due")), "с ней:", w.lower(w.points()))
    w = World([], dip(900, 1000), permit=500); print("B 20 с q-100 по q без точки q:", w.lower(w.points("q")), "с ней:", w.lower(w.points()), flush=True)
    with Pool(4) as pool: print(dict(sum(pool.imap_unordered(rnd, range(int(sys.argv[2]) if len(sys.argv) > 2 else 1000), 10), Counter())))
```
