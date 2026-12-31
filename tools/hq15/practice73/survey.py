"""Почему места становятся спорными и сколько бесспорных шагов есть, если исходная структура задана. Ученик не участвует."""
import sys, zipfile
from collections import Counter
from decimal import Decimal
from pathlib import Path
import key


def load(path):
    with zipfile.ZipFile(path) as z:
        rows = [l.split(',')[:5] for l in z.read(z.namelist()[0]).decode().split('\n')[1:] if l]
    step = max(len(p.partition('.')[2]) for r in rows for p in r[1:])
    k = Decimal(10) ** step
    out = [[int(r[0]) // 1000] + [int(Decimal(p) * k) for p in r[1:]] for r in rows]
    gap = out[1][0] - out[0][0]
    assert all(b[0] - a[0] == gap for a, b in zip(out, out[1:]))
    return out, step


if __name__ == '__main__':
    for tf in sys.argv[2:] or ('15m',):
        own, why, chain = Counter(), Counter(), Counter()
        for path in sorted(Path(sys.argv[1]).glob(f'*-{tf}-*.zip')):
            rows, _ = load(path)
            for a in range(0, len(rows) - 240, 240):
                for e in key.solve(rows[a:a + 240], reasons=True)['log']:
                    if not e['sure']:
                        continue
                    own[e['kind'], 'шаг ясен' if not e['why'] else 'шаг спорный'] += 1
                    chain[e['kind'], 'вся цепочка ясна' if e['clear'] else 'цепочка спорная'] += 1
                    for w in e['why'] + e.get('next', []):
                        why[e['kind'], w] += 1
        print('==', tf)
        for c in (own, chain, why):
            print('  ', '; '.join(f'{" / ".join(k)}: {v}' for k, v in sorted(c.items())))
