"""Ученик, редакция 82 поверх 77: вершина или минимум переносится на новый признанный край, равные края всегда последняя свеча.
Файл называется mover77.py, чтобы его брали прежние ask78 и ask79. Видит только закрытые свечи.

1. Коррекция началась: после вершины три встречные свечи, каждая закрылась дальше прежней встречной, перерыв разрешён.
2. Слом и продолжение: три свечи, у которых за линией хотя бы часть тела. Одна тень не считается.
"""
import json, sys
import pupil, mover, mover75


class Line(pupil.Line):
    def feed(self, i, o, c):
        body = max(self.side * (o - self.price), self.side * (c - self.price))
        if o == c or body <= 0:
            return None
        self.bodies += 1
        self.closed.append(i)
        return 'ясно' if self.bodies == 3 else None


class Mover(mover.Mover):
    def turned(self, start, s):
        last = len(self.bars) - 1
        top, same = start, 1
        for k in range(start + 1, last + 1):
            d = self.far(k, s) - self.far(top, s)
            same = 1 if d > 0 else same + (d == 0)
            if d >= 0:
                top = k
        chain, prev = 0, None
        for k in range(top, last + 1):
            o, c = s * self.bars[k][1], s * self.bars[k][4]
            if c >= o:
                continue
            chain = chain + 1 if prev is None or c < prev else 1
            prev = c
            if chain == 3:
                return top, s * self.far(top, s), same == 1, same == 1
        return None

    def step(self, bar):
        before, tip = len(self.log), self.tip
        super().step(bar)
        if tip is None or len(self.log) != before:
            return
        r = self.turned(self.start, self.side)                  # А9: три встречные после края дальше прежней точки
        if r and r[0] not in (self.start, tip[0]):
            k, price, ok, single = r
            self.tip, self.tips[-1] = (k, price), price
            self.lead = Line(price, k, len(self.bars) - 1, self.side)
            self.note('точка хода', point=k, price=price, single=single)

    def reverse(self, how):
        old, first, i, s = self.tip, self.start, len(self.bars) - 1, self.side
        self.turned = lambda *_: None                             # край ищем со следующей свечи после слома
        try:
            super().reverse(how)
        finally:
            del self.turned
        if not old:                                            # Б9: из равных краёв последний
            top = max(range(first, i + 1), key=lambda k: (self.far(k, s), k))
            self.start, self.base = top, (top, self.base[1])


pupil.Line = Line
mover.Mover = Mover
solve = mover.solve

if __name__ == '__main__':
    print(json.dumps(solve(json.loads(sys.stdin.read())['ряды']), ensure_ascii=False, sort_keys=True))
