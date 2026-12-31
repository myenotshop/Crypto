"""Г69. Счёт выходов за уровень для CONF и BOS. Открытая проверка преподавателей.

python3 -B g69_count.py
Предложение по оцениванию, не формула автора. Нет рынка, ученика и закрытых заданий.
Свеча = (открытие, закрытие), уровень 0, выход вверх. Для выхода вниз sign=-1.
Тело за уровнем: за линией есть ненулевая часть тела. Закрытие за уровнем: за линией цена закрытия.
Разрывы цены, доджи и равенство уровню моделью не решаются.
"""
from collections import Counter
from itertools import product

NO, YES = 'НЕТ', 'ЕСТЬ'
BACK, PAUSE = 'СПОРНО: третья вернулась', 'СПОРНО: не сказано, какие тела засчитаны до перерыва'


def need(ok, text):
    if not ok:
        raise SystemExit('НЕ СОШЛОСЬ: ' + text)


def marks(bars, s=1):
    """Для каждой свечи: 'З' закрылась за уровнем, 'В' тело вышло и вернулось, '-' тела за уровнем нет."""
    return ['З' if o != c and s * c > 0 else 'В' if o != c and s * o > 0 else '-' for o, c in bars]


def status(bars, s=1, returned_counts=False):
    """(ответ, номер свечи события). returned_counts: задание прямо засчитывает вернувшееся тело,
    как автор на рисунке №776–802. Тогда позднее третье тело даёт событие на своей свече."""
    body = close = 0
    pending = NO
    for i, m in enumerate(marks(bars, s), 1):
        body += m != '-'
        close += m == 'З'
        if close == 3:
            return YES, i
        if body >= 3 and pending == NO:
            if m == 'З' and returned_counts:
                return YES, i
            pending = PAUSE if m == 'З' else BACK
    return pending, None


# 1. Повтор перебора Людочки (103Я12): пороги трёх тел и трёх закрытий.
table, both_same_after_return = Counter(), None
total = 0
for size in range(1, 7):
    for closes in product((-2, -1, 1, 2), repeat=size):
        bars = list(zip((-1,) + closes, closes))
        total += 1
        m = marks(bars)
        at = lambda ok: next((n for n in range(1, size + 1) if sum(x in ok for x in m[:n]) == 3), None)
        t_body, t_close = at('ЗВ'), at('З')
        if 'В' in m:
            table['только тела' if t_body and not t_close else 'оба, разные свечи' if t_body != t_close
                  else 'оба, одна свеча до возврата' if t_body else 'ни один'] += 1
            # точное утверждение вместо прежнего «при каждом перерыве»
            if t_body:
                need((t_body != t_close) == ('В' in m[:t_body]), 'сдвиг только при возврате среди первых трёх тел')
        flip = [(-o, -c) for o, c in bars]
        for ctx in (False, True):
            need(status(bars, 1, ctx) == status(flip, -1, ctx), 'зеркало')
            got, n = status(bars, 1, ctx)
            need(got != YES or marks(bars)[n - 1] == 'З', 'событие только на закрытии за уровнем')
            for cut in range(1, size):
                early = status(bars[:cut], 1, ctx)
                need(early[0] != YES or early == (got, n), 'событие изменилось от будущих свечей')
need((total, sum(table.values())) == (5460, 4692), 'число рядов')
need(table == {'только тела': 1992, 'оба, разные свечи': 1600, 'ни один': 804, 'оба, одна свеча до возврата': 296}, 'таблица 103Я12')
print('перебор совпал с 103Я12:', dict(table))

# 2. Места урока. Открытие равно прошлому закрытию.
def row(closes, start=-1):
    return list(zip((start,) + tuple(closes), closes))


CASES = [
    ('№780–785, два тела', row((1, -1)), False, NO, None, 'автор отказал'),
    ('№796–810, две, перерыв, ещё одна', row((1, -1, -2, 1)), True, YES, 4, 'автор принял на поздней свече'),
    ('тот же ряд без указания, что засчитано', row((1, -1, -2, 1)), False, PAUSE, None, 'без балла'),
    ('№2084–2091, одна, коррекция, ещё две', row((1, -1, 1, 2)), False, YES, 4, 'автор принял'),
    ('№1138, №1576–1580, только тень', row((-2, -1)), False, NO, None, 'не считается'),
    ('№1384–1386, январь', row((1, 2, 1)), False, YES, 3, 'автор принял'),
    ('№1638–1640, май', row((1, 2, 1)), False, YES, 3, 'автор принял'),
    ('№1491–1496, март', row((1, 2, -1)), False, BACK, None, 'принят только этот показ'),
    ('№1582–1589, апрель', row((1, 2, -1)), True, BACK, None, 'принят только этот показ'),
]
for name, bars, ctx, want, n, said in CASES:
    need(status(bars, 1, ctx) == (want, n), name)
    print(f'{name}\t{"".join(marks(bars))}\t{want}\t{n or "-"}\t{said}')
late, third = row((1, -1, -2, 1)), row((1, 2, -1))
need(sum(m != '-' for m in marks(late)) == sum(m != '-' for m in marks(third)) == 3
     and marks(late).count('З') == marks(third).count('З') == 2
     and status(late, 1, True) != status(third, 1, True), 'поздняя третья и возврат третьей различаются при равных счётчиках')

# 3. Открытый пример В62 (hq17 round63/criteria/examples.py), уровень 110, счёт со свечи 5.
HEAD = [(106, 110, 105, 109), (109, 109.5, 106, 107), (107, 108, 103, 104), (104, 105, 100, 101),
        (101, 106, 100.5, 105), (105, 108, 104, 107), (107, 107.5, 102.5, 104)]
OLD = HEAD + [(104, 112, 103, 111), (111, 111.5, 108, 109), (109, 111, 107, 108), (108, 109.5, 107.5, 109), (109, 113, 108, 112)]
NEW = HEAD + [(104, 112, 103, 111), (111, 112.5, 110.5, 112), (112, 113, 111, 112.5)]


def ask(rows, last, ctx=False, flip=False):
    use = [(200 - o, 200 - l, 200 - h, 200 - c) for o, h, l, c in rows] if flip else rows
    s, level = (-1, 90) if flip else (1, 110)
    got, n = status([(o - level, c - level) for o, h, l, c in use[4:last]], s, ctx)
    return got, n + 4 if n else None


for flip in (False, True):
    for o, h, l, c in NEW:
        need(l <= min(o, c) < max(o, c) <= h, 'свеча')
    need(all(a[3] == b[0] for a, b in zip(NEW, NEW[1:])), 'непрерывность')
    need(ask(NEW, 9, flip=flip) == (NO, None) and ask(NEW, 10, flip=flip) == (YES, 10), 'новый B')
    need(ask(OLD, 11, flip=flip) == (NO, None) and ask(OLD, 12, flip=flip) == (PAUSE, None), 'старый B без контекста')
    need(ask(OLD, 12, True, flip) == (YES, 12), 'старый B с контекстом')
low = min(range(2, 11), key=lambda n: NEW[n - 1][2])
need((low, NEW[low - 1][2]) == (4, 100), 'HL нового B')
print('новый B: до 9-й НЕТ, на 10-й CONF, HL 100 у 4-й; старый B: CONF на 12-й только с указанным контекстом')
print('OK')
