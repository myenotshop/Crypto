"""Ученик, два периода и график целиком, редакция 79. Правила берёт из ask78 и mover77, своих не добавляет.

Вход: {"вопрос": "12", "свечи": [[t,o,h,l,c],...]} или {"вопрос": "график", "свечи": [...], "начало": время начала проверяемой части}.
"""
import json, sys
import ask78, pupil, mover77


def hours(rows):
    """Часовые свечи только из четырёх закрытых M15 одного часа UTC. Незакрытый час не используется."""
    out = []
    for i in range(len(rows) - 3):
        part = rows[i:i + 4]
        if part[0][0] % 3600 == 0 and part[3][0] == part[0][0] + 2700:
            out.append([part[0][0], part[0][1], max(r[2] for r in part), min(r[3] for r in part), part[3][4]])
    return out


def ask(q, rows, kind=None):
    return ask78.solve({'вопрос': q, 'свечи': rows, 'начало': rows[0][0], 'вид': kind})


def chart(rows, start):
    when = lambda k: None if k is None else rows[k][0]
    points, events = [], []
    state=pupil.read(rows)
    if not state['sure']:
        return {'ждать':'направление'}
    for e in state['log']:
        if when(e['at']) < start or e['kind'] == 'начало':
            continue
        if e['kind'] != 'слом':
            role = {('точка хода', 1): 'HH', ('точка хода', -1): 'LL', ('продолжение', 1): 'HL', ('продолжение', -1): 'LH'}[e['kind'], e['side']]
            points.append([role, e['price'], when(e['point']), when(e['at'])])
        if e['kind'] != 'точка хода':
            events.append([e['kind'], e['line'], when(e['at'])])
    return {'направление': ask('1', rows), 'точки': points, 'события': events, 'линия продолжения': ask('5.1', rows, 'линия продолжения'),
            'линия слома': ask('5.1', rows, 'линия слома'), 'движение': mover77.solve(rows)}


def solve(task):
    rows = task['свечи']
    if task['вопрос'] == '12':
        small, big = ask('1', rows), ask('1', hours(rows))
        return {'периоды': {'15m': small, '1h': big}, 'старший': big}
    return chart(rows, task['начало'])


if __name__ == '__main__':
    for line in sys.stdin:
        try:
            out = solve(json.loads(line))
        except Exception as e:
            out = {'сбой': repr(e)[:200]}
        print(json.dumps(out, ensure_ascii=False, sort_keys=True), flush=True)
