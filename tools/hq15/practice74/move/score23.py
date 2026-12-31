"""Сверка первых ответов 02.3 с эталоном одной стороны. Опоры и тип считаются отдельно. Зачёт не ставится: второй стороны нет."""
import json, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent
rows = lambda n: [json.loads(l) for l in (HERE / sys.argv[1] / n).read_text(encoding='utf-8').splitlines()]
key, first = rows('expected.jsonl'), {r['id']: r['ответ'] for r in rows(next((a for a in sys.argv[2:] if a != '-v'), 'first.jsonl'))}
assert len(key) == len(first) and all(k['id'] in first for k in key)
c = Counter()
for k in key:
    want, got, g = k['ответ'], first[k['id']], k['группа']
    c[g, 'всего'] += 1
    c[g, 'целиком'] += got == want
    if 'опори' in want:
        c[g, 'опоры'] += got.get('опори') == want['опори']
        c[g, 'тип'] += got.get('тип') == want['тип']
    if got != want and '-v' in sys.argv:
        print('НЕ СОВПАЛО', k['id'], g, '· ответ другого вида' if set(got) != set(want) else '· ' + ', '.join(x for x in want if got[x] != want[x]))
for g in sorted({g for g, _ in c}):
    extra = f", опоры {c[g, 'опоры']}, тип {c[g, 'тип']}" if (g, 'опоры') in c or g in ('імпульсний', 'класичний') else ''
    print(f"{g}: целиком {c[g, 'целиком']} из {c[g, 'всего']}{extra}")
print('всего', sum(v for (g, k), v in c.items() if k == 'целиком'), 'из', sum(v for (g, k), v in c.items() if k == 'всего'))
