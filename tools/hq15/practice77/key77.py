"""Эталон 02.3, редакция 77. Ученику не передавать, код ученика не импортируется.

Рабочее прочтение: «нить» и счёт по телу. Ответ обязан совпасть при трёх началах истории и при втором чтении встречных, «три с вершины».
Возвращает (ответ, оценивается, группа, совпал ли счёт по закрытию) или None.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / d) for d in ('practice75', 'practice74/move', 'practice73')]
import key75
from key75 import movekey

READING, OTHER, CLOSE, SHIFTS = ('нить', 'тело'), ('три с вершины', 'тело'), ('нить', 'закрытие'), (0, 20, 40)


def expected(rows, why=False):
    got = [movekey.state(rows, READING, f, True) for f in SHIFTS] + [movekey.state(rows, OTHER, 0, True)]
    if any(x[:4] != got[0][:4] for x in got):
        return None
    st = got[0]
    if st[0] == 'без оценки':
        return None
    same = movekey.state(rows, CLOSE, 0, True)[:3] == st[:3]
    if st[0] == 'ждать':
        return {'ждать': st[1]}, True, 'ждать: ' + st[1], same
    if st[0] == 'боковик':
        return {'тип': 'боковик', 'межі': list(st[1])}, True, 'боковик', same
    g = movekey.walk(movekey.key.solve(rows, 0, reasons=True, counter=READING[0], count=READING[1])['log'])[-1]
    ans = {'опори': dict(zip(('початок', 'кінець', 'відкат'), map(list, st[1]))), 'тип': st[2]}
    return ans, st[3] and not g['why'], st[2] + (' вгору' if st[1][0][1] < st[1][1][1] else ' вниз'), same
