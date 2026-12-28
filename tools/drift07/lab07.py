"""Искусственные ряды, контроли и подсчёт для DRIFT07. Правила в PLAN.md.

python3 lab07.py tune                 выбор порогов, seed 1000-1039
python3 lab07.py check                проверка, seed 7000-7199
python3 lab07.py stream РЯД SEED [ДОСТАВКА]  поток для drift07.py (stdout), истина (stderr)
python3 lab07.py score ИСТИНА КАРТОЧКИ подсчёт карточек любого метода
"""
from itertools import product
import json
from multiprocessing import Pool
from pathlib import Path
from random import Random
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'hyp01'))
from brain06 import CONTINUE, PASS, vote            # noqa: E402  контроль без изменений
from reliability06 import assess                    # noqa: E402
from drift07 import Context, DAY, DEFAULTS, Monitor  # noqa: E402

HORIZON = 15 * 60_000
N = 120
SCENES = ('stable90', 'stable80', 'noise', 'flip', 'break', 'fade', 'recover', 'pause_flip')
CHANGE = {'flip': 60, 'break': 60, 'fade': 40, 'recover': 40, 'pause_flip': 60}
DELIVERY = [(s, d) for s in ('stable90', 'flip') for d in ('late', 'lost', 'hidden')]
METHODS = ('drift07', 'window', 'guard06', 'always', 'oracle')
TUNE, CHECK = range(1000, 1040), range(7000, 7200)


def chance(scene, j):
    if scene == 'stable80':
        return 0.8
    if scene == 'noise':
        return 0.5
    if scene in ('flip', 'pause_flip'):
        return 0.9 if j < 60 else 0.1
    if scene == 'break':
        return 0.9 if j < 60 else 0.5
    if scene == 'fade':
        return 0.9 - 0.4 * min(max(j - 40, 0), 60) / 60
    if scene == 'recover':
        return 0.5 if 40 <= j < 80 else 0.9
    return 0.9


def series(scene, seed, delivery='time'):
    """[(id, контекст, j, at, due, received или None, y, p)]"""
    truth, post = Random(f'truth/{scene}/{seed}'), Random(f'post/{scene}/{delivery}/{seed}')
    rows = []
    for i in range(2 * N):
        ctx, j = 'AB'[i % 2], i // 2
        p = chance(scene, j) if ctx == 'A' else 0.15
        y = int(truth.random() < p)
        at = (i + (60 if scene == 'pause_flip' and i >= 120 else 0)) * DAY
        due = at + HORIZON
        got = due
        u = post.random()
        if delivery == 'late':
            got = due + int(u * 10 * DAY)
        elif delivery == 'lost' and u < 0.2:
            got = None
        elif delivery == 'hidden' and ctx == 'A' and y == 0 and u < 0.5:
            got = None
        rows.append((f'{ctx}{j}', ctx, j, at, due, got, y, p))
    return rows


def events(rows):
    """Общий порядок событий. При равном времени сначала исход, он всё равно не допускается."""
    out = [(at, 1, k, None) for k, (_, _, _, at, _, _, _, _) in enumerate(rows)]
    out += [(r[5], 0, k, r[6]) for k, r in enumerate(rows) if r[5] is not None]
    return sorted(out, key=lambda e: e[:3])


class Guard06:
    """Политика BRAIN-06: последние шесть исходов, затем восемь проверенных прогнозов."""

    def __init__(self):
        self.shadow, self.known, self.arrived = [], {}, []

    def judge(self, at):
        self.known.update((i, y) for r, i, y in self.arrived if r < at)
        self.arrived = [x for x in self.arrived if x[0] >= at]
        past = sorted(self.known.items())
        guess = vote(past[-6:])[0]
        audit = [(i, int((self.shadow[i] == CONTINUE) == bool(y)))
                 for i, y in past if self.shadow[i] != PASS][-8:]
        answer = assess(guess, audit)[0]
        self.shadow.append(guess)
        return None if answer == PASS else int(answer == CONTINUE)


def simulate(rows, params, methods=METHODS):
    """{метод: [(ответ, уверенность, прогноз в тени, отрезок)]} в порядке rows."""
    monitor = Monitor(**params)
    plain = {c: Context(dict(H=float('inf'), W=params['W'], warn=0)) for c in 'AB'}
    guard = {c: Guard06() for c in 'AB'}
    out = {m: [] for m in methods}
    for t, kind, k, y in events(rows):
        id, ctx, j, at, due, _, _, p = rows[k]
        if kind == 0:
            monitor.observe(id, t, y)
            plain[ctx].arrived.append((t, j, y))
            guard[ctx].arrived.append((t, j, y))
            continue
        card = monitor.decide(id, ctx, at, due)
        out['drift07'].append((card['answer'], card['confidence'], card['guess'], card['segment']))
        if 'window' in out:
            w = plain[ctx].judge(at)
            plain[ctx].cards.append(dict(w, id=id, at=at, due=due))
            out['window'].append((w['answer'], w['confidence'], w['guess'], None))
        if 'guard06' in out:
            out['guard06'].append((guard[ctx].judge(at), None, None, None))
        if 'always' in out:
            out['always'].append((1, None, None, None))
        if 'oracle' in out:
            top = max(p, 1 - p)
            out['oracle'].append((int(p > .5) if top >= .75 else None, round(1000 * top), None, None))
    monitor.close()
    return out


def grade(scene, rows, cards):
    """Счётчики одного ряда. Только A, кроме полей *_all."""
    c = CHANGE.get(scene)
    r = dict(right=0, wrong=0, held=0, right_all=0, wrong_all=0, held_all=0, post_wrong=0,
             post_right=0, post_held=0, pub=[], shadow=[])
    a = []
    for row, (ans, conf, guess, seg) in zip(rows, cards):
        kind = 'held' if ans is None else 'right' if ans == row[6] else 'wrong'
        r[kind + '_all'] += 1
        if row[1] == 'A':
            a.append((ans, seg))
            r[kind] += 1
            if c is not None and row[2] >= c:
                r['post_' + kind] += 1
            if ans is not None and conf is not None:
                r['pub'].append((conf, int(ans == row[6])))
            if guess is not None:
                r['shadow'].append((conf, int(guess == row[6])))
    seen = []
    for _, seg in a:
        if seg is not None and seg not in seen:
            seen.append(seg)
    trip = [int(s[1:]) for s in seen]
    r['false_alarms'] = sum(c is None or t < c for t in trip)
    if c is not None:
        end = N if scene == 'fade' else c + 31
        r['detect'] = next((j - c for j in range(c + 1, end)
                            if a[j][1] is not None and int(a[j][1][1:]) >= c), None)
        r['withdraw'] = next((j - c for j in range(c, N) if a[j][0] != 1), None)
    if scene == 'recover':
        r['back'] = next((j - 80 for j in range(80, N) if a[j][0] == 1), None)
    return r


def job(args):
    scene, delivery, seed, params = args
    rows = series(scene, seed, delivery)
    return {m: grade(scene, rows, cards) for m, cards in simulate(rows, params).items()}


def calibration(pairs):
    if not pairs:
        return None
    n, bins = len(pairs), {}
    for conf, ok in pairs:
        b = bins.setdefault(min(conf // 50, 19), [0, 0, 0])
        b[0] += 1; b[1] += conf; b[2] += ok
    said, hit = sum(c for c, _ in pairs) / 1000 / n, sum(ok for _, ok in pairs) / n
    return dict(n=n, said=round(said, 4), hit=round(hit, 4), over=round(said - hit, 4),
                ece=round(sum(abs(c / 1000 - k) for _, c, k in bins.values()) / n, 4),
                brier=round(sum((c / 1000 - ok) ** 2 for c, ok in pairs) / n, 4))


def utility(r):
    return (r['right_all'] - 3 * r['wrong_all']) / (2 * N)


def waits(values):
    found = sorted(v for v in values if v is not None)
    return dict(series=len(values), missed=len(values) - len(found),
                median=median(found) if found else None,
                p90=found[(9 * len(found) - 1) // 10] if found else None)


def summarize(results):
    out = {}
    for m in METHODS:
        rs = [r[m] for r in results]
        s = {k: sum(r[k] for r in rs) for k in ('right', 'wrong', 'held', 'post_right',
                                               'post_wrong', 'post_held')}
        s['utility'] = round(sum(map(utility, rs)) / len(rs), 4)
        s['published'] = calibration(sum((r['pub'] for r in rs), []))
        s['shadow'] = calibration(sum((r['shadow'] for r in rs), []))
        if m == 'drift07':
            s['false'] = dict(series=len(rs), with_alarm=sum(r['false_alarms'] > 0 for r in rs),
                              alarms=sum(r['false_alarms'] for r in rs))
        for k in ('detect', 'withdraw', 'back'):
            if k in rs[0] and (k != 'detect' or m == 'drift07'):
                s[k] = waits([r[k] for r in rs])
        out[m] = s
    return out


def interval(diffs):
    rng = Random(5007)
    n = len(diffs)
    means = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(2000))
    return [round(x, 4) for x in (sum(diffs) / n, means[50], means[-51])]


def tune():
    grid = [dict(H=h, W=w, warn=s) for h, w, s in product((20, 50, 100), (12, 20), (4, 0))]
    table = []
    with Pool() as pool:
        for params in grid:
            u, alarm = 0, []
            for scene in SCENES:
                rs = [r['drift07'] for r in
                      pool.map(job, [(scene, 'time', s, params) for s in TUNE])]
                u += sum(map(utility, rs)) / len(rs) / len(SCENES)
                if scene.startswith('stable'):
                    alarm.append(sum(r['false_alarms'] > 0 for r in rs) / len(rs))
            table.append(dict(params, utility=round(u, 5), alarm=alarm))
            print(json.dumps(table[-1]), flush=True)
    ok = [t for t in table if max(t['alarm']) <= 0.2]
    best = (max(ok, key=lambda t: t['utility']) if ok else min(table, key=lambda t: max(t['alarm'])))
    print('выбрано', json.dumps(best, ensure_ascii=False))


def check(seeds=CHECK, params=DEFAULTS):
    report, by_seed = {}, {m: [0.0] * len(seeds) for m in METHODS}
    with Pool() as pool:
        for scene, delivery in [(s, 'time') for s in SCENES] + DELIVERY:
            rs = pool.map(job, [(scene, delivery, s, params) for s in seeds])
            report[scene + '/' + delivery] = summarize(rs)
            if delivery == 'time':
                for m in METHODS:
                    for i, r in enumerate(rs):
                        by_seed[m][i] += utility(r[m]) / len(SCENES)
    report['utility_diff'] = {m: interval([a - b for a, b in zip(by_seed['drift07'], by_seed[m])])
                              for m in METHODS[1:]}
    report['utility_mean'] = {m: round(sum(v) / len(v), 4) for m, v in by_seed.items()}
    report['params'] = dict(params, seeds=[seeds[0], seeds[-1]])
    print(json.dumps(report, ensure_ascii=False, indent=1))


def stream(scene, seed, delivery='time'):
    rows = series(scene, int(seed), delivery)
    for t, kind, k, y in events(rows):
        id, ctx, _, at, due, _, _, _ = rows[k]
        print(json.dumps(dict(op='decide', id=id, context=ctx, at=at, due=due) if kind else
                         dict(op='outcome', id=id, received=t, y=y)))
    for r in rows:
        print(json.dumps(dict(id=r[0], y=r[6])), file=sys.stderr)


def score(truth, cards):
    """Слепая сверка: истина {id,y} построчно, карточки {id,answer,confidence} построчно."""
    y = {r['id']: r['y'] for r in map(json.loads, open(truth)) if 'y' in r}
    got = {r['id']: r for r in map(json.loads, open(cards)) if 'id' in r}
    if set(got) - set(y):
        raise SystemExit('карточка без истины')
    pub = [(r['confidence'], int(r['answer'] == y[i])) for i, r in got.items()
           if r['answer'] is not None]
    right = sum(ok for _, ok in pub)
    print(json.dumps(dict(total=len(y), no_card=len(y) - len(got), right=right,
                          wrong=len(pub) - right, held=len(got) - len(pub),
                          published=calibration([p for p in pub if p[0] is not None]),
                          alarms=len({r.get('segment') for r in got.values()} - {None}))))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('запускать без -O')
    commands = dict(tune=tune, check=check, stream=stream, score=score)
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]](*sys.argv[2:])
