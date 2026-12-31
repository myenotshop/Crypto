"""Серия 02.4–02.6, редакция 78.  python3 -B series78.py wide|plan|run|score|mutate ПАПКА_ЦЕН ИМЯ_СЕРИИ"""
import hashlib, json, random, subprocess, sys, tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
HERE = Path(__file__).resolve().parent
import key78
from survey import load

SIZE, QUOTA = 160, 20
UP = HERE.parent
PUPIL = [UP / 'practice73/pupil.py', UP / 'practice74/move/mover.py', UP / 'practice75/mover75.py', UP / 'practice77/mover77.py', HERE / 'ask78.py']
line = lambda x: json.dumps(x, ensure_ascii=False, sort_keys=True)
read = lambda p: [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()]
rows_of = lru_cache(None)(lambda p: load(p)[0])
files = lambda folder: sorted(folder.glob('*-15m-*.zip'))


def prompts(window, q, kind, cut):
    """Для вопроса 10 два среза: свеча перед событием и само событие. Каждый решается отдельно, без памяти."""
    return [{'вопрос': q, 'вид': kind, 'свечи': window[:c + 1], 'начало': window[max(0, c - key78.TAIL)][0]} for c in ((cut - 1, cut) if q == '10' else (cut,))]


def scan(path):
    rows, out = rows_of(path), []
    for a in range(0, len(rows) - SIZE + 1, SIZE):
        w, best = rows[a:a + SIZE], defaultdict(list)
        rnd = random.Random(f'78 {path.name} {a}')
        for x in key78.asks(w, rnd):
            best[f'{x[0]}|{x[4]}'].append(x)
        out.append((path.name, w[0][0], {k: rnd.choice(v) for k, v in best.items()}))
    return out


def plan(folder, home):
    with ProcessPoolExecutor() as pool:
        found = [x for part in pool.map(scan, files(folder), chunksize=2) for x in part]
    random.Random(78).shuffle(found)
    supply, count, used, picked = Counter(k for *_, f in found for k in f), Counter(), set(), []
    for k in [k for _ in range(QUOTA) for k in sorted(supply, key=lambda k: (supply[k], k))]:
        n = next((n for n, x in enumerate(found) if n not in used and k in x[2]), None)
        if n is not None:
            used.add(n)
            count[k] += 1
            picked.append((*found[n][:2], *found[n][2][k]))
    random.Random(79).shuffle(picked)
    home.mkdir(exist_ok=True)
    put = lambda name, rows: (home / name).open('x', encoding='utf-8').write(''.join(line(r) + '\n' for r in rows))
    put('tasks.jsonl', [{'id': f'78-{i:03}', 'файл': f, 'с': t, 'вопрос': q, 'вид': v, 'срез': c} for i, (f, t, q, v, c, *_) in enumerate(picked)])
    put('expected.jsonl', [{'id': f'78-{i:03}', 'вопрос': p[2], 'группа': p[6], 'ответ': p[5], 'по закрытию так же': p[7]} for i, p in enumerate(picked)])
    (home / 'expected.sha256').write_text(hashlib.sha256((home / 'expected.jsonl').read_bytes()).hexdigest() + '  expected.jsonl\n')
    print('окон', len(found), 'заданий', len(picked), 'монет', len({p[0].split('-')[0] for p in picked}), 'по закрытию иначе', sum(not p[7] for p in picked))
    for k in sorted(supply):
        print(f'  {k}: есть {supply[k]}, взято {count[k]}')


def ask(asked, change=None):
    """Отдельный процесс ученика. Видит только вопрос и закрытые свечи."""
    with tempfile.TemporaryDirectory() as tmp:
        hit = 0
        for p in PUPIL:
            text = p.read_text(encoding='utf-8')
            if change and change[0] == p.name:
                assert text.count(change[1]) == 1, change
                text, hit = text.replace(change[1], change[2]), 1
            (Path(tmp) / p.name).write_text(text, encoding='utf-8')
        assert hit or not change
        go = f'import sys, runpy; sys.path.insert(0, {tmp!r}); runpy.run_module("ask78", run_name="__main__")'
        out = subprocess.run([sys.executable, '-I', '-B', '-c', go], input='\n'.join(line(p) for ps in asked for p in ps), capture_output=True, text=True, cwd=tmp, check=True)
    got = iter([json.loads(l) for l in out.stdout.splitlines()])
    res = [[next(got) for _ in ps] for ps in asked]
    assert next(got, None) is None
    return [r if len(r) > 1 else r[0] for r in res]


def task_prompts(folder, tasks):
    out = []
    for t in tasks:
        rows = rows_of(folder / t['файл'])
        a = next(i for i, r in enumerate(rows) if r[0] == t['с'])
        out.append(prompts(rows[a:a + SIZE], t['вопрос'], t['вид'], t['срез']))
    return out


def run(folder, home):
    tasks = read(home / 'tasks.jsonl')
    with (home / 'first.jsonl').open('x', encoding='utf-8') as f:
        f.writelines(line({'id': t['id'], 'ответ': a}) + '\n' for t, a in zip(tasks, ask(task_prompts(folder, tasks))))


def score(folder, home):
    assert hashlib.sha256((home / 'expected.jsonl').read_bytes()).hexdigest() == (home / 'expected.sha256').read_text().split()[0]
    first, c = {r['id']: r['ответ'] for r in read(home / 'first.jsonl')}, Counter()
    for k in read(home / 'expected.jsonl'):
        good = first[k['id']] == k['ответ']
        for g in [(k['вопрос'], k['группа']), ('всего', '')] + [('по закрытию иначе', '')] * (not k['по закрытию так же']):
            c[g, 1] += 1
            c[g, 0] += good
        if not good:
            print('НЕ СОВПАЛО', k, first[k['id']])
    for g in sorted({g for g, _ in c}):
        print(f'{" ".join(g)}: {c[g, 0]} из {c[g, 1]}')


def compare(path):
    rows, asked, keys = rows_of(path), [], []
    for a in range(0, len(rows) - SIZE + 1, SIZE):
        w = rows[a:a + SIZE]
        for x in key78.asks(w, random.Random(f'wide {path.name} {a}')):
            asked.append(prompts(w, *x[:3]))
            keys.append((path.name, w[0][0], x))
    c, bad = Counter(), []
    for k, a in zip(keys, ask(asked)):
        same = a == json.loads(line(k[2][3]))
        c[k[2][0], k[2][4], same] += 1
        bad += [] if same else [(k, a)]
    return c, bad


def wide(folder, _):
    total, bad = Counter(), []
    with ProcessPoolExecutor() as pool:
        for c, b in pool.map(compare, files(folder)[::3], chunksize=2):
            total.update(c)
            bad += b
    for q, g in sorted({k[:2] for k in total}):
        print(f'{q} {g}: {total[q, g, True]} из {total[q, g, True] + total[q, g, False]}')
    for b in bad[:8]:
        print('РАСХОЖДЕНИЕ', *b)


BROKEN = {
    'слом по закрытию, как раньше': ('mover77.py', 'max(self.side * (o - self.price), self.side * (c - self.price))', 'self.side * (c - self.price)'),
    'тень за линией': ('mover77.py', 'if o == c or body <= 0:', 'if o == c or body <= -abs(o - c):'),
    'событие по двум свечам': ('mover77.py', 'self.bodies == 3', 'self.bodies == 2'),
    'две встречные': ('mover77.py', 'chain == 3', 'chain == 2'),
    'перерыв обнуляет встречные': ('mover77.py', '                continue\n', '                chain, prev = 0, None\n                continue\n'),
    'точка отката не самая дальняя': ('pupil.py', 'low = min(self.near(k, s) for k in range(k0 + 1, i + 1))', 'low = min(self.near(k, s) for k in range(max(k0 + 1, i - 4), i + 1))'),
    'линия слома не переносится': ('pupil.py', 'self.guard = Line(low * s, where[-1], i, -s)', 'self.guard = self.guard or Line(low * s, where[-1], i, -s)'),
    'линия работает от самой точки': ('pupil.py', 'self.lead = Line(price, k, len(self.bars) - 1, self.side)', 'self.lead = Line(price, k, k, self.side)'),
    'линия слома с момента точки': ('pupil.py', 'self.guard = Line(low * s, where[-1], i, -s)', 'self.guard = Line(low * s, where[-1], where[-1], -s)'),
    'после слома опоры нет': ('pupil.py', 'self.guard = Line(old[1], old[0], i, s)', 'self.guard = None'),
    'направление по одной серии': ('pupil.py', ' and s * (self.bases[-1] - self.bases[-2]) > 0', ''),
    'роли точек перепутаны': ('ask78.py', "('3', 1): 'HH'", "('3', 1): 'HL'"),
}


def damage(args):
    folder, home, name = args
    got = ask(task_prompts(folder, read(home / 'tasks.jsonl')), BROKEN[name])
    return name, Counter(k['вопрос'] for k, a in zip(read(home / 'expected.jsonl'), got) if a != k['ответ'])


def mutate(folder, home):
    with ProcessPoolExecutor() as pool:
        for name, miss in pool.map(damage, [(folder, home, n) for n in BROKEN]):
            print(f"{name}: {'ПОЙМАНО' if miss else 'не поймано'}, ошибок {sum(miss.values())}", dict(miss))


if __name__ == '__main__':
    {'plan': plan, 'run': run, 'score': score, 'wide': wide, 'mutate': mutate}[sys.argv[1]](Path(sys.argv[2]), HERE / sys.argv[3])
