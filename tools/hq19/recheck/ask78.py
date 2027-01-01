"""Ученик, точки и линии, редакция 78. Прежний слой ответов поверх правил mover77. Без номера, монеты и ключа.

Вход: {"вопрос", "свечи": [[t,o,h,l,c],...], "начало": время начала проверяемого участка, "вид": вид линии или null}.
"""
import json, sys
import pupil, mover77

pupil.Pupil = mover77.mover.Mover
WAIT = lambda why: {'ждать': why}


def solve(task):
    q, rows, kind = task['вопрос'], task['свечи'], task['вид']
    when = lambda k: None if k is None else rows[k][0]
    a = pupil.read(rows, next(i for i, r in enumerate(rows) if r[0] >= task['начало']))
    log, here = a['log'], len(rows) - 1
    last = log[-1] if log else None
    now = last if last and last['at'] == here else None
    if not a['sure']:
        return WAIT('направление')
    if q == '1':
        return {'направление': a['direction']} if a['direction'] else WAIT('направление')
    if q == '2':
        tips = [e for e in log if e['kind'] == 'точка хода']
        return {'цена': tips[-1]['price'], 'свеча': when(tips[-1]['point'])} if tips else WAIT('точка')
    if q in ('3', '4'):
        if now and now['kind'] == ('точка хода' if q == '3' else 'продолжение'):
            return {'цена': now['price'], 'свеча': when(now['point']), 'известно': rows[here][0],
                    'роль': {('3', 1): 'HH', ('3', -1): 'LL', ('4', 1): 'HL', ('4', -1): 'LH'}[q, now['side']]}
        return {'нет': True}
    if q in ('5.1', '8'):
        x = a['lead'] if kind == 'линия продолжения' else a['guard']
        if not x:
            return WAIT('точка' if kind == 'линия продолжения' else 'опора')
        return {'цена': x['price'], 'от': when(x['origin'])} | ({'с': when(x['since'])} if q == '8' else {})
    if q in ('5.2', '6', '7'):
        want = {'линия продолжения': 'продолжение', 'линия слома': 'слом', None: 'продолжение' if q == '6' else 'слом'}[kind]
        return {'уровень': now['line'], 'свеча': rows[here][0]} if now and now['kind'] == want else {'нет': True}
    if q == '9':
        d = a['depth']
        return {k: [when(d[e][0]), d[e][1]] for k, e in (('начало', 'begin'), ('конец', 'end'), ('откат', 'pull'))} | {'доля': [d['part'], d['whole']]} if d else WAIT('точка')
    if q == '10':
        if now and now['kind'] != 'начало':
            return {'установлено': now['kind'], 'уровень': now.get('line'), 'цена': now.get('price')}
        return {'установлено': 'нового нет', 'сторона': a['side']}
    if q == '11':
        if kind != 'направление структуры':
            raise ValueError('вид вопроса 11')
        return {'достаточно': kind} if a['direction'] else WAIT('направление')
    raise ValueError('вопрос')


if __name__ == '__main__':
    for line in sys.stdin:
        try:
            out = solve(json.loads(line))
        except Exception as e:
            out = {'сбой': repr(e)[:200]}
        print(json.dumps(out, ensure_ascii=False, sort_keys=True), flush=True)
