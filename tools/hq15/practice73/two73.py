"""Вопрос 12: M15 и H1 с одним моментом отсечки. Эталон часа берётся из отдельных часовых файлов биржи.

python3 -B two73.py ПАПКА plan    закрепить задания и эталон
python3 -B two73.py ПАПКА run     один прогон ученика и сверка
"""
import json, shutil, sys, tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import agree
from run73 import ask
from survey import load

HERE = Path(__file__).resolve().parent / 'v12'
LEN = 720                                                  # M15, 180 часов


def verdict(rows, shifts):
    got = [agree.view(rows, r, 0, f) for r in agree.READINGS for f in shifts]
    d = {g['1'] if g['side'] is not None else 0 for g in got}
    return d.pop() if len(d) == 1 else None                # 0: ни одно прочтение не установило направления


def one(job):
    path, a, extra = job
    rows = load(path)[0][a:a + LEN - extra]                # отсечка внутри часа
    end = rows[-1][0] + 900
    big = [r for r in load(Path(str(path).replace('-15m-', '-1h-')))[0] if rows[0][0] <= r[0] and r[0] + 3600 <= end]
    small = verdict(rows, (0, 200, 400)), verdict(big, (0, 10, 20))
    if None in small:
        return None
    show = lambda d: {'направление': d} if d else {'ждать': 'направление'}
    return {'файл': path.name, 'с': rows[0][0], 'длина': len(rows)}, {'периоды': {'15m': show(small[0]), '1h': show(small[1])}, 'старший': show(small[1])}


def main(folder, mode):
    if mode == 'plan':
        jobs = [(p, a, 1 + (a // LEN) % 3) for p in sorted(folder.glob('*-15m-*.zip')) for a in range(0, len(load(p)[0]) - LEN, LEN)]
        with ProcessPoolExecutor() as pool:
            found = [x for x in pool.map(one, jobs) if x]
        HERE.mkdir(exist_ok=True)
        for n, k in (('tasks', 0), ('expected', 1)):
            (HERE / f'{n}.jsonl').write_text(''.join(json.dumps({'id': f'12-{i:03}'} | ({'ответ': x[k]} if k else x[k]), ensure_ascii=False, sort_keys=True) + '\n' for i, x in enumerate(found)))
        print('окон', len(jobs), 'бесспорных', len(found), Counter((str(x[1]['периоды']['15m']), str(x[1]['старший'])) for x in found))
        return
    load_rows = lambda n: [json.loads(l) for l in (HERE / n).read_text().splitlines()]
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for n in ('ask.py', 'pupil.py'):
            shutil.copy(HERE.parent / n, tmp)
        for t in load_rows('tasks.jsonl'):
            rows = [r for r in load(folder / t['файл'])[0] if r[0] >= t['с']][:t['длина']]
            out.append({'id': t['id'], 'ответ': ask(Path(tmp), {'вопрос': '12', 'ряды': {'15m': rows}})})
    with (HERE / 'first.jsonl').open('x') as f:
        f.writelines(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in out)
    bad = [(k, g) for k, g in zip(load_rows('expected.jsonl'), out) if k != g]
    print('совпало', len(out) - len(bad), 'из', len(out), *bad[:3])


if __name__ == '__main__':
    main(Path(sys.argv[1]), sys.argv[2])
