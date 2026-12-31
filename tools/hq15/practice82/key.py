"""Редакция 82: точка хода переносится на новый признанный край (А9, ответ Стаса), Б9 везде последняя свеча. Прежний файл practice73/key.py не меняется.

Эталон Светочки для практики. Не передавать ученику. Считает другим способом: от события к событию по всему ряду.

Код ученика не импортируется. Это одна сторона. Второго независимого эталона нет, поэтому совпадение не зачёт.
"""


def e_base(log, e):
    """Цена, с которой начался текущий ход: прежняя точка хода на последнем сломе. None до первого слома."""
    cut = [k for k, x in enumerate(log[:log.index(e) + 1]) if x['kind'] == 'слом']
    return log[cut[-1]]['from_price'] if cut else None


def solve(rows, start=0, reasons=False, counter='подряд', count='закрытие'):
    """counter: 'подряд' три встречных подряд, каждая закрылась дальше; 'и тени' ещё и тень дальше; 'дальше' каждая дальше прежней встречной, перерыв разрешён;
    'любые' три встречных без условия дальности; 'нить' каждая дальше прежней встречной, перерыв разрешён, встречная не дальше начинает счёт заново;
    'три с вершины' как 'любые', но со свечи вершины. count: 'закрытие' третье закрытие, 'тело' третье тело за линией."""
    n = len(rows)
    O, H, L, C = ([r[j] for r in rows] for j in (1, 2, 3, 4))
    ext = lambda s: H if s > 0 else L                       # цена, самая дальняя в сторону s

    def crossing(line, s, after, until=n):
        """Номер третьего закрытия и бесспорность; счёт со свечи after+1."""
        ks = [k for k in range(after + 1, until) if O[k] != C[k] and (C[k] - line) * s > 0
              or count == 'тело' and O[k] != C[k] and (O[k] - line) * s > 0]
        if len(ks) < 3:
            return None
        a, _, b = ks[:3]
        odd = any((O[k] == C[k] and (C[k] - line) * s > 0) or (C[k] == line and O[k] != C[k]) for k in range(after + 1, b + 1))
        return b, not odd and (b - a + 1) - 3 <= 3

    def tally(line, s, after):
        ks = range(after + 1, n)
        inside = [k for k in ks if O[k] != C[k] and max(s * (O[k] - line), s * (C[k] - line)) > 0]
        closes = [k for k in inside if s * (C[k] - line) > 0]
        odd = any((O[k] == C[k] and s * (C[k] - line) > 0) or (O[k] != C[k] and C[k] == line) for k in ks)
        return dict(status='спорно' if odd or len(inside) >= 3 else 'нет', closed=len(closes))

    def edge(first, s, after):
        """Первое признание края в сторону s на свече позже after."""
        for i in range(max(after + 1, first + (2 if counter in ('нить', 'три с вершины') else 3)), n):
            if counter in ('нить', 'три с вершины'):             # прочтение 2 от 31.12, основание в practice76
                span = ext(s)[first:i + 1]
                best = max(span) if s > 0 else min(span)
                top = first + len(span) - 1 - span[::-1].index(best)
                got, last = 0, None
                for k in range(top, i + 1):                    # свеча самой вершины тоже считается, если она встречная
                    if (C[k] - O[k]) * s < 0:
                        got = got + 1 if last is None or counter != 'нить' or (C[k] - C[last]) * s < 0 else 1
                        last = k
                        if got == 3:
                            yield i, top, best, span.count(best) == 1, True
                            break
                continue
            if counter in ('дальше', 'любые'):
                span = ext(s)[first:i + 1]
                best = max(span) if s > 0 else min(span)
                top = first + len(span) - 1 - span[::-1].index(best)
                got, last = 0, None
                for k in range(top + 1, i + 1):
                    if (C[k] - O[k]) * s < 0 and (last is None or counter == 'любые' or (C[k] - C[last]) * s < 0):
                        got, last = got + 1, k
                if got >= 3:
                    yield i, top, best, span.count(best) == 1, True
                continue
            tri = range(i - 2, i + 1)
            if not all((C[k] - O[k]) * s < 0 for k in tri):
                continue
            if not all((C[k] - C[k - 1]) * s < 0 and (counter == 'подряд' or (ext(-s)[k] - ext(-s)[k - 1]) * s < 0) for k in (i - 1, i)):
                continue
            span = ext(s)[first:i + 1]
            best = max(span) if s > 0 else min(span)
            spots = [first + d for d, v in enumerate(span) if v == best]
            if spots[-1] > i - 3:
                continue
            against = [k for k in range(spots[0], i + 1) if (C[k] - O[k]) * s < 0]
            yield i, spots[-1], best, len(spots) == 1, len(spots) == 1 and len(against) == 3

    log = []
    options = [(i, k, p, one, ok, s) for s in (1, -1) for i, k, p, one, ok in [next(edge(0, s, -1), (None,) * 5)] if i is not None]
    st = dict(side=0, clear=True, tip=None, base=None, tips=[], bases=[], lead=None, guard=None, no_guard=False)
    now = -1
    if options:
        now = min(o[0] for o in options)
        same = [o for o in options if o[0] == now]
        i, k, p, one, ok, s = max(same, key=lambda o: o[1])
        st.update(side=-s, clear=ok and len(same) == 1, base=[k, p], bases=[p], guard=(p, k, i))
        first = k
        log.append(dict(kind='начало', at=i, side=-s, clear=st['clear'], point=k, price=p, single=one, why=[] if st['clear'] else ['начало']))
    while st['side']:
        s, todo = st['side'], []
        if True:                                               # А9: после признания край ищется дальше, новый заменяет прежний
            for i, k, p, one, ok in edge(first, s, now):
                if k != first and (st['tip'] is None or k != st['tip'][0]):
                    todo.append((i, 2, 'edge', (k, p, one, ok)))
                    break
        if st['lead'] and (x := crossing(st['lead'][0], s, st['lead'][2])):
            todo.append((x[0], 0, 'go', x[1]))
        if st['guard'] and (x := crossing(st['guard'][0], -s, st['guard'][2])):
            todo.append((x[0], 1, 'break', x[1]))
        if not todo:
            break
        now, _, what, info = min(todo, key=lambda x: x[:2])
        if what == 'edge':
            k, p, one, ok = info
            st['clear'] = st['clear'] and ok
            moved = st['tip'] is not None
            st['tip'] = [k, p]
            st['tips'][-1 if moved else len(st['tips']):] = [p]
            st['lead'] = (p, k, now)
            log.append(dict(kind='точка хода', moved=moved, at=now, side=s, clear=st['clear'], point=k, price=p, single=one,
                            why=[] if ok else ['равные края'] if not one else ['встречные']))
        elif what == 'go':
            k0 = st['tip'][0]
            back = ext(-s)[k0 + 1:now + 1]
            p = min(back) if s > 0 else max(back)
            spots = [k0 + 1 + d for d, v in enumerate(back) if v == p]
            prev = st['bases'][-1]
            why = [] if info else ['счёт за линией']
            good = info and (ext(-s)[k0] - p) * s > 0
            why += [] if (ext(-s)[k0] - p) * s > 0 else ['край у самой вершины']
            if (p - prev) * s <= 0:
                bodies = [v for k in range(k0 + 1, now + 1) for v in (O[k], C[k]) if (v - prev) * s < 0]
                fine = p != prev and not bodies and st['guard'] is not None
                good = good and fine
                why += [] if fine else ['откат за прежнюю точку']
            st['clear'] = st['clear'] and good
            log.append(dict(kind='продолжение', at=now, side=s, clear=st['clear'], line=st['lead'][0], origin=k0, point=spots[-1], price=p, single=len(spots) == 1, why=why))
            st.update(base=[spots[-1], p], guard=(p, spots[-1], now), lead=None, tip=None, no_guard=False)
            st['bases'].append(p)
            first = spots[-1]
        else:
            tip = st['tip']
            st['clear'] = st['clear'] and info
            log.append(dict(kind='слом', at=now, side=s, clear=st['clear'], line=st['guard'][0], origin=st['guard'][1], why=[] if info else ['счёт за линией']))
            if tip:
                far = any((ext(s)[k] - tip[1]) * s > 0 for k in range(tip[0] + 1, now + 1))
                st['clear'] = st['clear'] and not far
                log[-1]['next'] = ['дальняя тень'] if far else []
                st.update(guard=(tip[1], tip[0], now), base=tip)
            else:
                part = [ext(s)[k] * s for k in range(first, now + 1)]
                k = first + len(part) - 1 - part[::-1].index(max(part))
                log[-1]['next'] = ['опора отработана']
                st.update(guard=None, no_guard=True, clear=False, base=[k, ext(s)[k]])
            log[-1]['from_price'] = st['base'][1]
            st.update(side=-s, tip=None, lead=None, tips=[], bases=[st['base'][1]])
            first = st['base'][0]
            if counter in ('подряд', 'и тени') and any(i == now for i, *_ in [next(edge(first, -s, now - 1), (None,))]):
                raise ValueError('слом и край на одной свече: разобрать вручную')
    for e in log:
        if not e.get('single', True):
            e['point'] = None
    # направление впервые складывается на признании точки хода: две последние точки хода и отката одной стороны растут
    sure, run = False, []
    for e in log:
        e['sure'] = sure
        if e['kind'] in ('начало', 'слом'):
            run = []
        else:
            if e.get('moved'):                                  # перенос заменяет прежнюю точку этого же хода
                run.pop()
            run.append(e)
        a = [x['price'] for x in run if x['kind'] == 'точка хода'][-2:]
        b = [x['price'] for x in run if x['kind'] == 'продолжение']
        b = ([log[0]['price']] if e_base(log, e) is None else [e_base(log, e)]) + b if run else []
        b = b[-2:]
        if len(a) == 2 and len(b) == 2 and (a[1] - a[0]) * e['side'] > 0 and (b[1] - b[0]) * e['side'] > 0:
            sure = True
    for e in log:
        e.pop('from_price', None)
        if not reasons:
            e.pop('why')
            e.pop('next', None)
    s = st['side']
    show = lambda x, d: x and dict(price=x[0], origin=x[1], since=x[2], **tally(x[0], d, x[2]))
    grow = lambda v: len(v) > 1 and (v[-1] - v[-2]) * s > 0
    depth = None
    if st['tip'] and st['base']:
        k, top = st['tip']
        zone = range(max(start, k + 1), n)
        if len(zone):
            p = (min if s > 0 else max)(ext(-s)[j] for j in zone)
            spots = [j for j in zone if ext(-s)[j] == p]
            depth = dict(begin=list(st['base']), end=[k, top], pull=[spots[0] if len(spots) == 1 else None, p], part=abs(top - p), whole=abs(top - st['base'][1]), single=len(spots) == 1)
    return dict(direction=s if s and grow(st['tips']) and grow(st['bases']) else 0, side=s, clear=st['clear'], sure=sure,
                lead=show(st['lead'], s), guard=show(st['guard'], -s), no_guard=st['no_guard'], depth=depth, log=log)
