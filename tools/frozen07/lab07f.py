"""Стенд FROZEN07. Искусственные ряды, без сети.

  python3 -B lab07f.py ЗАКРЕПЛЁННОЕ tune  > tuning.json     # только обучающие seed
  python3 -B lab07f.py ЗАКРЕПЛЁННОЕ check > results.json    # проверочные seed
ЗАКРЕПЛЁННОЕ — папка с tools/hyp01, tools/drift07, tools/brain07_common нужных SHA (см. README).
"""
import json
import sys
from collections import defaultdict
from math import sqrt
from multiprocessing import Pool
from pathlib import Path
from random import Random
from statistics import mean, median, stdev

import frozen07

PINS = Path(sys.argv[1]).resolve() / 'tools' if len(sys.argv) > 1 else None
if PINS:
    sys.path[:0] = [str(PINS / x) for x in ('hyp01', 'drift07', 'brain07_common')]
from common07 import Episode, Prefix, DAY, HORIZON      # noqa: E402  общий адаптер, без правок
from drift07 import Monitor as Drift                    # noqa: E402
from durable07 import Durable                           # noqa: E402

N, HALF = 160, 80
TRAIN, HOLD = range(30000, 30120), range(31000, 31200)
CHANGE = dict(flip=80, loss=80, loss80=80, soften=80, fade=60, recover=60, pause_flip=80)
SCENES = ('stable90', 'stable80', 'noise', 'flip', 'loss', 'loss80', 'soften', 'fade',
          'recover', 'pause_flip', 'pause_same')
CONFIGS = [(s, 'time') for s in SCENES] + [(s, d) for s in ('stable90', 'flip', 'loss')
                                           for d in ('late', 'random', 'hidden')]
METHODS = ('V2', 'DRIFT07', 'FROZEN', 'RESET', 'OTHER', 'NOTIFY')


def chance(scene, ctx, j):
    if ctx != 'A':
        return dict(B=.15, C=.85 if j < 80 else .50, D=.50)[ctx]
    base = .80 if scene in ('stable80', 'loss80') else .50 if scene == 'noise' else .90
    if scene == 'fade':
        return .9 - .4 * min(max(j - 60, 0), 60) / 60
    if scene == 'recover':
        return .50 if 60 <= j < 110 else .90
    if j >= 80:
        return dict(flip=.10, pause_flip=.10, loss=.50, loss80=.50, soften=.65).get(scene, base)
    return base


def series(scene, delivery, seed, contexts='ABCD'):
    rows = []
    for ctx in contexts:
        c = 'ABCD'.index(ctx)
        truth, post = (Random(f'frozen07/{seed}/{ctx}'),
                       Random(f'frozen07/post/{seed}/{ctx}/{delivery}'))
        for j in range(N):
            at = (4 * j + c) * DAY // 2 + (60 * DAY if scene.startswith('pause') and j >= 80 else 0)
            y, u = int(truth.random() < chance(scene, ctx, j)), post.random()
            got = at + HORIZON
            if delivery == 'late' and ctx == 'A':
                got += int(u * 12 * DAY)
            if delivery == 'random' and u < .10 or \
               delivery == 'hidden' and ctx == 'A' and y == 0 and u < .45:
                got = None
            rows.append(Episode(f'{ctx}{j}', ctx, j, at, at + HORIZON, got, y))
    return sorted(rows, key=lambda r: r.at)


def feed(rows):
    """Одинаковая лента для всех: при равном времени решение раньше исхода."""
    ev = [(e.at, 0, e) for e in rows] + [(e.got, 1, e) for e in rows if e.got is not None]
    return sorted(ev, key=lambda x: (x[0], x[1], x[2].id))


def run_monitor(rows, m):
    at, out = {e.id: e.at for e in rows}, {}
    for t, outcome, e in feed(rows):
        if outcome:
            m.observe(e.id, t, e.y)
            continue
        d = m.decide(e.id, e.ctx, e.at, e.due)
        out[e.id] = dict(answer=d['answer'], conf=(d['confidence'] or 0) / 1000,
                         alarm=at[d['segment']] if d['segment'] else None,
                         warning=d.get('warning', False), why=d['why'],
                         unknown=d.get('unknown'), event=d.get('alarm'), claim=d.get('claim'))
    m.close()
    return out


def run_v2(rows):
    own, out = defaultdict(lambda: Prefix(Durable)), {}
    for t, outcome, e in feed(rows):
        if outcome:
            own[e.ctx].arrive(e, t, e.y)
            continue
        r = own[e.ctx].judge(e)
        out[e.id] = dict(answer=r['answer'], conf=max(r['p'], 1 - r['p']), alarm=r['alarm'],
                         warning=bool(r['warning']), why=r['reason'])
    return out


def run_all(rows, params):
    other = {**params['other'], 'mute': True}
    return dict(V2=run_v2(rows), DRIFT07=run_monitor(rows, Drift()),
                FROZEN=run_monitor(rows, frozen07.Monitor(**params['chosen'], mute=True)),
                RESET=run_monitor(rows, frozen07.Monitor(**params['chosen'], mute=False)),
                OTHER=run_monitor(rows, frozen07.Monitor(**other)),
                NOTIFY=run_monitor(rows, Drift(H=1e300)))


def oracle(rows, p0, q, H):
    """Тот же счёт, но с настоящими вероятностями. Номера решений, где он сработал."""
    known, score, fired = [], 1.0, []
    seq = [e for e in rows if e.ctx == 'A']
    waiting = sorted((e.got, e.j, e.y) for e in seq if e.got is not None)
    for e in seq:
        while waiting and waiting[0][0] < e.at:
            _, j, y = waiting.pop(0)
            score = max(score, 1.0) * (q / p0 if y else (1 - q) / (1 - p0))
            if score >= H:
                fired.append((j, e.j))
                score = 1.0
    return fired


ORACLE = dict(flip=(.9, .1), pause_flip=(.9, .1), loss=(.9, .5), loss80=(.8, .5),
              soften=(.9, .65), fade=(.9, .5), recover=(.9, .5), stable90=(.9, .5), stable80=(.8, .5),
              pause_same=(.9, .5))


def measure(seq, card, change, scene, stop=N):
    """Показатели одного метода на одном контексте одного ряда."""
    start = HALF if change is None else change
    out = {}
    for name, part in (('first30', seq[start:start + 30]), ('half', seq[start:])):
        said = [(card[e.id]['conf'], int(card[e.id]['answer'] == e.y), e.got is not None)
                for e in part if card[e.id]['answer'] is not None]
        right = sum(h for _, h, _ in said)
        out[name] = dict(n=len(part), said=len(said), right=right, wrong=len(said) - right,
                         conf=sum(c for c, _, _ in said),
                         warned=sum(card[e.id]['warning'] for e in part),
                         seen=sum(d for *_, d in said), seen_right=sum(h for _, h, d in said if d),
                         seen_conf=sum(c for c, _, d in said if d))
    def fresh(a, b):
        before = card[seq[a - 1].id]['alarm'] if a else None
        return {card[e.id]['alarm'] for e in seq[a:b]} - {None, before}
    out['false_full'] = bool(fresh(0, N if change is None else change))
    if change is None:
        out['false_half'] = bool(fresh(HALF, N))
        return out
    line = seq[change].at
    end = N if scene == 'fade' else change + 30
    out['delay'] = next((e.j - change for e in seq[change:end]
                         if (card[e.id]['alarm'] or -1) >= line), None)
    last = card[seq[end - 1].id]
    out['unknown_at_miss'] = last.get('unknown') if out['delay'] is None else None
    out['quiet'] = next((e.j - change for e in seq[change:end] if card[e.id]['answer'] != 1), None)
    if scene == 'recover':
        out['back'] = next((e.j - 110 for e in seq[110:] if card[e.id]['answer'] == 1), None)
    return out


def one(job):
    scene, delivery, seed, params = job
    # Остальные контексты от A не зависят (есть тест), поэтому считаются один раз.
    contexts = 'ABCD' if (scene, delivery) == ('stable90', 'time') else 'A'
    rows = series(scene, delivery, seed, contexts)
    cards = run_all(rows, params)
    res = {}
    for ctx in contexts:
        seq = [e for e in rows if e.ctx == ctx]
        change = CHANGE.get(scene) if ctx == 'A' else 80 if ctx == 'C' else None
        for m in METHODS:
            res[ctx, m] = measure(seq, cards[m], change, scene if ctx == 'A' else 'loss')
    events = [c['event'] for i, c in cards['FROZEN'].items() if c['event'] and i[0] == 'A']
    res['original'] = [sum(e['original'] for e in events), len(events)]
    if scene in ORACLE:
        p0, q = ORACLE[scene]
        fired, change = oracle(rows, p0, q, params['oracle'][str(p0)]), CHANGE.get(scene)
        if change is None:
            res['oracle'] = any(j >= HALF for j, _ in fired)
        else:
            end = N if scene == 'fade' else change + 30
            res['oracle'] = next((k - change for j, k in fired if j >= change and k < end), None)
    return res


def wilson(k, n):
    z, p = 1.96, k / n
    mid, half = p + z * z / 2 / n, z * sqrt(p * (1 - p) / n + z * z / 4 / n / n)
    return [round((mid - half) / (1 + z * z / n), 4), round((mid + half) / (1 + z * z / n), 4)]


def paired(xs):
    m, h = mean(xs), 1.96 * stdev(xs) / sqrt(len(xs))
    return [round(m, 4), round(m - h, 4), round(m + h, 4)]


def utility(r, cost):
    return (r['right'] - cost * r['wrong']) / r['n']


def excess(r):
    return r['conf'] - r['right']


def waits(xs):
    found = [x for x in xs if x is not None]
    k = len(xs) - len(found)
    return dict(missed=k, of=len(xs), ci=wilson(k, len(xs)),
                median_found=median(found) if found else None)


def total(rs):
    out = {}
    for part in ('first30', 'half'):
        s = {k: sum(r[part][k] for r in rs) for k in rs[0][part]}
        n = s['said']
        out[part] = dict(n=s['n'], right=s['right'], wrong=s['wrong'], held=s['n'] - n,
                         warned=s['warned'],
                         confidence=round(s['conf'] / n, 4) if n else None,
                         accuracy=round(s['right'] / n, 4) if n else None,
                         gap=round((s['conf'] - s['right']) / n, 4) if n else None,
                         gap_delivered=round((s['seen_conf'] - s['seen_right']) / s['seen'], 4)
                         if s['seen'] else None,
                         excess_per_path=round((s['conf'] - s['right']) / len(rs), 4),
                         utility={c: round(utility(s, int(c)), 4) for c in ('3', '6')})
    for k in ('false_half', 'false_full'):
        if k in rs[0]:
            x = sum(r[k] for r in rs)
            out[k] = [x, len(rs), wilson(x, len(rs))]
    for k in ('delay', 'quiet', 'back'):
        if k in rs[0]:
            out[k] = waits([r[k] for r in rs])
    if 'delay' in rs[0]:
        out['missed_with_unknown'] = sum(bool(r['unknown_at_miss']) for r in rs)   # только FROZEN ведёт этот счёт
    return out


def check(params, seeds=HOLD):
    report = {}
    with Pool(4) as pool:
        for scene, delivery in CONFIGS:
            rs = pool.map(one, [(scene, delivery, s, params) for s in seeds], 5)
            box = {f'{c}/{m}': total([r[c, m] for r in rs])
                   for c in 'ABCD' for m in METHODS if (c, m) in rs[0]}
            box['refuted_original_of_all'] = [sum(r['original'][i] for r in rs) for i in (0, 1)]
            if 'oracle' in rs[0]:
                xs = [r['oracle'] for r in rs]
                box['oracle'] = waits(xs) if scene in CHANGE else [sum(xs), len(xs)]
            vs = {}
            for m in METHODS:
                if m == 'FROZEN':
                    continue
                pair = [(r['A', 'FROZEN'], r['A', m]) for r in rs]
                v = {f'{p}_utility{c}': paired([utility(a[p], c) - utility(b[p], c) for a, b in pair])
                     for p in ('first30', 'half') for c in (3, 6)}
                v['first30_excess'] = paired([excess(a['first30']) - excess(b['first30'])
                                              for a, b in pair])
                if scene in CHANGE:
                    v['missed'] = paired([(a['delay'] is None) - (b['delay'] is None)
                                          for a, b in pair])
                vs[m] = v
            box['frozen_minus'] = vs
            report[f'{scene}/{delivery}'] = box
    return report


def verdict(r):
    A = lambda s, m: r[f'{s}/time'][f'A/{m}']
    miss = lambda s, m: A(s, m)['delay']['missed'] / A(s, m)['delay']['of']
    false = lambda s, m: A(s, m)['false_half'][0] / A(s, m)['false_half'][1]
    diff = lambda s, m, k: r[f'{s}/time']['frozen_minus'][m][k]
    F = 'FROZEN'
    ex = {m: A('loss', m)['first30']['excess_per_path'] for m in (F, 'DRIFT07')}
    return dict(
        C1=false('stable90', F) <= .05 and false('stable80', F) <= .10,
        C2=miss('flip', F) <= .05, C3=miss('loss', F) <= .15,
        C4=miss('soften', F) <= .50 and miss('fade', F) <= .20,
        C5=all(diff(s, 'DRIFT07', 'missed')[2] < 0 for s in ('flip', 'loss')),
        C6=all(miss(s, F) <= miss(s, 'V2') + .05 for s in ('flip', 'loss')) and
           all(false(s, F) <= false(s, 'V2') + .03 for s in ('stable90', 'stable80')),
        C7=ex[F] <= .8 * ex['DRIFT07'],
        C8=diff('loss', 'DRIFT07', 'half_utility3')[1] > 0 and
           diff('stable90', 'DRIFT07', 'half_utility3')[0] >= -.02)


# ---------- выбор порогов, только обучающие seed ----------
TUNE = ('stable90', 'stable80', 'flip', 'loss', 'soften')


def tune_one(job):
    params, scene, seed = job
    rows = series(scene, 'time', seed, 'A')
    r = measure(rows, run_monitor(rows, frozen07.Monitor(**params)), CHANGE.get(scene), scene)
    return (r['false_half'] if scene not in CHANGE else r['delay'] is None), utility(r['half'], 3)


def tune():
    grid = [dict(mode=mode, z=z, H=H, alts=alts) for mode, zs in (('first', [0]), ('ladder', [0, .5, 1, 1.5]))
            for z in zs for alts in ([500], [500, 650]) for H in (8, 12, 20, 30, 50, 80)]
    with Pool(4) as pool:
        def rates(params, **more):
            rs = pool.map(tune_one, [({**params, **more}, s, x) for s in TUNE for x in TRAIN], 20)
            k = len(TRAIN)
            return {s: (mean(a for a, _ in rs[i * k:(i + 1) * k]), mean(u for _, u in rs[i * k:(i + 1) * k]))
                    for i, s in enumerate(TUNE)}
        table = []
        for g in grid:
            r = rates(g, Hw=g['H'], mute=False)
            table.append(dict(g, rate={s: round(v[0], 4) for s, v in r.items()},
                              missed=round(sum(r[s][0] for s in ('flip', 'loss', 'soften')), 4)))

        def pick(mode=None):
            rows = [t for t in table if mode in (None, t['mode'])]
            ok = [t for t in rows if t['rate']['stable90'] <= .03 and t['rate']['stable80'] <= .07]
            if ok:
                return min(ok, key=lambda t: (t['missed'], -t['H'])), True
            return min(rows, key=lambda t: (t['rate']['stable90'] + t['rate']['stable80'], t['missed'])), False
        best, allowed = pick()
        rest, rest_allowed = pick('first' if best['mode'] == 'ladder' else 'ladder')
        warn = {}

        def finish(t):
            p = {k: t[k] for k in ('mode', 'z', 'H', 'alts')}
            u = {Hw: round(mean(v[1] for v in rates(p, Hw=Hw, mute=True).values()), 5)
                 for Hw in (2, 3, 5, 8, 12) if Hw < t['H']}
            warn[t['mode']] = u
            return dict(p, Hw=max(u, key=lambda h: (u[h], h)))
        params = dict(chosen=finish(best), other=finish(rest))
    lim, orc = {'0.9': ('stable90', .03), '0.8': ('stable80', .07)}, {}
    for p, (scene, top) in lim.items():
        for H in (20, 50, 100, 200, 400, 800, 1600, 3200):
            f = mean(any(j >= HALF for j, _ in oracle(series(scene, 'time', s, 'A'), float(p), .5, H))
                     for s in TRAIN)
            if f <= top:
                break
        else:
            raise ValueError('oracle grid too small')
        orc[p] = H
    params['oracle'] = orc
    return dict(seeds=[TRAIN[0], TRAIN[-1]], within_limits=dict(chosen=allowed, other=rest_allowed),
                params=params, warn_utility=warn, table=table)


if __name__ == '__main__':
    if sys.argv[2:] == ['tune']:
        out = tune()
    elif sys.argv[2:] == ['check']:
        params = json.loads(Path(__file__).with_name('tuning.json').read_text())['params']
        r = check(params)
        out = dict(seeds=[HOLD[0], HOLD[-1]], params=params, verdict=verdict(r), scenarios=r)
    else:
        raise SystemExit(__doc__)
    print(json.dumps(out, indent=1, sort_keys=True))
