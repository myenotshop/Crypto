"""Пересдача урока 1 по новому А9.  python3 -B exam82.py fetch|plan|run|score|mutate ПАПКА_ЦЕН ИМЯ_СЕРИИ   Условия в spec.md
Программа та же, что в Э81. Заменены ключ, ученик, монеты и отбор: key.py и mover77.py лежат рядом."""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'practice75'), str(HERE.parent / 'practice74/move'), str(HERE.parent / 'practice73')]
import key, mover77                                          # до остальных: дальше все берут эти редакции
sys.path.insert(0, str(HERE.parent / 'practice81'))
import exam81, second
from exam81 import key78, line, read, series77, series78, series79
assert key78.key is key and Path(key.__file__).parent == HERE == Path(mover77.__file__).parent

exam81.HERE = HERE
exam81.MONTHS = [f'2025-{m:02}' for m in range(1, 13)] + [f'2026-{m:02}' for m in range(1, 7)]
second.BASE['moving'] = 'замена'
for m in (series77, series78, series79):
    m.PUPIL = [HERE / 'mover77.py' if p.name == 'mover77.py' else p for p in m.PUPIL]


def drop(folder, t):
    """Как в Э81, но А9 больше не причина."""
    rows = series79.rows_of(folder / t['файл'])
    a = next(i for i, r in enumerate(rows) if r[0] == t['с'])
    w = rows[a:a + t['свечей']]
    if t['вопрос'] == '12':
        big = [r for r in series79.rows_of(folder / t['файл'].replace('-15m-', '-1h-')) if w[0][0] <= r[0] and r[0] + 3600 <= w[-1][0] + 900]
        if any(key78.view(r, key78.READINGS[0], 0, 0) is None for r in (w, big)):
            return 'направление ни разу не сложилось'
    say = lambda **kw: line(second.answer(w, t, dict(second.BASE, **kw)))
    return 'равные края' if say(tie='first') != say() else None


exam81.drop = drop
STAY = ('mover77.py', 'if tip is None or len(self.log) != before:', 'if True:')
NEW = {'вершина не переносится': STAY,
       'перенос как вторая вершина': ('mover77.py', 'self.tip, self.tips[-1] = (k, price), price', 'self.tip = (k, price); self.tips.append(price)'),
       'линия CONF остаётся на старой вершине': ('mover77.py', 'self.lead = Line(price, k, len(self.bars) - 1, self.side)\n            self.note', 'self.note')}


def damage(args):
    folder, home, kind, name = args
    m = {77: series77, 78: series78, 79: series79}[kind]
    h = home / str(kind)
    tasks, keys = read(h / 'tasks.jsonl'), read(h / 'expected.jsonl')
    change = NEW.get(name) or m.BROKEN.get(name) or series78.BROKEN[name]
    got = m.answers(folder, tasks, change) if kind == 77 else m.ask(m.task_prompts(folder, tasks), change) if kind == 78 else m.ask([m.prompt(folder, t) for t in tasks], change)
    return kind, name, sum(bool(exam81.check.wrong(k['ответ'], a)) for k, a in zip(keys, got)), len(keys)


def mutate(folder, home):
    one = 'направление по одной серии'
    jobs = [(folder, home, k, n) for k, m in ((77, series77), (78, series78), (79, series79)) for n in [*m.BROKEN, *NEW] + [one] * (k == 77)]
    with ProcessPoolExecutor() as pool:
        for kind, name, bad, n in pool.map(damage, jobs):
            print(kind, name + ':', 'ПОЙМАНО' if bad else 'не поймано', bad, 'из', n)


if __name__ == '__main__':
    f = globals().get(sys.argv[1]) or getattr(exam81, sys.argv[1])
    f(Path(sys.argv[2]), HERE / sys.argv[3] if len(sys.argv) > 3 else None)
