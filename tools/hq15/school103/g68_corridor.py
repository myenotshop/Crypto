"""Г68. Когда ответ о CONF или BOS однозначен при споре «третье тело» или «третье закрытие».

python3 -B g68_corridor.py
Предложение преподавателей для проверки, не правило Хомяка. Сделок, рынка и ученика здесь нет.
Свеча = (открытие, закрытие), уровень 0, выход вверх. Для выхода вниз цены отражаются.
"""
from itertools import product

NO, OPEN, YES = 'НЕТ', 'СПОРНО', 'ЕСТЬ'


def counts(bars, sign=1):
    """Тела с ненулевой частью за уровнем и закрытия за уровнем."""
    body = sum(o != c and max(sign * o, sign * c) > 0 for o, c in bars)
    close = sum(o != c and sign * c > 0 for o, c in bars)
    return body, close


def verdict(bars, sign=1):
    body, close = counts(bars, sign)
    return YES if close >= 3 else NO if body < 3 else OPEN


def first(bars, test):
    return next((n for n in range(1, len(bars) + 1) if test(bars[:n])), None)


def need(ok, text):
    if not ok:
        raise SystemExit('НЕ СОШЛОСЬ: ' + text)


# 1. Полный перебор непрерывных рядов: открытие равно прошлому закрытию.
total = paused = split = 0
for size in range(1, 7):
    for closes in product((-2, -1, 1, 2), repeat=size):
        bars, last = [], -1
        for c in closes:
            bars.append((last, c))
            last = c
        body, close = counts(bars)
        need(body >= close, 'закрытий больше, чем тел')
        need((body, close) == counts([(-o, -c) for o, c in bars], -1), 'зеркало')
        by_body = first(bars, lambda b: counts(b)[0] >= 3)
        by_mixed = first(bars, lambda b: counts(b)[0] >= 3 and b[-1][1] > 0 and b[-1][0] != b[-1][1])
        by_close = first(bars, lambda b: counts(b)[1] >= 3)
        order = [x or 99 for x in (by_body, by_mixed, by_close)]
        need(order == sorted(order), 'порядок трёх способов счёта')
        marks = [verdict(bars[:n]) for n in range(1, size + 1)]
        need(marks == sorted(marks, key=(NO, OPEN, YES).index), 'вывод вернулся назад')
        need(verdict(bars) != YES or None not in (by_body, by_mixed, by_close), 'ЕСТЬ не у всех способов')
        need(verdict(bars) != NO or (by_body, by_mixed, by_close) == (None,) * 3, 'НЕТ не у всех способов')
        total += 1
        # перерыв: после закрытия за уровнем цена вернулась
        back = any(a[1] > 0 > b[1] for a, b in zip(bars, bars[1:]))
        if back:
            paused += 1
            need(any(o > 0 > c for o, c in bars) and body > close, 'возврат без тела за линией')
        split += by_body != by_close

# 2. Места урока. З закрылась за уровнем, В тело вышло и вернулось, Т только тень, Н нет выхода.
SHAPE = {'З': (-1, 1), 'з': (1, 2), 'В': (1, -1), 'Т': (-1, -2), 'Н': (-2, -1)}
LESSON = [
    ('№780–785, два тела', 'зВ', NO, 'отказ'),
    ('№788–810, к двум добавлена ещё одна', 'зВНЗ', OPEN, 'принято'),
    ('№1138, у LH только тень', 'Т', NO, 'слома ещё нет'),
    ('№1384–1386, январь', 'Ззз', YES, 'принято'),
    ('№1491–1496, март', 'ЗзВ', OPEN, 'принято'),
    ('№1576–1580, тень у BOS', 'Т', NO, 'не считается'),
    ('№1582–1589, апрель', 'ЗзВ', OPEN, 'принято'),
    ('№1638–1640, май', 'Ззз', YES, 'принято'),
]
print(f'рядов {total}, с возвратом после закрытия {paused}, у способов разное время или наличие события {split}')
for place, code, expect, said in LESSON:
    got = verdict([SHAPE[x] for x in code])
    need(got == expect, place)
    need(not (got == NO and said == 'принято'), 'принято при НЕТ')
    print(f'{place}\t{code.upper()}\t{got}\tавтор: {said}')

# 3. Открытые примеры В62 (round63/criteria/examples.py, 3b2b42ca). Только открытие и закрытие.
B = [(106, 109), (109, 107), (107, 104), (104, 101), (101, 105), (105, 107), (107, 104),
     (104, 111), (111, 109), (109, 108), (108, 109), (109, 112)]
C = [(92, 89), (89, 87), (87, 89)]
D = [(106, 104), (104, 103), (103, 105), (105, 102), (102, 101), (101, 101.5), (101.5, 99), (99, 98), (98, 97)]
E = [(99, 97), (97, 99), (99, 101), (101, 103), (103, 100), (100, 97), (97, 94), (94 + 1, 94), (94, 93)]
NEW_B = B[:7] + [(104, 111), (111, 112), (112, 112.5)]
for name, bars, level, sign, start, expect in (
        ('B, вопросы 4 и 5', B, 110, 1, 4, (NO, OPEN)),
        ('C, вопрос 6', C, 90, -1, 0, (NO, YES)),
        ('D, вопрос 7', D, 100, -1, 3, (NO, YES)),
        ('E, вопрос 8', E, 96, -1, 4, (NO, YES)),
        ('замена для B', NEW_B, 110, 1, 4, (NO, YES))):
    rows = [(o - level, c - level) for o, c in bars[start:]]
    got = verdict(rows[:-1], sign), verdict(rows, sign)
    need(got == expect, name + ' ' + str(got))
    print(f'{name}\tдо последней свечи {got[0]}\tпосле {got[1]}\tтел и закрытий {counts(rows, sign)}')
# контроль: перепутанный счёт обязан дать другой ответ
need(verdict([SHAPE[x] for x in 'ЗзВ']) != YES and counts([SHAPE[x] for x in 'ЗзВ']) == (3, 2), 'март')
print('OK')
