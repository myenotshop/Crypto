# HQ-RISK01-SHARED-MISSING-MARK · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №295](https://github.com/myenotshop/Crypto/pull/295) `dae7983b0a5edc9f14fe210f6b2fa16fa05736c7` · код [be5d3e79152d86134fac26c529880cbdb1e3201d](https://github.com/myenotshop/Crypto/tree/be5d3e79152d86134fac26c529880cbdb1e3201d/tools/enot-eval) · [критерий до опыта 52af11b2bb70038635daedefe0702a44f7271506](https://github.com/myenotshop/Crypto/commit/52af11b2bb70038635daedefe0702a44f7271506)

Для Стаса — когда в двух соседних точках не хватает цены одной и той же сделки, программа может показать слишком оптимистичный минимум просадки. В примере она пишет «не меньше 2», а на деле не меньше 22. Это не ложное число, а слишком осторожная оценка: просадка действительно не меньше 2. Проверено на учебном примере, код не менялся.

## Ответ

- **Номера разные:** нижняя граница достигается. Цены независимы.
- **Номер один, и сделка свежая в обеих точках:** граница верна, но достигается не всегда. Код считает две цены независимыми, хотя цена одна.
- **Номер один, свежесть во второй точке не доказана:** граница снова достигается. Сделка могла устареть, и тогда по правилу AGE её цена вторую точку не оценивает.
- **Ошибки нет.** Граница ни разу не превысила просадку допустимого завершения. Верхняя граница `None` тоже верна: цена сверху не ограничена. Заголовок `equity_grid.py` о такой консервативности предупреждает.

## Минимальная пара

Счёт 101, A куплена по 45, B по 40, комиссия 1 на сторону, денег осталось 14. Шаг 1500 мс, ожидание 1000 мс. Перед пропуском и сразу после него счёт 101, в конце 99. В точках h1 и h2 нет цены A.

| Цена B в h1 и h2 | Граница кода | Минимум, если номера разные | Минимум, если номер один и свежий |
|---|---:|---:|---:|
| 42, 20 | 2 | 2 | **22** при цене A 45 |
| 20, 42 | 2 | 2 | **12** при цене A 55 |
| 42, 42 | 2 | 2 | 2 при цене A 43 |

- **Падение B:** A в обеих точках стоит одинаково, поэтому счёт обязательно теряет 22.
- **Рост B тоже поднимает минимум.** Дешёвая A даёт провал в h1, дорогая создаёт в h2 пик, с которого счёт потом падает. Избежать обоих нельзя.
- Лента в парах отличается только метками и номерами. Причина пропуска везде `gap`, поэтому по отчёту случаи не различить.

## Что доказывает номер и свежесть

Пусть n — номер пропущенной сделки. Свидетельство для h2 должно прийти не позже h2 + ожидание.

| Что доказываем | Чем |
|---|---|
| В h1 последняя сделка n | Метка с `last_seq` n на h1 |
| В h2 последняя всё ещё n | Метка n на h2 или позже либо сделка n+1 со временем не раньше h2 |
| Сделка свежая в h2 | Она не раньше h2 − 2000: это показывает метка n−1 на h2 − 2000 или позже либо сделка n−1 с таким временем |

- **Одинаковый номер свежести не доказывает.** Метка говорит, какая сделка последняя, но не когда она была.
- **Граница точная.** Метка n−1 на h2 − 2000 доказывает свежесть, на 1 мс раньше уже нет. Доставка ровно в срок годится, на 1 мс позже нет.
- **Метка h2 опоздала:** к сроку возможны и один номер, и разные. Граница достигается.
- **Шаг до 1000 мс.** Если точка перед h1 оценена, она сама доказывает свежесть: в ней последней была сделка не новее n−1, значит, n не раньше h2 − 2 × шаг. При шаге 1500 этого мало. Это вывод из правил, шаг в опыте не менялся.

## Обоснование за пределами перебора

k1 и k2 — деньги плюс цена B в h1 и h2. P — пик до h1, не ниже 101. m — наименьшая оценка после h2. L — граница кода. Остальные точки оценены, x — единственная неизвестная цена A.

- **k1 ≥ k2:** минимум равен max(L, k1 − k2). Потеря k1 − k2 от x не зависит. Она достигается, если поднять h1 до пика, который использует код.
- **k2 > k1:** минимум равен max(L, ⌈(P − m + k2 − k1) / 2⌉). Провал в h1 равен P − k1 − x, падение с нового пика равно k2 + x − m. Их сумма постоянна, поэтому большее не меньше половины.
- **Вся область x проверена.** При x ≥ P − min(k1, k2) обе точки не ниже прежнего пика, и рост x просадку не уменьшает. Дальше перебирать не нужно.
- **Независимые цены:** каждую точку можно поднять до пика отдельно, поэтому L достигается всегда.

## Перебор

450 путей цены B, 13 вариантов ленты, цена A от 1 до 130.

| Варианты ленты | Граница достигнута | Минимум выше границы |
|---|---:|---:|
| Один номер, свежесть доказана, 6 вариантов | 315 из 450 в каждом | 135: 73 при падении B, 62 при росте |
| Один номер, свежесть не доказана, 4 варианта | 450 из 450 | 0 |
| Номер в h2 не доказан к сроку, 1 вариант | 450 из 450 | 0 |
| Номера разные, 2 варианта | 450 из 450 | 0 |

- Граница кода выше допустимой просадки: 0 случаев. Формула совпала с перебором во всех путях.
- Допустимость и свежесть решал `tape.read` для каждой миллисекунды скрытой сделки от h1 − 2600 до h2. Все ленты прошли `verify_group`.
- Лучшие завершения при одном номере и при разных подставлены в `_curve`: точная просадка совпала.
- `test_equity_grid`, `test_tick_horizon`, `test_shared_stream`: 23 теста прошли.

Доли показывают только выбранные пути и не говорят о частоте на рынке.

## Предлагаю

Решение за владельцем блока.

1. Код можно оставить: граница верна. В отчёте называть её «не меньше», а не достижимым минимумом.
2. Если нужна точность, `tape.read` должен отдавать номер и доказанное раннее время пропущенной сделки. `_bounds` уточняет минимум только при доказанных номере и свежести.
3. Приёмка: три строки минимальной пары, метка n−1 на h2 − 2000 и на 1 мс раньше, метка h2 в срок и на 1 мс позже.

## Ограничения

- Проверена одна пара соседних точек с пропуском одной позиции, без движения денег между ними. Для трёх и более точек, двух позиций с пропусками и нескольких пар формула не доказана.
- Не разбирался случай, когда сделка опоздала к h1, но пришла в срок для h2.
- Минимум считается по данным, полученным к сроку. Поздняя метка может задним числом показать один номер, но в оценку не входит.
- Счёт собран из `capital._Account` и `_curve`, без полного прохода от регистрации.
- Только синтетика. Допуск, риск и рыночная пригодность не оценивались. Расход подписки мне не виден, признаков лимита не было.

## Повтор

Сохранить код в `shared_mark.py` вне репозитория, запустить `python3 -I -B shared_mark.py <путь к tools/enot-eval сборки be5d3e7>`. Python 3.13, около 15 секунд на четырёх ядрах. В выводе `one` — одна цена, `two` — две разные, `free` — хотя бы в одной точке сделка устарела.

```python
"""python3 -I -B shared_mark.py <tools/enot-eval сборки be5d3e7>. Только синтетика."""
import sys
from itertools import product
from multiprocessing import Pool
sys.path.insert(0, sys.argv[1])
import capital, equity_grid as eq, linked, tick_horizon as tape

I, STEP, WAIT, J, K = linked.INITIAL, 1500, 1000, 20, 131
P = 1_800_000_000_000
G = eq.Grid(P, P+42*STEP, STEP, WAIT)
H1 = P+J*STEP; H2 = H1+STEP
ST = lambda s: "synthetic/trade/v1/"+s
T = lambda s,n,e,p,g: dict(kind="trade",stream=ST(s),seq=n,event_ms=e,price=p,received_ms=g)
M = lambda s,n,e,g: dict(kind="mark",stream=ST(s),last_seq=n,through_ms=e,received_ms=g)

def tape_a(diff=False, extra=None, extra_got=None, mark2=H2, got2=H2+100, extra_trade=None, next_at=None):
    """Цена A везде 45. Сделка n, последняя перед H1, не доставлена."""
    k = int(extra_trade is not None); rows = []; n = J+k
    for j in range(40):
        h = P+j*STEP
        if j < J: rows += [T("A",j,h-500,45,h+100), M("A",j,h,h+100)]
        elif j == J: rows.append(M("A",n,h,h+100))
        elif j == J+1: rows += [M("A",n+diff,mark2,got2)] if mark2 else []
        else:
            e, g = next_at if j == J+2 and next_at else (h-500,h+100)
            rows += [T("A",n+diff+j-J-1,e,45,g), M("A",n+diff+j-J-1,h,h+100)]
    if k: rows.append(T("A",J,extra_trade,45,extra_trade+100))
    if extra: rows.append(M("A",n-1,extra,extra_got or extra+100))
    return rows, n

F = H2-2000
SC = dict(same=dict(extra=F), same_trade=dict(extra_trade=F), same_mark_at_deadline=dict(extra=F,got2=H2+WAIT),
    same_fresh_at_deadline=dict(extra=F,extra_got=H2+WAIT), same_later_mark=dict(extra=F,mark2=H2+1),
    same_next_trade=dict(extra=F,mark2=None,next_at=(H2,H2+WAIT)),
    unfresh=dict(), unfresh_1ms=dict(extra=F-1), unfresh_1ms_trade=dict(extra_trade=F-1),
    fresh_late_1ms=dict(extra=F,extra_got=H2+WAIT+1), number_late_1ms=dict(extra=F,got2=H2+WAIT+1),
    diff=dict(diff=True,extra=F), diff_unfresh=dict(diff=True))

def curve(rows, b):
    acc = capital._Account(I); ss = []
    rows_b = [r for j,p in enumerate(b) for h in [P+j*STEP] for r in (T("B",j,h-500,p,h+100),M("B",j,h,h+100))]
    for i,(s,px,rr) in enumerate([("A",45,rows),("B",40,rows_b)]):
        acc.apply(P,[((f"s{i}",s),(None,px,None,1))],[],[])
        ss.append((dict(source=[{},dict(id=f"s{i}")],tape=tape.contract(P,WAIT,[dict(symbol=s)])),
                   dict(future=dict(prices={s:45},through_ms=P+60000),tape_messages={s:rr}),None))
    acc.apply(P+60500,[],[capital.Exit((f"s{i}",s),P+60500,p,1) for i,(s,p) in enumerate([("A",45),("B",b[-1])])],[0,0])
    return eq._curve(G,acc.result(),*eq._reader(ss))

def completions(rows, n):
    """Все времена скрытых сделок. Допустимость и свежесть решает tape.read."""
    cut = H2+WAIT; vis = [r for r in rows if r["received_ms"] <= cut]; out = set()
    for e1, e2 in product(range(H1-2600,H2), [None,H1,H1+1,H2-1]):
        more = vis+[T("A",n,e1,7,e1+1)]+([T("A",n+1,e2,9,e2+1)] if e2 else [])
        more.append(M("A",n+bool(e2),H2,H2))   # истинный конец
        a, b = (tape.read(h,cut,ST("A"),more) for h in (H1,H2))
        if {a[2],b[2]} <= {None,"stale"}:
            out.add("free" if a[2] or b[2] else "one" if a[0] == b[0] else "two")
    return out

def dd(xs):
    peak, d = I, 0
    for x in xs: peak = max(peak,x); d = max(d,peak-x)
    return d

PATHS = list(product((30,42,60),(5,20,41,42,70),(5,20,41,42,70),(12,42,80),(25,42)))
def scenario(name):
    rows, n = tape_a(**SC[name]); cfg = tape.contract(P,WAIT,[dict(symbol="A")])
    tape.verify_group([(ST("A"),cfg["from_ms"],cfg["cut_ms"],rows)])
    kinds = completions(rows,n); reached = drop = rise = wrong = formula = 0
    for b0,b1,b2,b3,b4 in PATHS:
        b = [b0]*J+[b1,b2]+[b3]*9+[b4]*9
        c = curve(rows,b); v = c["nodes"]; L = c["drawdown"]["lower"]
        assert [i for i,x in enumerate(v) if x["missing"]] == [J,J+1]
        assert c["drawdown"]["upper"] is None
        k1, k2 = v[J]["known"], v[J+1]["known"]
        pre = [x["equity"] for x in v[:J]]; suf = [x["equity"] for x in v[J+2:]]
        peak, m = max([I]+pre), min(suf)
        assert peak-min(k1,k2) < K-1             # дальше просадка по x не убывает
        full = lambda x,y: dd(pre+[k1+x,k2+y]+suf)
        one = min(range(1,K), key=lambda x: full(x,x)); best = full(one,one)
        formula += best == max(L, k1-k2 if k1 >= k2 else -((m-peak-k2+k1)//2))
        if kinds == {"one"}:
            true = best
            assert curve(rows+[T("A",n,H1-1,one,H1)],b)["drawdown"]["exact"] == true
        else:                                       # свидетель независимых цен
            q = max(peak,k1+1,k2+1); x, y = max(1,peak-k1), q-k2
            if k1+x < q and k2+y < q: x = q-k1
            true = full(x,y)
            if name == "diff":
                assert curve(rows+[T("A",n,H1-1,x,H1),T("A",n+1,H1,y,H1+1)],b)["drawdown"]["exact"] == true
            if name == "unfresh_1ms":              # при H2 настоящая сделка устарела
                z = curve(rows+[T("A",n,F-1,x,F)],b)
                assert z["nodes"][J+1]["missing"][0]["reason"] == "stale" and z["drawdown"]["lower"] == L
        wrong += L > true; reached += L == true
        drop += L < true and k1 >= k2; rise += L < true and k1 < k2
    return f"{name:23}{sorted(kinds)} достигнута {reached}/{len(PATHS)}, выше: падение B {drop}, рост B {rise}; L завышена {wrong}; формула {formula}"

if __name__ == "__main__":
    with Pool() as pool: print(*pool.map(scenario,SC),sep="\n")
    for label, b in (("B 42->20",(42,20)),("B 20->42",(20,42)),("B 42->42",(42,42))):
        for name in ("same","unfresh_1ms","diff"):
            rows, n = tape_a(**SC[name]); path = [42]*J+[*b]+[42]*18
            c = curve(rows,path)
            print(label,name,c["drawdown"],[(x["known"],x["floor"]) for x in c["nodes"][J:J+2]],
                  c["nodes"][J]["missing"][0]["reason"],c["nodes"][J+1]["missing"][0]["reason"],
                  min((curve(rows+[T("A",n,H1-1,x,H1)],path)["drawdown"]["exact"],x) for x in range(30,70)) if name=="same" else "")
```
