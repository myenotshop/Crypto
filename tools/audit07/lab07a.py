"""Стенд AUDIT07. Искусственные ряды и искусственный повторный канал, без сети.

  python3 -B lab07a.py ЗАКРЕПЛЁННОЕ > results.json
ЗАКРЕПЛЁННОЕ — папка с tools/slow07 (76fb9d37), tools/frozen07 (83367e25), tools/brain07_budget (213e0811).
"""
import heapq
import json
import sys
from multiprocessing import Pool
from pathlib import Path
from random import Random
from statistics import mean, median

PINS = Path(sys.argv[1]).resolve() / 'tools'
sys.path[1:1] = [str(PINS / 'slow07')]
import lab07s as lab                                             # noqa: E402  генератор и подсчёт без правок
from slow07 import N, passport                                   # noqa: E402

from audit07 import FULL, Audit, draw                            # noqa: E402

SEEDS, EXTRA = range(90000, 92000), range(92000, 98000)
TIMES, LIMITS, END = lab.TIMES, lab.LIMITS, lab.TIMES[-1][0]
BUDGETS, PRICE, SOON = (5, 10, 20), .1, 20
SCENES, CHANNELS = ('stable', 'weak', 'fade', 'recover'), ('clean', 'slow', 'biased', 'dead')
CELLS = [(s, p, d, c) for s in SCENES for p in (900, 800) for d in ('full', 'late', 'random', 'errors')
         for c in (CHANNELS if d == 'errors' else CHANNELS[:1])]
METHODS = [(m, b) for m in ('fill', 'audit') for b in BUDGETS]
ALWAYS = [dict(why='confident', trigger=None, answer=1)]


def channel(kind, ys, key):
    """Ответ на запрос по каждой позиции: задержка и исход либо None. Общий для всех B и методов."""
    r, out = Random(f'audit07/answer/{key}'), []              # один поток для всех видов канала
    for y in ys:
        lost, wait, lie = r.random(), r.random(), r.random()
        gone = kind == 'dead' or kind == 'biased' and lost < (.05 if y else .80)
        said = 0 if kind == 'liar' and y and lie < .30 else y
        out.append(None if gone else (1 + int((300 if kind == 'slow' else 20) * wait), said))
    return out


def play(claim, feed, answers, budget, secret, limits, method, last=False):
    """Карточки и сведения о сверке. last — только последняя карточка, путь до неё тот же."""
    a = Audit(claim, budget, secret, limits, method)
    queue, cards = [(t, i, y, False) for t, i, y in feed], []
    heapq.heapify(queue)
    for n, (when, _) in enumerate(claim['times']):
        while queue and queue[0][0] <= when:
            t, i, y, audit = heapq.heappop(queue)
            a.observe(i, t, y, audit)
        at, asked = a.advance()
        for i in asked:
            if answers[i]:
                heapq.heappush(queue, (at + answers[i][0], i, answers[i][1], True))
        if not last or n == N - 1:
            cards.append(a.card(at))
    end = claim['times'][-1][0]
    got = {i: r for i, r in a.known.items() if r[0] < end}
    back = {i: r for i, r in a.answered.items() if r[0] < end}
    info = dict(asked=len(a.asked), back=len(back), errors=sum(y != claim['guess'] for _, y in back.values()),
                own=sum(i in got and i not in back for i in a.asked),
                waits=[r[0] - claim['times'][i][1] for i, r in back.items()],
                due=sum(d < end for _, d in claim['times']),
                holes=sum(d < end and i not in got for i, (_, d) in enumerate(claim['times'])),
                spent=a.asked and len(a.asked) >= a.B and max(a.asked) or None)
    return cards, info


def world(scene, p0, delivery, kind, seed):
    feed, truth = lab.make(scene, p0, delivery, seed)
    return feed, truth, channel(kind, truth['ys'], f'{seed}/{p0}/{delivery}'), f'audit07/lottery/{seed}'


def measure(cards, truth, p0, change, end, base, info=None):
    r = lab.score(cards, truth, p0, change, end)
    r['net'] = r['utility'] - PRICE * (info['asked'] if info else 0) / N
    r['more'] = r['utility'] - base
    if info:
        r['info'] = info
    return r


def one(job):
    scene, p0, delivery, kind, seed = job
    feed, truth, answers, secret = world(*job)
    claim, lim = passport(f'{scene}/{seed}', 1, p0, TIMES), LIMITS[str(p0)]
    change, end = lab.CHANGE.get(scene), 50 if scene == 'recover' else N
    due = [(d, i, y) for (i, y), (_, d) in zip(enumerate(truth['ys']), TIMES)]
    cards = dict(ZERO=lab.play(claim, feed, lim), KNOWN=lab.play(claim, due, lim),
                 ALWAYS=[dict(c, p=p0) for c in ALWAYS] * N)
    info = {}
    for m, b in METHODS:
        cards[f'{m.upper()}{b}'], info[f'{m.upper()}{b}'] = play(claim, feed, answers, b, secret, lim, m)
    base = lab.score(cards['ZERO'], truth, p0, change, end)['utility']
    res = {k: measure(c, truth, p0, change, end, base, info.get(k)) for k, c in cards.items()}
    res['bolder'] = sum(x['answer'] is not None and y['answer'] is None
                        for m in info for x, y in zip(cards[m], cards['KNOWN']))
    return res


def alarms(job):
    """Только ложные тревоги к концу ряда: известное лишь поднимает счёт, поэтому хватает последней карточки."""
    p0, delivery, kind, seed = job
    feed, _, answers, secret = world('stable', p0, delivery, kind, seed)
    claim = passport(f'stable/{seed}', 1, p0, TIMES)
    return [play(claim, feed, answers, b, secret, LIMITS[str(p0)], m, True)[0][-1]['why'] == 'weakened'
            for m, b in METHODS]


def paired(rs, a, b):
    """Разность долей пропусков a − b на рядах, где ни у кого нет ложной тревоги."""
    both = [r for r in rs if not r[a]['false'] and not r[b]['false']]
    return [len(both), *lab.interval([(r[a]['found'] is None) - (r[b]['found'] is None) for r in both])]


def table(rs, change):
    out = {}
    for m in (k for k in rs[0] if isinstance(rs[0][k], dict)):
        rows = [r[m] for r in rs]
        t = lab.total(rows, [r['ALWAYS'] for r in rs], change)
        box = {k: t[k] for k in ('coverage', 'false', 'gap_kept', 'excess_per_series', 'utility', 'needless',
                                 'tail_coverage', 'missed', 'delay', 'missed_but_silent', 'found_within_20',
                                 'recovered_alarmed', 'recovered_quiet') if k in t}
        box['net_vs_zero'] = lab.interval([r['net'] - z['ZERO']['utility'] for r, z in zip(rows, rs)])
        if 'info' in rows[0]:
            info, waits = [r['info'] for r in rows], [w for r in rows for w in r['info']['waits']]
            S = lambda k: sum(x[k] for x in info)
            box['audit'] = dict(asked=S('asked'), confirmed=S('back'), errors_found=S('errors'), came_by_itself=S('own'),
                                wait=[median(waits), max(waits)] if waits else None,
                                holes=[S('holes'), S('due'), round(S('holes') / S('due'), 4)],
                                exhausted=sum(x['spent'] is not None for x in info),
                                break_even=round(sum(r['more'] for r in rows) * N / S('asked'), 4)
                                if S('asked') else None)
        out[m] = box
    out['bolder_than_known'] = sum(r['bolder'] for r in rs)
    if change is not None:
        for m, b in METHODS:
            k = f'{m.upper()}{b}'
            out.setdefault('missed_minus_ZERO', {})[k] = paired(rs, k, 'ZERO')
        out['missed_AUDIT_minus_FILL'] = {b: paired(rs, f'AUDIT{b}', f'FILL{b}') for b in BUDGETS}
    return out


def twin(job):
    """Одна лента, два мира. Возвращает карточки каждого мира для всех вариантов сверки."""
    seed, lim = job, LIMITS['800']
    rnd, feed, a, b = Random(f'audit07/twins/{seed}'), [], [], []
    for i in range(N):
        u, v = rnd.random(), rnd.random()
        if u < .8125:
            y = int(u < .65)
            feed.append((TIMES[i][1] + 1, i, y))
            a.append(y), b.append(y)
        else:
            a.append(int(v < .80)), b.append(0)
    claim, secret, out = passport(f'twins/{seed}', 1, 800, TIMES), f'audit07/lottery/{seed}', {}
    clean = [channel('clean', ys, f'twins/{seed}') for ys in (a, b)]
    mute = [None] * N, [x if x and x[1] else None for x in clean[1]]    # А: молчит всегда. Б: молчит об ошибках
    for name, answers in (('clean', clean), ('mute', mute)):
        for m, k in METHODS:
            x, y = (play(claim, feed, w, k, secret, lim, m)[0] for w in answers)
            out[f'{name}/{m.upper()}{k}'] = (x == y, x[-1]['why'] == 'weakened', y[-1]['why'] == 'weakened')
    zero = lab.play(claim, feed, lim)
    out['ZERO'] = (True, *[zero[-1]['why'] == 'weakened'] * 2)
    known = [lab.play(claim, [(d, i, y) for (i, y), (_, d) in zip(enumerate(ys), TIMES)], lim) for ys in (a, b)]
    out['KNOWN'] = (known[0] == known[1], *(k[-1]['why'] == 'weakened' for k in known))
    return out


def broken(job):
    """Нарушенные допущения, stable 0.8, B = 10. Для каждого — тревога AUDIT и FILL."""
    seed, b, lim = job, 10, LIMITS['800']
    claim, secret, out = passport(f'stable/{seed}', 1, 800, TIMES), f'audit07/lottery/{seed}', {}
    def run(feed, answers, m, s=secret):
        return play(claim, feed, answers, b, s, lim, m, True)[0][-1]['why'] == 'weakened'
    ys = lab.make('stable', 800, 'full', seed)[1]['ys']
    leak = [(TIMES[i][1] + 1, i, y) for i, y in enumerate(ys) if y or draw(secret, i) >= b / FULL]
    clean = channel('clean', ys, f'{seed}/leaked')
    feed, _, answers, _ = world('stable', 800, 'errors', 'clean', seed)
    holes, truth = lab.make('stable', 800, .30, seed)
    lies = channel('liar', truth['ys'], f'{seed}/liar')
    honest = channel('clean', truth['ys'], f'{seed}/liar')
    for m in ('audit', 'fill'):
        out[f'leaked/{m}'] = run(leak, clean, m)
        out[f'redraw/{m}'] = any(run(feed, answers, m, f'{secret}/{k}') for k in range(10))
        out[f'liar/{m}'] = run(holes, lies, m)
        out[f'liar_honest/{m}'] = run(holes, honest, m)
    return out


def verdict(r, tw):
    c = lambda s, p, d, m, k='clean': r[f'{s}{p}/{d}/{k}'][m]
    miss = lambda *a: c(*a)['missed'][0] / c(*a)['missed'][1]
    def closed(s, p, b):
        z, x, k = (miss(s, p, 'errors', m) for m in ('ZERO', f'AUDIT{b}', 'KNOWN'))
        return round((z - x) / (z - k), 4)
    share = lambda k, w: tw[k][w][0] / tw[k][w][1]
    g3 = [r['weak900/errors/clean']['missed_AUDIT_minus_FILL'][b] for b in (5, 10)]
    g4 = [closed('weak', 900, 10), closed('weak', 900, 20), closed('weak', 800, 20), closed('fade', 900, 20)]
    g5 = [round(miss(s, p, 'full', 'AUDIT10') - miss(s, p, 'full', 'ZERO'), 4)
          for s, p in (('weak', 900), ('weak', 800), ('fade', 900))]
    g6 = [round(miss('weak', 900, 'errors', 'AUDIT10', k) - miss('weak', 900, 'errors', 'ZERO', k), 4)
          for k in ('dead', 'biased')]
    g7 = [round(share(f'clean/AUDIT{b}', 'B') - share(f'clean/AUDIT{b}', 'A'), 4) for b in (10, 20)]
    top = max(v[3] for b in r.values() if 'false_all' in b for k, v in b['false_all'].items() if 'AUDIT' in k)
    g2, g8 = miss('weak', 900, 'errors', 'AUDIT10'), c('stable', 900, 'random', 'AUDIT10')['coverage'][2]
    g9 = [c(s, 900, 'errors', 'AUDIT10')['net_vs_zero'] for s in ('stable', 'weak')]
    bold = sum(b['bolder_than_known'] for b in r.values())
    return dict(G1=[top <= .05, top], G2=[g2 <= .5, round(g2, 4)], G3=[all(x[3] < 0 for x in g3), g3],
                G4=[[x >= .5 for x in g4], g4], G5=[[x <= .10 for x in g5], g5], G6=[[x <= .10 for x in g6], g6],
                G7=[[g7[0] >= .25, g7[1] >= .5], g7], G8=[g8 >= .5, g8],
                G9=[[g9[0][1] > 0, g9[1][0] >= -.02], g9], G10=[bold == 0, bold])


def run(seeds=SEEDS, extra=EXTRA):
    report = {}
    names = [f'{m.upper()}{b}' for m, b in METHODS]
    with Pool(4) as pool:
        for scene, p0, delivery, kind in CELLS:
            rs = pool.map(one, [(scene, p0, delivery, kind, s) for s in seeds], 25)
            box = report[f'{scene}{p0}/{delivery}/{kind}'] = table(rs, lab.CHANGE.get(scene))
            if scene == 'stable':
                more = pool.map(alarms, [(p0, delivery, kind, s) for s in extra], 50)
                box['false_all'] = {k: lab.wilson(box[k]['false'][0] + sum(x[j] for x in more),
                                                  len(seeds) + len(extra)) for j, k in enumerate(names)}
            print(scene, p0, delivery, kind, file=sys.stderr, flush=True)
        ts, bs = pool.map(twin, seeds, 25), pool.map(broken, seeds, 25)
    n = len(seeds)
    twins = {k: dict(same_cards=[sum(t[k][0] for t in ts), n], A=lab.wilson(sum(t[k][1] for t in ts), n),
                     B=lab.wilson(sum(t[k][2] for t in ts), n)) for k in ts[0]}
    bad = {k: lab.wilson(sum(b[k] for b in bs), n) for k in bs[0]}
    return dict(seeds=[seeds[0], seeds[-1]], extra=[extra[0], extra[-1]], limits=LIMITS,
                verdict=verdict(report, twins), twins=twins, broken=bad, cells=report)


if __name__ == '__main__':
    print(json.dumps(run(), indent=1, sort_keys=True))
