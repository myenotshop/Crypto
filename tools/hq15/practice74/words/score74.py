"""Оценка первых ответов по ключу: термин, термин с причиной, вид высказывания. Ключ и ответы не меняет."""
import json, sys
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent


def rows(series, key):
    T = (H / f'{series}.tsv').read_text().splitlines()
    K = [l.split('\t') for l in Path(key).read_text().splitlines()]
    assert [t.split('\t')[0] for t in T] == [k[0] for k in K]
    return T, K


def score(series, key, method, show=False):
    T, K = rows(series, key)
    G = [json.loads(l) for l in (H / f'{series}-first{method}.jsonl').read_text().splitlines()]
    c, by = Counter(), Counter()
    for t, k, g in zip(T, K, G, strict=True):
        if k[1] == '-':
            c['без балла'] += 1
            continue
        a, why = k[1].split(' ', 1)
        got = (g['термін'], g['причина']) if isinstance(g, dict) else tuple(g)
        ok = got == (int(a), why)
        c['всего'] += 1
        c['термин'] += got[0] == int(a)
        c['с причиной'] += ok
        by[k[2], 'всего'] += 1
        by[k[2], 'верно'] += ok
        if isinstance(g, dict):
            c['вид'] += g['вид'] == k[2]
        if show and not ok:
            print(f"  {k[0]}: ключ {k[1]} [{k[2]}] · ответ {got}" + (f" [{g['вид']}]" if isinstance(g, dict) else ''))
    return c, by


if __name__ == '__main__':
    series, key = sys.argv[1:3]
    for m in ('73', '74', 'ML'):
        c, by = score(series, key, m, '-v' in sys.argv)
        print(m, dict(c), {k: f"{by[k, 'верно']}/{by[k, 'всего']}" for k in sorted({a for a, _ in by})})
