"""Бесспорность по согласию прочтений. Эталон Светочки, ученику не передавать.

Задание оценивается, только если ответ один и тот же при всех восьми допустимых прочтениях урока и при трёх началах видимой истории:
встречные свечи: подряд и дальше по закрытиям; то же и по теням; дальше с перерывом; любые три. Счёт за линией: третье закрытие; третье тело (показы марта и апреля).
Оценка «по опыту» одной сильной свечой не включена: по уроку это не правило для начинающего (№2056–2068).
"""
import key

READINGS = [(a, b) for a in ('подряд', 'и тени', 'дальше', 'любые') for b in ('закрытие', 'тело')]


def view(rows, t0, start, first):
    """Ответы по вопросам с привязкой ко времени свечи, чтобы разные начала истории сравнивались."""
    a = {}
    r = key.solve(rows[first:], max(0, start - first), counter=t0[0], count=t0[1])
    when = lambda k: None if k is None else rows[first + k][0]
    a['1'] = r['direction']
    old = [e for e in r['log'] if e['sure']]
    tips, backs = ([e for e in r['log'] if e['kind'] == k] for k in ('точка хода', 'продолжение'))
    here = len(rows) - 1 - first
    a['side'] = r['side'] if r['sure'] else None
    a['3'] = (tips[-1]['price'], when(tips[-1]['point']), when(tips[-1]['at'])) if tips and tips[-1] is r['log'][-1] else 'нет'
    a['4'] = (backs[-1]['price'], when(backs[-1]['point']), when(backs[-1]['at'])) if backs and backs[-1] is r['log'][-1] else 'нет'
    line = lambda x: x and (x['price'], when(x['origin']))
    a['5.1 продолжение'], a['5.1 слом'] = line(r['lead']), line(r['guard'])
    a['8'] = r['guard'] and (r['guard']['price'], when(r['guard']['since']))
    last = r['log'][-1] if r['log'] and r['log'][-1]['at'] == here else None
    a['6'] = (last['line'], when(last['at'])) if last and last['kind'] == 'продолжение' else 'нет'
    a['7'] = (last['line'], when(last['at'])) if last and last['kind'] == 'слом' else 'нет'
    d = r['depth']
    a['9'] = d and tuple(tuple((when(d[k][0]), d[k][1])) for k in ('begin', 'end', 'pull')) + (d['part'], d['whole'])
    return a


def expected(rows, start, shifts=(0, 20, 40)):
    """Вопрос -> общий ответ, только если согласны все прочтения и направление установлено во всех."""
    got = [view(rows, r, start, f) for r in READINGS for f in shifts]
    if any(g['side'] is None for g in got) or len({g['side'] for g in got}) != 1:
        return {}
    return {q: got[0][q] for q in got[0] if all(g[q] == got[0][q] for g in got)}
