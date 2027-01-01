"""Направления всех ветвей на каждой свече: новый счёт экрана против кода ученика.
python3 -B branches.py ПАПКА_hold.py ПАПКА_practice80 ПАПКА_ЦЕН ОТВЕТЫ.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
import forks

def one(job):
    t, screen = job
    rows = forks.candles(forks.PRICES, t)
    bad = []
    for n in range(5, len(rows) + 1):
        # В разборе ученика 'ждать' и ещё не сложившееся направление это 0.
        got = sorted({a.get('направление', 0) for _, a in forks.branches({'вопрос': '1'}, rows[:n], True)})
        if ','.join(map(str, got)) != screen[n - 1]:
            bad.append((n, got, screen[n - 1]))
    return t['id'], len(rows), bad

if __name__ == '__main__':
    said = dict(json.load(open(sys.argv[4])))
    tasks = [json.loads(l) for p in sorted((forks.E / 'practice82/e').glob('*/second.jsonl')) for l in p.read_text().splitlines()]
    B3 = {'Э79-004', 'Э78-176', 'Э78-490', 'Э79-025', 'Э79-034', 'Э79-077', 'Э78-363', 'Э77-221', 'Э78-273', 'Э77-313', 'Э79-193'}
    pick = [t for t in tasks if t['id'] in B3] + [t for t in tasks if t['свечей'] <= 250][::40]
    with ProcessPoolExecutor() as pool:
        got = list(pool.map(one, [(t, said[t['id']]) for t in pick]))
    print('рядов', len(got), 'свечей', sum(n for _, n, _ in got), 'расхождений', sum(len(b) for *_, b in got))
    print([(i, b[:3]) for i, _, b in got if b][:8])
