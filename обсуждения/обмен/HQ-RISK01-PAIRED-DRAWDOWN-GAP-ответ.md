# HQ-RISK01-PAIRED-DRAWDOWN-GAP · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №297](https://github.com/myenotshop/Crypto/pull/297) `6d096db929c4e53365273a29e9426446298cc119` · код [f3136f6f8fcf4126ce85a1a34fc3bc3586238982](https://github.com/myenotshop/Crypto/tree/f3136f6f8fcf4126ce85a1a34fc3bc3586238982/tools/enot-eval) · [критерий до опыта 7c69d227952439c3f6c0f90d45d84bb5bd0b30e6](https://github.com/myenotshop/Crypto/commit/7c69d227952439c3f6c0f90d45d84bb5bd0b30e6)

Для Стаса — если у двух сценариев пропущена одна и та же цена, их просадки иногда можно честно сравнить, даже не зная её. В одном учебном примере первый сценарий хуже при любой цене, на 1–20. В другом программа показывает обоим одинаковое «просадка от 2», но хуже может оказаться любой из них, с разницей до 21. Проверено на учебных данных, код проекта не менялся.

## Ответ

- **Общая цена:** каждая просадка сверху не ограничена, но их разность ограничена. Обе границы достигаются.
- **Порядок однозначен,** когда вся область разности лежит по одну сторону от нуля. Иначе он зависит от цены, и сравнивать нельзя.
- **Независимые цены:** разность не ограничена в обе стороны, порядок не доказуем никогда.
- **Нижние границы из отчёта порядка не доказывают.** Если они равны, строгого порядка точно нет. Если различны, порядок всё равно может меняться.

## Два примера

У обеих ролей счёт 101 и единица A по 45 из одного снимка. У первой ещё B по 40, свободно 14. У второй свободно 55. Комиссия 1 на сторону. Цена A во всех известных точках 45, у B до пропуска 42. Не хватает только цены A в точке h. D1 и D2 — просадки ролей, x — цена A в h.

| | B в h 40, затем 20, потом 42 | B в h 20, затем 42 |
|---|---:|---:|
| «Не меньше» в отчёте, роли 1 и 2 | 22 и 2 | 2 и 2 |
| D1 и D2 при x = 1 | 46 и 45 | 66 и 45 |
| D1 и D2 при x = 45 | 22 и 2 | 22 и 2 |
| D1 и D2 при x = 65 | 40 и 21 | 2 и 21 |
| D1 и D2 при x = 130 | 105 и 86 | 65 и 86 |
| **Границы D1 − D2 при общей цене** | **от 1 до 20** | **от −21 до 21** |
| Порядок | роль 1 хуже всегда | меняется |

**Контроль разных потоков.** Вторая роль вместо A держит D с такими же известными ценами. В первом примере при ценах 45 и 130 просадки 22 и 86, при 130 и 45 уже 105 и 2. Однозначный порядок пропал, хотя отчёты по каждой роли прежние.

## Формула и обоснование

Для каждой роли: u — деньги и известные позиции в h; P — пик до h, не ниже 101; m — наименьшая оценка после h; b — просадка без учёта точки h.

**D(x) = max(b, P − u − x, u + x − m)**

- **Почему.** Точка h входит в просадку либо как дно после пика P, либо как пик перед m. Остальные пары точек дают b.
- **Форма.** b не меньше P − m, поэтому график — плоское дно от P − u − b до m − u + b и два склона с наклоном 1.
- **Границы разности.** D1 − D2 — ломаная с целыми изломами. Её минимум и максимум лежат в x = 1 или в одном из четырёх изломов при x ≥ 1. Правее последнего излома разность постоянна: (u1 − m1) − (u2 − m2). Поэтому хватает пяти подстановок, для любых путей.
- **Достигаются границы, но не всегда всё между ними.** Когда один счёт на левом склоне, а другой на правом, разность меняется сразу на 2. Во втором примере значение 0 недостижимо.
- **Независимые цены.** Одной роли ставим лучшую цену, другой сколь угодно высокую, затем наоборот. Точка до выхода, поэтому последующее падение растёт без предела.
- **Связь с нижними границами L.** Если D1 > D2 при всех x, то в точке минимума D1 имеем L1 = D1 > D2 ≥ L2. Значит, L1 > L2 необходимо, но недостаточно.

## Что доказывает общую цену

1. **Тождество.** Один снимок и символ, то есть один ключ, поток, h и срок. Обе роли получают один и тот же ответ `tape.read`. Совпадения символа или причины `gap` мало.
2. **Свежесть.** К сроку h + ожидание доказано, что последняя сделка перед h была не раньше h − 2000.

**Номер сделки для одной точки не нужен.** Какая бы сделка ни была последней, цена у ролей одна. Этим случай отличается от пары времён в №296.

Допустимые завершения перебраны по миллисекундам, их судил `tape.read`:

| Что известно к сроку | Причина в отчёте | Может ли цена оказаться устаревшей |
|---|---|---|
| Шаг 1500, метка сделки n на h, в том числе ровно в срок | `gap` | нет |
| Шаг 1500, n раньше h, точный номер в h неизвестен | `gap` | нет |
| Шаг 1500, метка на h опоздала на 1 мс | `no_boundary` | **да** |
| Шаг 1500, видна только сделка n+1 после h | `gap` | **да** |
| Шаг 3000, метка n−1 на h − 2000, в том числе ровно в срок | `gap` | нет |
| Шаг 3000, метка n−1 на h − 2001 или опоздала на 1 мс | `gap` | **да** |

- При шаге до 2000 мс свежесть доказывает пара меток: n−1 на предыдущей точке и n на h.
- Сама причина `gap` свежести не доказывает, даже при шаге 1500.

## Перебор

| Пара ролей | Путей | Строгий порядок | Нестрогий | Равны всегда | Меняется |
|---|---:|---:|---:|---:|---:|
| A+B против A и денег | 2880 | 1170 | 228 | 9 | 1473 |
| A+B против A+C | 8640 | 2615 | 837 | 25 | 5163 |

- Формула совпала с перебором x от 1 до 300 на всех 11 520 путях. За последним изломом разность постоянна.
- 36 635 пар просадок после подстановки сделки в `_curve` совпали точно.
- При независимых ценах оба знака получились на всех 11 520 путях по той же формуле. На самом `_curve` это проверено в двух примерах.
- Среди путей с меняющимся порядком нижние границы различались в 1347 из 1473 и в 4522 из 5163. Вычитать их и называть победителя было бы ошибкой.
- Обратных случаев, когда порядок строгий, а нижние границы равны или говорят иное, нет.
- 32 теста `equity_grid`, `shared_drawdown`, `tick_horizon`, `shared_stream`, `isolated_curve` прошли.

Гипотезы из критерия не опровергнуты. Доли относятся только к выбранным путям и не говорят о частоте на рынке.

## Когда отказаться от сравнения

- Ключи, потоки или h различаются, либо свежесть к сроку не доказана.
- Область разности содержит оба знака. Если ноль лишь на краю, допустимо только «не хуже».
- У роли есть ещё один пропуск: другая позиция, вторая точка, неизвестная или запрещённая продажа.
- Проводки не зафиксированы или сами зависят от неизвестной цены.

## Предлагаю

Решение за владельцем блока.

1. Для пары ролей считать границы D1 − D2 по пяти точкам и выводить их отдельной строкой. Просадки каждой роли оставить как есть.
2. Не вычитать нижние границы разных ролей и не сортировать по ним.
3. Приёмка: оба примера, контроль с D и строки таблицы свежести.

## Ограничения

- Одна точка, одна общая позиция в одну единицу, фиксированные проводки. Для нескольких общих пропусков формула не доказана.
- Один снимок. Один символ в разных снимках имеет разные ключи и сроки, этот случай не проверялся.
- Порядок по просадке условный: он верен для этих проводок и ничего не говорит о качестве стратегии.
- Счета собраны из `capital._Account` и `_curve`, без полного прохода от регистрации ролей.
- Формула выведена на бумаге до записи критерия. Первый запуск остановила ошибка в моей синтетической ленте: метка противоречила сделке. Лента и проверка свежести исправлены, критерий не менялся.
- Только синтетика. Расход подписки мне не виден, признаков лимита не было.

## Повтор

Из сборки f3136f6 нужны `tools/enot-eval` и `tools/brain02`. Сохранить код в `paired_gap.py` вне репозитория и запустить `python3 -I -B paired_gap.py <путь к tools>`. Python 3.13, около 70 секунд на четырёх ядрах. SHA-256 файла `7dd0605095cb98317a1233d3fe9250bc1a5b5df18e964c35a4005d9f6aedcab9`. Нулевые счётчики в вывод не попадают.

```python
"""python3 -I -B paired_gap.py <tools сборки f3136f6>. Только синтетика."""
import sys
from collections import Counter
from itertools import product
from multiprocessing import Pool
sys.path[:0] = [sys.argv[1]+"/enot-eval", sys.argv[1]+"/brain02"]
import capital, equity_grid as eq, linked, tick_horizon as tape

I, STEP, WAIT, J = linked.INITIAL, 1500, 1000, 20
P = 1_800_000_000_000
G = eq.Grid(P, P+42*STEP, STEP, WAIT); H = P+J*STEP; CUT = H+WAIT; F = H-tape.AGE
BUY = dict(A=45, B=40, C=30, D=45)
ST = lambda s: "synthetic/trade/v1/"+s
T = lambda s,n,e,p,g: dict(kind="trade",stream=ST(s),seq=n,event_ms=e,price=p,received_ms=g)
M = lambda s,n,e,g: dict(kind="mark",stream=ST(s),last_seq=n,through_ms=e,received_ms=g)
FULL = [(J,H,H+100)]           # n последняя у h; n-1 доказана предыдущей точкой, шаг < 2000

def feed(s, prices, hole=None, x=None):
    """hole — метки вокруг пропуска. x — подставленная цена сделки n."""
    rows = []
    for j, p in enumerate(prices):
        h = P+j*STEP
        if hole is not None and j == J:
            rows += [M(s,*m) for m in hole]
            if x is not None: rows.append(T(s,J,H-1,x,H))
        else:
            rows += [T(s,j,h-500,p,h+100), M(s,j,h,h+100)]
    return rows

def curves(roles, tapes, last):
    """Один снимок и один читатель, отдельный счёт 101 у каждой роли."""
    cfg = tape.contract(P,WAIT,[dict(symbol=s) for s in tapes])
    session = (dict(source=[{},dict(id="s")],tape=cfg),
               dict(future=dict(prices=last,through_ms=P+60000),tape_messages=tapes),None)
    read, due = eq._reader([session]); out = []
    for role in roles:
        acc = capital._Account(I)
        for s in role: acc.apply(P,[(("s",s),(None,BUY[s],None,1))],[],[])
        acc.apply(P+60500,[],[capital.Exit(("s",s),P+60500,last[s],1) for s in role],[0]*len(role))
        res = acc.result(); assert set(r["action"] for r in res["ledger"]) == {"enter","exit"}
        out.append(eq._curve(G,res,read,due))
    return out

def dd(xs):
    peak, d = I, 0
    for x in xs: peak = max(peak,x); d = max(d,peak-x)
    return d

def parts(c):
    v = c["nodes"]; assert [i for i,x in enumerate(v) if x["missing"]] == [J]
    pre = [x["equity"] for x in v[:J]]; post = [x["equity"] for x in v[J+1:]]; u = v[J]["known"]
    p = max([I]+pre); m = min(post); b = dd(pre+[p]+post)
    return pre, u, post, p, m, b, p-u-b, m-u+b        # плоское дно [a, c]

def D(q, x): return max(q[5], q[6]+q[5]-x, x-q[7]+q[5])
def bounds(q, r):
    knots = {1}|{max(1,k) for k in (*q[6:],*r[6:])}
    vals = {x: D(q,x)-D(r,x) for x in knots}
    lo, hi = min(vals.values()), max(vals.values())
    return lo, hi, min(x for x in vals if vals[x]==lo), min(x for x in vals if vals[x]==hi)
def order(lo, hi):
    return ("равны" if lo == hi == 0 else "строгий" if lo > 0 or hi < 0 else
            "нестрогий" if lo == 0 or hi == 0 else "меняется")

def line(v0, dip, at, after, end): return [v0]*8+[dip]*2+[v0]*(J-10)+[at]+[after]*3+[end]*(40-J-4)
APATH = list(product((45,70),(20,45),(45,),(20,45,70),(30,45)))
BPATH = list(product((42,),(1,20,42),(1,20,40,42,70),(5,20,42,70),(20,42)))
CPATH = [(30,30,30,30,30),(30,10,45,30,30),(30,30,12,8,33)]

def case(job):
    roles, a, b, c = job
    path = dict(A=line(*a),B=line(*b),C=line(*c)); last = {s:p[-1] for s,p in path.items()}
    base = {s: feed(s,path[s]) for s in "BC"}
    go = lambda x=None: curves(roles, dict(A=feed("A",path["A"],FULL,x),**base), last)
    one, two = go(); q, r = parts(one), parts(two); lo, hi, xl, xh = bounds(q,r)
    full = [dd(q[0]+[q[1]+x]+q[2])-dd(r[0]+[r[1]+x]+r[2]) for x in range(1,301)]
    n = Counter(formula=(min(full),max(full)) == (lo,hi) and full[-1] == full[-2] and max(1,q[7],r[7]) < 300)
    n["попытки"] += 1
    n["дыры"] += len(set(full)) != hi-lo+1
    for x in {1,xl,xh,300}:
        e = [z["drawdown"]["exact"] for z in go(x)]
        assert e == [D(q,x),D(r,x)] and e[0]-e[1] == full[x-1]; n["подстановки"] += 1
    L = [z["drawdown"]["lower"] for z in (one,two)]
    assert all(z["drawdown"]["upper"] is None for z in (one,two))
    assert L == [min(D(z,x) for x in range(1,301)) for z in (q,r)]
    k = order(lo,hi); n[k] += 1
    s = lambda v: (v>0)-(v<0)
    if k == "строгий": n["строгий, нижние не так"] += s(lo) != s(L[0]-L[1])
    if k == "меняется" and L[0] != L[1]: n["меняется, нижние различны"] += 1
    n["разность нижних вне границ"] += not lo <= L[0]-L[1] <= hi
    # независимые цены: одна роль на своём минимуме, у другой цена велика
    x1 = min(range(1,301),key=lambda x:D(q,x)); x2 = min(range(1,301),key=lambda x:D(r,x))
    n["независимо оба знака"] += D(q,x1)-D(r,1000) < 0 < D(q,1000)-D(r,x2)
    return n

def fresh():
    """Завершения перебираются по времени скрытых сделок, судит tape.read."""
    at = lambda e, g=CUT-100: (("mark",0,e,g))
    end, nxt = ("mark",1,H,H+100), ("trade",2,H+400,H+500)
    sc = {"шаг 1500, метка n у h":(1500,[end]), "шаг 1500, метка n в срок":(1500,[("mark",1,H,CUT)]),
          "шаг 1500, метка n +1 мс":(1500,[("mark",1,H,CUT+1)]),
          "шаг 1500, видна лишь n+1 после h":(1500,[nxt]),
          "шаг 1500, номер в h неизвестен":(1500,[("mark",1,H-100,H),nxt]),
          "шаг 3000, метка n у h":(3000,[end]), "шаг 3000, n-1 у h-2000":(3000,[at(F),end]),
          "шаг 3000, n-1 у h-2001":(3000,[at(F-1),end]), "шаг 3000, n-1 в срок":(3000,[at(F,CUT),end]),
          "шаг 3000, n-1 +1 мс":(3000,[at(F,CUT+1),end])}
    for name,(step,ev) in sc.items():
        rows = [T("A",0,H-step-501,45,H-step), M("A",0,H-step,H-step+100)]
        for kind,n,e,g in ev: rows.append(M("A",n,e,g) if kind == "mark" else T("A",n,e,9,g))
        cfg = tape.contract(P,WAIT,[dict(symbol="A")])
        tape.verify_group([(ST("A"),cfg["from_ms"],cfg["cut_ms"],rows)])
        why = tape.read(H,CUT,ST("A"),rows)[2]; seen = Counter()
        vis = [r for r in rows if r["received_ms"] <= CUT]
        for e in range(H-step,H+400):                  # сделка 1, при необходимости и метка у h
            for tail in ([], [M("A",0,H,H)], [M("A",1,H,H)]):
                v = tape.read(H,CUT,ST("A"),vis+[T("A",1,e,7,CUT)]+tail)
                if v[2] in (None,"stale"): seen[v[2] or f"цена {v[0]}"] += 1
        print(f"{name:34} пропуск {why}; завершения {dict(seen)}")

def show():
    A = [45]*40
    for name,(at,after) in dict(однозначно=(40,20),меняется=(20,42)).items():
        B = [42]*J+[at,after]+[42]*18; last = dict(A=45,B=42)
        go = lambda x=None: curves(("AB","A"),dict(A=feed("A",A,FULL,x),B=feed("B",B)),last)
        one, two = go(); q, r = parts(one), parts(two)
        print("\n",name,"границы",bounds(q,r),order(*bounds(q,r)[:2]),one["drawdown"],two["drawdown"],"P,m,b,a,c",q[3:],r[3:],"u",q[1],r[1])
        every = [[z["drawdown"]["exact"] for z in go(x)] for x in range(1,131)]
        d = [p-s for p,s in every]; assert (min(d),max(d)) == bounds(q,r)[:2]
        print("  нули при x",[x+1 for x,v in enumerate(d) if v==0],"недостижимы",sorted(set(range(min(d),max(d)+1))-set(d)))
        for x in (1,25,44,45,46,55,65,130): print("  x",x,every[x-1],d[x-1])
        # другой поток: вторая роль держит D с теми же оценками, цены x и y независимы
        for x,y in ((45,130),(130,45),(45,45)):
            z = curves(("AB","D"),dict(A=feed("A",A,FULL,x),B=feed("B",B),D=feed("D",A,FULL,y)),dict(last,D=45))
            print("  разные потоки",x,y,[k["drawdown"]["exact"] for k in z])

if __name__ == "__main__":
    fresh(); show()
    jobs = {"AB против A": [(("AB","A"),a,b,CPATH[0]) for a in APATH for b in BPATH],
            "AB против AC": [(("AB","AC"),a,b,c) for a in APATH for b in BPATH for c in CPATH]}
    with Pool() as pool:
        for name, js in jobs.items():
            print("\n",name,len(js),dict(sum(pool.imap_unordered(case,js,8),Counter())))
```
