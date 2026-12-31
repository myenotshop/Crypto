"""Ученик 02.3, редакция 77. Прежний ученик с двумя новыми правилами урока. Видит только закрытые свечи.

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

    def reverse(self, how):
        self.turned = lambda *_: None                             # край ищем со следующей свечи после слома
        try:
            super().reverse(how)
        finally:
            del self.turned


pupil.Line = Line
mover.Mover = Mover
solve = mover.solve

if __name__ == '__main__':
    print(json.dumps(solve(json.loads(sys.stdin.read())['ряды']), ensure_ascii=False, sort_keys=True))
