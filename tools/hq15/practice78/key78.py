"""Эталон 02.4–02.6, редакция 78. Ученику не передавать, код ученика не импортируется.

asks(свечи окна, срез) -> [(вопрос, вид, ответ, группа, совпал ли счёт по закрытию)], только бесспорное по spec.md.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'practice73'))
import key

READINGS, CLOSE, SHIFTS, TAIL, FIRST = (('нить', 'тело'), ('три с вершины', 'тело')), ('нить', 'закрытие'), (0, 20, 40), 20, 80


def view(rows, reading, first, start):
    """Всё, о чём можно спросить на последней свече. Свечи названы временем."""
    r = key.solve(rows[first:], max(0, start - first), reasons=True, counter=reading[0], count=reading[1])
    if not r['sure']:
        return None
    log, now = r['log'], rows[-1][0]
    when = lambda k: None if k is None else rows[first + k][0]
    fresh = log[-1] if when(log[-1]['at']) == now else None
    kind = fresh and fresh['kind']
    tip = next((e for e in reversed(log) if e['kind'] == 'точка хода'), None)
    line = lambda x: x and (x['price'], when(x['origin']), when(x['since']))
    d = r['depth']
    return dict(side=r['side'], up=r['direction'], kind=kind, broken=log[-1]['kind'] == 'слом', tip=tip and (tip['price'], when(tip['point'])), tip_side=tip and tip['side'],
                fresh=fresh and (fresh.get('price'), when(fresh.get('point')), fresh.get('line')), lead=line(r['lead']), guard=line(r['guard']),
                depth=d and [[when(d[k][0]), d[k][1]] for k in ('begin', 'end', 'pull')] + [[d['part'], d['whole']]],
                doubt=any(e['why'] or e.get('next') for e in log[-3:]))


def answers(v, now, rows):
    """{(вопрос, вид): (ответ, группа)} по одному чтению."""
    s, k, (price, spot, level), out = v['side'], v['kind'], v['fresh'] or (None,) * 3, {}
    up = 'рост' if s > 0 else 'снижение'
    if v['up']:
        out['1', None] = {'направление': v['up']}, up
        out['11', 'направление структуры'] = {'достаточно': 'направление структуры'}, 'достаточно'
    elif v['broken']:
        out['1', None] = {'ждать': 'направление'}, 'после слома'
    if v['tip'] and v['tip'][1]:
        out['2', None] = {'цена': v['tip'][0], 'свеча': v['tip'][1]}, 'HH' if v['tip_side'] > 0 else 'LL'
    against = sum((r[4] - r[1]) * s < 0 for r in rows[-3:])
    beyond = lambda x, side: x and max((r[2 if side > 0 else 3] - x[0]) * side for r in rows[-1:]) > 0
    if k == 'точка хода' and spot:
        out['3', None] = {'цена': price, 'свеча': spot, 'известно': now, 'роль': 'HH' if s > 0 else 'LL'}, 'HH' if s > 0 else 'LL'
    elif k is None and not v['lead'] and against >= 2:
        out['3', None] = {'нет': True}, 'похоже, точки нет'
    if k == 'продолжение' and spot:
        out['4', None] = {'цена': price, 'свеча': spot, 'известно': now, 'роль': 'HL' if s > 0 else 'LH'}, 'HL' if s > 0 else 'LH'
    elif k is None and beyond(v['lead'], s):
        out['4', None] = {'нет': True}, 'похоже, точки нет'
    for q, name, what, x, side in (('6', 'линия продолжения', 'продолжение', v['lead'], s), ('7', 'линия слома', 'слом', v['guard'], -s)):
        if k == what:
            got = {'уровень': level, 'свеча': now}, 'событие'
        elif k is None and beyond(x, side):
            got = {'нет': True}, 'похоже, события нет'
        else:
            continue
        out[q, None], out['5.2', name] = got, (got[0], f'{name}, {got[1]}')
    if v['lead'] and v['lead'][1]:
        out['5.1', 'линия продолжения'] = {'цена': v['lead'][0], 'от': v['lead'][1]}, 'линия продолжения'
    elif not v['lead']:
        out['5.1', 'линия продолжения'] = {'ждать': 'точка'}, 'линии продолжения ещё нет'
    if v['guard'] and v['guard'][1]:
        out['5.1', 'линия слома'] = {'цена': v['guard'][0], 'от': v['guard'][1]}, 'линия слома'
        out['8', 'линия слома'] = dict(zip(('цена', 'от', 'с'), v['guard'])), 'после слома' if v['broken'] else up
    d = v['depth']
    if d and all(x[0] for x in d[:3]):
        out['9', None] = dict(zip(('начало', 'конец', 'откат', 'доля'), d)), 'измерима'
    return out


def agreed(window, cut):
    rows = window[:cut + 1]
    got = [view(rows, r, f, cut - TAIL) for r in READINGS for f in SHIFTS]
    if any(g is None or g['doubt'] or g['side'] != got[0]['side'] for g in got):
        return None
    all_ = [answers(g, rows[-1][0], rows) for g in got]
    close = view(rows, CLOSE, 0, cut - TAIL)
    close = answers(close, rows[-1][0], rows) if close else {}
    return got[0], {k: (*a, close.get(k, (None,))[0] == a[0]) for k, a in all_[0].items() if all(o.get(k, (None,))[0] == a[0] for o in all_)}


def cuts(window, rnd):
    """Срезы: свеча события, свеча перед ним и шесть случайных."""
    at = [e['at'] for e in key.solve(window, counter='нить', count='тело')['log']]
    return sorted({c for a in at for c in (a - 1, a) if c >= FIRST} | set(rnd.sample(range(FIRST, len(window)), 6)))


def asks(window, rnd):
    out, before = [], (None, None)
    for cut in cuts(window, rnd):
        got = agreed(window, cut)
        if got:
            v, a = got
            out += [(q, kind, cut, *x) for (q, kind), x in a.items()]
            q = {'продолжение': '6', 'слом': '7'}.get(v['kind'])
            if before[0] == cut - 1 and before[1]['kind'] is None and q and (q, None) in a and (v['kind'] == 'слом' or v['fresh'][1]):
                new = {'установлено': v['kind'], 'уровень': v['fresh'][2], 'цена': v['fresh'][0]}
                out.append(('10', None, cut, [{'установлено': 'нового нет', 'сторона': before[1]['side']}, new], v['kind'], a[q, None][2]))
        before = (cut, got[0]) if got else (None, None)
    if all(view(window[:16], r, 0, 0) is None for r in READINGS):
        out += [('11', 'направление структуры', 15, {'ждать': 'направление'}, 'недостаточно', True), ('1', None, 15, {'ждать': 'направление'}, 'недостаточно', True)]
    return out
