"""Ученик, графическая часть, редакция 73. Читает закрытые свечи по одной. Ключей, номеров заданий и будущего не получает.

Исправляет три ограничения school53-54: остановку на возврате цены, отказ при разрыве цены и остановку на свече без тела.
Вход: строка JSON [[время, открытие, максимум, минимум, закрытие], ...], целые шаги цены. Выход: журнал и состояние.
"""
import json, sys


class Line:
    """Одна рабочая линия и счёт выходов за неё."""
    def __init__(self, price, origin, since, side):
        self.price, self.origin, self.since, self.side = price, origin, since, side
        self.closed, self.bodies, self.unclear = [], 0, False

    def feed(self, i, o, c):
        out, start = self.side * (c - self.price), self.side * (o - self.price)
        if o == c:
            self.unclear |= out > 0
            return None
        if out > 0:
            self.closed.append(i)
            self.bodies += 1
        elif start > 0:
            self.bodies += 1
        self.unclear |= out == 0
        if len(self.closed) == 3:
            return 'ясно' if not self.unclear and self.closed[2] - self.closed[0] <= 5 else 'спорно'
        return None

    def status(self):
        return 'спорно' if self.bodies >= 3 or self.unclear else 'нет'


class Pupil:
    def __init__(self):
        self.bars, self.log = [], []
        self.side = 0                    # сторона хода: 1 рост, -1 снижение
        self.lead = self.guard = None    # линия продолжения и линия слома
        self.tip = None                  # (номер, цена) признанной точки по ходу
        self.base = None                 # точка отката, с которой начался ход
        self.tips, self.bases = [], []
        self.clear = True
        self.no_guard = False
        self.sure = False                # направление хотя бы раз установлено по обеим сериям

    # --- вспомогательное, цены в сторону хода
    def far(self, k, s):
        return s * self.bars[k][2 if s > 0 else 3]

    def near(self, k, s):
        return s * self.bars[k][3 if s > 0 else 2]

    def turned(self, start, s):
        """Край хода от свечи start и признание тремя встречными подряд, заканчивающимися сейчас."""
        last = len(self.bars) - 1
        best = max(self.far(k, s) for k in range(start, last + 1))
        where = [k for k in range(start, last + 1) if self.far(k, s) == best]
        top = where[-1]
        if last - top < 3:
            return None
        body = lambda k: s * (self.bars[k][4] - self.bars[k][1])
        for k in (last - 2, last - 1, last):
            if body(k) >= 0:
                return None
        for a, b in ((last - 2, last - 1), (last - 1, last)):
            if s * (self.bars[b][4] - self.bars[a][4]) >= 0 or self.near(b, s) >= self.near(a, s):
                return None
        against = sum(body(k) < 0 for k in range(where[0], last + 1))
        ok = against == 3 and len(where) == 1
        return top, best * s, ok, len(where) == 1

    def note(self, kind, **kw):
        if not kw.get('single', True):
            kw['point'] = None               # равные края: цена известна, свеча нет
        self.log.append(dict(kind=kind, at=len(self.bars) - 1, side=self.side, clear=self.clear, sure=self.sure, **kw))

    def add(self, bar):
        self.step(bar)
        self.sure |= self.direction() != 0

    def step(self, bar):
        t, o, h, l, c = bar
        if not l <= min(o, c) <= max(o, c) <= h or (self.bars and t <= self.bars[-1][0]):
            raise ValueError('свеча')
        self.bars.append(bar)
        i = len(self.bars) - 1
        if not self.side:
            return self.begin()
        hit = self.lead and self.lead.feed(i, o, c)
        broke = self.guard and self.guard.feed(i, o, c)
        if hit:
            return self.confirm(hit)
        if broke:
            return self.reverse(broke)
        if self.tip is None:
            self.look()

    def begin(self):
        found = [(s, r) for s in (1, -1) if (r := self.turned(0, s))]
        if not found:
            return
        s, (k, price, ok, single) = max(found, key=lambda x: x[1][0])
        if len(found) == 2:
            ok = False
        self.side, self.clear = -s, ok
        self.base = (k, price)
        self.bases = [price]
        self.start = k
        self.guard = Line(price, k, len(self.bars) - 1, s)
        self.note('начало', point=k, price=price, single=single)

    def look(self):
        r = self.turned(self.start, self.side)
        if not r or r[0] == self.start:
            return
        k, price, ok, single = r
        self.clear &= ok
        self.tip = (k, price)
        self.tips.append(price)
        self.lead = Line(price, k, len(self.bars) - 1, self.side)
        self.note('точка хода', point=k, price=price, single=single)

    def confirm(self, how):
        s, i, k0 = self.side, len(self.bars) - 1, self.tip[0]
        self.clear &= how == 'ясно'
        low = min(self.near(k, s) for k in range(k0 + 1, i + 1))
        where = [k for k in range(k0 + 1, i + 1) if self.near(k, s) == low]
        if self.near(k0, s) <= low:
            self.clear = False
        old = s * self.bases[-1]
        if low <= old:                               # точка отката не дальше от хода, чем прежняя
            g = self.guard
            if g is None or low == old or any(s * (self.bars[k][j] - self.bases[-1]) < 0 for k in range(k0 + 1, i + 1) for j in (1, 4)):
                self.clear = False
        self.note('продолжение', line=self.lead.price, origin=k0, point=where[-1], price=low * s, single=len(where) == 1)
        self.base = (where[-1], low * s)
        self.bases.append(low * s)
        self.guard = Line(low * s, where[-1], i, -s)
        self.start, self.tip, self.lead, self.no_guard = where[-1], None, None, False

    def reverse(self, how):
        s, i = self.side, len(self.bars) - 1
        self.clear &= how == 'ясно'
        self.note('слом', line=self.guard.price, origin=self.guard.origin)
        old = self.tip
        first = old[0] if old else self.start
        if old:
            if any(self.far(k, s) > s * old[1] for k in range(old[0] + 1, i + 1)):
                self.clear = False
            self.guard = Line(old[1], old[0], i, s)
            self.bases = [old[1]]
            self.base = old
        else:
            self.guard, self.no_guard, self.clear = None, True, False
            top = max(range(first, i + 1), key=lambda k: self.far(k, s))
            self.base = (top, s * self.far(top, s))
            self.bases = [self.base[1]]
        self.side, self.tip, self.lead, self.tips = -s, None, None, []
        self.start = self.base[0]
        if self.turned(self.start, self.side):
            self.clear = False                       # край признан той же свечой, что и слом
            self.look()

    # --- ответы
    def direction(self):
        if self.side and len(self.tips) > 1 and len(self.bases) > 1:
            s = self.side
            if s * (self.tips[-1] - self.tips[-2]) > 0 and s * (self.bases[-1] - self.bases[-2]) > 0:
                return s
        return 0

    def depth(self, start):
        if self.tip is None or self.base is None:
            return None
        s, (k, top) = self.side, self.tip
        low = [(self.near(j, s), -j) for j in range(max(start, k + 1), len(self.bars))]
        if not low:
            return None
        price, j = min(low)
        single = sum(p == price for p, _ in low) == 1
        return dict(begin=list(self.base), end=[k, top], pull=[-j if single else None, price * s], part=abs(top - price * s),
                    whole=abs(top - self.base[1]), single=single)

    def answer(self, start=0):
        show = lambda x: x and dict(price=x.price, origin=x.origin, since=x.since, status=x.status(), closed=len(x.closed))
        return dict(direction=self.direction(), side=self.side, clear=self.clear, sure=self.sure, lead=show(self.lead), guard=show(self.guard),
                    no_guard=self.no_guard, depth=self.depth(start), log=self.log)


def read(rows, start=0):
    p = Pupil()
    for row in rows:
        p.add(row)
    return p.answer(start)


if __name__ == '__main__':
    for line in sys.stdin:
        x = json.loads(line)
        print(json.dumps(read(x['rows'], x.get('start', 0)), ensure_ascii=False, sort_keys=True), flush=True)
