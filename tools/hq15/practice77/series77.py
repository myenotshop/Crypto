"""Серия 02.3, редакция 77. Команды и порядок те же, что в series75.py.  python3 -B series77.py plan|run|score|wide|mutate ПАПКА_ЦЕН ИМЯ_СЕРИИ"""
import hashlib, json, random, sys, tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'practice75'))
import key77
import series75 as old
from series75 import BLOCK, QUOTA, SIZE, STEP, load, read, window

PUPIL = [HERE.parent / 'practice73/pupil.py', HERE.parent / 'practice74/move/mover.py', HERE.parent / 'practice75/mover75.py', HERE / 'mover77.py']


def scan(path):
    rows, out = load(path)[0], []
    for a in range(0, len(rows) - BLOCK + 1, BLOCK):
        found = {}
        for end in range(a + SIZE - 1, a + BLOCK, STEP):
            w = rows[end - SIZE + 1:end + 1]
            got = key77.expected(w)
            if got and got[1]:
                found.setdefault(got[2], (w[0][0], got[0], got[3]))
        out.append((path.name, found))
    return out


def plan(folder, home):
    with ProcessPoolExecutor() as pool:
        blocks = [b for part in pool.map(scan, old.files(folder), chunksize=4) for b in part]
    random.Random(77).shuffle(blocks)
    used, picked = set(), []
    for tag, want in QUOTA.items():
        have = [n for n, (_, f) in enumerate(blocks) if tag in f and n not in used]
        for n in have[:want]:
            used.add(n)
            picked.append((tag, blocks[n][0], *blocks[n][1][tag]))
        print(f'{tag}: блоков {sum(tag in f for _, f in blocks)}, взято {min(want, len(have))}')
    random.Random(78).shuffle(picked)
    home.mkdir(exist_ok=True)
    text = lambda rows: ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows)
    tasks = text({'id': f'77-{i:03}', 'файл': f, 'с': t} for i, (_, f, t, *_) in enumerate(picked))
    keys = text({'id': f'77-{i:03}', 'группа': g, 'ответ': a, 'по закрытию так же': c} for i, (g, _, _, a, c) in enumerate(picked))
    with (home / 'tasks.jsonl').open('x', encoding='utf-8') as f:
        f.write(tasks)
    with (home / 'expected.jsonl').open('x', encoding='utf-8') as f:
        f.write(keys)
    (home / 'expected.sha256').write_text(hashlib.sha256(keys.encode()).hexdigest() + '  expected.jsonl\n')
    print('блоков', len(blocks), 'заданий', len(picked), 'монет', len({p[1].split('-')[0] for p in picked}), 'по закрытию иначе', sum(not p[4] for p in picked))


def pupils(tmp, change=None):
    hit = 0
    for p in PUPIL:
        text = p.read_text(encoding='utf-8')
        if change and change[0] == p.name:
            assert text.count(change[1]) == 1, change
            text, hit = text.replace(change[1], change[2]), 1
        (Path(tmp) / p.name).write_text(text, encoding='utf-8')
    assert hit or not change


ONE = '''import json, sys
sys.path.insert(0, {home!r})
import mover77
for line in sys.stdin:
    try:
        out = mover77.solve(json.loads(line))
    except Exception as e:
        out = dict(сбой=repr(e)[:200])
    print(json.dumps(out, ensure_ascii=False, sort_keys=True), flush=True)
'''


def answers(folder, tasks, change=None):
    """Отдельный процесс ученика. На вход только ряды свечей, без номеров, монет и ключа."""
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        pupils(tmp, change)
        text = '\n'.join(json.dumps(window(folder, t)) for t in tasks)
        out = subprocess.run([sys.executable, '-I', '-B', '-c', ONE.format(home=tmp)], input=text, capture_output=True, text=True, cwd=tmp, check=True)
    got = [json.loads(l) for l in out.stdout.splitlines()]
    assert len(got) == len(tasks)
    return got


def run(folder, home):
    tasks = read(home / 'tasks.jsonl')
    with (home / 'first.jsonl').open('x', encoding='utf-8') as f:
        for t, a in zip(tasks, answers(folder, tasks)):
            f.write(json.dumps({'id': t['id'], 'ответ': a}, ensure_ascii=False, sort_keys=True) + '\n')


def score(folder, home):
    assert hashlib.sha256((home / 'expected.jsonl').read_bytes()).hexdigest() == (home / 'expected.sha256').read_text().split()[0]
    first, c = {r['id']: r['ответ'] for r in read(home / 'first.jsonl')}, Counter()
    for k in read(home / 'expected.jsonl'):
        good = first[k['id']] == k['ответ']
        for g in (k['группа'], 'всего') + (('из них по закрытию иначе',) if not k['по закрытию так же'] else ()):
            c[g, 1] += 1
            c[g, 0] += good
        if not good:
            print('НЕ СОВПАЛО', k['id'], k['группа'], k['ответ'], first[k['id']])
    for g in [*QUOTA, 'всего', 'из них по закрытию иначе']:
        print(f'{g}: {c[g, 0]} из {c[g, 1]}')


def compare(path):
    sys.path[:0] = [str(p.parent) for p in PUPIL]
    import mover77
    rows, c, bad = load(path)[0], Counter(), []
    for end in range(SIZE - 1, len(rows), 40):
        w = rows[end - SIZE + 1:end + 1]
        got = key77.expected(w)
        if got:
            mine = json.loads(json.dumps(mover77.solve(w)))
            same = mine == json.loads(json.dumps(got[0]))
            c[got[2], 1] += 1
            c[got[2], 0] += same
            if not same:
                bad.append((path.name, w[0][0], got, mine))
    return c, bad


def wide(folder, home):
    total, bad = Counter(), []
    with ProcessPoolExecutor() as pool:
        for c, b in pool.map(compare, old.files(folder), chunksize=4):
            total.update(c)
            bad += b
    for g in sorted({g for g, _ in total}):
        print(f'{g}: {total[g, 0]} из {total[g, 1]}')
    for b in bad[:6]:
        print('РАСХОЖДЕНИЕ', *b)


BROKEN = {
    'слом по закрытию, как раньше': ('mover77.py', 'max(self.side * (o - self.price), self.side * (c - self.price))', 'self.side * (c - self.price)'),
    'тень за линией': ('mover77.py', 'if o == c or body <= 0:', 'if o == c or body <= -abs(o - c):'),
    'слом по двум свечам': ('mover77.py', 'self.bodies == 3', 'self.bodies == 2'),
    'две встречные': ('mover77.py', 'chain == 3', 'chain == 2'),
    'перерыв обнуляет встречные': ('mover77.py', '                continue\n', '                chain, prev = 0, None\n                continue\n'),
    'без свечи вершины': ('mover77.py', 'range(top, last + 1)', 'range(top + 1, last + 1)'),
    'импульс до 45%': ('mover75.py', '30 * whole', '44 * whole'),
    'классика от 55%': ('mover75.py', '45 * whole', '55 * whole'),
    'берёт первый откат вместо последнего': ('mover.py', 'g = p.legs[-1]', 'g = p.legs[0]'),
    'боковик после 60 свечей': ('mover.py', "last['at'] < 30", "last['at'] < 60"),
}


def damage(args):
    folder, home, name = args
    got = answers(folder, read(home / 'tasks.jsonl'), BROKEN[name])
    return name, Counter(k['группа'] for k, a in zip(read(home / 'expected.jsonl'), got) if a != k['ответ'])


def mutate(folder, home):
    with ProcessPoolExecutor() as pool:
        for name, miss in pool.map(damage, [(folder, home, n) for n in BROKEN]):
            print(f"{name}: {'ПОЙМАНО' if miss else 'не поймано'}, ошибок {sum(miss.values())}", dict(miss))


if __name__ == '__main__':
    {'plan': plan, 'run': run, 'score': score, 'wide': wide, 'mutate': mutate}[sys.argv[1]](Path(sys.argv[2]), HERE / sys.argv[3])
