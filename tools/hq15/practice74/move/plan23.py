"""Отбор заданий 02.3 и эталон одной стороны. Ученик не участвует и этот файл не получает.

python3 -B plan23.py ПАПКА_ЦЕН ИМЯ_СЕРИИ   пишет ИМЯ/tasks.jsonl и ИМЯ/expected.jsonl. Сырые цены в репозиторий не пишутся.
Блок 200 свечей - не больше одного задания. Все ряды по 160 свечей.
"""
import json, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import movekey
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'practice73'))
from survey import load

HERE = Path(__file__).resolve().parent
BLOCK, SIZE, QUOTA = 200, 160, 40


def block(job):
    path, a = job
    rows = load(path)[0][a:a + BLOCK]
    found, loose = {}, Counter()
    for end in range(SIZE - 1, BLOCK):
        w = rows[end - SIZE + 1:end + 1]
        got = movekey.expected(w)
        if got is None:
            loose['прочтения расходятся или без оценки'] += 1
            continue
        ans, scored, tag = got
        if scored:
            found.setdefault(tag, (w[0][0], ans))
        else:
            loose[tag] += 1
    return path.name, found, dict(loose)


def main(folder, name):
    jobs = [(p, a) for p in sorted(folder.glob('*-15m-*.zip')) for a in range(0, len(load(p)[0]) - BLOCK + 1, BLOCK)]
    cache = folder / f'found23-{name}.json'
    if not cache.exists():
        with ProcessPoolExecutor() as pool:
            cache.write_text(json.dumps(list(pool.map(block, jobs, chunksize=4)), ensure_ascii=False))
    found = json.loads(cache.read_text())
    supply, loose = Counter(k for _, f, _ in found for k in f), Counter()
    for _, _, l in found:
        loose.update(l)
    order = sorted(supply, key=lambda k: supply[k])
    used, tasks, keys, count = set(), [], [], Counter()
    for k in [k for _ in range(QUOTA) for k in order]:
        for n, (file, f, _) in enumerate(found):
            if n not in used and k in f:
                used.add(n)
                count[k] += 1
                i = f'23-{len(tasks):03}'
                tasks.append({'id': i, 'файл': file, 'с': f[k][0], 'длина': SIZE})
                keys.append({'id': i, 'группа': k, 'ответ': f[k][1]})
                break
    (HERE / name).mkdir(exist_ok=True)
    for n, rows in (('tasks.jsonl', tasks), ('expected.jsonl', keys)):
        (HERE / name / n).write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    print('блоков', len(jobs), 'заданий', len(tasks))
    for k in sorted(supply):
        print(f'  {k}: блоков с таким ответом {supply[k]}, взято {count[k]}')
    print('  срезов без оценки:', dict(loose))


if __name__ == '__main__':
    main(Path(sys.argv[1]), sys.argv[2])
