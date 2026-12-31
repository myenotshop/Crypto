"""Ученик, 02.3: тип движения и собственный выбор опор. Получает только закрытые свечи. Без линий, опор, ключа и номера задания.

Структуру строит сам прежним чтением (pupil.py практики 73), опоры каждого отката запоминает в момент продолжения.
Вход: {"ряды": [[t,o,h,l,c], ...]}. Выход: отказ, боковик с границами или опоры последнего отката и тип.
"""
import json, sys
import pupil


def zone(part, whole):
    """Название по доле отката. Числа из урока приблизительные, спорные участки названы отдельно."""
    if 100 * part <= 20 * whole:
        return 'імпульсний'
    if 100 * part <= 30 * whole:
        return 'імпульсний, спірно'
    if 100 * part < 45 * whole:
        return 'без назви'
    if 100 * part <= 75 * whole:
        return 'класичний'
    return 'глибше 75'


class Mover(pupil.Pupil):
    def __init__(self):
        super().__init__()
        self.legs, self.base_one, self.tip_one = [], False, False

    def note(self, kind, **kw):
        super().note(kind, **kw)
        one = self.log[-1].get('point') is not None
        if kind in ('начало', 'продолжение'):
            self.base_one = one
        elif kind == 'точка хода':
            self.tip_one = one

    def confirm(self, how):
        begin, end, ones = self.base, self.tip, (self.base_one, self.tip_one)
        super().confirm(how)
        self.legs.append(dict(begin=begin, end=end, pull=self.base, one=ones + (self.base_one,)))

    def reverse(self, how):
        had, one = self.tip is not None, self.tip_one
        super().reverse(how)
        self.legs, self.base_one = [], had and one

    def range(self):
        """Боковик: после признания точки по ходу 30 тихих свечей и по два чередующихся захода к каждой линии."""
        last = self.log[-1] if self.log else None
        if not last or last['kind'] != 'точка хода' or not self.lead or not self.guard:
            return None
        if len(self.bars) - 1 - last['at'] < 30:
            return None
        s, top, low = self.side, self.lead.price, self.guard.price
        width, seq = abs(top - low), []
        for k in range(self.tip[0], len(self.bars)):
            up = 3 * (s * top - self.far(k, s)) <= width
            down = 3 * (self.near(k, s) - s * low) <= width
            if up != down and (not seq or seq[-1] != up):
                seq.append(up)
        return sorted((top, low)) if len(seq) >= 4 and seq[0] else None


def solve(rows):
    p = Mover()
    for r in rows:
        p.add(r)
    if not p.sure:
        return {'ждать': 'напрямок'}
    if (edges := p.range()):
        return {'тип': 'боковик', 'межі': edges}
    if not p.legs:
        return {'ждать': 'відкат'}
    g = p.legs[-1]
    spot = lambda x, one: [rows[x[0]][0] if one else None, x[1]]
    return {'опори': {'початок': spot(g['begin'], g['one'][0]), 'кінець': spot(g['end'], g['one'][1]), 'відкат': spot(g['pull'], g['one'][2])},
            'тип': zone(abs(g['end'][1] - g['pull'][1]), abs(g['end'][1] - g['begin'][1]))}


if __name__ == '__main__':
    print(json.dumps(solve(json.loads(sys.stdin.read())['ряды']), ensure_ascii=False, sort_keys=True))
