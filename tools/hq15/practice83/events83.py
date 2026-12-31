"""python3 -B events83.py ПАПКА_ЦЕН   События и направление из trade83.js против ключа Э82 (другая программа, другой способ счёта).
Ключ читает ряд целиком от события к событию. Спорные места он помечает иначе, поэтому сверяются сами события, стороны, точки и направление сданного счёта."""
import json, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'practice82'))
import key
STEP, LIMIT = {'1d': 96, '4h': 16, '1h': 4, '15m': 1}, 9000
DUMP = """const T=require(process.argv[1]),s=JSON.parse(require('fs').readFileSync(process.argv[2])),r=T.read(T.group(s.rows,process.argv[3]).slice(0,+process.argv[4]));
console.log(JSON.stringify({events:r.events.map(e=>[e.i,e.kind,e.d,e.p]),plain:r.say.map(x=>x[2])}))"""


def bars(rows, n):
    at = next(i for i, r in enumerate(rows) if r[0] % (n * 900000) == 0)
    cut = [rows[i:i + n] for i in range(at, len(rows) - n + 1, n)]
    return [[g[0][0], g[0][1], max(r[2] for r in g), min(r[3] for r in g), g[-1][4]] for g in cut]


def one(job):
    path, tf = job
    rows = bars(json.loads(path.read_text())['rows'], STEP[tf])[:LIMIT]
    js = json.loads(subprocess.run(['node', '-e', DUMP, str(HERE / 'trade83.js'), str(path), tf, str(LIMIT)], capture_output=True, text=True, check=True).stdout)
    log = key.solve(rows, counter='нить', count='тело')['log']
    events, plain, tips, bases, sure, now, n, last, side = [], [], [], [], False, 0, 0, None, 0
    for i in range(len(rows)):
        while n < len(log) and log[n]['at'] == i:
            e = log[n]
            n += 1
            if e['kind'] == 'начало':
                bases, tips = [e['price']], []
            elif e['kind'] == 'точка хода':
                tips[-1 if e.get('moved') else len(tips):] = [e['price']]
                last, side = (e['point'], e['price']), e['side']
            elif e['kind'] == 'продолжение':
                bases.append(e['price'])
                events.append([i, 'продолжение', e['side'], e['price']])
                last = None
            else:                                               # слом: новый ход идёт от прежней точки хода или от самого дальнего края
                s = e['side']
                if last is None or side != s:
                    a = max(k for k, x in enumerate(rows[:i + 1]) if x[3 if s > 0 else 2] == bases[-1]) if bases else 0
                    base = max(r[2] for r in rows[a:i + 1]) if s > 0 else min(r[3] for r in rows[a:i + 1])
                else:
                    base = last[1]
                events.append([i, 'слом', -s, base])
                bases, tips, last = [base], [], None
            side = e['side'] if e['kind'] != 'слом' else -e['side']
            up = lambda v: len(v) > 1 and (v[-1] - v[-2]) * side > 0
            now = side if up(tips) and up(bases) else 0
            sure = sure or now != 0
        plain.append(now if sure else 0)
    return path.stem, tf, len(rows), len(events), sum(a != b for a, b in zip(events, js['events'])) + abs(len(events) - len(js['events'])), sum(a != b for a, b in zip(plain, js['plain']))


if __name__ == '__main__':
    jobs = [(p, tf) for tf in STEP for p in sorted(Path(sys.argv[1]).glob('*.json'))]
    with ProcessPoolExecutor() as pool:
        out = list(pool.map(one, jobs))
    for tf in STEP:
        part = [r for r in out if r[1] == tf]
        print(tf, 'свечей', sum(r[2] for r in part), 'событий', sum(r[3] for r in part), 'разошлось событий', sum(r[4] for r in part), 'направление на свечах', sum(r[5] for r in part))
