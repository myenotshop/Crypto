"""Серия 02.2 и 02.7, редакция 79.  python3 -B series79.py wide|plan|run|score|mutate ПАПКА_ЦЕН ИМЯ_СЕРИИ"""
import hashlib, json, random, subprocess, sys, tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
HERE = Path(__file__).resolve().parent
import key79
from survey import load

UP = HERE.parent
PUPIL = [UP / 'practice73/pupil.py', UP / 'practice74/move/mover.py', UP / 'practice75/mover75.py', UP / 'practice77/mover77.py', UP / 'practice78/ask78.py', HERE / 'ask79.py']
SIZE = {'12': 720, 'график': 200}                             # длина окна М15
BLOCK = {'12': 760, 'график': 280}                            # из блока не больше одного задания
QUOTA = {'12': 20, 'график': 25}
line = lambda x: json.dumps(x, ensure_ascii=False, sort_keys=True)
read = lambda p: [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()]
rows_of = lru_cache(4)(lambda p: load(p)[0])


def files(folder):
    return [p for p in sorted(folder.glob('*-15m-*.zip')) if Path(str(p).replace('-15m-', '-1h-')).exists()]


def alive(rows):
    return sum(r[2] == r[3] for r in rows) * 20 <= len(rows)


def expected(q, path, w):
    """(ответ, группа, отметки, начало) или None."""
    if q == 'график':
        return key79.chart(w)
    end = w[-1][0] + 900
    big = [r for r in rows_of(Path(str(path).replace('-15m-', '-1h-'))) if w[0][0] <= r[0] and r[0] + 3600 <= end]
    late = [r for r in w if r[0] >= end - end % 3600]
    now = [late[0][0], late[0][1], max(r[2] for r in late), min(r[3] for r in late), late[-1][4]]
    scale = 1 if big[-1][4] == next(r[4] for r in w if r[0] == big[-1][0] + 2700) else None
    got = key79.pair(w, big, big + [now] if scale else big)
    return got and (*got, None)


def scan(job):
    path, q = job
    try:
        rows, out = rows_of(path), []
        rows_of(Path(str(path).replace('-15m-', '-1h-')))
    except AssertionError:                                    # в ряду пропущены свечи
        return []
    if len(rows) < SIZE[q] or not alive(rows):
        return out
    for a in range(0, len(rows) - BLOCK[q] + 1, BLOCK[q]):
        found, rnd = defaultdict(list), random.Random(f'79 {q} {path.name} {a}')
        for end in range(a + SIZE[q], a + BLOCK[q] + 1, 5):
            if q == '12' and rows[end - 1][0] % 3600 == 2700:
                continue
            w = rows[end - SIZE[q]:end]
            if got := expected(q, path, w):
                found[got[1]].append((path.name, w[0][0], q, *got))
        out.append({k: rnd.choice(v) for k, v in found.items()})
    return out


def every(folder):
    jobs = [(p, q) for q in SIZE for p in files(folder)]
    with ProcessPoolExecutor() as pool:
        return [x for part in pool.map(scan, jobs, chunksize=4) for x in part]


def plan(folder, home):
    names = {p.name.split('-')[0] for p in files(folder)}
    assert not names & set((HERE / 'used.txt').read_text().split()), 'монета уже была'
    found, picked, used = every(folder), [], set()
    random.Random(79).shuffle(found)
    supply, count = Counter((x[2], k) for f in found for k, x in f.items()), Counter()
    for k in [k for _ in range(max(QUOTA.values())) for k in sorted(supply, key=lambda k: (supply[k], k))]:
        n = next((n for n, f in enumerate(found) if n not in used and k[1] in f), None)
        if n is not None and count[k] < QUOTA[k[0]]:
            used.add(n)
            count[k] += 1
            picked.append(found[n][k[1]])
    random.Random(80).shuffle(picked)
    home.mkdir(exist_ok=True)
    put = lambda name, rows: (home / name).open('x', encoding='utf-8').write(''.join(line(r) + '\n' for r in rows))
    put('tasks.jsonl', [{'id': f'79-{i:03}', 'файл': f, 'с': t, 'вопрос': q} | ({'начало': s} if s else {}) for i, (f, t, q, _, _, _, s) in enumerate(picked)])
    put('expected.jsonl', [{'id': f'79-{i:03}', 'вопрос': p[2], 'группа': p[4], 'ответ': p[3], 'отметки': p[5]} for i, p in enumerate(picked)])
    (home / 'expected.sha256').write_text(hashlib.sha256((home / 'expected.jsonl').read_bytes()).hexdigest() + '  expected.jsonl\n')
    print('монет просмотрено', len(names), 'блоков', len(found), 'заданий', len(picked), 'монет в заданиях', len({p[0].split('-')[0] for p in picked}))
    for k in sorted(supply):
        print(f'  {" ".join(k)}: есть {supply[k]}, взято {count[k]}')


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
        go = f'import sys, runpy; sys.path.insert(0, {tmp!r}); runpy.run_module("ask79", run_name="__main__")'
        out = subprocess.run([sys.executable, '-I', '-B', '-c', go], input='\n'.join(map(line, asked)), capture_output=True, text=True, cwd=tmp, check=True)
    got = [json.loads(l) for l in out.stdout.splitlines()]
    assert len(got) == len(asked)
    return got


def prompt(folder, t):
    rows = rows_of(folder / t['файл'])
    a = next(i for i, r in enumerate(rows) if r[0] == t['с'])
    return {'вопрос': t['вопрос'], 'свечи': rows[a:a + SIZE[t['вопрос']]]} | ({'начало': t['начало']} if 'начало' in t else {})


def run(folder, home):
    tasks = read(home / 'tasks.jsonl')
    with (home / 'first.jsonl').open('x', encoding='utf-8') as f:
        f.writelines(line({'id': t['id'], 'ответ': a}) + '\n' for t, a in zip(tasks, ask([prompt(folder, t) for t in tasks])))


def wrong(want, got):
    """Имена неверных частей. Неоценённое движение пропускается."""
    return [k for k, v in want.items() if not (k == 'движение' and v is None) and got.get(k) != v]


def score(folder, home):
    assert hashlib.sha256((home / 'expected.jsonl').read_bytes()).hexdigest() == (home / 'expected.sha256').read_text().split()[0]
    first, c = {r['id']: r['ответ'] for r in read(home / 'first.jsonl')}, Counter()
    for k in read(home / 'expected.jsonl'):
        got, want = first[k['id']], k['ответ']
        bad = wrong(want, got)
        for g in [k['вопрос'] + ' всего', k['вопрос'] + ' ' + k['группа']] + [k['вопрос'] + ' * ' + x for x in k['отметки']]:
            c[g, 1] += 1
            c[g, 0] += not bad
        if k['вопрос'] == 'график':
            for part in ('точки', 'события'):
                c['записи: ' + part, 1] += len(want[part])
                c['записи: ' + part, 0] += sum(x in got.get(part, []) for x in want[part])
                c['лишние записи', 1] += sum(x not in want[part] for x in got.get(part, []))
            c['движение оценено', 1] += want['движение'] is not None
            c['движение оценено', 0] += want['движение'] is not None and 'движение' not in bad
        if bad:
            print('НЕ СОВПАЛО', k['id'], bad, want, got)
    for g in sorted({g for g, _ in c}):
        print(f'{g}: {c[g, 0]} из {c[g, 1]}')


def wide(folder, _):
    """Известные монеты: ученик против эталона на всех найденных местах."""
    found = [x for f in every(folder) for x in f.values()]
    got, c = ask([prompt(folder, dict(zip(('файл', 'с', 'вопрос'), x)) | ({'начало': x[6]} if x[6] else {})) for x in found]), Counter()
    for x, a in zip(found, got):
        bad = wrong(json.loads(line(x[3])), a)
        for g in [x[4]] + ['* ' + m for m in x[5]] + ['движение оценено'] * (x[2] == 'график' and x[3]['движение'] is not None):
            c[x[2], g, not bad] += 1
        if bad:
            print('РАСХОЖДЕНИЕ', x[:3], x[6], bad, {k: (x[3][k], a.get(k)) for k in bad})
    for q, g in sorted({k[:2] for k in c}):
        print(f'{q} {g}: {c[q, g, True]} из {c[q, g, True] + c[q, g, False]}')


BROKEN = {
    'незакрытый час взят за закрытый': ('ask79.py', "ask('1', hours(rows))", "ask('1', hours(rows + [[rows[-1][0] + 900 * k] + [rows[-1][4]] * 4 for k in (1, 2, 3)]))"),
    'старший по младшему': ('ask79.py', "'старший': big}", "'старший': small}"),
    'событие по двум свечам': ('mover77.py', 'self.bodies == 3', 'self.bodies == 2'),
    'слом по закрытию, как раньше': ('mover77.py', 'max(self.side * (o - self.price), self.side * (c - self.price))', 'self.side * (c - self.price)'),
    'тень за линией': ('mover77.py', 'if o == c or body <= 0:', 'if o == c or body <= -abs(o - c):'),
    'две встречные': ('mover77.py', 'chain == 3', 'chain == 2'),
    'точка отката не самая дальняя': ('pupil.py', 'low = min(self.near(k, s) for k in range(k0 + 1, i + 1))', 'low = min(self.near(k, s) for k in range(max(k0 + 1, i - 4), i + 1))'),
    'линия слома не переносится': ('pupil.py', 'self.guard = Line(low * s, where[-1], i, -s)', 'self.guard = self.guard or Line(low * s, where[-1], i, -s)'),
    'после слома опоры нет': ('pupil.py', 'self.guard = Line(old[1], old[0], i, s)', 'self.guard = None'),
    'направление по одной серии': ('pupil.py', ' and s * (self.bases[-1] - self.bases[-2]) > 0', ''),
    'роли точек перепутаны': ('ask79.py', "('точка хода', 1): 'HH'", "('точка хода', 1): 'HL'"),
    'точка известна сразу': ('ask79.py', "when(e['point']), when(e['at'])]", "when(e['point']), when(e['point'])]"),
    'боковик не замечает': ('mover.py', 'if (edges := p.range()):', 'if (edges := None):'),
}


def damage(args):
    folder, home, name = args
    got = ask([prompt(folder, t) for t in read(home / 'tasks.jsonl')], BROKEN[name])
    return name, Counter(k['вопрос'] for k, a in zip(read(home / 'expected.jsonl'), got) if wrong(k['ответ'], a))


def mutate(folder, home):
    with ProcessPoolExecutor() as pool:
        for name, miss in pool.map(damage, [(folder, home, n) for n in BROKEN]):
            print(f"{name}: {'ПОЙМАНО' if miss else 'не поймано'}, ошибок {sum(miss.values())}", dict(miss))


if __name__ == '__main__':
    {'plan': plan, 'run': run, 'score': score, 'wide': wide, 'mutate': mutate}[sys.argv[1]](Path(sys.argv[2]), HERE / sys.argv[3])
