"""Независимая сверка Б3: ветви считает код ученика Э82, фильтр hold.py только сравнивается.

python3 -B forks.py ПАПКА_hold.py ПАПКА_practice80_из_ab5faf4c ПАПКА_ЦЕН
"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1] / 'hq15'
HOLD, G80, PRICES = map(Path, sys.argv[1:4])
sys.path[:0] = [str(HOLD), str(G80)] + [str(E / ('practice' + n)) for n in ('82', '79', '78', '75', '74/move', '73')]
import pupil, mover, mover77, ask78, ask79
from prices import candles
import hold

plan, asked, same = {}, [], False                           # выбор ветви: (шаг свечей, время, опора, край) -> дальний край?


class Forked(mover77.Mover):
    def reverse(self, how):
        old, s, i = self.tip, self.side, len(self.bars) - 1
        far = old and max(range(old[0], i + 1), key=lambda k: (self.far(k, s), k))
        meet = old and self.turned(old[0], s)                # третья встречная на самой свече слома
        super().reverse(how)
        if not old or self.far(far, s) <= s * old[1] or (meet and not same):
            return
        name = (self.bars[1][0] - self.bars[0][0], self.bars[i][0], old[1], s * self.far(far, s))
        if name not in asked:
            asked.append(name)
        if plan.get(name):
            p = (far, s * self.far(far, s))
            self.guard = pupil.Line(p[1], p[0], i, s)
            self.base, self.bases, self.start = p, [p[1]], p[0]


mover.Mover = pupil.Pupil = Forked


def student(t, rows):
    q = t['вопрос']
    if q == '02.3':
        return mover77.solve(rows)
    if q in ('12', 'график'):
        return ask79.solve(dict(t, свечи=rows))
    one = lambda rs: ask78.solve(dict(вопрос=q, вид=t.get('вид'), начало=rs[max(0, len(rs) - 21)][0], свечи=rs))
    return [one(rows[:-1]), one(rows)] if q == '10' else one(rows)


def branches(t, rows, together=False):
    """Все ветви: [(выбор, ответ)]. Первая — как сдано."""
    global plan, asked, same
    same, todo, out = together, [{}], []
    while todo:
        plan, asked = todo.pop(0), []
        out.append((plan, student(t, rows)))
        done = len(plan)
        new = [n for n in asked if n not in plan]
        if new:                                              # развилка по первому ещё не выбранному слому
            out.pop()
            todo += [{**plan, new[0]: v} for v in (False, True)]
        if len(out) + len(todo) > 64:
            raise ValueError('ветвей больше 64')
    return out


def one(t):
    rows = candles(PRICES, t)
    q = {k: t[k] for k in ('вопрос', 'начало', 'вид') if k in t}
    norm = lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False)
    b, w = branches(q, rows), branches(q, rows, True)
    first = b[0][1]
    verdict = hold.verdict(rows, q, first)
    return dict(id=t['id'], q=q['вопрос'], branches=len(b), differ=len({norm(a) for _, a in b}) > 1, wide=len(w), wide_differ=len({norm(a) for _, a in w}) > 1,
                hold=verdict.get('ждать') if verdict != first else None, first=first)


if __name__ == '__main__':
    tasks = [json.loads(l) for p in sorted((E / 'practice82/e').glob('*/second.jsonl')) for l in p.read_text().splitlines()]
    tasks.sort(key=lambda t: t['файл'])
    with ProcessPoolExecutor() as pool:
        got = list(pool.map(one, tasks, chunksize=40))
    print('заданий', len(got), '· с развилкой', sum(g['branches'] > 1 for g in got), '· вместе с третьей встречной на свече слома', sum(g['wide'] > 1 for g in got))
    for g in got:
        if g['wide'] > 1 or g['hold']:
            print(g['id'], g['q'], 'ветвей', g['branches'], 'расходятся' if g['differ'] else 'одинаковы', '· широкое чтение', g['wide'], 'расходятся' if g['wide_differ'] else 'одинаковы', '· фильтр', g['hold'] or 'оставил')
    bad = [g['id'] for g in got if g['differ'] != (g['hold'] == 'Б3') or g['hold'] not in (None, 'Б3')]
    print('фильтр и ветви разошлись:', bad or 'нет')
    pick = {t['id']: t for t in tasks}
    saga, milk = pick['Э78-273'], pick['Э79-077']
    rows = candles(PRICES, saga)
    flip = [[t, 10**6 - o, 10**6 - l, 10**6 - h, 10**6 - c] for t, o, h, l, c in rows]
    for name, rs in (('SAGA', rows), ('SAGA зеркало', flip)):
        for n in (77, 78, 111):
            print(name, 'свечей', n, [a for _, a in branches({'вопрос': '1'}, rs[:n])], '=> фильтр', hold.verdict(rs[:n], {'вопрос': '1'}, branches({'вопрос': '1'}, rs[:n])[0][1]))
    rows = candles(PRICES, milk)
    q = {'вопрос': '5.1', 'вид': 'линия слома'}
    for n in (115, 116):
        b = branches(q, rows[:n])
        print('MILK 5.1, свечей', n, [a for _, a in b], '=> фильтр', hold.verdict(rows[:n], q, b[0][1]))
    # Тот же вопрос на каждой свече двух рядов: фильтр обязан совпадать с ветвями везде, а не в одной точке.
    for name, t, kinds in (('SAGA', saga, None), ('MILK', milk, None)):
        rs, miss, waits = candles(PRICES, t), [], 0
        for q in ({'вопрос': '1'}, {'вопрос': '5.1', 'вид': 'линия слома'}, {'вопрос': '5.1', 'вид': 'линия продолжения'}, {'вопрос': '02.3'}):
            for n in range(5, min(len(rs), 330) + 1, 1 if len(rs) < 200 else 3):
                b = branches(q, rs[:n])
                d, v = any(a != b[0][1] for _, a in b), hold.verdict(rs[:n], q, b[0][1])
                waits += d
                if d != (v == {'ждать': 'Б3'} ) or (not d and v != b[0][1]):
                    miss.append((q['вопрос'], n, b[0][1], v))
        print(name, 'по свечам: расхождений ветвей', waits, '· фильтр не совпал', len(miss), miss[:3])
