"""Решение по тексту step2.md / format.md. python3 -B solver.py -> answers.jsonl; python3 -B solver.py alt -> счёт изменений"""
import json, sys, collections
from pathlib import Path
from prices import tasks, candles, load
HERE = Path(__file__).resolve().parent
T, O, H, L, C = range(5)
BASE = dict(
    tie='last',        # равные края: точка на первой свече
    moving=False,       # признанная точка хода стоит до подтверждения/слома | True переезд как вторая точка, для отбора Э81 | 'замена' правило Э82
    latch=True,         # набранные до подтверждения 3 встречные остаются в силе
    start_same=True,    # точка хода может быть признана на той же свече, что и первый край
    carry=False,         # Б2 буквально: после слома тела за линией считаются с признания точки
    a6='keep',          # точка отработана: линии нет, но точка остаётся первой точкой отката | drop | line
    point_first=False,  # В5: на одной свече сначала подтверждение, потом слом, точка не признаётся
    both=False,         # подтверждение и слом на одной свече: слом по старой линии отпадает
    pull_incl=False,    # свеча точки хода в поиск точки отката не входит
    edge_incl=True, guard_first=True,    # свеча точки отката в поиск точки хода не входит
    side_leg=True,      # в направлении только точки текущего хода (после последнего слома)
    slom_point=False,   # точка, ставшая первой точкой отката при сломе, не «признана» заново
    slom_price=False,   # вопрос 10, слом: «цена» = null
    q10keys=False,      # вопрос 10: ключи как в примере
    since='признание',  # Б4: 30 свечей от признания | точка
    b4point=True,       # Б4: свеча точки участвует в заходах
    sideways_last=False,
    noleg='none',       # слом, а в этом ходе точки хода не было: линии и точки отката нет | old — взять последнюю точку прежнего хода той же стороны
    persist=False,      # серии разошлись без слома: направления нет | True — держится до слома
    fresh=False,        # встречные свечи до подтверждения/слома засчитываются | True — счёт только с следующей свечи
    zone_eq=True,       # касание границы трети — заход
    mid=30,             # порог импульсный/классический
)


class Edge:
    """А2: край в сторону s (1 вершина, -1 минимум)"""
    def __init__(self, s, o):
        self.s, self.o, self.i, self.p, self.n, self.last, self.done, self.hit = s, o, None, None, 0, None, False, False

    def feed(self, i, r):
        s = self.s
        e = r[H] if s == 1 else r[L]
        self.hit = False
        if self.i is None or (e - self.p) * s > 0 or (e == self.p and self.o['tie'] == 'last'):
            self.i, self.p, self.n, self.last, self.done = i, e, 0, None, False
        if (r[C] - r[O]) * s < 0:
            self.n = self.n + 1 if self.last is not None and (r[C] - self.last) * s < 0 else 1
            self.last = r[C]
            if self.n >= 3:
                self.hit = not self.done
                self.done = True
                if not self.o['latch']:
                    self.hit = self.n == 3

    def ok(self):
        return self.done if self.o['latch'] else self.hit


def beyond(r, price, s):
    """А1, Б1: часть тела за линией в сторону s"""
    return r[O] != r[C] and ((max(r[O], r[C]) - price) * s > 0 if s == 1 else min(r[O], r[C]) < price)


def far(rows, a, b, s, o):
    """самый дальний край на свечах a..b"""
    k = H if s == 1 else L
    best = None
    for i in range(a, b + 1):
        if best is None or (rows[i][k] - rows[best][k]) * s > 0 or (o['tie'] == 'last' and rows[i][k] == rows[best][k]):
            best = i
    return (best, rows[best][k])


def structure(rows, o):
    """Разметка ряда. Точка = (номер свечи, цена)"""
    S = dict(side=None, ever=False, dir=None, move=None, moverec=None, lastmove=None, stop=None, stopset=None,
             pull=None, moves=[], pulls=[], points=[], events=[], done=None, confirmed=False, log=[], both=0, same=0,
             a6=0, noleg=0, dirage=None)
    first = {1: Edge(1, o), -1: Edge(-1, o)}
    edge = None
    cn = sn = 0           # свечи за линиями
    old = {1: None, -1: None}
    prev = {1: None, -1: None}

    def scan(start, upto, side):
        e = Edge(side, o)
        for j in range(max(start, 0), upto + 1):
            e.feed(j, rows[j])
        if o['fresh']:
            e.n, e.last, e.done = 0, None, False
        return e

    def direction():
        if not o['persist']:
            S['dir'] = None
        m, p = S['moves'], S['pulls']
        if len(m) > 1 and len(p) > 1:
            s = S['side']
            if (m[-1][1] - m[-2][1]) * s > 0 and (p[-1][1] - p[-2][1]) * s > 0:
                S['dir'], S['ever'] = s, True

    off = 0 if o['edge_incl'] else 1
    for i, r in enumerate(rows):
        if S['side'] is None:
            for e in first.values():
                e.feed(i, r)
            got = [e for e in first.values() if e.done]
            if got:
                e = max(got, key=lambda e: e.i)
                pt = (e.i, e.p)
                S.update(side=-e.s, pull=pt, stop=pt, stopset=i, pulls=[pt])
                S['points'].append(('HL' if e.s == -1 else 'LH', pt, i))
                edge = scan(e.i + off, i, -e.s)
                if o['start_same'] and edge.i is not None and edge.ok():
                    pass
                else:
                    continue
            else:
                continue
            fresh = True
        else:
            fresh = False
        s = S['side']

        def recognise():
            pt = (edge.i, edge.p)
            if o['guard_first'] and S['pull'] and edge.i == S['pull'][0]:
                return False
            if S['move'] == pt or (S['move'] and not o['moving']):
                return False
            had = o['moving'] == 'замена' and S['move'] is not None
            S.update(move=pt, moverec=i, lastmove=pt)
            S['moves'][-1 if had else len(S['moves']):] = [pt]      # перенос заменяет точку этого же хода
            S['points'].append(('HH' if s == 1 else 'LL', pt, i))
            S['log'].append(('точка хода', None, pt[1], i))
            direction()
            return True

        def recog_step():
            if not fresh:
                edge.feed(i, r)
            return edge.ok() and recognise()
        # счёт за линиями на этой свече: линия продолжения существует с прежних свечей
        c_hit = s_hit = False
        if not fresh:
            if S['move'] and beyond(r, S['move'][1], s):
                cn += 1
                c_hit = cn >= 3
            if S['stop'] and beyond(r, S['stop'][1], -s):
                sn += 1
                s_hit = sn >= 3
        old_stop = S['stop']
        recd = False
        if not c_hit and (o['point_first'] or not s_hit):
            recd = recog_step()
            if recd:
                cn = 0
                S['same'] += s_hit
        if c_hit:
            lvl, mv = S['move'][1], S['move']
            pt = far(rows, mv[0] + (0 if o['pull_incl'] else 1), i, -s, o)
            S['done'] = (S['pull'], mv, pt)
            S.update(move=None, pull=pt, stop=pt, stopset=i, confirmed=True)
            S['pulls'].append(pt)
            S['points'].append(('HL' if s == 1 else 'LH', pt, i))
            S['events'].append(('продолжение', lvl, i))
            S['log'].append(('продолжение', lvl, pt[1], i))
            direction()
            cn = sn = 0
            edge = scan(pt[0] + off, i, s)
            if s_hit:
                S['both'] += 1
                if not o['both']:
                    s_hit = False
        if s_hit:
            lvl = old_stop[1]
            live = S['move']
            leg = S['moves'][-1] if S['moves'] else None
            prev[s] = leg or prev[s]
            if not leg and o['noleg'] == 'old' and prev[s]:
                live = prev[s]
            if not o['side_leg']:
                old[s] = (S['moves'], S['pulls'])
            ns = -s
            keep = live or (leg if o['a6'] != 'drop' else None)
            line = live or (leg if o['a6'] == 'line' else None)
            if not live:
                S['a6' if leg else 'noleg'] += 1
            if not live:
                keep = far(rows, (S['pull'] or old_stop)[0], i, s, o)
            origin = keep[0] if keep else leg[0] if leg else (S['pull'][0] if S['pull'] else old_stop[0])
            sn = cn if (o['carry'] and live) else 0
            S['events'].append(('слом', lvl, i))
            S['log'].append(('слом', lvl, keep[1] if keep and o['slom_price'] else None, i))
            S.update(side=ns, move=None, pull=keep, stop=line, stopset=i if line else None,
                     moves=[], pulls=[keep] if keep else [], dir=None, confirmed=False, done=None)
            if not o['side_leg'] and old[ns]:
                S['pulls'] = old[ns][1] + S['pulls']
                S['moves'] = []
            if keep and o['slom_point']:
                S['points'].append(('HL' if ns == 1 else 'LH', keep, i))
            cn = 0
            edge = scan(origin + off, i, ns)
    return S


def line(rows, pt, wait):
    return {'цена': pt[1], 'от': rows[pt[0]][T]} if pt else {'ждать': wait}


def q1(S):
    return {'направление': S['dir']} if S['dir'] else {'ждать': 'направление'}


def sideways(rows, S, o):
    if not (S['move'] and S['stop']):
        return False
    n = len(rows) - 1
    if n - (S['moverec'] if o['since'] == 'признание' else S['move'][0]) < 30:
        return False
    lo, hi = sorted((S['move'][1], S['stop'][1]))
    if lo >= hi:
        return False
    want, k = S['side'], 0
    for r in rows[S['move'][0] + (0 if o['b4point'] else 1):]:
        e = 0 if o['zone_eq'] else 1
        up, dn = 3 * (hi - r[H]) + e <= hi - lo, 3 * (r[L] - lo) + e <= hi - lo
        if up != dn and (1 if up else -1) == want:
            k += 1
            want = -want
    return k >= 4


def movement(rows, S, o):
    if not S['ever']:
        return {'ждать': 'напрямок'}
    if sideways(rows, S, o):
        return {'тип': 'боковик', 'межі': sorted((S['move'][1], S['stop'][1]))}
    if not S['confirmed']:
        return {'ждать': 'відкат'}
    a, b, c = S['done']
    if a is None:
        return {'ждать': 'відкат'}
    t = lambda p: [rows[p[0]][T], p[1]]
    small = abs(b[1] - c[1]) * 100 <= o['mid'] * abs(b[1] - a[1])
    return {'тип': 'імпульсний' if small else 'класичний', 'опори': {'початок': t(a), 'кінець': t(b), 'відкат': t(c)}}


def hours(rows):
    by = collections.OrderedDict()
    for r in rows:
        by.setdefault(r[T] // 3600 * 3600, []).append(r)
    return [[t, g[0][O], max(x[H] for x in g), min(x[L] for x in g), g[-1][C]] for t, g in by.items() if len(g) == 4]


def new(rows, o):
    S = structure(rows, o)
    if not S['ever']:
        return {'ждать': 'направление'}
    now = [x for x in S['log'] if x[3] == len(rows) - 1]
    if not now:
        a = {'установлено': 'нового нет', 'сторона': S['side']}
        return dict(a, уровень=None, цена=None) if o['q10keys'] else a
    k, lvl, price, _ = now[-1]
    a = {'установлено': k, 'уровень': lvl, 'цена': price}
    return dict(a, сторона=S['side']) if o['q10keys'] else a


def answer(rows, t, o):
    q, n = t['вопрос'], len(rows) - 1
    last = rows[n][T]
    if q == '12':
        a, b = q1(structure(rows, o)), q1(structure(hours(rows), o))
        return {'периоды': {'15m': a, '1h': b}, 'старший': b}
    if q == '10':
        return [new(rows[:-1], o), new(rows, o)]
    S = structure(rows, o)
    if q == '02.3':
        return movement(rows, S, o)
    if not S['ever']:
        return {'ждать': 'направление'}
    if q == '1':
        return q1(S)
    if q == '2':
        return {'цена': S['lastmove'][1], 'свеча': rows[S['lastmove'][0]][T]}
    if q in '34':
        for role, pt, k in S['points']:
            if k == n and role in (('HH', 'LL') if q == '3' else ('HL', 'LH')):
                return {'роль': role, 'цена': pt[1], 'свеча': rows[pt[0]][T], 'известно': last}
        return {'нет': True}
    cont, stop = line(rows, S['move'], 'точка'), line(rows, S['stop'], 'опора')
    if q == '5.1':
        return cont if t['вид'] == 'линия продолжения' else stop
    if q in ('5.2', '6', '7'):
        want = 'продолжение' if q == '6' or t.get('вид') == 'линия продолжения' else 'слом'
        for k, lvl, i in S['events']:
            if i == n and k == want:
                return {'уровень': lvl, 'свеча': last}
        return {'нет': True}
    if q == '8':
        return dict(stop, с=rows[S['stopset']][T]) if S['stop'] else stop
    if q == '9':
        if not S['move'] or not S['pull']:
            return {'ждать': 'точка'}
        a, b = S['pull'], S['move']
        k = max(b[0] + 1, next(i for i, r in enumerate(rows) if r[T] >= t['начало']))
        c = far(rows, k, n, -S['side'], o)
        f = lambda p: [rows[p[0]][T], p[1]]
        return {'начало': f(a), 'конец': f(b), 'откат': f(c), 'доля': [abs(b[1] - c[1]), abs(b[1] - a[1])]}
    if q == '11':
        return {'достаточно': t['вид']} if S['dir'] else {'ждать': 'направление'}
    if q == 'график':
        w = t['начало']
        return {'направление': q1(S),
                'точки': [[role, p[1], rows[p[0]][T], rows[k][T]] for role, p, k in S['points'] if rows[k][T] >= w],
                'события': [[k, lvl, rows[i][T]] for k, lvl, i in S['events'] if rows[i][T] >= w],
                'линия продолжения': cont, 'линия слома': stop, 'движение': movement(rows, S, o)}
    raise ValueError(q)


def run(**kw):
    o = dict(BASE, **kw)
    return [answer(candles(HERE / 'prices', t), t, o) for t in tasks()]


if __name__ == '__main__':
    base = run()
    with open(HERE / 'answers.jsonl', 'w', encoding='utf-8') as f:
        for t, a in zip(tasks(), base):
            f.write(json.dumps({'id': t['id'], 'ответ': a}, ensure_ascii=False) + '\n')
    if sys.argv[1:] == ['alt']:
        for kw in (dict(tie='last'), dict(moving=True), dict(latch=False), dict(start_same=False), dict(carry=False), dict(a6='drop'),
                   dict(a6='line'), dict(point_first=False), dict(both=True), dict(pull_incl=True), dict(edge_incl=True),
                   dict(slom_point=True), dict(slom_price=True), dict(q10keys=True), dict(since='точка'), dict(b4point=False), dict(mid=45), dict(mid=37.5)):
            d = [t['вопрос'] for t, a, b in zip(tasks(), base, run(**kw)) if a != b]
            print(kw, len(d), dict(collections.Counter(d)))
