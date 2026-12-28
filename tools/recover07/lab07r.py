"""Стенд RECOVER07. Искусственные ряды, без сети.

  python3 -B lab07r.py ЗАКРЕПЛЁННОЕ > results.json
ЗАКРЕПЛЁННОЕ — папка с tools/slow07 (76fb9d37) и tools/audit07 (38d2af4b).
"""
import heapq
import json
import sys
from math import comb, sqrt
from multiprocessing import Pool
from pathlib import Path
from random import Random
from statistics import mean, median, stdev

PINS = Path(sys.argv[1]).resolve() / 'tools'
sys.path[1:1] = [str(PINS / 'slow07'), str(PINS / 'audit07')]
from audit07 import Audit                                        # noqa: E402  детектор без правок
from slow07 import N, passport                                   # noqa: E402

from recover07 import SIZE, TICKS, WINDOWS, Gate, need           # noqa: E402

LIMITS = json.loads((PINS / 'slow07' / 'calibration.json').read_text())
SEEDS, MANY = range(110000, 112000), range(110000, 118000)
STEP, HORIZON, AFTER, PRICE, BUDGET = 10, 20, 150, .1, 10
SCENES = ('stable', 'mild', 'strong', 'fade', 'recover', 'false20', 'false50', 'partial')
MODES = ('full', 'errors/clean', 'errors/dead', 'errors/biased')
LIES = ('lie_first', 'lie_audit')
T = tuple((STEP * i, STEP * i + HORIZON) for i in range(N + AFTER + TICKS + N))
BACK = dict(stable=1, recover=11, false20=11, false50=1)         # первая позиция с долей p0 после сигнала


def chance(scene, p0, i, s):
    """Доля успехов на позиции i; s — позиция сигнала или None."""
    top, low, deep = p0 / 1000, p0 / 1000 - .15, p0 / 1000 - .30
    if scene == 'stable':
        return top
    if scene == 'fade':
        return top - .30 * min(max(i - 20, 0), 60) / 60
    if s is None or i <= s or scene in ('mild', 'strong'):
        return top if i < 30 else low if scene == 'mild' else deep
    j = i - s
    if scene == 'partial':
        return top - .05
    start, end = dict(recover=(11, 10 ** 9), false20=(11, 30), false50=(1, 50))[scene]
    return deep if j < start else top if j <= end else low


class World:
    """Истина и доставка. Одни и те же случайные числа для всех доставок и методов."""

    def __init__(self, scene, p0, seed, mode='full', s=None):
        self.scene, self.p0, self.seed, self.mode, self.s = scene, p0, seed, mode, s
        r = [Random(f'recover07/{seed}/{p0}/{k}') for k in ('truth', 'first', 'audit')]
        self.u = [r[0].random() for _ in T]
        self.f = [(r[1].random(), r[1].random()) for _ in T]
        self.a = [(r[2].random(), r[2].random()) for _ in T]

    def p(self, i):
        return chance(self.scene, self.p0, i, self.s)

    def y(self, i):
        return int(self.u[i] < self.p(i))

    def first(self, i):
        """(когда, что сказано) либо None. До сигнала доставка всегда полная и верная."""
        y, (lost, lie) = self.y(i), self.f[i]
        if self.s is not None and i > self.s:
            if self.mode.startswith('errors') or self.mode == 'lie_audit':
                if lost < (.05 if y else .50):
                    return None
            if self.mode == 'lie_first' and lie < .5:
                y = 1
        return T[i][1] + 1, y

    def answer(self, i):
        y, (lost, wait) = self.y(i), self.a[i]
        if self.mode == 'errors/dead' or self.mode == 'errors/biased' and lost < (.05 if y else .80):
            return None
        return 1 + int(20 * wait), 1 if self.mode == 'lie_audit' else y


def audit_run(w, start, role, stop, first=False):
    """AUDIT07 по штатному порядку: advance, затем card. Возвращает [(позиция, карточка)] и число запросов."""
    claim = passport(f'{w.scene}/{w.seed}/{role}', 1, w.p0, T[start:start + N])
    a = Audit(claim, BUDGET, f'recover07/lottery/{w.seed}/{role}', LIMITS[str(w.p0)], 'audit')
    queue, cards = [], []
    for n in range(min(N, stop - start + 1)):
        i = start + n
        while queue and queue[0][0] <= T[i][0]:
            t, k, y, back = heapq.heappop(queue)
            a.observe(k, t, y, back)
        at, asks = a.advance()
        for k in asks:
            got = w.answer(start + k)
            if got:
                heapq.heappush(queue, (at + got[0], k, got[1], True))
        cards.append((i, a.card(at)))
        if first and w.s is None and cards[-1][1]['why'] == 'weakened':
            w.s = i
        got = w.first(i)
        if got:
            heapq.heappush(queue, (got[0], n, got[1], False))
    return cards, len(a.asked)


def gate_run(w, signal, known=False):
    """Карточки gate. known — все исходы приходят верно сразу после срока."""
    s = w.s
    g, queue, asks_total = Gate(signal, w.p0, 1, T[s + 1:s + 1 + TICKS]), [], 0
    for i in range(s + 1, s + 1 + TICKS):
        while queue and queue[0][0] <= T[i][0]:
            t, at, y, back = heapq.heappop(queue)
            g.observe(at, t, y, back)
        card, asks = g.advance()
        for at in asks:
            got = w.answer(at // STEP)
            if got:
                heapq.heappush(queue, (card.at + got[0], at, got[1], True))
        if card.state != 'waiting':
            break
        got = (T[i][1] + 1, w.y(i)) if known else w.first(i)
        if got:
            heapq.heappush(queue, (got[0], T[i][0], got[1], False))
    return g


def price(w, said, asked):
    """Цена на 150 решений после сигнала. said — позиции с ответом."""
    s, hits = w.s, [w.y(i) for i in said]
    held = [i for i in range(s + 1, s + 1 + AFTER) if w.p(i) * 1000 >= w.p0 - 1e-6]
    talk = set(said)
    return dict(said=len(said), right=sum(hits), asked=asked, utility=(4 * sum(hits) - 3 * len(said) - PRICE * asked) / AFTER,
                excess=len(said) * w.p0 / 1000 - sum(hits), good_n=len(held), good_held=sum(i not in talk for i in held))


def one(job):
    """Один ряд: общий сигнал, затем все доставки."""
    scene, p0, seed, modes = job
    base = World(scene, p0, seed)
    cards, _ = audit_run(base, 0, 'first', N - 1, True)
    if base.s is None:
        return None
    s, last = base.s, base.s + AFTER
    signal = cards[s][1]
    out = dict(seed=seed, s=s, original_answers=sum(c['answer'] is not None for i, c in cards if i >= s))
    top = gate_run(World(scene, p0, seed, 'full', s), signal, True).cards[-1]      # истина одна для всех доставок
    for mode in modes:
        w = World(scene, p0, seed, mode, s)
        end = gate_run(w, signal).cards[-1]
        r = dict(opened=None, answered=None, asked_gate=end.asked, asked_watch=0, alarm=None)
        said = []
        if end.state == 'opened':
            o = s + 1 + end.step
            watch, r['asked_watch'] = audit_run(w, o + 1, 'watch', last)
            said = [i for i, c in watch if c['answer'] is not None]
            alarm = next((i for i, c in watch if c['why'] == 'weakened'), None)
            r.update(opened=o - s, p=round(w.p(o), 6), answered=said[0] - s if said else None,
                     alarm=alarm and alarm - s, known=end.known[end.window], good=end.good[end.window])
        r['bolder'] = end.state == 'opened' and (top.state != 'opened' or top.step > end.step)
        r['best'] = top.state == 'opened'
        r['gate'] = price(w, said, r['asked_gate'] + r['asked_watch'])
        naive, asked = audit_run(w, s + 1, 'restart', last)
        r['restart'] = price(w, [i for i, c in naive if c['answer'] is not None], asked)
        out[mode] = r
    return out


def wilson(k, n):
    if not n:
        return None
    z, p = 1.96, k / n
    mid, half = p + z * z / 2 / n, z * sqrt(p * (1 - p) / n + z * z / 4 / n / n)
    return [k, n, round((mid - half) / (1 + z * z / n), 4), round((mid + half) / (1 + z * z / n), 4)]


def interval(xs):
    m, h = mean(xs), 1.96 * stdev(xs) / sqrt(len(xs))
    return [round(m, 4), round(m - h, 4), round(m + h, 4)]


def money(rs):
    S = lambda k: sum(r[k] for r in rs)
    return dict(utility=interval([r['utility'] for r in rs]), said=S('said'), right=S('right'), asked=S('asked'),
                excess_per_series=interval([r['excess'] for r in rs]),
                needless_refusal=[S('good_held'), S('good_n')])


def table(rows, scene, p0, mode):
    """rows — только ряды с сигналом. Знаменатель каждой доли стоит вторым числом."""
    rs = [r[mode] for r in rows]
    n, low = len(rs), p0 / 1000 - .15
    back = [r for r in rs if r['opened'] is not None]
    early = [r for r in back if r['p'] <= low + 1e-6]
    middle = [r for r in back if low + 1e-6 < r['p'] < p0 / 1000 - 1e-6]
    box = dict(opened=wilson(len(back), n), refused=wilson(n - len(back), n), premature=wilson(len(early), n),
               opened_between=wilson(len(middle), n), known_gate_opened=wilson(sum(r['best'] for r in rs), n),
               bolder=sum(r['bolder'] for r in rs), unsupported=sum(r['good'] < need(p0) for r in back),
               asked_gate=sum(r['asked_gate'] for r in rs), asked_watch=sum(r['asked_watch'] for r in rs),
               GATE=money([r['gate'] for r in rs]), RESTART=money([r['restart'] for r in rs]))
    if back:
        box.update(support=dict(median=median(r['known'] for r in back), min=min(r['known'] for r in back),
                                good_median=median(r['good'] for r in back)),
                   second_alarm=wilson(sum(r['alarm'] is not None for r in back), len(back)),
                   opened_at=[median(r['opened'] for r in back), len(back)])
        if scene in BACK:
            real = [r['opened'] - BACK[scene] for r in back if r['p'] * 1000 >= p0 - 1e-6]
            talk = [r['answered'] - BACK[scene] for r in back if r['p'] * 1000 >= p0 - 1e-6 and r['answered']]
            box['delay_opened'] = [median(real), max(real), len(real)] if real else None
            box['delay_answer'] = [median(talk), max(talk), len(talk)] if talk else None
    return box


def exact(scene, p0):
    """Доля возвратов при полной доставке: два независимых окна."""
    miss = 1.0
    for k in range(WINDOWS):
        d = [1.0]
        for j in range(SIZE * k + 1, SIZE * (k + 1) + 1):
            p, new = chance(scene, p0, 1000 + j, 1000), [0.0] * (len(d) + 1)
            for i, x in enumerate(d):
                new[i] += x * (1 - p)
                new[i + 1] += x * p
            d = new
        miss *= 1 - sum(d[need(p0):])
    return round(1 - miss, 4)


def retries(p0):
    """Доля ложных возвратов при доле L, если gate запускать снова без нового сигнала."""
    q = p0 / 1000 - .15
    a = sum(comb(SIZE, k) * q ** k * (1 - q) ** (SIZE - k) for k in range(need(p0), SIZE + 1))
    return {m: round(1 - (1 - a) ** (WINDOWS * m), 4) for m in (1, 2, 5, 10)}


def verdict(c):
    g = lambda s, p, m: c[f'{s}{p}/{m}']
    P, weak = (900, 800), ('mild', 'strong')
    r1 = max(g(s, p, m)['premature'][3] for s in (*weak, 'fade') for p in P for m in MODES)
    r2 = {f'{p}/{m}': round(g('recover', p, m)['opened'][0] / g('recover', p, m)['opened'][1], 4) for p in P for m in MODES[:2]}
    r3 = {p: g('recover', p, 'full')['GATE']['utility'] for p in P}
    r4 = min(g(s, p, m)['GATE']['utility'][1] for s in weak for p in P for m in MODES)
    r5 = max(g('false20', p, m)['premature'][3] for p in P for m in MODES)
    r6 = {p: [g('false50', p, 'full')['GATE']['utility'][0], *g('false50', p, 'full')['second_alarm'][:2]] for p in P}
    r7 = [sum(b[k] for n, b in c.items() if 'lie' not in n) for k in ('bolder', 'unsupported')]
    r8 = {f'{s}{p}': [g(s, p, 'full')[k]['excess_per_series'][0] for k in ('GATE', 'RESTART')] for s in weak for p in P}
    return dict(R1=[r1 <= .05, r1], R2=[all(x >= .5 for x in r2.values()), r2], R3=[all(x[1] > 0 for x in r3.values()), r3],
                R4=[r4 >= -.01, r4], R5=[r5 <= .10, r5],
                R6=[all(x[0] >= -.02 for x in r6.values()), all(x[1] >= x[2] / 2 for x in r6.values()), r6],
                R7=[r7 == [0, 0], r7], R8=[all(a <= b / 2 for a, b in r8.values()), r8])


def run(seeds=SEEDS, many=MANY):
    cells, signals, original, paths = {}, {}, 0, {}
    with Pool(4) as pool:
        for scene in SCENES:
            for p0 in (900, 800):
                use = many if scene in ('stable', 'mild') else seeds
                modes = MODES + (LIES if scene == 'mild' else ())
                rows = [r for r in pool.map(one, [(scene, p0, s, modes) for s in use], 25) if r]
                signals[f'{scene}{p0}'] = dict(signalled=len(rows), series=len(use), median_at=median(r['s'] for r in rows))
                original += sum(r['original_answers'] for r in rows)
                for m in modes:
                    cells[f'{scene}{p0}/{m}'] = table(rows, scene, p0, m)
                full = [r for r in rows if r['full']['opened'] is not None]
                if scene in ('mild', 'false50') and full:          # первый путь-опровержение по порядку seed
                    paths[f'{scene}{p0}'] = dict(seed=full[0]['seed'], signal=full[0]['s'], **full[0]['full'])
                print(scene, p0, len(rows), file=sys.stderr, flush=True)
    return dict(seeds=[seeds[0], seeds[-1]], many=[many[0], many[-1]], need={p: need(p) for p in (900, 800)},
                verdict=verdict(cells), signals=signals, original_answers_after_signal=original,
                exact={f'{s}{p}': exact(s, p) for s in SCENES if s != 'fade' for p in (900, 800)},
                retries={p: retries(p) for p in (900, 800)}, first_counterexample=paths, cells=cells)


if __name__ == '__main__':
    print(json.dumps(run(), indent=1, sort_keys=True))
