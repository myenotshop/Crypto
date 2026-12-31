"""Ученик, слой ответов. Получает одну задачу: вопрос, период, закрытые свечи. Без номера, ключа и длины ряда впереди.

Вход: {"вопрос", "ряды": {период: [[t,o,h,l,c],...]}, "начало": время начала проверяемого участка, "вид": вид линии или вывода}.
Недостаток данных называется причиной из общего списка: направление, точка, опора.
"""
import json, sys
import pupil

WAIT = lambda why: {'ждать': why}


def when(rows, k):
    return None if k is None else rows[k][0]


def hours(rows):
    """Часовые свечи только из четырёх закрытых M15 одного часа UTC. Незакрытый час не используется."""
    out = []
    for i in range(len(rows) - 3):
        part = rows[i:i + 4]
        if part[0][0] % 3600 == 0 and part[3][0] == part[0][0] + 2700:
            out.append([part[0][0], part[0][1], max(r[2] for r in part), min(r[3] for r in part), part[3][4]])
    return out


def solve(task):
    q, series, kind = task['вопрос'], task['ряды'], task.get('вид')
    if q == '12':
        (name, rows), = series.items()
        series = {name: rows, '1h': hours(rows)}
        out = {tf: side(pupil.read(rows)) for tf, rows in series.items()}
        big = max(series, key=lambda tf: series[tf][1][0] - series[tf][0][0])
        return {'периоды': out, 'старший': out[big]}
    (tf, rows), = series.items()
    start = next((i for i, r in enumerate(rows) if r[0] >= task.get('начало', 0)), len(rows))
    a = pupil.read(rows, start)
    log, here = a['log'], len(rows) - 1
    last = log[-1] if log else None
    if q == '11':
        if not a['sure']:
            return WAIT('направление')
        return {'достаточно': kind}
    if not a['sure']:
        return WAIT('направление')
    if q == '1':
        return {'направление': a['direction']} if a['direction'] else WAIT('направление')
    if q == '2':
        tips = [e for e in log if e['kind'] == 'точка хода']
        return {'цена': tips[-1]['price'], 'свеча': when(rows, tips[-1]['point'])} if tips else WAIT('точка')
    if q in ('3', '4'):
        want = 'точка хода' if q == '3' else 'продолжение'
        if last and last['at'] == here and last['kind'] == want:
            return {'цена': last['price'], 'свеча': when(rows, last['point']), 'известно': rows[here][0],
                    'роль': {('3', 1): 'HH', ('3', -1): 'LL', ('4', 1): 'HL', ('4', -1): 'LH'}[q, last['side']]}
        return {'нет': True}
    if q in ('5.1', '8'):
        x = a['lead'] if kind == 'линия продолжения' else a['guard']
        if not x:
            return WAIT('точка' if kind == 'линия продолжения' else 'опора')
        return {'цена': x['price'], 'от': when(rows, x['origin'])} | ({'с': when(rows, x['since'])} if q == '8' else {})
    if q in ('5.2', '6', '7'):
        want = {'линия продолжения': 'продолжение', 'линия слома': 'слом', None: 'продолжение' if q == '6' else 'слом'}[kind]
        if last and last['at'] == here and last['kind'] == want:
            return {'уровень': last['line'], 'свеча': rows[here][0]}
        return {'нет': True}
    if q == '9':
        d = a['depth']
        if not d:
            return WAIT('точка')
        return {k: [when(rows, d[e][0]), d[e][1]] for k, e in (('начало', 'begin'), ('конец', 'end'), ('откат', 'pull'))} | {'доля': [d['part'], d['whole']]}
    if q == '10':
        if last and last['at'] == here and last['kind'] != 'начало':
            return {'установлено': last['kind'], 'уровень': last.get('line'), 'цена': last.get('price')}
        return {'установлено': 'нового нет', 'сторона': a['side']}
    raise ValueError('вопрос')


def side(a):
    return {'направление': a['direction']} if a['sure'] and a['direction'] else WAIT('направление')


if __name__ == '__main__':
    print(json.dumps(solve(json.loads(sys.stdin.read())), ensure_ascii=False, sort_keys=True))
