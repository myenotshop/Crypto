"""Сверка первых ответов с эталоном одной стороны. Это практика: зачёт не ставится, второй стороны нет."""
import json, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = lambda n: [json.loads(l) for l in (HERE / sys.argv[1] / n).read_text(encoding='utf-8').splitlines()]
key, first = rows('expected.jsonl'), {r['id']: r for r in rows(sys.argv[2] if len(sys.argv) > 2 else 'first.jsonl')}
assert len(key) == len(first) == len({k['id'] for k in key}) and all(k['id'] in first for k in key)
good, total = Counter(), Counter()
for k in key:
    q = k['id'].rsplit('-', 1)[0]
    got = first[k['id']]['ответ']
    if isinstance(got, list):
        got = [{x: g.get(x) for x in w} | {x: v for x, v in g.items() if x not in w and x in ('установлено',)} for g, w in zip(got, k['ответ'])]
    ok = got == k['ответ']
    total[q, k['группа']] += 1
    good[q, k['группа']] += ok
    if not ok:
        print('НЕ СОВПАЛО', k['id'], k['группа'], 'ожидалось', k['ответ'], 'получено', first[k['id']]['ответ'])
for q in sorted(total, key=lambda x: (float(x[0]), x[1])):
    print(f'{q[0]:>4} {q[1]}: {good[q]} из {total[q]}')
print('всего', sum(good.values()), 'из', sum(total.values()))
