"""Strict three-way audit of persisted rows. No input file is modified."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f'duplicate field {k}')
        result[k] = v
    return result


def read(paths, digest=None):
    rows = {}
    for path in paths:
        data = path.read_bytes()
        if digest:
            require(hashlib.sha256(data).hexdigest() == digest, str(path))
        for line in data.splitlines():
            row = json.loads(line, object_pairs_hook=unique)
            i = row['id']
            require(i not in rows, f'duplicate {i}')
            rows[i] = row
    return rows


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def graded(q, expected, actual):
    if q == 'график' and expected['движение'] is None:
        if not isinstance(actual, dict) or set(actual) != set(expected):
            return False
        actual = {**actual, 'движение': None}
    return canonical(expected) == canonical(actual)


def audit(current):
    tasks = read([HERE/'tasks.jsonl'], 'd037b2aa615a20d6957dc18cb861835e35c3784afd711fe0faf628cfb4fe36f8')
    answers = read([HERE/'answers.jsonl'], 'a2d6b48e2fbae29da5c524fd765d07d12a7458d21476c9002cb5a34a35513c92')
    keep = read([current], 'd7845f35012e9a783af1902cc2a8a8125f518f9f0ed4225d30a81142e54a7f63')
    require(len(tasks) == 1087 and list(tasks) == list(answers), 'coverage')
    require(len(keep) == 934 and all(canonical(tasks[i]) == canonical(t) for i,t in keep.items()), 'subset')
    roots = [HERE.parent / d for d in ('practice77/f', 'practice78/g', 'practice79/h')]
    for p in roots:
        require(hashlib.sha256((p/'expected.jsonl').read_bytes()).hexdigest() ==
                (p/'expected.sha256').read_text().split()[0], str(p))
    key = read([p/'expected.jsonl' for p in roots])
    first = read([p/'first.jsonl' for p in roots])
    require(len(key) == 1136 and key.keys() == first.keys() and tasks.keys() <= key.keys(), 'key ids')
    print('excluded before 1087', sorted(key.keys() - tasks.keys()))
    counts, masks, raw = Counter(), Counter(), Counter()
    for i, task in tasks.items():
        q, group = task['вопрос'], '934' if i in keep else '153'
        counts[group, q] += 1
        k, a, b = (rows[i]['ответ'] for rows in (key, answers, first))
        require(q == key[i].get('вопрос','02.3'), i)
        require(graded(q, k, a) and graded(q, k, b), i)
        if q == 'график' and k['движение'] is None:
            masks[group] += 1
        if canonical(a) != canonical(b):
            d = b['движение']
            x, y, z = (d['опори'][s][1] for s in ('початок','кінець','відкат'))
            n, m = 100*abs(y-z), abs(y-x)
            band = '30-45' if 30*m < n < 45*m else '>75' if n > 75*m else None
            require(m and band and a['движение'] == {'ждать':'відкат'}, i)
            raw[group, band] += 1
            print('ungraded', i, group, band, d['тип'], n, m)
    print('graded matches', sorted(counts.items()))
    print('masked', masks, 'raw differences', raw)
    require(not graded('1', {'направление':1}, {'направление':True}), 'bool')
    g = {'движение':None, 'точки':[['HH', 7, 0, 1800]]}
    require(graded('график',g,dict(g,движение={})) and
            not graded('график',g,dict(g,точки=[['HH',7,0,900]])) and
            not graded('график',g,dict(g,extra=0)), 'mask leak')
    print('controls OK')


if __name__ == '__main__':
    audit(Path(sys.argv[1]))
