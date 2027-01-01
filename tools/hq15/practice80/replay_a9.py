"""After-key sensitivity analysis. Does not write or grade new pupil answers."""
from collections import Counter
from pathlib import Path
import sys

from independent80 import Walk, hours, pivot, edge, PIVOT, BREAK, CONT
from fast80 import read as candles, index
from verify80 import read, require, canonical, graded, HERE


class Revised(Walk):
    # Two sensitivity controls, not operational defaults.
    use_unconfirmed = False
    move_ties = True

    def __init__(self, rows):
        self.moves = []
        self.early = []
        super().__init__(rows)

    def take(self, i, row):
        old, side = self.top, self.d
        super().take(i, row)
        if not old:
            return
        if self.current:
            if self.current['установлено'] == BREAK:
                j = edge(self.rows, old[0], i, side)
                if (self.point(j, side)[1]-old[1])*side > 0:
                    self.early.append(row[0])
                    if self.use_unconfirmed:
                        self.base = self.stop = self.bases[-1] = self.point(j, side)
            return
        j = pivot(self.rows, self.base[0], i, side)
        if j is None or j <= old[0]:
            return
        new = self.point(j, side)
        if new[1] == old[1] and not self.move_ties:  # Б9 control
            return
        self.moves.append((old, new, i))
        self.top = self.last = self.tops[-1] = new
        self.recognized = i
        self.a = 0
        self.points.pop()
        self.record(PIVOT, None, new, 'HH' if side == 1 else 'LL')

    def answer(self, task):
        if task['вопрос'] == '12':
            h = type(self)(hours(self.rows))
            self.moves.extend(h.moves)
            self.early.extend(h.early)
            return {'периоды':{'15m':self.trend(),'1h':h.trend()}, 'старший':h.trend()}
        return super().answer(task)


class Far(Revised):
    use_unconfirmed = True


class Strict(Revised):
    move_ties = False


def controls():
    # Low 90 -> high 110 recognised -> one wick 114 -> three lower closes.
    seed = [(92,95,90,94),(94,97,93,96),(96,100,95,99),
            (108,110,104,106),(106,108,102,104),(104,105,100,102)]
    tail = [(108,114,105,107),(107,109,103,105),(105,106,101,103)]
    simultaneous = [(113,114,106,107),(112,113,103,105),(111,112,101,103)]
    for side in [1,-1]:
        def series(rest):
            return [[i*900, o,h,l,c] if side == 1 else
                    [i*900,200-o,200-l,200-h,200-c]
                    for i,(o,h,l,c) in enumerate(seed+rest)]
        for n in range(3):
            a = Revised(series(tail[:n]))
            require(a.top == (3,100+10*side) and not a.moves, 'premature move')
        b = Revised(series(tail))
        require(b.top == (6,100+14*side) and b.a == 0 and len(b.points)==1
                and b.points[0][2:] == [5400,7200], 'replacement')
        c = Revised(series(simultaneous))
        require(not c.moves and c.events == [[CONT,100+10*side,7200]], 'priority')
        d = Revised(series([(113,114,106,107)]+tail[1:]+[(111,115,110,112)]))
        require(len(d.moves)==1 and d.a==0 and not d.events, 'old body carried')
        tie = series([(108,110,105,107)]+tail[1:])
        require(Revised(tie).top[0]==6 and Strict(tie).top[0]==3, 'tie control')
    print('HH/LL prefix, replacement, time, reset and CONF priority OK')


def run(folder, current):
    controls()
    keep = read([current], 'd7845f35012e9a783af1902cc2a8a8125f518f9f0ed4225d30a81142e54a7f63')
    old = read([HERE/'answers.jsonl'], 'a2d6b48e2fbae29da5c524fd765d07d12a7458d21476c9002cb5a34a35513c92')
    tasks = read([HERE/'tasks.jsonl'], 'd037b2aa615a20d6957dc18cb861835e35c3784afd711fe0faf628cfb4fe36f8')
    key = read([HERE.parent/d/'expected.jsonl' for d in ('practice77/f','practice78/g','practice79/h')])
    counts = Counter()
    for i,t in sorted(tasks.items(), key=lambda x:x[1]['файл']):
        if index.cache_info().currsize > 10:
            index.cache_clear()
        rows = candles(folder,t)
        require(all(b[0]-a[0]==900 for a,b in zip(rows,rows[1:])), i)
        case = Revised(rows)
        result = case.answer(t)
        group = '934' if i in keep else '153'
        q = t['вопрос']
        raw = canonical(result) != canonical(old[i]['ответ'])
        changed = not graded(q,key[i]['ответ'],result)
        flags = [name for name,flag in [('move',case.moves),('early',case.early),
                 ('raw',raw),('changed',changed)] if flag]
        if case.early:
            alt = Far(rows).answer(t)
            affected = not graded(q, key[i]['ответ'], alt)
            print('B3',i,case.early,'sensitive' if affected else 'stable',
                  canonical(alt) if affected else '-')
            counts[group,'sensitive'] += int(affected)
        if case.moves:
            strict = Strict(rows).answer(t)
            if canonical(strict) != canonical(result):
                print('B9',i,group,'tie changes answer')
                counts[group,'tie'] += 1
        counts[group,'all'] += 1
        for name in flags:
            counts[group,name] += 1
        if flags or group=='153':
            print(i,group,q,','.join(flags) or '-')
    print(sorted(counts.items()))
    require(counts['934','early']==11 and counts['934','sensitive']==1, 'recheck B3 list')
    require(counts['153','tie']==6 and not counts['934','tie'], 'recheck tie list')
    # Regression for the one B3 case where the choice changes the scored field.
    rows = candles(folder,tasks['77-034'])
    require([i for i in range(87,127) if rows[i][1]!=rows[i][4] and
             min(rows[i][1],rows[i][4]) < 6218000] == [112,113,126], 'crossings')
    for variant, expected in ((Revised,(87,6416000)), (Far,(124,6440000))):
        require(variant(rows[:126]).top==(87,6416000), 'prior top')
        at_break=variant(rows[:127])
        require(at_break.events[-1]==[BREAK,6218000,1794324600] and
                at_break.stop==expected and at_break.early==[1794324600], 'B3 split')
    require(Revised(rows[:157]).movement()=={'ждать':'відкат'} and
            Revised(rows[:158]).movement()=={'тип':'боковик','межі':[6156000,6416000]}
            and Far(rows).movement()=={'ждать':'відкат'}, '77-034 outcome')
    print('77-034 prefixes OK')
    require(counts['934','all']==934 and counts['153','all']==153, 'coverage')
    require(not counts['934','changed'], 'changed graded fields in 934')
    require(counts['153','changed'] == 153, 'not all excluded answers changed')


if __name__ == '__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
