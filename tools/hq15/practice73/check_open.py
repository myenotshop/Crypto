"""Открытая сверка ученика с эталоном на случайных рядах и на рядах school54. Не зачёт."""
import json, random, sys
from collections import Counter
from pathlib import Path
import key, pupil

HERE = Path(__file__).resolve().parent


def walk(seed, n=120):
    r, p, out = random.Random(seed), 5000, []
    drift = 0
    for i in range(n):
        if i % 11 == 0:
            drift = r.choice((-9, -5, 0, 5, 9))
        o = p + r.choice((0, 0, 0, -1, 1, 2))
        c = o + drift + r.randint(-14, 14)
        h, l = max(o, c) + r.randint(0, 6), min(o, c) - r.randint(0, 6)
        out.append([i, o, h, l, c])
        p = c
    return out


def flip(rows):
    return [[t, 20000 - o, 20000 - l, 20000 - h, 20000 - c] for t, o, h, l, c in rows]


def mirror(a):
    out = json.loads(json.dumps(a))
    def fix(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ('price', 'line') and v is not None:
                    x[k] = 20000 - v
                elif k in ('side', 'direction'):
                    x[k] = -v
                elif k in ('begin', 'end', 'pull'):
                    x[k] = [v[0], 20000 - v[1]]
                else:
                    fix(v)
        elif isinstance(x, list):
            for v in x:
                fix(v)
    fix(out)
    return out


def main(count):
    kinds, bad = Counter(), 0
    for seed in range(count):
        rows = walk(seed)
        for data in (rows, flip(rows)):
            p = pupil.Pupil()
            old = 0
            for i, bar in enumerate(data):
                p.add(bar)
                if i % 7 and i != len(data) - 1:
                    continue
                a = json.loads(json.dumps(p.answer(max(0, i - 10))))
                b = json.loads(json.dumps(key.solve(data[:i + 1], max(0, i - 10))))
                if a != b:
                    bad += 1
                    if bad < 4:
                        print('РАЗНИЦА', seed, i, {k: (a[k], b[k]) for k in a if a[k] != b[k]})
                assert a['log'][:old] == p.log[:old]
                old = len(a['log'])
            for x in p.log:
                kinds[x['kind'], x['clear']] += 1
        assert mirror(pupil.read(rows, 100)) == json.loads(json.dumps(pupil.read(flip(rows), 100))), 'зеркало'
    print('рядов', 2 * count, 'расхождений', bad, dict(kinds))


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 150)
