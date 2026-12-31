"""Серия 02.3, редакция 75.  python3 -B series75.py plan|run|score|wide|mutate ПАПКА_ЦЕН ИМЯ_СЕРИИ

plan пишет задания и эталон, run один раз пишет первые ответы (ученик в отдельном процессе, видит только 160 свечей), score сверяет.
wide сверяет обе программы на всех срезах, mutate проверяет, что серия ловит испорченного ученика. Сырые цены в репозиторий не класть.
"""
import json, random, shutil, subprocess, sys, tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import key75
from survey import load

HERE = Path(__file__).resolve().parent
BLOCK, SIZE, STEP = 200, 160, 4
QUOTA = {'імпульсний вгору': 50, 'імпульсний вниз': 50, 'класичний вгору': 50, 'класичний вниз': 50, 'боковик': 100, 'ждать: відкат': 40, 'ждать: напрямок': 40}


def scan(path):
    rows, out = load(path)[0], []
    for a in range(0, len(rows) - BLOCK + 1, BLOCK):
        found = {}
        for end in range(a + SIZE - 1, a + BLOCK, STEP):
            w = rows[end - SIZE + 1:end + 1]
            got = key75.expected(w)
            if got and got[1]:
                found.setdefault(got[2], (w[0][0], got[0]))
        out.append((path.name, found))
    return out


def files(folder):
    return sorted(folder.glob('*-15m-*.zip'))


def plan(folder, home):
    with ProcessPoolExecutor() as pool:
        blocks = [b for part in pool.map(scan, files(folder), chunksize=8) for b in part]
    random.Random(75).shuffle(blocks)
    used, picked = set(), []
    for tag, want in QUOTA.items():
        have = [n for n, (_, f) in enumerate(blocks) if tag in f and n not in used]
        for n in have[:want]:
            used.add(n)
            picked.append((tag, blocks[n][0], *blocks[n][1][tag]))
        print(f'{tag}: блоков {sum(tag in f for _, f in blocks)}, взято {min(want, len(have))}')
    random.Random(76).shuffle(picked)
    home.mkdir(exist_ok=True)
    tasks = [{'id': f'75-{i:03}', 'файл': f, 'с': t} for i, (_, f, t, _) in enumerate(picked)]
    keys = [{'id': f'75-{i:03}', 'группа': g, 'ответ': a} for i, (g, _, _, a) in enumerate(picked)]
    for name, rows in (('tasks.jsonl', tasks), ('expected.jsonl', keys)):
        with (home / name).open('x', encoding='utf-8') as f:
            f.writelines(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows)
    print('блоков', len(blocks), 'заданий', len(tasks), 'монет', len({t['файл'].split('-')[0] for t in tasks}))


def read(path):
    return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines()]


def window(folder, t):
    return [r for r in load(folder / t['файл'])[0] if r[0] >= t['с']][:SIZE]


def answer(home, rows):
    code = f'import sys; sys.path.insert(0, {str(home)!r}); import runpy; runpy.run_module("mover75", run_name="__main__")'
    out = subprocess.run([sys.executable, '-I', '-B', '-c', code], input=json.dumps({'ряды': rows}), capture_output=True, text=True, cwd=home, timeout=30)
    return json.loads(out.stdout) if not out.returncode else {'сбой': out.stderr.strip().split('\n')[-1][:200]}


def pupils(tmp, change=None):
    for p in (HERE.parent / 'practice73/pupil.py', HERE.parent / 'practice74/move/mover.py', HERE / 'mover75.py'):
        text = p.read_text(encoding='utf-8')
        if change and change[0] == p.name:
            assert text.count(change[1]) == 1, change
            text = text.replace(change[1], change[2])
        (Path(tmp) / p.name).write_text(text, encoding='utf-8')


def answers(folder, tasks, change=None):
    with tempfile.TemporaryDirectory() as tmp:
        pupils(tmp, change)
        with ThreadPoolExecutor(4) as pool:
            return list(pool.map(lambda t: answer(tmp, window(folder, t)), tasks))


def run(folder, home):
    tasks = read(home / 'tasks.jsonl')
    got = answers(folder, tasks)
    with (home / 'first.jsonl').open('x', encoding='utf-8') as f:
        f.writelines(json.dumps({'id': t['id'], 'ответ': a}, ensure_ascii=False, sort_keys=True) + '\n' for t, a in zip(tasks, got))
    print('ответов', len(got))


def score(folder, home):
    first, c = {r['id']: r['ответ'] for r in read(home / 'first.jsonl')}, Counter()
    for k in read(home / 'expected.jsonl'):
        good = first[k['id']] == k['ответ']
        c[k['группа'], 1] += 1
        c[k['группа'], 0] += good
        if not good:
            print('НЕ СОВПАЛО', k['id'], k['группа'], k['ответ'], first[k['id']])
    for g in QUOTA:
        print(f'{g}: {c[g, 0]} из {c[g, 1]}')
    print('всего', sum(v for (_, n), v in c.items() if not n), 'из', sum(v for (_, n), v in c.items() if n))


def compare(path):
    sys.path.insert(0, str(HERE.parent / 'practice73'))
    import mover75
    rows, c, bad = load(path)[0], Counter(), []
    for end in range(SIZE - 1, len(rows), 8):
        w = rows[end - SIZE + 1:end + 1]
        got = key75.expected(w)
        if got:
            same = json.loads(json.dumps(mover75.solve(w))) == json.loads(json.dumps(got[0]))
            c[got[2], 1] += 1
            c[got[2], 0] += same
            if not same:
                bad.append((path.name, w[0][0], got, mover75.solve(w)))
    return c, bad


def wide(folder, home):
    total, bad = Counter(), []
    with ProcessPoolExecutor() as pool:
        for c, b in pool.map(compare, files(folder), chunksize=8):
            total.update(c)
            bad += b
    for g in sorted({g for g, _ in total}):
        print(f'{g}: {total[g, 0]} из {total[g, 1]}')
    for b in bad[:5]:
        print('РАСХОЖДЕНИЕ', *b)


BROKEN = {
    'импульс до 45%': ('mover75.py', '30 * whole', '44 * whole'),
    'импульс только до 20%, как в прежнем прочтении': ('mover75.py', '30 * whole', '20 * whole'),
    'классика от 55%': ('mover75.py', '45 * whole', '55 * whole'),
    'доля от начала хода, а не от конца': ('mover.py', "zone(abs(g['end'][1] - g['pull'][1])", "zone(abs(g['begin'][1] - g['pull'][1])"),
    'берёт первый откат вместо последнего': ('mover.py', 'g = p.legs[-1]', 'g = p.legs[0]'),
    'боковик после 60 свечей': ('mover.py', "last['at'] < 30", "last['at'] < 60"),
}


def mutate(folder, home):
    tasks, keys = read(home / 'tasks.jsonl'), read(home / 'expected.jsonl')
    for name, change in BROKEN.items():
        got = answers(folder, tasks, change)
        miss = Counter(k['группа'] for k, a in zip(keys, got) if a != k['ответ'])
        print(f"{name}: {'ПОЙМАНО' if miss else 'не поймано'}, ошибок {sum(miss.values())}", dict(miss))


if __name__ == '__main__':
    {'plan': plan, 'run': run, 'score': score, 'wide': wide, 'mutate': mutate}[sys.argv[1]](Path(sys.argv[2]), HERE / sys.argv[3])
