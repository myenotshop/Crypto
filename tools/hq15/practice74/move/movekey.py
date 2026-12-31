"""Эталон Светочки для 02.3. Ученику не передавать. Код ученика не импортируется.

Считает иначе, чем ученик: берёт журнал событий эталона практики 73 (key.py) и восстанавливает опоры проходом по журналу.
Ответ ожидается, только если он один при восьми прочтениях и трёх началах истории. Это исследовательский отбор, не правило автора.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'practice73'))
import key

READINGS = [(a, b) for a in ('подряд', 'и тени', 'дальше', 'любые') for b in ('закрытие', 'тело')]
SIZE, QUIET, HALF = 160, 30, 15


def name(part, whole):
    share = 100 * part / whole
    if share <= 20:
        return 'імпульсний', True
    if share <= 30:
        return 'імпульсний, спірно', False
    if share < 45:
        return 'без назви', False
    if share <= 75:
        return 'класичний', share <= 70                      # редакция 3: 70-75 без балла, в уроке названо «70%»
    return 'глибше 75', False


def walk(log):
    """Откаты текущего хода: начало, конец, край. После слома началом служит прежняя точка по ходу."""
    base, tip, legs = None, None, []
    for e in log:
        if e['kind'] == 'начало':
            base, tip, legs = (e['point'], e['price']), None, []
        elif e['kind'] == 'точка хода':
            tip = e
        elif e['kind'] == 'продолжение':
            legs.append(dict(begin=base, end=(tip['point'], e['line']), pull=(e['point'], e['price']), at=e['at'], why=tip['why'] + e['why'], first=not legs))
            base, tip = (e['point'], e['price']), None
        else:
            base, tip, legs = ((tip['point'], tip['price']) if tip else None), None, []
    return legs


def touches(rows, s, top, low, start):
    width, seq = abs(top - low), []
    for r in rows[start:]:
        far, near = (r[2], r[3]) if s > 0 else (r[3], r[2])
        up = (top - far) * s * 3 <= width
        down = (near - low) * s * 3 <= width
        if up and down or not (up or down):
            continue
        if not seq or seq[-1] != ('верх' if up else 'низ'):
            seq.append('верх' if up else 'низ')
    return seq[:4] == ['верх', 'низ', 'верх', 'низ']


def state(rows, reading, first, main):
    part = rows[first:]
    r = key.solve(part, 0, reasons=True, counter=reading[0], count=reading[1])
    when = lambda k: None if k is None else part[k][0]
    if not r['sure']:
        return 'ждать', 'напрямок'
    last, here = r['log'][-1], len(part) - 1
    legs = walk(r['log'])
    quiet = here - last['at']
    waits = last['kind'] == 'точка хода' and r['lead'] and r['guard']
    if waits and quiet >= QUIET and touches(part, r['side'], r['lead']['price'], r['guard']['price'], r['lead']['origin']):
        if last['point'] is None:                            # редакция 2: равные края у точки по ходу не оцениваются, но и отказом не становятся
            return 'без оценки', 'боковик с равными краями'
        return 'боковик', tuple(sorted((r['lead']['price'], r['guard']['price'])))
    if not legs:
        return 'ждать', 'відкат'
    if waits and quiet >= HALF:
        return 'без оценки', 'похоже на боковик'
    g = legs[-1]
    if g['begin'] is None:
        return 'без оценки', 'начало хода не установлено'
    spots = tuple((when(g[k][0]), g[k][1]) for k in ('begin', 'end', 'pull'))
    kind, scored = name(abs(g['end'][1] - g['pull'][1]), abs(g['end'][1] - g['begin'][1]))
    return ('відкат', spots, kind, scored and not g['first'] and all(x[0] is not None for x in spots)) + ((not g['why'],) if main else ())   # редакция 3: первый откат хода без балла


def expected(rows, shifts=(0, 20, 40)):
    """Общий ответ и признак оценки. None, если прочтения расходятся."""
    assert len(rows) == SIZE
    try:
        first = state(rows, READINGS[0], 0, True)
        rest = [state(rows, r, f, False) for r in READINGS for f in shifts if (r, f) != (READINGS[0], 0)]
    except ValueError:                                      # слом и край на одной свече: эталон не считает, срез без оценки
        return None
    if any(x != first[:4] for x in rest):
        return None
    if first[0] == 'ждать':
        return {'ждать': first[1]}, True, 'ждать: ' + first[1]
    if first[0] == 'боковик':
        return {'тип': 'боковик', 'межі': list(first[1])}, True, 'боковик'
    if first[0] == 'без оценки':
        return None
    ans = {'опори': dict(zip(('початок', 'кінець', 'відкат'), map(list, first[1]))), 'тип': first[2]}
    return ans, first[3] and first[4], first[2]
