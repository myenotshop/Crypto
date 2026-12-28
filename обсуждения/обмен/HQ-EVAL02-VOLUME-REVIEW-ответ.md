# ENOT-SKR5-ACK HQ-EVAL02-VOLUME-REVIEW

Черновик. Первичная позиция до сверки.

## 1. Первичная позиция

Записана отдельным коммитом до открытия `v2.json`, `v3.json`, `final.json`, отчёта и сценариев verify. До этого я прочла планы и код, поэтому числа внутри планов видела: 4,169 против 4,382 для v2 на 240 H и 0,58 против 4,38 для ровного эффекта. Предложение v3 разделить обычную часть и потерю я тоже видела до своего варианта. Мой вариант развивает его и от него не независим. Другую ветку опыта не читала.

**Что считаю верным**
- Отбор и контроль идут на независимых потоках. Остановки входят в знаменатель и только сужают успех.
- Граница v2 законна для выровненных независимых групп: ставка 0,0075 оставляет множитель положительным при −126.
- Граница v3 законна при её паспорте. Параметр 632 на H не меньше разброса любого из шести миров. Замена пропуска потерей идёт в худшую сторону.

**Где ошибка или слабое место**
1. v1 на 240 H. При потере с частотой 1% выборка без единой потери выпадает с вероятностью 0,99^240 = 9,0%. Разброс тогда мал, среднее около +1, и t-интервал объявляет победу. Ожидаю ложные победы около 9% в мире tail.
2. v2 платит лишнее. Победа требует обеих длин сразу, поэтому делить ошибку между длинами 6 и 12 не нужно: достаточно порога ln 40 вместо ln 80 при тех же 5% на два направления.
3. Произведение множителей v2 допускает проверку в любой момент (неравенство Вилля). Запрет раннего успеха для такой статистики не нужен и стоит календаря.
4. Гейт меряет ложную победу и мощность. Ложное отклонение полезной версии критерием не ограничено.
5. Паспорт v3 — строка, которую передаёт вызывающий. Код не может заметить потери сериями или режим длиннее шести H.
6. H — это 10 дней. 1 440 H равны 39 годам, 2 880 H — 79 годам, 240 H — 6,6 года. Для календаря рынка непригодны все три срока.

**План моего итогового прогона, зафиксирован до него.** Поток 9201 для `trial`, 5 000 повторов на ячейку. Поток 9202 для `breaks`, 4 000 повторов. Разведка шла на потоках 9101–9105, сроки выбраны по ней. Критерий прежний: верх ложных побед ≤5%, низ мощности ≥80%, точные границы, поправка 0,05/36. Провал любой ячейки варианта означает провал варианта. Для A и B победа с бесполезной версией в списке не считается успехом.
- **A.** Отбор на 300 H, затем одна версия до 1 080 H, порог ln 40, проверка каждые 60 H.
- **B.** Без отдельного отбора: все 20 версий сразу до 900 H, порог ln(20/0,025) = ln 800.
- **Bshared.** То же до 1 440 H, у всех 20 версий общие шоки и потери.

```python
"""Независимая рецензия EVAL02. Только синтетика. python3 -I -B review.py <каталог eval02> <режим>"""
import sys, math, json
import numpy as np
from scipy.stats import beta, binom, norm
sys.path.insert(0, sys.argv[1])
import eval02 as old, v2, v3

REG = 632.                      # тот же параметр разброса на H, что в v3; блок 6 H
QS = (.0005, .0115)             # заранее выбранные частоты потери для ставки
EDGES = np.concatenate([np.arange(0, .06, .00025), [.06]])
A, B = EDGES[:-1], EDGES[1:]
LAM = np.maximum(4.5-100*(A+B)/2, 0)/REG

def logs(reg, bad):
    """Нижняя граница log e-value на каждом кратном 60 сроке, минимум по всем p."""
    k = np.arange(60, reg.shape[1]+1, 60)
    s = reg.reshape(len(reg), -1, 60).sum(2).cumsum(1)[..., None]
    c = bad.reshape(len(bad), -1, 60).sum(2).cumsum(1)[..., None]
    n = k[None, :, None]
    def loss(a, b):
        parts = [np.where(q < a, c*np.log(q/b)+(n-c)*np.log((1-q)/(1-np.minimum(a, .999999))), 0.) for q in QS]
        return np.logaddexp(*parts)-math.log(2)
    e = LAM*(s-5-n*(100*B+.1))-REG*LAM**2*n/2+loss(A, B)
    # p >= 0.06: только частота потерь; LR растёт по p, если c/n <= 0.06
    end = np.where(c[..., 0] <= .06*n[..., 0], loss(np.array([.06]), np.array([.06]))[..., 0], -np.inf)
    return np.minimum(e.min(2), end)

def certify(net, miss, logthr):
    """Срок первой победы (0 = нет). Остановки прежние; удаление лучшего H прежнее."""
    reg, seen = v3.split_any(net, miss)
    low = net-100*miss
    k = np.arange(60, net.shape[1]+1, 60)
    cum = low.reshape(len(net), -1, 60).sum(2).cumsum(1)
    top = np.maximum.accumulate(low.reshape(len(net), -1, 60).max(2), 1)
    gap = miss.reshape(len(net), -1, 60).sum(2).cumsum(1)
    halted = np.logical_or.accumulate((cum < -4*k) | (20*gap > k), 1)
    ok = (logs(reg, seen | miss) >= logthr) & (cum-top > .1*(k-1)) & ~halted
    return np.where(ok.any(1), k[ok.argmax(1)], 0)

def split_any(net, miss):
    loss = net < -50; reg = net+100*loss
    if (loss & miss).any() or reg.min() < -26 or reg.max() > 31: raise ValueError('domain')
    return reg, loss
v3.split_any = split_any

def cp(k, n, a): return (float(beta.ppf(a, k, n-k+1)) if k else 0., float(beta.isf(a, k+1, n-k)) if k < n else 1.)

def floor():
    """Потолок мощности ЛЮБОГО теста при допущениях v2: блоки b независимы, H в [-126,31], среднее <=0."""
    e = 4/130
    for b in (6, 12):
        for a in (.05, 1/80):
            need = math.ceil(math.log(.8/a)/-math.log1p(-e))*b
            print(f'v2-class b={b} alpha={a:.4f}: N>={need}; потолок мощности N=240 {min(1,a*(1-e)**(-240//b)):.3f}, N=2880 {min(1,a*(1-e)**(-2880//b)):.3f}')
    for a in (.05, .025, 1/80):
        z = norm.isf(a)+norm.ppf(.8)
        print(f'gauss-класс 632/H, alpha={a:.4f}: N>={math.ceil(z*z*632/16/6)*6}')
    print('P(нет потерь за 240 H, p=1%)', .99**240, ' v2 макс. log N=240', 20*math.log1p(.0075*30.9), 'порог', math.log(80))
    print('v3 полуширина N=240/1440', [math.sqrt(2*632*math.log(80)/n) for n in (240, 1440)],
          'верх p при 0 потерь', [1-80**(-1/n) for n in (240, 1440)])

def breaks(seed, reps):
    """Те же нулевые средние, но нарушено допущение, которое код не видит."""
    rng = np.random.default_rng(seed)
    for L in (1, 6, 12, 24, 60):
        hit = {'v2': 0, 'v3': 0, 'мой': 0}
        for _ in range(reps//100):
            for name, N in (('v2', 2880), ('v3', 1440), ('мой', 1080)):
                d = (2*rng.binomial(8, .5, (100, N))-8)*.25
                bad = np.repeat(rng.random((100, N//L)) < .04, L, 1)
                x = d+4-100*bad; m = np.zeros_like(bad)
                if name == 'мой':
                    hit[name] += int((certify(x, m, math.log(40)) > 0).sum()); continue
                o = v2.decide(x, m)[0] if name == 'v2' else v3.decide(x, m, v3.LAW)[0]
                hit[name] += int((o == 'win').sum())
        print(f'серия потерь {L} H, p=4%, среднее 0:', {k: (v/reps, round(cp(v, reps, .05/24)[0], 4)) for k, v in hit.items()})
    for L, shift in ((6, 3), (24, 0), (60, 0)):
        hit = {'v2': 0, 'v3': 0, 'мой': 0}
        for _ in range(reps//100):
            for name, N in (('v2', 2880), ('v3', 1440), ('мой', 1080)):
                z = np.repeat(2*rng.integers(0, 2, (100, N//L+1))-1, L, 1)[:, shift:shift+N]
                x = (2*rng.binomial(8, .5, (100, N))-8)*1.+10*z; m = np.zeros(x.shape, bool)
                if name == 'мой':
                    hit[name] += int((certify(x, m, math.log(40)) > 0).sum()); continue
                o = v2.decide(x, m)[0] if name == 'v2' else v3.decide(x, m, v3.LAW)[0]
                hit[name] += int((o == 'win').sum())
        print(f'режим {L} H, сдвиг {shift}, среднее 0:', {k: (v/reps, round(cp(v, reps, .05/24)[0], 4)) for k, v in hit.items()})

def trial(seed, reps, D, NA, NI, NS, only=-1):
    """A: выбор на D, затем один вариант до NA. B: все 20 сразу до NB, порог 20/alpha.
    shared: у всех 20 одни и те же шоки, сбои и потери (худший случай для B)."""
    rows = []
    for j, w in enumerate(old.WORLDS):
        for alt in (0, 1):
            if only not in (-1, 2*j+alt): continue
            edge = np.zeros(20)
            if alt: edge[-4:] = 4.
            r1, r2, r3 = (np.random.default_rng([seed, j, alt, z]) for z in range(3))
            got = {'A': [], 'B': [], 'Bshared': []}; good = 0
            for _ in range(reps//50):
                x, m = old.generate(r1, w, (50, 20, D)); x += edge[None, :, None]
                p = old.choose(x, m, False); good += int((edge[p] > 0).sum())
                y, g = old.generate(r2, w, (50, NA))
                t = certify(y+edge[p, None], g, math.log(40))
                got['A'] += [(a, bool(edge[q] > 0)) for a, q in zip(t, p)]
                for name, NB in (('B', NI), ('Bshared', NS)):
                    y, g = old.generate(r3, w, (50, 20 if name == 'B' else 1, NB))
                    y = (y+edge[None, :, None]).reshape(-1, NB)
                    g = np.broadcast_to(g, (50, 20, NB)).reshape(-1, NB)
                    t = certify(y, g, math.log(800)).reshape(50, 20)
                    t = np.where(t == 0, 10**9, t)
                    first = t.min(1)
                    for i in range(50):
                        won = np.flatnonzero(t[i] == first[i]) if first[i] < 10**9 else []
                        # любая бесполезная среди названных = ложный вывод
                        got[name].append((int(first[i]) if len(won) else 0, bool(len(won) and (edge[won] > 0).all())))
            for name, z in got.items():
                win = sum(a > 0 for a, _ in z); hit = sum(bool(a > 0 and u) for a, u in z)
                k = int(hit if alt else win); lo, hi = cp(k, reps, .05/36)
                tm = [a if a else (dict(A=NA, B=NI, Bshared=NS)[name]) for a, _ in z]
                rows.append(dict(arm=name, world=w[0], alt=alt, event=k, n=reps, rate=k/reps, bound=round(lo if alt else hi, 4),
                    ok=bool(lo >= .8 if alt else hi <= .05), wrong=int(win-hit), mean_H=round(float(np.mean(tm)), 1), good_picks=good if name == 'A' else None))
                print(json.dumps(rows[-1]), flush=True)

mode = sys.argv[2]
if mode == 'floor': floor()
if mode == 'breaks': breaks(int(sys.argv[3]), int(sys.argv[4]))
if mode == 'trial': trial(*map(int, sys.argv[3:]))
```
