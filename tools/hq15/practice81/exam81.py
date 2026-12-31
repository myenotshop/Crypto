"""Экзамен урока 1.  python3 -B exam81.py fetch|plan|run|score|mutate ПАПКА_ЦЕН ИМЯ_СЕРИИ   Условия в spec.md"""
import hashlib, json, random, sys, urllib.request
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(HERE.parent / f'practice{n}') for n in (80, 79, 78, 77, 75, 73)]
import check, key78, second, series75, series77, series78, series79
from survey import load

MONTHS = ['2025-12'] + [f'2026-{m:02}' for m in range(1, 10)]
NEED = {'02.2': 60, '02.3': 200, '02.4–02.6': 300, '02.7': 80}
SKILL = lambda q: {'12': '02.2', '02.3': '02.3', 'график': '02.7'}.get(q, '02.4–02.6')
line = lambda x: json.dumps(x, ensure_ascii=False, sort_keys=True)
read = series79.read


def fetch(folder, _):
    folder.mkdir(parents=True, exist_ok=True)

    def one(job):
        coin, tf, m = job
        name = f'{coin}-{tf}-{m}.zip'
        for _ in range(3):
            try:
                if not (folder / name).exists():
                    (folder / name).write_bytes(urllib.request.urlopen(f'https://data.binance.vision/data/futures/um/monthly/klines/{coin}/{tf}/{name}', timeout=40).read())
                return 'есть'
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return 'нет на бирже'
            except OSError:
                pass
        return 'сбой ' + name
    jobs = [(c, tf, m) for c in (HERE / 'coins-exam.txt').read_text().split() for tf in ('15m', '1h') for m in MONTHS]
    with ThreadPoolExecutor(24) as pool:
        print(Counter(pool.map(one, jobs)))


def drop(folder, t):
    """Почему задание без балла, иначе None. Решает второй счёт, ответов ученика ещё нет."""
    rows = series79.rows_of(folder / t['файл'])
    a = next(i for i, r in enumerate(rows) if r[0] == t['с'])
    w = rows[a:a + t['свечей']]
    if t['вопрос'] == '12':
        big = [r for r in series79.rows_of(folder / t['файл'].replace('-15m-', '-1h-')) if w[0][0] <= r[0] and r[0] + 3600 <= w[-1][0] + 900]
        if any(key78.view(r, key78.READINGS[0], 0, 0) is None for r in (w, big)):
            return 'направление ни разу не сложилось'
    say = lambda **kw: line(second.answer(w, t, dict(second.BASE, **kw)))
    base = say()
    if say(tie='first') != base:
        return 'равные края'
    if say(moving=True) != base or say(moving=True, tie='first') != base:
        return 'А9'


def task(kind, name, x):
    """Задание второго счёта из находки серии 77, 78 или 79."""
    if kind == 77:
        return dict(вопрос='02.3', файл=name, с=x[0], свечей=series75.SIZE)
    if kind == 78:
        t0, (q, v, cut, *_) = x
        t = dict(вопрос=q, файл=name, с=t0, свечей=cut + 1)
        return t | ({'вид': v} if v else {}) | ({'начало': t0 + 900 * max(0, cut - 20)} if q == '9' else {})
    t = dict(вопрос=x[2], файл=name, с=x[1], свечей=series79.SIZE[x[2]])
    return t | ({'начало': x[6]} if x[6] else {})


def safe77(path):
    return series77.scan(path) if series79.alive(load(path)[0]) else []


def safe78(path):
    return series78.scan(path) if series79.alive(load(path)[0]) else []


def good(path):
    try:
        load(path), load(Path(str(path).replace('-15m-', '-1h-')))
        return True
    except AssertionError:
        return False


def plan(folder, home):
    files = [p for p in series79.files(folder) if good(p)]
    with ProcessPoolExecutor() as pool:
        f77 = [(n, {k: (n, v) for k, v in f.items()}) for part in pool.map(safe77, files, chunksize=4) for n, f in part]
        f78 = [(n, {k: (n, (t, x)) for k, x in f.items()}) for part in pool.map(safe78, files, chunksize=2) for n, t, f in part]
        jobs = [(p, q) for q in series79.SIZE for p in files]
        f79 = [(None, {k: (x[0], x) for k, x in f.items()}) for part in pool.map(series79.scan, jobs, chunksize=4) for f in part]
    home.mkdir(parents=True, exist_ok=True)
    lost, total = Counter(), Counter()
    for kind, found in ((77, f77), (78, f78), (79, f79)):
        random.Random(8100 + kind).shuffle(found)
        supply = Counter(k for _, f in found for k in f)
        limit = {k: series75.QUOTA[k] if kind == 77 else series78.QUOTA if kind == 78 else series79.QUOTA[next(f[k][1][2] for _, f in found if k in f)] for k in supply}
        used, count, at, picked = set(), Counter(), Counter(), []
        for k in [k for _ in range(max(limit.values(), default=0)) for k in sorted(supply, key=lambda k: (supply[k], k))]:
            while count[k] < limit[k] and at[k] < len(found):
                n, at[k] = at[k], at[k] + 1
                if n in used or k not in found[n][1]:
                    continue
                name, x = found[n][1][k]
                t = task(kind, name, x)
                why = drop(folder, t)
                total[SKILL(t['вопрос'])] += 1
                if why:
                    lost[SKILL(t['вопрос']), why] += 1
                    continue
                used.add(n)
                count[k] += 1
                picked.append((k, name, x, t))
                break
        random.Random(8200 + kind).shuffle(picked)
        tasks, keys, extra = [], [], []
        for i, (k, name, x, t) in enumerate(picked):
            id = f'Э{kind}-{i:03}'
            extra.append({'id': id} | t)
            if kind == 77:
                tasks.append({'id': id, 'файл': name, 'с': x[0]})
                keys.append({'id': id, 'группа': k, 'ответ': x[1], 'по закрытию так же': x[2]})
            elif kind == 78:
                t0, (q, v, cut, ans, group, close, *_) = x
                tasks.append({'id': id, 'файл': name, 'с': t0, 'вопрос': q, 'вид': v, 'срез': cut})
                keys.append({'id': id, 'вопрос': q, 'группа': group, 'ответ': ans, 'по закрытию так же': close})
            else:
                f, t0, q, ans, group, marks, start = x
                tasks.append({'id': id, 'файл': f, 'с': t0, 'вопрос': q} | ({'начало': start} if start else {}))
                keys.append({'id': id, 'вопрос': q, 'группа': group, 'ответ': ans, 'отметки': marks})
        h = home / str(kind)
        h.mkdir()
        for file, rows in (('tasks', tasks), ('expected', keys), ('second', extra)):
            (h / f'{file}.jsonl').open('x', encoding='utf-8').write(''.join(line(r) + '\n' for r in rows))
        (h / 'expected.sha256').write_text(hashlib.sha256((h / 'expected.jsonl').read_bytes()).hexdigest() + '  expected.jsonl\n')
        print(kind, 'участков', len(found), 'заданий', len(picked), 'монет', len({p[1].split('-')[0] for p in picked}))
        for k in sorted(supply, key=str):
            print('  ', k, 'есть', supply[k], 'взято', count[k], 'из', limit[k])
    print('проверено кандидатов', dict(total), 'отпало', {f'{a}: {b}': n for (a, b), n in sorted(lost.items())})


def run(folder, home):
    for kind, m in ((77, series77), (78, series78), (79, series79)):
        m.run(folder, home / str(kind))


def score(folder, home):
    ok, all_, by, twin = Counter(), Counter(), Counter(), []
    for kind in (77, 78, 79):
        h = home / str(kind)
        assert hashlib.sha256((h / 'expected.jsonl').read_bytes()).hexdigest() == (h / 'expected.sha256').read_text().split()[0]
        for t, k, a in zip(*(read(h / f'{n}.jsonl') for n in ('second', 'expected', 'first'))):
            assert t['id'] == k['id'] == a['id']
            s, bad = SKILL(t['вопрос']), check.wrong(k['ответ'], a['ответ'])
            all_[s] += 1
            by[t['вопрос']] += 1
            ok[s] += not bad
            if bad:
                print('ошибка', t['id'], t['вопрос'], bad)
            rows = series79.rows_of(folder / t['файл'])
            i = next(i for i, r in enumerate(rows) if r[0] == t['с'])
            if check.wrong(k['ответ'], json.loads(line(second.answer(rows[i:i + t['свечей']], t, second.BASE)))):
                twin.append(t['id'])
    thin = [q for q in by if SKILL(q) == '02.4–02.6' and by[q] < 15]
    for s, need in NEED.items():
        good_ = all_[s] >= need and not (s == '02.4–02.6' and thin)
        print(s, f'{ok[s]} из {all_[s]}', 'мало данных' if not good_ else 'сдан' if 100 * ok[s] >= 99 * all_[s] else 'НЕ СДАН')
    print('всего', sum(ok.values()), 'из', sum(all_.values()), '· вопросы', dict(sorted(by.items())), '· мало', thin)
    print('второй счёт разошёлся с ключом', len(twin), twin)


def mutate(folder, home):
    """«Одна серия» на 02.3. Остальные подмены запускаются mutate из series77, 78 и 79 на папках e/77, e/78, e/79."""
    tasks, keys = read(home / '77/tasks.jsonl'), read(home / '77/expected.jsonl')
    got = series77.answers(folder, tasks, series78.BROKEN['направление по одной серии'])
    print('направление по одной серии, 02.3: ошибок', sum(k['ответ'] != a for k, a in zip(keys, got)), 'из', len(keys))


if __name__ == '__main__':
    globals()[sys.argv[1]](Path(sys.argv[2]), HERE / sys.argv[3] if len(sys.argv) > 3 else None)
