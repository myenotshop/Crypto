"""Эталон 02.3, редакция 75. Ученику не передавать, код ученика не импортируется.

Одно рабочее прочтение вместо восьми: три встречные подряд, каждая закрылась дальше; счёт по закрытию за линией.
Ответ обязан совпасть при трёх началах истории. Первый откат хода без балла, как в 74.
Причина «встречные» больше не снимает задание: чтение встречных выбрано (прочтение 2). Остальные причины спорности снимают.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'practice74/move'), str(HERE.parent / 'practice73')]
import movekey

READING, SHIFTS = ('подряд', 'закрытие'), (0, 20, 40)


def name(part, whole):
    share = 100 * part / whole
    if share <= 30:
        return 'імпульсний', True
    if share < 45:
        return 'без назви', False
    if share <= 75:
        return 'класичний', share <= 70
    return 'глибше 75', False


movekey.name = name


def plain(rows):
    g = movekey.walk(movekey.key.solve(rows, 0, reasons=True, counter=READING[0], count=READING[1])['log'])[-1]
    return set(g['why']) <= {'встречные'}


def expected(rows):
    """(ответ, оценивается, группа) или None."""
    try:
        got = [movekey.state(rows, READING, f, True) for f in SHIFTS]
    except ValueError:
        return None
    if any(x[:4] != got[0][:4] for x in got):
        return None
    st = got[0]
    if st[0] == 'ждать':
        return {'ждать': st[1]}, True, 'ждать: ' + st[1]
    if st[0] == 'боковик':
        return {'тип': 'боковик', 'межі': list(st[1])}, True, 'боковик'
    if st[0] == 'без оценки':
        return None
    ans = {'опори': dict(zip(('початок', 'кінець', 'відкат'), map(list, st[1]))), 'тип': st[2]}
    way = ' вгору' if st[1][0][1] < st[1][1][1] else ' вниз'
    return ans, st[3] and plain(rows), st[2] + way
