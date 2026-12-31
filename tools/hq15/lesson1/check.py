"""Проверка lesson1.js.  python3 -B check.py ПАПКА_ЦЕН_ЭКЗАМЕНА ПАПКА_ЗНАКОМЫХ_ЦЕН [ШАГ_ПО_ФАЙЛАМ] [15m|1h]   Условия в spec.md, меньше минуты."""
import json, random, subprocess, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / f'practice{n}') for n in (81, 80, 79, 78, 77, 75, 73)]
import types


def last_of_equal(name, old, new):
    """Б9: из равных краёв берётся последняя свеча. Сданный Енот и ключ при сломе без признанной точки брали первую.
    Файлы экзамена не меняются, поправка живёт только здесь. Сколько мест она задела, видно в строке «Б9»."""
    text = (HERE.parent / 'practice73' / f'{name}.py').read_text(encoding='utf-8')
    assert text.count(old) == 1
    m = types.ModuleType(name)
    exec(compile(text.replace(old, new), name, 'exec'), m.__dict__)
    return m


import exam81, second, pupil, mover77, key as key_exam
from survey import load
pupil.Pupil = mover77.mover.Mover
key = last_of_equal('key', 'k = first + part.index(max(part))', 'k = first + len(part) - 1 - part[::-1].index(max(part))')


class Fixed(mover77.mover.Mover):
    def reverse(self, how):
        old, first, i, s = self.tip, self.start, len(self.bars) - 1, self.side
        super().reverse(how)
        if not old:
            top = max(range(first, i + 1), key=lambda k: (self.far(k, s), k))
            self.start, self.base = top, (top, self.base[1])


OPTS = {'сданный Енот': {}, 'ключ': {}, 'второй счёт': {}, 'тень': {'moving': True}, 'равные края': {'first': True}, 'любые три': {'any': True}}
SIZE = 400


def js(asked):
    out = subprocess.run(['node', str(HERE / 'dump.js')], input='\n'.join(json.dumps(a) for a in asked), capture_output=True, text=True, check=True)
    return [json.loads(l) for l in out.stdout.splitlines()]


def exam(folder):
    """Ответы 02.3 и 02.7 сданного Енота против модуля."""
    bad, n = 0, Counter()
    names = {'імпульсний': 'импульсное', 'класичний': 'классическое', 'без назви': 'без названия', 'глибше 75': 'глубже 75%', 'боковик': 'боковик'}
    waits = {'напрямок': 'направление', 'відкат': 'откат'}

    def moved(a, rows):
        when = lambda k: None if k is None else rows[k][0]
        def same(m):
            if 'ждать' in a:
                return m == {'wait': waits[a['ждать']]}
            if 'межі' in a:
                return m == ['боковик', a['межі']]
            return isinstance(m, list) and m[0] == names[a['тип']] and [[when(k), p] for k, p in m[1:]] == [a['опори'][x] for x in ('початок', 'кінець', 'відкат')]
        return same
    for kind in (77, 79):
        h = HERE.parent / 'practice81/e' / str(kind)
        pairs = [(t, a['ответ']) for t, a in zip(exam81.read(h / 'second.jsonl'), exam81.read(h / 'first.jsonl')) if t['вопрос'] in ('02.3', 'график')]
        windows = []
        for t, _ in pairs:
            rows = exam81.series79.rows_of(folder / t['файл'])
            i = next(i for i, r in enumerate(rows) if r[0] == t['с'])
            windows.append(rows[i:i + t['свечей']])
        for (t, a), w, m in zip(pairs, windows, js([dict(rows=w, mode='steps', opt={}) for w in windows])):
            n[t['вопрос']] += 1
            if t['вопрос'] == '02.3':
                ok = moved(a, w)(m['move'])
            else:
                when = lambda k: None if k is None else w[k][0]
                log = [e for e in m['log'] if when(e[1]) >= t['начало'] and e[0] != 'начало']
                points = [[e[0], e[2], when(e[3]), when(e[1])] for e in log if e[0] != 'слом']
                events = [['слом' if e[0] == 'слом' else 'продолжение', e[4], when(e[1])] for e in log if e[4] is not None]
                d, _, lead, guard, _ = m['steps'][-1]
                line = lambda x, y: ('ждать' in y) if x is None else y == {'цена': x[0], 'от': when(x[1])}
                ok = (points == a['точки'] and events == a['события'] and a['направление'] == ({'направление': d} if d else {'ждать': 'направление'})
                      and line(lead, a['линия продолжения']) and line(guard, a['линия слома']) and moved(a['движение'], w)(m['move']))
            bad += not ok
    return dict(n), bad


def reference(rows, name):
    """Другая программа на каждой свече: (направление, сторона, линии)."""
    out = []
    if name in ('сданный Енот', 'как на экзамене'):
        p, L = (pupil.Pupil if name == 'как на экзамене' else Fixed)(), lambda x: x and [x.price, x.origin]
        for r in rows:
            p.add(r)
            out.append([(p.direction() if p.sure else None), p.side, L(p.lead), L(p.guard), len(p.log)])
        kinds = {('точка хода', 1): 'HH', ('точка хода', -1): 'LL', ('продолжение', 1): 'HL', ('продолжение', -1): 'LH'}
        return out, [[kinds.get((e['kind'], e['side']), e['kind']), e['at'], e.get('price'), e.get('point'), e.get('line')] for e in p.log]
    for n in range(20, len(rows) + 1, 7):                       # эти счёты каждый раз идут с начала, поэтому каждая седьмая свеча
        if name in ('любые три', 'ключ'):
            a = key.solve(rows[:n], counter='нить' if name == 'ключ' else 'три с вершины', count='тело')
            L = lambda x: x and [x['price'], x['origin']]
            out.append((n, [(a['direction'] if a['sure'] else None), a['side'], L(a['lead']), L(a['guard'])]))
        else:
            a = second.structure(rows[:n], dict(second.BASE, **{'тень': {'moving': True}, 'равные края': {'tie': 'first'}, 'второй счёт': {}}[name]))
            L = lambda x: x and [x[1], x[0]]
            out.append((n, [(a['dir'] or 0) if a['ever'] else None, a['side'] or 0, L(a['move']), L(a['stop'])]))
    return out, None


def one(path):
    try:
        rows = load(path)[0]
    except AssertionError:
        return Counter({('пропущено', 'в ряду дыры'): 1}), []
    if len(rows) < SIZE + 50 or not exam81.series79.alive(rows):
        return Counter({('пропущено', 'короткий или стоящий ряд'): 1}), []
    rnd, c, bad = random.Random(path.name), Counter(), []
    at = rnd.randrange(len(rows) - SIZE)
    w = rows[at:at + SIZE]
    for (name, opt), m in zip(OPTS.items(), js([dict(rows=w, mode='steps', opt=o) for o in OPTS.values()])):
        want, log = reference(w, name)
        pairs = zip(want, m['steps']) if log is not None else ((x, m['steps'][n - 1][:4]) for n, x in want)
        for i, (x, y) in enumerate(pairs):
            c[name, 'свечей'] += 1
            if x != y:
                c[name, 'разошлось'] += 1
                bad.append((name, path.name, w[0][0], i, x, y))
        if log is not None:
            c[name, 'записей'] += len(log)
            c[name, 'записи разошлись'] += log != m['log']
    c['Б9', 'участков, где экзаменационный файл отличался'] += reference(w, 'как на экзамене')[1] != reference(w, 'сданный Енот')[1]
    cut = rnd.randrange(100, SIZE - 50)                          # другое будущее после свечи cut
    other = rows[(at + 700) % (len(rows) - SIZE):][:SIZE - cut]
    future = w[:cut] + [[w[cut - 1][0] + (w[1][0] - w[0][0]) * (j + 1)] + r[1:] for j, r in enumerate(other)]
    (a, b), (x, y) = js([dict(rows=r, mode='say') for r in (w, future)]), js([dict(rows=r, mode='steps', opt={}) for r in (w, future)])
    now = [e for e in x['log'] if e[1] < cut]
    c['будущее', 'проверок'] += 1
    c['будущее', 'изменило'] += a[:cut] != b[:cut] or now != [e for e in y['log'] if e[1] < cut] or x['steps'][:cut] != y['steps'][:cut]
    for d, why, plain, agree in a[200:]:
        if (why or '').startswith('спорное'):
            c['спорно, а сданный счёт', 'тоже ждёт' if not plain else 'дал направление, у всех одно' if agree else 'дал направление, у других иное'] += 1
        c['говорит', 'рост или снижение' if d else 'спорное место' if why.startswith('спорное') else why] += 1
        for part in (why or '').removeprefix('спорное место: ').split('; ') if (why or '').startswith('спорное') else ():
            c['спорно', part] += 1
    return c, bad


if __name__ == '__main__':
    with ProcessPoolExecutor() as pool:
        step, tf = int(sys.argv[3]) if len(sys.argv) > 3 else 7, sys.argv[4] if len(sys.argv) > 4 else '15m'
        first = pool.submit(exam, Path(sys.argv[1]))
        total, bad = Counter(), []
        for c, b in pool.map(one, sorted(Path(sys.argv[2]).glob(f'*-{tf}-*.zip'))[::step], chunksize=2):
            total.update(c)
            total['участки', 'монет и месяцев'] += ('пропущено', 'в ряду дыры') not in c and ('пропущено', 'короткий или стоящий ряд') not in c
            bad += b
        print('экзамен: заданий, не совпало', *first.result())
    for k in sorted(total):
        print(*k, total[k])
    for b in bad[:6]:
        print('РАСХОЖДЕНИЕ', *b)
