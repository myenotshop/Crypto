"""Ученик 02.3, редакция 75. Тот же ученик 74, изменено одно: откат до 30% включительно называется «імпульсний» без оговорки.

Основание: рабочее прочтение 3 (contradictions.md), письменный урок 02.3 «не перевищують приблизно 20-30%».
"""
import json, sys
import mover


def zone(part, whole):
    if 100 * part <= 30 * whole:
        return 'імпульсний'
    if 100 * part < 45 * whole:
        return 'без назви'
    if 100 * part <= 75 * whole:
        return 'класичний'
    return 'глибше 75'


mover.zone = zone
solve = mover.solve

if __name__ == '__main__':
    print(json.dumps(solve(json.loads(sys.stdin.read())['ряды']), ensure_ascii=False, sort_keys=True))
