"""Чистые графики 02.3 для чтения глазами: только свечи и номера, порядок перемешан по хешу, ответы не печатаются.

python3 -B eye23.py ПАПКА_ЦЕН ИМЯ_СЕРИИ ВЫХОД   состав: 3 «класичний», 3 «боковик» из серии и 2 «імпульсний» из широкой сверки
"""
import hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'practice73'))
import movekey
from draw73 import draw
from survey import load

folder, name, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
out.mkdir(exist_ok=True)
h = lambda x: hashlib.sha256(f'глаз23/{x}'.encode()).hexdigest()
tasks = {t['id']: t for t in map(json.loads, (HERE / name / 'tasks.jsonl').read_text(encoding='utf-8').splitlines())}
keys = [json.loads(l) for l in (HERE / name / 'expected.jsonl').read_text(encoding='utf-8').splitlines()]
picked = []
for group in ('класичний', 'боковик'):
    ids = sorted((k['id'] for k in keys if k['группа'] == group), key=h)[:3]
    picked += [(tasks[i]['файл'], tasks[i]['с'], group) for i in ids]
fast = []
for path in sorted(folder.glob('*-15m-*.zip'), key=lambda p: h(p.name)):
    rows = load(path)[0]
    for end in range(159, len(rows), 40):
        w = rows[end - 159:end + 1]
        try:
            st = movekey.state(w, movekey.READINGS[0], 0, True)
        except ValueError:
            continue
        if st[0] == 'відкат' and st[2] == 'імпульсний' and st[3]:
            fast.append((path.name, w[0][0], 'імпульсний'))
            break
    if len(fast) == 2:
        break
picked = sorted(picked + fast, key=lambda x: h(f'{x[0]}/{x[1]}'))
for n, (file, t0, group) in enumerate(picked, 1):
    rows = [r for r in load(folder / file)[0] if r[0] >= t0][:160]
    draw(rows, out / f'{n}.png')
(out / 'picked.json').write_text(json.dumps(picked, ensure_ascii=False))
print('графиков', len(picked))
