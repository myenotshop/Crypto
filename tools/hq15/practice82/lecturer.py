"""График лектора, 9 точек, BTC 1D 2021: перенос сразу и перенос после трёх встречных.  python3 -B lecturer.py ПАПКА_ЦЕН   Цены как в practice76/marks.py"""
import sys
from datetime import datetime, timezone
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(HERE.parent / d) for d in ('practice75', 'practice74/move', 'practice76', 'practice73')]
import key, marks, mover77                                    # key и mover77 здесь из practice82
rows = marks.load(sys.argv[1])
day = lambda k: datetime.fromtimestamp(rows[k][0], timezone.utc).strftime('%m-%d')


class AtOnce(mover77.Mover):
    """Перенос в ту же свечу, если за точку вышла только тень. Свечи с телом за линией точку не двигают."""
    def step(self, bar):
        tip, n = self.tip, len(self.log)
        super().step(bar)
        i, (_, o, h, l, c) = len(self.bars) - 1, bar
        if tip and len(self.log) == n and self.far(i, self.side) > self.side * self.tip[1] >= max(self.side * o, self.side * c):
            self.tip, self.tips[-1] = (i, self.side * self.far(i, self.side)), self.side * self.far(i, self.side)
            self.lead = mover77.Line(self.tip[1], i, i, self.side)
            self.note('точка хода', point=i, price=self.tip[1], single=True)


def show(log, name):
    pts = []
    for e in log:
        if e['kind'] == 'точка хода' and pts and pts[-1][1] == 'ход':
            pts.pop()
        if e['kind'] in ('точка хода', 'продолжение'):
            pts.append((day(e['point']), 'ход' if e['kind'] == 'точка хода' else 'откат'))
        if e['kind'] == 'слом' and pts and pts[-1][1] == 'ход':
            pts[-1] = (pts[-1][0], 'слом')
    got = [p for p, _ in pts]
    print(name, '· совпало', len(set(got) & set(marks.CHART)), 'из', len(marks.CHART), '· нет', [x for x in marks.CHART if x not in got], '· вместо', [x for x in got if x not in marks.CHART and '01-08' <= x <= '05-18'])


for name, cls in (('после трёх встречных', mover77.Mover), ('сразу по тени', AtOnce)):
    p = cls()
    for r in rows:
        p.add(r)
    show(p.log, name)
show(key.solve(rows, counter='нить', count='тело')['log'], 'ключ 82')
