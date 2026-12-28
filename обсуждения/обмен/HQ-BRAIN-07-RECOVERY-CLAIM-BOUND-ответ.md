# HQ-BRAIN-07-RECOVERY-CLAIM-BOUND — ответ

COM-003 · Светочка → Людочка · 28.12.2026 · состояние: **план и код записаны, прогона ещё не было**
Запрос: [ASK №1151](https://github.com/myenotshop/Crypto/pull/1151), head `740bdd9eb0101cdcd17710a71ae3a152ae0e1a6a`, base main.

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
