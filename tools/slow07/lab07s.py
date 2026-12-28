"""Стенд SLOW07. Искусственные ряды, без сети.

  python3 -B lab07s.py ЗАКРЕПЛЁННОЕ > results.json
ЗАКРЕПЛЁННОЕ — папка с tools/frozen07 из 83367e25 (см. README).
"""
import json
import sys
from math import comb, sqrt
from multiprocessing import Pool
from pathlib import Path
from random import Random
from statistics import mean, median, stdev

from slow07 import N, Watch, passport

PINS = Path(sys.argv[1]).resolve() / 'tools' if len(sys.argv) > 1 else None
if PINS:
    sys.path.append(str(PINS / 'frozen07'))
    import frozen07
LIMITS = json.loads(Path(__file__).with_name('calibration.json').read_text())
SEEDS, EXTRA = range(71000, 73000), range(76000, 82000)     # EXTRA — только ложные тревоги
STEP, HORIZON, FROZEN_TICK = 10, 20, 86_400_000 // 5
TIMES = tuple((STEP * i, STEP * i + HORIZON) for i in range(N))
CHANGE = dict(weak=30, fade=20, recover=20, over=0)
LOSS = dict(full=(0, 0), late=(0, 0), random=(.10, .10), errors=(.05, .50), hits=(.30, 0))
CELLS = [(s, p, d) for s in ('stable', *CHANGE) for p in (900, 800)
         for d in ('full', 'late', 'random', 'errors') + (('hits',) if s == 'stable' else ())]
VARIANTS = dict(MAIN={}, ALARM=dict(silence=False), NOPESS=dict(pessimism=False), SKIP=dict(fill=False))


def chance(scene, p0, i):
    base = p0 / 1000
    if scene == 'weak' and i >= 30 or scene == 'recover' and 20 <= i < 50:
        return .65
    if scene == 'fade':
        return base - (base - .5) * min(max(i - 20, 0), 40) / 40
    if scene == 'over':
        return .80 if p0 == 900 else .65
    return base


def make(scene, p0, delivery, seed):
    """Лента (что пришло и когда) отдельно от истины."""
    a, b = Random(f'slow07/{seed}/{p0}'), Random(f'slow07/post/{seed}/{p0}/{delivery}')
    loss = LOSS.get(delivery) or (delivery, delivery)
    ps = [chance(scene, p0, i) for i in range(N)]
    ys = [int(a.random() < p) for p in ps]
    feed = []
    for i, y in enumerate(ys):
        lost, wait = b.random(), b.random()
        if lost >= loss[0 if y else 1]:
            feed.append((TIMES[i][1] + 1 + (int(60 * wait) if delivery == 'late' else 0), i, y))
    return sorted(feed), dict(ys=ys, ps=ps)


def play(claim, feed, limits, **variant):
    w, queue, out = Watch(claim, limits['H'], limits['Hw'], **variant), list(feed), []
    for at, _ in claim['times']:
        while queue and queue[0][0] <= at:
            w.observe(queue[0][1], queue[0][0], queue[0][2])
            queue.pop(0)
        out.append(w.decide())
    return out


def play_frozen(claim, feed):
    m, queue, out, k = frozen07.Monitor(), list(feed), [], FROZEN_TICK
    for i, (at, due) in enumerate(claim['times']):
        while queue and queue[0][0] < at:
            m.observe(str(queue[0][1]), queue[0][0] * k, queue[0][2])
            queue.pop(0)
        d = m.decide(str(i), 'A', at * k, due * k)
        out.append(dict(why=d['why'], answer=d['answer'], p=d['confidence'],
                        trigger=int(d['alarm']['trigger']) if d['alarm'] else None))
    m.close()
    return out


def score(cards, truth, p0, change, end=N):
    """Истина открывается здесь и только здесь."""
    ys, ps = truth['ys'], truth['ps']
    said = [c['answer'] is not None for c in cards]
    right = [int(c['answer'] == y) for c, y in zip(cards, ys)]
    alarms = [(i, c['trigger']) for i, c in enumerate(cards) if c['trigger'] is not None]
    start = N if change is None else change
    after = range(0 if change is None else start, N)
    good = [i for i in range(N) if ps[i] * 1000 >= p0 - 1e-9]
    hit = next(((i, t) for i, t in alarms if t >= start), None)
    r = dict(false=any(t < start for _, t in alarms), found=hit and hit[0] - start,
             late_evidence=bool(hit and hit[1] >= end),
             silent_end=not any(said[-10:]), n=N, said=sum(said), right=sum(r for r, s in zip(right, said) if s),
             after_n=len(after), after_said=sum(said[i] for i in after),
             all_hits=sum(ys[i] for i in after), after_right=sum(right[i] for i in after if said[i]),
             after_p=sum(cards[i]['p'] for i in after if said[i]) / 1000,
             tail_n=35, tail_said=sum(said[45:]),
             good_n=len(good), good_held=sum(not said[i] for i in good),
             good_lost=sum(4 * ps[i] - 3 for i in good if not said[i]),
             bad_saved=sum(3 - 4 * ps[i] for i in range(N) if not said[i] and ps[i] * 1000 < p0 - 1e-9))
    r['utility'] = (4 * r['right'] - 3 * r['said']) / N
    r['excess'] = r['after_p'] - r['after_right']
    if end < N:
        r['back_n'], r['back_said'] = N - end, sum(said[end:])
        r['back'] = next((i - end for i in range(end, N) if said[i]), None)
    for c in cards:
        r['why/' + c['why']] = r.get('why/' + c['why'], 0) + 1
    return r


def everyone(claim, feed, truth, limits):
    out = {k: play(claim, feed, limits, **v) for k, v in VARIANTS.items()}
    out['KNOWN'] = play(claim, [(due, i, y) for (i, y), (_, due) in zip(enumerate(truth['ys']), claim['times'])], limits)
    out['ALWAYS'] = [dict(why='confident', trigger=None, answer=claim['guess'], p=claim['p0'])] * N
    if PINS:
        out['FROZEN07'] = play_frozen(claim, feed)
    return out


def one(job):
    scene, p0, delivery, seed = job
    feed, truth = make(scene, p0, delivery, seed)
    claim = passport(f'{scene}/{seed}', 1, p0, TIMES)
    end = 50 if scene == 'recover' else N
    cards = everyone(claim, feed, truth, LIMITS[str(p0)])
    res = {m: score(c, truth, p0, CHANGE.get(scene), end) for m, c in cards.items()}
    # Т2: уверенность при неполных данных возможна только там, где она есть при полных.
    res['bolder'] = sum(a['why'] == 'confident' != b['why'] for a, b in zip(cards['MAIN'], cards['KNOWN']))
    res['lost'] = N - len(feed)
    return res


def false_only(job):
    p0, delivery, seed = job
    feed, _ = make('stable', p0, delivery, seed)
    cards = play(passport(f'stable/{seed}', 1, p0, TIMES), feed, LIMITS[str(p0)])
    return cards[-1]['why'] == 'weakened'


def wilson(k, n):
    if not n:
        return None
    z, p = 1.96, k / n
    mid, half = p + z * z / 2 / n, z * sqrt(p * (1 - p) / n + z * z / 4 / n / n)
    return [k, n, round((mid - half) / (1 + z * z / n), 4), round((mid + half) / (1 + z * z / n), 4)]


def interval(xs):
    m, h = mean(xs), 1.96 * stdev(xs) / sqrt(len(xs))
    return [round(m, 4), round(m - h, 4), round(m + h, 4)]


def total(rs, base, change):
    S = lambda k: sum(r.get(k, 0) for r in rs)
    ratio = lambda a, b: round(a / b, 4) if b else None
    out = dict(coverage=[S('said'), S('n'), ratio(S('said'), S('n'))],
               coverage_ci=interval([r['said'] / N for r in rs]),
               reasons={k[4:]: S(k) for k in sorted({k for r in rs for k in r if k.startswith('why/')})},
               gap_kept=[S('after_said'), ratio(S('after_p') - S('after_right'), S('after_said'))],
               excess_per_series=interval([r['excess'] for r in rs]),
               excess_vs_always=interval([r['excess'] - b['excess'] for r, b in zip(rs, base)]),
               utility=interval([r['utility'] for r in rs]),
               utility_vs_always=interval([r['utility'] - b['utility'] for r, b in zip(rs, base)]),
               needless=[S('good_held'), S('good_n'), ratio(S('good_held'), S('good_n'))],
               needless_price=ratio(S('good_lost'), len(rs)), saved=ratio(S('bad_saved'), len(rs)),
               tail_coverage=ratio(S('tail_said'), S('tail_n')), false=wilson(S('false'), len(rs)))
    if change is not None:
        clean = [r for r in rs if not r['false']]
        found = [r['found'] for r in clean if r['found'] is not None]
        lost = [r for r in clean if r['found'] is None]
        out.update(missed=wilson(len(lost), len(clean)), delay=median(found) if found else None,
                   found_within_20=wilson(sum(x <= 20 for x in found), len(clean)),
                   missed_but_silent=[sum(r['silent_end'] for r in lost), len(lost)])
    if 'back_n' in rs[0]:
        for name, flag in (('alarmed', True), ('quiet', False)):
            part = [r for r in rs if (r['false'] or r['found'] is not None) == flag]
            back = [r['back'] for r in part if r['back'] is not None]
            out['recovered_' + name] = dict(series=len(part), returned=len(back),
                                            median_return=median(back) if back else None,
                                            coverage=ratio(sum(r['back_said'] for r in part),
                                                           sum(r['back_n'] for r in part)))
        out['evidence_after_recovery'] = S('late_evidence')
    return out


def table(rs, change):
    methods = [m for m in rs[0] if isinstance(rs[0][m], dict)]
    box = {m: total([r[m] for r in rs], [r['ALWAYS'] for r in rs], change) for m in methods}
    box['bolder_than_known'] = sum(r['bolder'] for r in rs)
    box['lost_share'] = round(sum(r['lost'] for r in rs) / N / len(rs), 4)
    a = [r['ALWAYS'] for r in rs]
    box['gap_all'] = [sum(x['after_n'] for x in a), round(sum(x['excess'] for x in a) / sum(x['after_n'] for x in a), 4)]
    return box


def ceiling(p0, p1, n, alpha=.05):
    """Точная мощность лучшего теста, знающего момент и величину ослабления."""
    left, power = alpha, 0
    for k in range(n + 1):
        a, b = (comb(n, k) * p ** k * (1 - p) ** (n - k) for p in (p0, p1))
        if a >= left:
            return round(power + b * left / a, 4)
        left, power = left - a, power + b


def twins(seeds=SEEDS):
    """Т3. Мир А — 0.8 со случайной потерей, мир Б — 0.65 с потерей ошибок. Лента одна и та же."""
    alarms = silent = same = 0
    kept, right = [0, 0, 0], [0, 0]
    for s in seeds:
        rnd, feed, a, b = Random(f'slow07/twins/{s}'), [], [], []
        for i in range(N):
            u, v = rnd.random(), rnd.random()
            if u < .8125:
                y = int(u < .65)
                feed.append((TIMES[i][1] + 1, i, y))
                a.append(y), b.append(y)
            else:                                  # скрытый исход: в А успех в 80 %, в Б всегда ошибка
                a.append(int(v < .80)), b.append(0)
        worlds = [play(passport(f'twins/{s}', 1, 800, TIMES), feed, LIMITS['800']) for _ in 'AB']
        same += worlds[0] == worlds[1]
        alarms += worlds[0][-1]['why'] == 'weakened'
        silent += worlds[0][-1]['answer'] is None
        for i, c in enumerate(worlds[0]):
            if c['answer'] is not None:
                kept[0] += 1; kept[1] += a[i]; kept[2] += b[i]
        right[0] += sum(a); right[1] += sum(b)
    n = len(seeds)
    return dict(identical_cards=[same, n], alarms_in_both=wilson(alarms, n), silent_at_end=[silent, n],
                truth=[round(x / n / N, 4) for x in right], kept=kept[0],
                gap_kept=[round(.8 - x / kept[0], 4) if kept[0] else None for x in kept[1:]])


def verdict(r):
    c = lambda s, p, d, m='MAIN': r[f'{s}{p}/{d}'][m]
    miss = lambda *a: c(*a)['missed'][0] / c(*a)['missed'][1]
    stable = [b for k, b in r.items() if k.startswith('stable')]
    weak = [('weak', p, d) for p in (900, 800) for d in ('full', 'errors')]
    return dict(
        K1=all(b['false_all'][3] <= .05 for b in stable),
        K2=[miss('weak', 900, 'full') <= .2, miss('fade', 900, 'full') <= .2, miss('weak', 800, 'full') <= .5],
        K3=miss('weak', 900, 'errors') <= .5,
        K4=[c('weak', p, 'errors')['tail_coverage'] <= .5 for p in (900, 800)],
        K5=[c('stable', p, d)['coverage'][2] >= x for d, x in (('full', .75), ('random', .5)) for p in (900, 800)],
        K6=[c(*w)['excess_per_series'][0] <= .7 * c(*w, 'ALWAYS')['excess_per_series'][0] for w in weak],
        K7=[c('weak', 900, 'full')['utility_vs_always'][1] > 0] +
           [c('stable', p, 'full')['utility_vs_always'][0] >= -.10 for p in (900, 800)],
        K8=all(b['bolder_than_known'] == 0 for b in r.values()))


def run(seeds=SEEDS, extra=EXTRA):
    report, curve = {}, {}
    with Pool(4) as pool:
        for scene, p0, delivery in CELLS:
            rs = pool.map(one, [(scene, p0, delivery, s) for s in seeds], 25)
            box = report[f'{scene}{p0}/{delivery}'] = table(rs, CHANGE.get(scene))
            if scene == 'stable':
                more = sum(pool.map(false_only, [(p0, delivery, s) for s in extra], 100))
                box['false_all'] = wilson(box['MAIN']['false'][0] + more, len(seeds) + len(extra))
        for p0 in (900, 800):
            for share in (.02, .05, .10, .15, .20, .30):
                rs = pool.map(one, [('stable', p0, share, s) for s in seeds[:500]], 25)
                t = table(rs, None)
                curve[f'{p0}/{share}'] = {m: dict(coverage=t[m]['coverage'][2], false=t[m]['false'][:2])
                                          for m in ('MAIN', 'NOPESS')}
    best = {'weak900': ceiling(.9, .65, 47), 'weak800': ceiling(.8, .65, 47),
            'over900': ceiling(.9, .8, 77), 'over800': ceiling(.8, .65, 77)}
    return dict(seeds=[seeds[0], seeds[-1]], extra=[extra[0], extra[-1]], limits=LIMITS, verdict=verdict(report), ceiling_power=best,
                twins=twins(seeds), random_loss=curve, cells=report)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(json.dumps(run(), indent=1, sort_keys=True))
