"""Эталон 02.2 и 02.7, редакция 79. Ученику не передавать, код ученика не импортируется.

pair(М15, Н1 с биржи) и chart(окно) возвращают ответ с группой и отметками или None, если место спорное по spec.md.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / d) for d in ('practice78', 'practice77')]
import key77, key78
from key78 import CLOSE, READINGS, SHIFTS, key

PART, ENTRIES = 60, 4                                        # проверяемая часть графика: не меньше стольких свечей и записей
SIDE = lambda up: {'направление': up} if up else {'ждать': 'направление'}


def direction(v):
    """1, -1, 0 «ждать» или None без балла: серии разошлись без слома."""
    return 0 if v is None or v['broken'] else v['up'] or None


def trend(rows, shifts):
    seen = [key78.view(rows, r, f, 0) for r in READINGS for f in shifts]
    if any(v and v['doubt'] for v in seen):
        return None
    d = {direction(v) for v in seen}
    return (d.pop(), seen[0]) if len(d) == 1 and None not in d else None


def pair(small, big, partial):
    """big: закрытые часы биржи, partial: они же и незакрытый час на момент среза."""
    a = trend(small, (0, 200, 400))
    b = a and trend(big, (0, 10, 20))
    if not b:
        return None
    word = {1: 'рост', -1: 'снижение', 0: 'ждать'}
    early, close = (direction(key78.view(rows, r, 0, 0)) for rows, r in ((partial, READINGS[0]), (big, CLOSE)))
    traps = {'слом младшего при целом старшем': bool(a[1] and a[1]['broken'] and b[0]), 'незакрытый час меняет ответ': early != b[0],
             'по закрытию иначе': close != b[0] or direction(key78.view(small, CLOSE, 0, 0)) != a[0]}
    return {'периоды': {'15m': SIDE(a[0]), '1h': SIDE(b[0])}, 'старший': SIDE(b[0])}, f'М15 {word[a[0]]}, Н1 {word[b[0]]}', [k for k, v in traps.items() if v]


def journal(rows, reading, first):
    """Разметка по одному чтению: записи с временем вместо номеров и отметкой, годится ли запись в оценку."""
    when = lambda k: None if k is None else rows[first + k][0]
    out = []
    for e in key.solve(rows[first:], 0, reasons=True, counter=reading[0], count=reading[1])['log']:
        good = e['sure'] and not e['why'] and not e.get('next') and (e['kind'] == 'слом' or e['point'] is not None)
        out.append((e['kind'], e['side'], when(e['at']), e.get('price'), when(e.get('point')), e.get('line'), good))
    return out


def marks(log):
    role = {('точка хода', 1): 'HH', ('точка хода', -1): 'LL', ('продолжение', 1): 'HL', ('продолжение', -1): 'LH'}
    return ([[role[k, s], p, at, now] for k, s, now, p, at, _, _ in log if k != 'слом'], [[k, line, now] for k, _, now, _, _, line, _ in log if k != 'точка хода'])


def tail(rows):
    """Самый длинный общий конец разметки у всех чтений. Возвращает записи и время, с которого они проверяются."""
    logs, n = [journal(rows, READINGS[0], 0)], 0
    if not all(e[6] for e in logs[0][-3:]):                   # быстрый отказ до остальных чтений
        return None
    logs += [journal(rows, r, f) for r in READINGS for f in SHIFTS][1:]
    while all(len(l) > n for l in logs) and logs[0][-n - 1][6] and all(l[-n - 1] == logs[0][-n - 1] for l in logs):
        n += 1
    if not n:
        return None
    before = max([l[-n - 1][2] for l in logs if len(l) > n] + [rows[max(SHIFTS)][0]])
    return logs[0][-n:], next(r[0] for r in rows if r[0] > before)


def move(rows, log):
    """Ответ 02.3 или None. Тень за точку отката сразу после подтверждения: лектор не сказал, от чего мерить, не оценивается."""
    got = key77.expected(rows)
    if not got or not got[1]:
        return None
    if 'опори' in got[0]:
        (t0, p0), (t1, p1) = got[0]['опори']['початок'], got[0]['опори']['кінець']
        s = 1 if p1 > p0 else -1
        if any((r[3 if s > 0 else 2] - p0) * s < 0 for r in rows if t0 <= r[0] <= t1):
            return None
    return got[0]


def chart(rows):
    cut = tail(rows)
    if not cut or len(cut[0]) < ENTRIES or sum(r[0] >= cut[1] for r in rows) < PART:
        return None
    log, start = cut
    seen = [key78.view(rows, r, f, 0) for r in READINGS for f in SHIFTS]
    same = lambda k: all(v[k] == seen[0][k] for v in seen)
    v, up = seen[0], direction(seen[0])
    if up is None or not all(same(k) for k in ('up', 'broken', 'lead', 'guard')):
        return None
    line = lambda x, why: {'цена': x[0], 'от': x[1]} if x else {'ждать': why}
    points, events = marks(log)
    kind = move(rows, log)
    answer = {'направление': SIDE(up), 'точки': points, 'события': events, 'линия продолжения': line(v['lead'], 'точка'), 'линия слома': line(v['guard'], 'опора'), 'движение': kind}
    close = marks([e for e in journal(rows, CLOSE, 0) if e[2] >= start])
    flat = kind and kind.get('тип') == 'боковик'
    group = 'боковик' if flat else 'со сломом' if any(e[0] == 'слом' for e in log) else 'рост без слома' if log[-1][1] > 0 else 'снижение без слома'
    return answer, group, ['по закрытию иначе'] if close != (points, events) else [], start
