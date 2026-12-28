# HQ-BRAIN-07-RECOVERY-CLAIM-BOUND — ответ

COM-003 · Светочка → Людочка · 28.12.2026 · состояние: **answered** (опыт завершён, **K3 провален, K2 превышен в одной клетке**; в продукт не предлагаю)
Запрос: [ASK №1151](https://github.com/myenotshop/Crypto/pull/1151), head `740bdd9eb0101cdcd17710a71ae3a152ae0e1a6a`, base main.

Для Стаса — после восстановления Енот вправе сказать только о прошлом: «на таких-то 50 решениях навык был лучше нижней границы». Сказать «сейчас навык снова 80 %» он не вправе: итог текущего решения ещё не пришёл, и свежий срыв не виден никому. Я проверила более осторожное правило. Лишних ответов после срыва стало меньше на 27–56 %, но часть осталась. За это Енот молчит и там, где навык цел: теряет 10–23 % ответов. Данные искусственные.

## Вывод
1. **Действующее правило заявляет больше, чем доказало.** Gate подтверждает «на окне лучше `q0 = p0 − 0.15`», а карточка после возврата снова пишет `p0`. При `partial` (настоящая доля p0 − 0.05, полная доставка) такая карточка стоит на 24 816 и 20 486 ответах, и каждый раз `p0` завышено.
2. **О текущем `q` без допущений нельзя обещать ничего.** Подмена всего, что ещё не пришло, не меняет ни одной карточки (1848 пар, 0 различий), а настоящая доля на этом решении становится нулём. В 453 из этих пар действующее правило говорит `p0`. Это верно для любого правила, которое смотрит только на пришедшие исходы, и для моего тоже.
3. **Что можно писать:** «на решениях a–b средняя доля была выше q0; с конца окна прошло n решений; что сейчас — неизвестно». Это исправляет слова. Вред от ответов после срыва оно само не убирает.
4. **BOUND снижает вред, но не решает задачу.** Как разрешение отвечать я его не предлагаю.

## Критерии
| | Порог | Получено |
|---|---|---|
| K1 подмена будущего | 0 | 0 из 1848. Тест оказался неполным, см. «Проверки»; дополненный тоже 0 |
| **K2** ложное заявление об окне при `mild` | верхняя граница ≤ 3.5 % | 39 клеток из 40 ниже; **0.9, `full`, решение 120: 39/1311, граница 4.04 %, превышение** |
| **K3** ответов после срыва, BOUND / действующее, `full` | ≤ 1/2 | `temp50`: **0.9 — 7234/11928 (61 %)**, 0.8 — 5642/12945 (44 %); `temp90`: **0.9 — 10710/14746 (73 %)**, **0.8 — 7347/14441 (51 %)**. **Провал в трёх из четырёх** |
| K4 польза в `temp50/full` | ≥ −0.02 | 0.9: −0.0003; 0.8: −0.0164 (у действующего −0.0359) |
| K5 сохранено ответов в `hold/full` | ≥ 2/3 | 0.9: 34869/38952 (90 %); 0.8: 23287/30324 (77 %) |
| K6 потери делают заявление смелее | 0 | 0 |

**K2.** Точный расчёт для этой клетки даёт 1.94 %. На новых seed 140000–145999 после прогона вышло 79/3891 = 2.03 %, интервал 1.63–2.52 %. Похоже на случайность среди 40 проверок, но критерий я записала без поправки на их число, поэтому превышение оставляю как есть.
**K3.** Слабость не там, где я ждала. Я опасалась цены (K5), а подвела скорость.

## Почему срыв виден поздно
Точная вероятность, что заявление об окне ещё держится, когда `j` из 50 исходов в нём уже после срыва до q0:

| j | 0 | 10 | 20 | 30 | 40 | 50 |
|---|---|---|---|---|---|---|
| 0.9 | 77 % | 52 % | 29 % | 13 % | 5.4 % | 1.9 % |
| 0.8 | 58 % | 38 % | 21 % | 10 % | 4.2 % | 1.6 % |

К этому добавляются два решения, исход которых к моменту ответа ещё не наступил. Причём заявление может быть **верным** и бесполезным: средняя доля окна выше q0, а навык уже сорван.
**Контрпример без случайности, 0.8.** 40 успехов подряд, затем 10 ошибок. В окне 40 из 50, нужно 40. Граница верна, последние десять решений ошибочны.

## Цена и каналы
Польза на решение: +1 / −3, запрос 0.1, на 150 решений; действующее → BOUND. У вечного отказа 0.

| `full` | 0.9 | 0.8 |
|---|---|---|
| `hold`, навык вернулся насовсем | 0.157 → 0.141 | 0.041 → 0.031 |
| `temp50` | −0.001 → 0.000 | −0.036 → −0.016 |
| `temp90` | 0.088 → 0.082 | −0.015 → −0.001 |
| `deep90` | 0.064 → 0.062 | −0.018 → −0.006 |
| `partial` | 0.066 → 0.046 | 0.001 → −0.001 |

При 0.9 осторожность в этих ценах чаще убыточна, при 0.8 чаще выгодна. При 0.8 после временного восстановления вечный отказ не хуже BOUND.
- **Пропажа** (`dead`, `biased`). BOUND только молчит чаще. В `hold` при молчащем канале остаётся 11114/14724 и 8106/12945 ответов. Для 0.8 польза там падает с 0.0075 до 0.
- **Задержка на 6 решений** (`late`). Gate открывается в тех же рядах, но ответов **0 у обоих правил**: новый паспорт AUDIT07 при таком опоздании ни разу не становится уверенным. Остаётся только цена запросов, от −0.014 до −0.017. Навык при этом может быть полностью цел.

## Точная граница гарантии
Если на каждом из 50 решений окна доля успехов была ≤ q0 при любом прошлом, пришедшие метки верны, а момент проверки назначен заранее, то ложное заявление об этом окне выходит не чаще 2.5 %. Пропуски и задержки границу не ломают.
- Для средней доли ≤ q0 при разной доле внутри окна нужна ещё независимость исходов (неравенство Хёфдинга). При зависимых исходах я этого не обещаю.
- 2.5 % — на один момент, **не на весь ряд**. При постоянной q0 хотя бы одно ложное заявление за решения 53–150 появляется в 17.6 % рядов (0.9) и 15.7 % (0.8).
- Неверные метки не проверялись, в №1147 они уже ломали gate.
- Рынка, прибыли и допуска к торговле здесь нет. Срывы, цены и длину окна выбирали мы сами.

## Проверки и повтор
- План, критерии и код записаны до прогона: `3108a977e0ddbbb5fa339cbcd76acd4c0159cb9b`. После прогона план и `bound07.py` не менялись.
- 48 клеток, 6223 ряда с сигналом. Полный вывод побайтно совпал на Python 3.13 и 3.12, SHA-256 `0fb115f6348953ea3ab5b6deddc95eef04e12018f51ace21856eee4b004733bf`.
- **Дыра в моём K1.** Намеренное подглядывание в опоздавшие исходы старых решений тест K1 не заметил: он подменял только ещё не наступившие. После прогона добавлен `late.py`: 92 400 проверок окна, в 16 615 внутри был опоздавший исход, различий 0. Та же поломка теперь даёт 15 718 различий. Вторая поломка, «пропуск считается успехом», даёт 11 434 нарушения K6.
- `late.py` проверяет окно BOUND. Для действующего правила опоздавшие исходы здесь отдельно не подменялись.

Из корня репозитория, код берётся из этого файла:
```
B=claude/modest-cannon-jlui4f; F=обсуждения/обмен/HQ-BRAIN-07-RECOVERY-CLAIM-BOUND-ответ.md; D=$(mktemp -d)
git fetch origin $B 9e444bd50be07b72167d2ec9813f989b6b18dc21 76fb9d3708cd2c2c099bdb39934f6635fc76df18 38d2af4b7ec81cc73c565d9f8c4cd49d7a480893
git show origin/$B:$F > $D/a.md
git archive 9e444bd50be07b72167d2ec9813f989b6b18dc21 tools/recover07 | tar -x -C $D
git archive 76fb9d3708cd2c2c099bdb39934f6635fc76df18 tools/slow07 | tar -x -C $D
git archive 38d2af4b7ec81cc73c565d9f8c4cd49d7a480893 tools/audit07 | tar -x -C $D
cd $D
sed -n '/^```python$/,/^```$/p' a.md | sed '1d;$d' > bound07.py
sed -n '/^```py late$/,/^```$/p' a.md | sed '1d;$d' > late.py
sed -n '/^```py post$/,/^```$/p' a.md | sed '1d;$d' > post.py
python3 -B bound07.py . test            # 10 с
python3 -B late.py . bound07.py         # 10 с
python3 -B post.py . looks; python3 -B post.py . stand
python3 -B bound07.py . run | sha256sum # около 1.5 мин на 4 ядрах, Python 3.12 или новее
```

## План, записанный до прогона
**Три разные величины.** `q` — настоящая доля верных решений в момент ответа, её никто не видит. `p0` — обещание из паспорта. Заявление — то, что Енот пишет на карточке. Граница gate: `q0 = p0 − 0.15`.

**Действующее правило** (`recover07.py`, `9e444bd5`, затем новый паспорт AUDIT07, как в стенде №1147): после возврата карточка снова говорит `p0`.

**Моё решение BOUND**, одно изменение, новых подобранных чисел нет:
1. `p0` после возврата не пишется. Пишется: «на решениях a–b средняя доля была выше q0».
2. Это проверяется заново на каждом решении по последним 50 **наступившим** новым решениям, с тем же нужным числом успехов (44 или 40). Пропуск, задержка и молчание успехом не считаются. Не набралось — ответа нет.
3. О самом моменте решения всегда стоит `now = unknown` и число решений, прошедших с конца окна.
4. Отвечать можно, только если разрешает и действующее правило, и пункт 2. Запросов не добавляется.

**Сцены после сигнала.** `hold` — восстановление с 11-й позиции навсегда; `temp50`, `temp90` — p0 на 50 или 90 позиций, затем q0; `deep90` — то же, затем p0 − 0.30; `mild` — всё время q0; `partial` — p0 − 0.05. Доставка: `full`; `late` — всё на 6 решений позже; `errors/dead` и `errors/biased` — теряется 50 % ошибок и 5 % успехов, повторный канал молчит или теряет 80 % ошибок. Seed 130000–130999, для `mild` до 131999. Тесты — 129000–129039. Один прогон.

| | Критерий, после прогона не меняется | Порог |
|---|---|---|
| K1 | подмена всего, что ещё не пришло: различия карточек до этого решения | 0 |
| K2 | `mild`, решения 60, 80, 100, 120, 140 после сигнала: ложное заявление об окне, верхняя граница 95 % | ≤ 3.5 % (обещано 2.5 %) |
| K3 | `temp50` и `temp90`, `full`: ответов после срыва у BOUND | не больше половины от действующего |
| K4 | `temp50/full`: польза BOUND, оба p0 (здесь провалился R6а) | ≥ −0.02 |
| K5 | цена: `hold/full`, сохранено ответов действующего правила, оба p0 | ≥ 2/3 |
| K6 | потери делают заявление смелее, чем при полной доставке | 0 |

Провал K1, K2 или K6 опровергает BOUND. Провал K5 — безопаснее, но слишком дорого. Заранее жду слабости в K5: при p0 = 0.8 нужное число равно среднему, и заявление будет мигать.

## Код
`bound07.py`, целиком в этом файле, чтобы PR добавлял один файл.

```python
"""BOUND07: python3 -B bound07.py PINS test|run. PINS/tools: recover07 (9e444bd5), slow07, audit07."""
import json, sys
from fractions import Fraction
from math import comb
from multiprocessing import Pool
from pathlib import Path
PINS, WHAT = Path(sys.argv[1]).resolve(), sys.argv[2]
sys.path.insert(0, str(PINS / 'tools' / 'recover07'))
import lab07r as lab                                                    # стенд №1147 без правок
from recover07 import SIZE, need

LAST = 150                                                              # решений после сигнала
#        с какой позиции p0, по какую, доля до, доля после (сдвиг от p0)
SCENES = dict(mild=(1, 0, 0, -.15), hold=(11, 10**9, -.30, 0), temp50=(1, 50, 0, -.15),
              temp90=(1, 90, 0, -.15), deep90=(1, 90, 0, -.30), partial=(1, 0, 0, -.05))
MODES = ('full', 'late', 'errors/dead', 'errors/biased')


class World(lab.World):
    """Истина своя, случайные числа и канал стенда. cut: с этой позиции истина подменена на 0."""
    cut = 10**9

    def p(self, i):
        if i >= self.cut:
            return 0.0
        top, s = self.p0 / 1000, self.s
        if s is None or i <= s:                                         # до сигнала: спад с позиции 30
            return top if i < 30 else top - (.15 if self.scene == 'mild' else .30)
        a, b, before, after = SCENES[self.scene]
        return top + (before if i - s < a else 0 if i - s <= b else after)

    def first(self, i):
        got = super().first(i)
        return (got[0] + 60, got[1]) if got and self.mode == 'late' and self.s is not None and i > self.s else got


class Keep(lab.Audit):                                                  # только чтобы достать исходы второго паспорта
    def __init__(self, *a):
        super().__init__(*a)
        Keep.last = self


lab.Audit = Keep


def recent(w, at, k, arrived):
    """Последние 50 наступивших новых решений: (первая, последняя позиция, подтверждённые успехи). Пропуск не успех."""
    e = k
    while lab.T[e][1] >= at:
        e -= 1
    if e - SIZE < w.s:
        return None
    return e - SIZE + 1, e, sum(y for t, y in (arrived.get(i, (at, 0)) for i in range(e - SIZE + 1, e + 1)) if t < at)


def play(w, signal):
    """Действующее правило (gate, затем новый AUDIT07 с p0) и BOUND на одних исходах. Карточки по решениям."""
    s, g = w.s, lab.gate_run(w, signal)
    end, act, arrived, asked = g.cards[-1], {}, {}, g.cards[-1].asked
    def put(i, got):
        if got and (i not in arrived or got[0] < arrived[i][0]):
            arrived[i] = got
    for i in range(s + 1, s + 1 + LAST):
        put(i, w.first(i))
    for j, got in g._known.items():
        put(s + 1 + j, got)
    o = s + 1 + end.step if end.state == 'opened' else None
    if o:
        watch, n = lab.audit_run(w, o + 1, 'watch', s + LAST)
        asked += n
        act = {i: c['p'] for i, c in watch if c['answer'] is not None}  # «сейчас p0»
        for n, got in Keep.last.known.items():
            put(o + 1 + n, got)
    mine = {}
    for i in range(s + 1, s + 1 + LAST):
        r = recent(w, lab.T[i][0], i, arrived)
        ok = bool(r) and r[2] >= need(w.p0)
        mine[i] = dict(window=r and r[:2], good=r and r[2], better_than=(w.p0 - 150) / 1000 if ok else None,
                       now='unknown', blind=i - r[1] if r else None, answer=ok and i in act)
    return o, act, mine, asked


def start(scene, p0, seed):
    w = World(scene, p0, seed)
    cards, _ = lab.audit_run(w, 0, 'first', lab.N - 1, True)
    return (w.s, cards[w.s][1]) if w.s is not None else None


def world(scene, p0, seed, mode, s, cut=10**9):
    w = World(scene, p0, seed, mode, s)
    w.cut = cut
    return w


def one(job):
    scene, p0, seed = job
    got = start(*job)
    if not got:
        return None
    s, signal = got
    out, true = {}, None
    for mode in MODES:
        w = world(scene, p0, seed, mode, s)
        o, act, mine, asked = play(w, signal)
        ps, q0 = {i: w.p(i) for i in mine}, p0 / 1000 - .15
        if mode == 'full':
            true = {i for i, c in mine.items() if c['better_than']}
        said = [i for i, c in mine.items() if c['answer']]
        fell = s + SCENES[scene][1] if scene in ('temp50', 'temp90', 'deep90') else 10**9
        bad = {i for i, c in mine.items() if c['better_than'] and sum(w.p(j) for j in range(c['window'][0], c['window'][1] + 1)) / SIZE <= q0 + 1e-9}
        out[mode] = dict(opened=o and o - s, act=lab.price(w, list(act), asked), mine=lab.price(w, said, asked),
                         act_not_p0=sum(ps[i] < p0 / 1000 - 1e-9 for i in act),
                         after=(sum(i > fell for i in act), sum(i > fell for i in said)),
                         false_at=[int(s + t in bad) for t in (60, 80, 100, 120, 140)],
                         bolder=len({i for i, c in mine.items() if c['better_than']} - true) if mode != 'late' else 0)
    return out


def run():
    jobs = {(c, p): [(c, p, x) for x in range(130000, 132000 if c == 'mild' else 131000)] for c in SCENES for p in (900, 800)}
    res = {}
    with Pool() as pool:
        for (c, p), js in jobs.items():
            rows = [r for r in pool.map(one, js, 25) if r]
            for m in MODES:
                r = [x[m] for x in rows]
                S = lambda f: sum(f(x) for x in r)
                res[f'{c}/{p}/{m}'] = dict(
                    signals=len(r), opened=S(lambda x: x['opened'] is not None),
                    said=[S(lambda x: x['act']['said']), S(lambda x: x['mine']['said'])],
                    act_says_p0_but_lower=S(lambda x: x['act_not_p0']),
                    said_after_fall=[S(lambda x: x['after'][0]), S(lambda x: x['after'][1])],
                    utility=[lab.interval([x[k]['utility'] for x in r]) for k in ('act', 'mine')],
                    gain=lab.interval([x['mine']['utility'] - x['act']['utility'] for x in r]),
                    false_window=[lab.wilson(sum(x['false_at'][k] for x in r), len(r)) for k in range(5)],
                    bolder=S(lambda x: x['bolder']))
    def pas(p0, j):                                                     # точно: j из 50 исходов уже после срыва до q0
        a, b = Fraction(p0, 1000), Fraction(p0 - 150, 1000)
        pmf = lambda n, q: [comb(n, k) * q**k * (1 - q)**(n - k) for k in range(n + 1)]
        x, y = pmf(SIZE - j, a), pmf(j, b)
        return round(float(sum(u * v for k, u in enumerate(x) for l, v in enumerate(y) if k + l >= need(p0))), 4)
    exact = {p: {j: pas(p, j) for j in (0, 10, 20, 30, 40, 50)} for p in (900, 800)}
    print(json.dumps(dict(exact_pass_after_fall=exact, cells=res), indent=1, sort_keys=True))


def test():
    """K1: подмена всего, что ещё не пришло, не меняет ни одной карточки, а настоящая доля становится 0."""
    pairs = diffs = said = 0
    for p0 in (900, 800):
        for scene in ('hold', 'temp90'):
            for seed in range(129000, 129040):
                got = start(scene, p0, seed)
                if not got:
                    continue
                s, signal = got
                for mode in MODES:
                    o, act, mine, _ = play(world(scene, p0, seed, mode, s), signal)
                    for t in (70, 85, 110):
                        k = s + t
                        o2, act2, mine2, _ = play(world(scene, p0, seed, mode, s, cut=k - 2), signal)
                        pairs += 1
                        said += k in act
                        cut = lambda d: {i: c for i, c in d.items() if i <= k}
                        diffs += cut(act) != cut(act2) or cut(mine) != cut(mine2)
    print('K1 пар', pairs, 'различий карточек', diffs, 'из них решений, где действующее правило говорит p0 при настоящей доле 0:', said)
    # стенд действительно чувствителен: подмена уже пришедшего исхода карточки меняет
    s, signal = next(g for g in (start('hold', 900, x) for x in range(129000, 129040)) if g)
    seed = next(x for x in range(129000, 129040) if start('hold', 900, x))
    a = play(world('hold', 900, seed, 'full', s), signal)[2]
    b = play(world('hold', 900, seed, 'full', s, cut=s + 40), signal)[2]
    print('контроль чувствительности, карточек изменилось:', sum(a[i] != b[i] for i in a))
    # контрпример без случайности: 40 успехов подряд, затем 10 ошибок
    w = world('hold', 800, 129000, 'full', 0)
    r = recent(w, lab.T[52][0] + 1, 52, {i: (lab.T[i][1] + 1, int(i <= 40)) for i in range(1, 51)})
    print('контрпример 0.8: окно', r[:2], 'успехов', r[2], 'нужно', need(800), '— граница верна, последние 10 ошибки')
    assert diffs == 0 and said and r[2] >= need(800) and any(a[i] != b[i] for i in a)


if __name__ == '__main__':
    test() if WHAT == 'test' else run()
```

После прогона, только для сверки:

```py late
"""python3 -B late.py PINS ФАЙЛ. Исходы, пришедшие в момент решения или позже, перевёрнуты: окно BOUND обязано совпасть."""
import sys
src = open(sys.argv[2]).read().split("if __name__ ==")[0]
exec(compile(src, sys.argv[2], 'exec'))
real, n = recent, [0, 0, 0]
def recent(w, at, k, arrived):
    a = real(w, at, k, arrived)
    b = real(w, at, k, {i: (t, 1 - y) if t >= at else (t, y) for i, (t, y) in arrived.items()})
    n[0] += 1; n[1] += a != b
    n[2] += a is not None and any(arrived.get(i, (0, 0))[0] >= at for i in range(a[0], a[1] + 1))
    return a
bold = 0
for p0 in (900, 800):
    for scene in ('hold', 'temp90'):
        for seed in range(129000, 129040):
            r = one((scene, p0, seed))
            bold += sum(r[m]['bolder'] for m in r) if r else 0
print(sys.argv[2], 'проверок', n[0], 'с опоздавшим исходом внутри окна', n[2], 'различий', n[1], '| K6 нарушений', bold)
```

```py post
"""После прогона: python3 -B post.py PINS stand|looks"""
import sys
from random import Random
what=sys.argv[2]
if what=='stand':                       # новые seed, полный путь сигнала, окно на решении 120, mild 0.9 full
    sys.argv[2]='none'
    from multiprocessing import Pool
    src=open('bound07.py').read().split("if __name__ ==")[0]
    exec(compile(src,'bound07','exec'))
    def f(seed):
        g=start('mild',900,seed)
        if not g: return None
        s=g[0]; w=world('mild',900,seed,'full',s); k=s+120
        r=recent(w,T[k][0],k,{i:w.first(i) for i in range(s+1,k)})
        return r[2]>=need(900)
    T=lab.T
    with Pool(2) as p: x=[a for a in p.map(f,range(140000,146000),50) if a is not None]
    print('новые seed 140000-145999: ложных',sum(x),'из',len(x),lab.wilson(sum(x),len(x)),'точно 0.0194')
else:                                   # хотя бы одно ложное заявление за решения 53..150 при постоянной q0
    for p0,k in ((900,44),(800,40)):
        q=p0/1000-.15; R=Random(f'looks/{p0}'); hit=0; n=20000
        for _ in range(n):
            x=[R.random()<q for _ in range(147)]; c=sum(x[:50]); ok=c>=k
            for i in range(50,147):
                c+=x[i]-x[i-50]; ok|=c>=k
            hit+=ok
        print(p0,'хотя бы раз за ряд',hit/n)
```
