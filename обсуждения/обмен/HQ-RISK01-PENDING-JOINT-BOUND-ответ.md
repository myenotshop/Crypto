# HQ-RISK01-PENDING-JOINT-BOUND · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №327](https://github.com/myenotshop/Crypto/pull/327) 4f2b44c99cfbb3ba781ff471f15687a4922145ca · код [92562e6782ccb96197129446c5ead19e8f10c15f](https://github.com/myenotshop/Crypto/tree/92562e6782ccb96197129446c5ead19e8f10c15f/tools/enot-eval) · [критерий до опыта 96126284d72e1eec506dac5b027190be8acb7564](https://github.com/myenotshop/Crypto/commit/96126284d72e1eec506dac5b027190be8acb7564)

Для Стаса — пока ответа о покупке нет, доказанной можно считать меньшую из двух просадок: «если купили» и «если отказали». Каждую надо считать по всему участку целиком. В учебном примере так доказано падение на 21, а выбор лучшего и худшего счёта отдельно в каждый момент даёт только 2. Данные учебные, код проекта не менялся.

## Правило

D — попытка купить C, p — получен ответ, w — ожидание. Срез h — конец миллисекунды h, цены строго до h. Окно ожидания — срезы D…p−w−1. K — цена и комиссия C. R — счёт при отказе, F — при покупке: до D они равны, с D F = R + цена C − K. Начальный счёт тоже пик.

- **J, целые пути:** меньшая из просадок R и F на всём участке до p−w−1.
- **P, покадрово:** наибольшее падение от худшего счёта на раннем срезе к лучшему на позднем.

**P ≤ J ≤ настоящая просадка.** Любое падение, найденное покадрово, есть и на пути R, и на пути F, поэтому P не больше J. Настоящий путь — один из двух, поэтому J не больше его просадки.

**Когда J точна.** Оба исхода допустимы, K известна, все нужные цены получены в срок. Тогда при меньшем из исходов просадка ровно J, и до ответа обещать больше нельзя.

## Где подходы расходятся

Счёт в начале 101, до заявки 100. B куплена по 40, C стоит 50, комиссия 1. Первое число в строке — срез до заявки.

| Пример | R | F | J | P |
|---|---|---|---|---|
| C не меняется, комиссия 1 | 100, 120, 100 | 100, 119, 99 | 20 | 19 |
| то же без комиссии | 100, 120, 100 | 100, 120, 100 | 20 | 20 |
| **падения в разных срезах** | 100, 80, 100 | 100, 99, 79 | **21** | **2** |
| общее дно | 100, 100, 80 | 100, 99, 79 | 21 | 21 |
| пик 121 до заявки | 120, 80, 100 | 120, 99, 79 | 40 | 21 |
| пик внутри ожидания | 100, 120, 80, 120 | 100, 119, 99, 79 | 40 | 20 |

**Минимальный пример** при начальном счёте 101 — один срез до заявки и два в ожидании:

- С комиссией 1 достаточно, чтобы B сдвинулась на 1 при неизменной C: R 102, 101 и F 101, 100. J = 1, P = 0.
- Без комиссии нужны встречные движения: R 100, 101 и F 101, 100. J = 1, P = 0.
- При одном срезе в ожидании разницы нет никогда: пик у путей общий, поэтому J = P.

**Когда равенство гарантировано:**

- F = R на всём окне;
- главный пик обоих путей был до заявки, и оба достигают дна в одном срезе.

Если C не меняется, P теряет не больше комиссии.

## Последний срез до ответа

B стоит 20 только в срезе 4, заявка в срезе 1, w = 5.

| Ответ получен | Окно | J | После ответа: отказ / покупка |
|---|---|---|---|
| 9 | 1…3 | 1 | 21 / 22 |
| 10 | 1…4 | 21 | 21 / 22 |
| 11 | 1…5 | 21 | 21 / 22 |

При ответе в 9 срез 4 уже относится к одному известному пути. Записывать его падение в раннюю J нельзя. Ответ ровно в h+w считается своевременным.

Сборка во всех трёх случаях отметила без ответа те же срезы. Поле `drawdown_by_deadline` у неё при этом пусто, хотя 21 при ответе в 10 и 11 доказано к сроку. **J может заполнить этот пробел.**

## Пропуски и одинаковые метки

В примере «падения в разных срезах»:

| Что пропало | J | P | Почему |
|---|---|---|---|
| C в первом срезе ожидания | 21 | 1 | дно R известно без C, дно F позже |
| C во втором | 2 | 2 | падение F не доказано |
| B в первом | 1 | 1 | падение R не доказано |
| B во втором | 2 | 2 | падение F не доказано |
| B в первом, цена пришла ровно в срок | 21 | 2 | пропуска нет |
| B в первом, на 1 мс позже срока | 1 | 1 | поздняя цена не используется |

- При пропуске сначала берётся нижняя граница каждого пути, затем меньшая из двух.
- Две сделки B по 20 и 40 в одной мс: счёт видит только 40, J = 1.
- Сделка в мс заявки попадает в следующий срез, а не в срез D.

## Сверка с перебором

J считалась функцией сборки `_curve` с шагом 1 мс. Отдельный код заново строил счёт по сообщениям и перебирал все пары срезов и все значения пропущенных цен от 1 до 31.

| Проверка | Полные цены | Задержки и потери |
|---|---|---|
| миров | 40 000 | 18 572 |
| J не равна перебору | 0 | 0 |
| J больше просадки одного из путей | 0 | 0 |
| P > J | 0 | 0 |
| все цены известны, но J не точна | 0 из 40 000 | 0 из 4 388 |
| J изменилась после удаления всего, что пришло с p | 0 | 0 |
| P < J | 8 799 | 2 639 |

Во втором столбце из 40 000 созданных миров пропущены те, где у пути больше двух срезов с неизвестной ценой: полный перебор там слишком велик. Доли описывают мои генераторы, а не рынок.

Потери P двух видов. Лучший и худший счёт берутся с разных путей: 7 400 миров. Для каждой пары срезов исход выбирается заново: 1 684 мира. Поэтому выбирать один исход на пару срезов недостаточно, нужен один на весь участок.

## Где J нельзя применять

- **Частичное исполнение.** При половине объёма в том же примере просадка 11,5, меньше J = 21. P = 2 остаётся верной и здесь.
- **Цена покупки неизвестна до ответа.** Если C куплена по 20 вместо 50, просадка 20, тоже меньше 21. Тогда минимум нужно брать и по возможным ценам.
- **Пропуски цен.** J верна, но может быть не самой сильной: если в соседних срезах действует одна и та же сделка, правило сборки `shared_marks` дало больше в 32 мирах.

## Предлагаю для приёмки

Решение за владельцем блока.

1. Вести до ответа два состояния, «отказ» и «покупка», у каждого свой пик и своя просадка. J — меньшая просадка. Одного прохода достаточно.
2. Хранить J отдельно от оценки после ответа, с последним срезом p−w−1. После ответа её не переписывать.
3. Контрольные числа: 21 против 2; комиссия 20 против 19; ответ 9, 10, 11 даёт 1, 21, 21.
4. При частичном исполнении или неизвестной цене покупки J не показывать.

## Ограничения

- Одна открытая позиция, одна заявка, без выходов и следующих заявок. Окна до 9 срезов, цены 1…12.
- Проводки обоих путей заданы напрямую, полная регистрация плана не запускалась.
- После первого запуска исправлено одно обращение к полю сборки в моём стенде. Критерий и расчёт не менялись.
- Восемь связанных модулей тестов сборки прошли: 56 из 56.
- Только синтетика, без вывода о стратегии. Расход подписки мне не виден, признаков лимита не было.

## Повтор

Из сборки 92562e6 нужны `tools/enot-eval` и `tools/brain02`. Сохранить код в `joint.py` вне репозитория и запустить `python3 -I -B joint.py <полный путь к tools> 40000`. Python 3.13, один процесс, около минуты; без числа — 6000 миров, несколько секунд. SHA-256 файла `0196b270517e7a1d3b43265dd7406025e1d460bb519543d2c052f1b60eed6e3e`.

```python
"""python3 -I -B joint.py <tools сборки 92562e6> [число миров]. Только синтетика."""
import random, sys
from collections import Counter
from copy import deepcopy
from itertools import product
sys.path[:0] = [sys.argv[1]+"/enot-eval", sys.argv[1]+"/brain02"]
import equity_grid as eq

T, M0, B, C = 10**6, eq.linked.INITIAL, ("s", "B"), ("s", "C")
STREAM = {k: "synthetic/trade/v1/"+k for k in "BC"}

# Мир: сделки (событие, цена, получено) и границы {срез: получено}; None в получении — потеря.
def rows(sym, w):
    out = [dict(kind="trade", stream=STREAM[sym], seq=n, event_ms=T+e, price=p, received_ms=T+g)
           for n, (e, p, g) in enumerate(w[sym]) if g is not None]
    return out+[dict(kind="mark", stream=STREAM[sym], through_ms=T+h, received_ms=T+g,
                     last_seq=sum(e < h for e, *_ in w[sym])-1) for h, g in w["m"+sym].items() if g is not None]

def curves(w, last, msgs=None):
    """Узлы сборки с шагом 1 мс для отказа (0) и покупки (1)."""
    msgs = msgs or {s: rows(s, w) for s in "BC"}
    session = (dict(source=[None, dict(id="s")], tape=dict(cut_ms=T+10**5, streams=STREAM)),
               dict(future=dict(prices=dict(B=1, C=1), through_ms=T+10**6), tape_messages=msgs), None)
    read, due = eq._reader([session])
    b, k = w["costB"], w["K"]
    led = [dict(key=B, action="enter", at_ms=T, before=M0, after=M0-b)]
    buy = led+[dict(key=C, action="enter", at_ms=T+w["D"], before=M0-b, after=M0-b-k)]
    grid = eq.Grid(T, T+last, 1, w["w"])
    acc = [dict(ledger=l, cash=l[-1]["after"], fees=0) for l in (led, buy)]
    return [eq._curve(grid, a, read, due) for a in acc], acc, session, grid

# Собственный расчёт, без функций сборки.
def price(w, s, h, timely=True):
    n = sum(e < h for e, *_ in w[s])-1
    if not timely:
        return w[s][n][1]
    cut = h+w["w"]
    got = lambda g: g is not None and g <= cut
    if not got(w[s][n][2]):
        return None
    ok = any(got(g) and t >= h and sum(e < t for e, *_ in w[s])-1 == n for t, g in w["m"+s].items())
    return w[s][n][1] if ok or n+1 < len(w[s]) and got(w[s][n+1][2]) else None

def paths(w, last, timely=True):
    """Пары (известная часть, число неизвестных цен)."""
    res = [], []
    for h in range(last+1):
        b, c = price(w, "B", h, timely), price(w, "C", h, timely)
        base = M0-w["costB"]
        res[0].append((base+(b or 0), b is None))
        res[1].append((base+(b or 0)-w["K"]+(c or 0), (b is None)+(c is None)) if h >= w["D"] else res[0][-1])
    return res

def dd(v):
    return max([0]+[a-b for i, a in enumerate(v) for b in v[i:]]+[M0-b for b in v])

def least(path, top):
    """Полный перебор неизвестных: сумма n положительных цен это любое целое от n."""
    holes = [i for i, (_, n) in enumerate(path) if n]
    best = None
    for f in product(*(range(path[i][1], top) for i in holes)):
        v = [k for k, _ in path]
        for i, x in zip(holes, f):
            v[i] += x
        best = dd(v) if best is None else min(best, dd(v))
    return best

def frame(R, F):
    """P: худший счёт раннего среза минус лучший счёт позднего. Неизвестный лучший счёт дном не бывает."""
    lo = [M0]+[min(a+n, b+m) for (a, n), (b, m) in zip(R, F)]
    hi = [None]+[None if n or m else max(a, b) for (a, n), (b, m) in zip(R, F)]
    return max([0]+[lo[i]-hi[j] for j in range(len(hi)) if hi[j] is not None for i in range(j+1)])

def pairwise(R, F):
    """Q: исход один на пару срезов, но для каждой пары свой. Только полные цены."""
    r, f = ([M0]+[k for k, _ in x] for x in (R, F))
    return max(min(r[i]-r[j], f[i]-f[j]) for j in range(len(r)) for i in range(j+1))

indep = lambda c: c.get("independent_lower", c["drawdown"]["lower"])
known = lambda path: not any(n for _, n in path)

def world(rng, clean):
    n, D, w = rng.randint(4, 9), rng.randint(1, 3), rng.randint(0, 5)
    fee = rng.choice((0, 1, 2)); cost = rng.randint(3, 8)
    x = dict(D=D, w=w, costB=rng.randint(4, 9), K=cost+fee, fee=fee, cost=cost, last=max(D, n-1))
    late = lambda: rng.randint(0, w) if clean else rng.choice((0, 0, 0, w, w, w+1, w+4, None))
    flat = rng.random() < .15
    for s in "BC":
        ev = sorted(rng.choice(range(x["last"]+3)) for _ in range(rng.randint(2, 7)))
        tr = [(-1, cost if s == "C" else x["costB"], -1)]
        tr += [(e, cost if flat and s == "C" else rng.randint(1, 12), e) for e in ev]
        if not clean:
            tr = tr[:1]+[(e, p, None if (g := late()) is None else e+g) for e, p, _ in tr[1:]]
        x[s] = tr
        x["m"+s] = {h: None if (g := late()) is None else h+g for h in range(x["last"]+4)}
    return x

def check(seed, clean, c):
    w = world(random.Random(seed), clean)
    last = w["last"]                       # p-w-1
    p = last+w["w"]+1
    R, F = paths(w, last)
    if max(sum(1 for _, n in x if n) for x in (R, F)) > 2:
        return
    c["миров"] += 1
    (r, f), *_ = curves(w, last)
    for mine, his in ((R, r), (F, f)):
        assert mine == [(v["known"], len(v["missing"])) for v in his["nodes"]], ("срез", seed)
    J, brute = min(indep(r), indep(f)), min(least(R, 32), least(F, 32))
    assert J == brute, ("перебор", seed, J, brute)
    true = [dd([k for k, _ in x]) for x in paths(w, last, False)]
    strong = min(r["drawdown"]["lower"], f["drawdown"]["lower"])
    P = frame(R, F)
    assert P <= J <= strong <= min(true), ("порядок", seed, P, J, strong, true)
    full = known(R) and known(F)
    c["все цены известны"] += full
    c["P < J"] += P < J
    c["больше с учётом одной сделки в соседних срезах"] += strong > J
    if full:
        assert J == min(true), ("точность", seed)
        Q = pairwise(R, F); assert P <= Q <= J
        c["P < Q"] += P < Q; c["Q < J"] += Q < J
        a, b = ([M0]+[k for k, _ in x] for x in (R, F))
        if a == b:
            c["условие F = R"] += 1; assert P == J
        pre = max(a[:w["D"]+1])
        if pre >= max(a) and pre >= max(b) and any(a[t] == min(a) and b[t] == min(b) for t in range(w["D"]+1, len(a))) \
                and true == [pre-min(a), pre-min(b)]:
            c["условие общего дна"] += 1; assert P == J
        if all(y == x-w["fee"] for x, y in zip(a[w["D"]+1:], b[w["D"]+1:])):
            c["C не менялась"] += 1; c["C не менялась, P < J"] += P < J
            assert J-P <= w["fee"]
    # Стереть всё, что получено с p и позже, и заменить поздние цены.
    cut = {s: [m for m in rows(s, w) if m["received_ms"] < T+p] for s in "BC"}
    (r2, f2), *_ = curves(w, last, cut)
    assert (indep(r2), indep(f2)) == (indep(r), indep(f)), ("поздний факт", seed)
    # Ранние границы не уменьшаются, ответ может только добавить.
    prev = 0
    for h in range(last+1):
        g = min(eq._bounds(x["nodes"][:h+1])["lower"] for x in (r, f)); assert g >= prev; prev = g
    c["после ответа больше J: отказ"] += indep(r) > J; c["после ответа больше J: покупка"] += indep(f) > J

def simple(bs, cs, D=1, w=5, costB=40, K=51, miss=()):
    """Цена bs[h], cs[h] действует в срезе h; сделка в h-1."""
    x = dict(D=D, w=w, costB=costB+1, K=K, last=len(bs)-1)
    for s, v in (("B", bs), ("C", cs)):
        x[s] = [(h-1, p, None if s+str(h) in miss else h-1) for h, p in enumerate(v)]
        x["m"+s] = {h: h for h in range(len(v))}
    return x

def show(name, x):
    R, F = paths(x, x["last"]); (r, f), *_ = curves(x, x["last"])
    J = min(indep(r), indep(f)); assert J == min(least(R, 90), least(F, 90))
    t = lambda q: " ".join("?" if n else str(k) for k, n in q)
    print(f"{name}: отказ [{t(R)}] {indep(r)} · покупка [{t(F)}] {indep(f)} · J {J} · P {frame(R, F)}")
    return J

def smallest():
    """Весь малый набор: пик до заявки M, затем n срезов; изменения R и F от -2 до 2, комиссия отдельно."""
    for n in (1, 2):
        best, bad = {}, Counter()
        for fee in (0, 1):
            for v in product(range(-2, 3), repeat=2*n):
                a = [(M0+d, 0) for d in v[:n]]; b = [(M0+d+g-fee, 0) for d, g in zip(v[:n], v[n:])]
                J, P = min(dd([k for k, _ in q]) for q in (a, b)), frame(a, b)
                assert P <= J
                if P < J:
                    bad[fee] += 1; size = sum(map(abs, v))
                    if size < best.get(fee, (99,))[0]:
                        best[fee] = size, "R", [k for k, _ in a], "F", [k for k, _ in b], "J", J, "P", P
        print(f"срезов в ожидании {n}: различий {dict(bad)} из {5**(2*n)} на комиссию; минимум {best}")

def reserves(x, p, deny):
    """Действующая разметка резерва в сборке: что она сообщает к сроку."""
    (_, _), acc, session, grid = curves(x, x["last"]+4)
    a = deepcopy(acc[0 if deny else 1])
    dec = [dict(key=B, action="reserve", amount=x["costB"]), dict(key=C, action="reserve", amount=x["K"])]
    batch = dict(status="atomic_batch", variants=[dict(accounts=dict(local=dict(
        settled=a, decisions=dec, released=[dict(key=C, at_ms=T+p)] if deny else [])))])
    eq.annotate_reserves(grid, [session], batch, [dict(snapshot="s", uid="B", at_ms=T, proof_ms=T),
                                                  dict(snapshot="s", uid="C", at_ms=T+x["D"], proof_ms=T+p)])
    v = batch["variants"][0]["accounts"]["local"]["valuation"]
    late = [n["at_ms"]-T for n in v["nodes"] if n["entry_after_deadline"]]
    return late, v["drawdown_by_deadline"], v["drawdown"]["lower"]

if __name__ == "__main__":
    smallest()
    print("Примеры, первый срез до заявки")
    show("комиссия", simple([40, 60, 40], [50, 50, 50]))
    show("без комиссии", simple([40, 60, 40], [50, 50, 50], K=50))
    main = [40, 20, 40], [50, 70, 30]
    show("разные срезы", simple(*main))
    show("общее дно", simple([40, 40, 20], [50, 50, 50]))
    show("пик до заявки 121", simple([60, 20, 40], [50, 70, 30]))
    show("пик внутри", simple([40, 60, 20, 60], [50, 50, 70, 10]))
    for m in ("C1", "C2", "B1", "B2"):
        x = simple(*main); s, h = m[0], int(m[1])
        x[s][h] = (*x[s][h][:2], None)
        for t in list(x["m"+s]):
            if t > h: x["m"+s][t] = t
        show("пропала "+m, x)
    x = simple(*main); x["B"][1] = (0, 20, 1+x["w"]); show("цена B1 ровно в срок", x)
    x["B"][1] = (0, 20, 2+x["w"]); show("цена B1 на 1 мс позже", x)
    x = simple([40, 40, 40], [50, 50, 50]); x["B"] = [(-1, 40, -1), (0, 20, 0), (0, 40, 0)]
    show("20 и 40 в одной мс", x)
    x = simple([40, 40, 40], [50, 50, 50]); x["B"] = [(-1, 40, -1), (1, 20, 1)]
    show("сделка в мс заявки", x)
    print("Ответ и последний срез: дно обоих путей 20 только в срезе 4, w=5")
    y = simple([40, 40, 40, 40, 20, 40, 40, 40, 40, 40, 40, 40], [50]*12)
    for p in (9, 10, 11):
        z = dict(y, last=p-y["w"]-1); J = show(f"ответ {p}, окно 1..{z['last']}", z)
        for deny in (1, 0):
            late, by, retro = reserves(z, p, deny)
            print("   сборка", "отказ" if deny else "покупка", "без ответа к сроку", late, "по сроку", by, "после", retro)
            assert late == list(range(1, z["last"]+1))
    half = [M0, 100, (80+99)/2, (100+79)/2]
    print("частичное 1/2 в «разных срезах»: просадка", dd(half), "· цена покупки 20 вместо 50:", dd([M0, 100, 129, 109]))
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
    for clean in (True, False):
        c = Counter()
        for seed in range(n):
            check(seed, clean, c)
        print("полные цены" if clean else "задержки и потери", dict(c))
```
