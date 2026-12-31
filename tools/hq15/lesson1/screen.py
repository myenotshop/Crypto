"""Экран на прошлых ценах.  python3 -B screen.py ПАПКА_ЦЕН   40 монет, М15 и Н1: свечи подставлены вместо Binance, метки и направление
на экране сверяются со сданным Енотом (равные края по Б9). Около минуты, нужен Playwright."""
import json, random, subprocess, sys, zipfile
from pathlib import Path
from check import Fixed, HERE, exam81, load
folder, rnd = Path(sys.argv[1]), random.Random(20251)
KINDS = {('точка хода', 1): 'HH', ('точка хода', -1): 'LL', ('продолжение', 1): 'HL', ('продолжение', -1): 'LH'}
jobs, seen = [], set()
files = sorted(folder.glob('*.zip'))
rnd.shuffle(files)
for p in files:
    coin, tf = p.name.split('-')[:2]
    if (coin, tf) in seen or sum(t == tf for _, t in seen) >= 40 or not coin.isascii():
        continue
    try:
        rows = load(p)[0]
    except AssertionError:
        continue
    if len(rows) < 640 or not exam81.series79.alive(rows):
        continue
    seen.add((coin, tf))
    with zipfile.ZipFile(p) as z:
        raw = [l.split(',')[:12] for l in z.read(z.namelist()[0]).decode().split('\n')[1:] if l]
    raw, rows = raw[-1000:], rows[-1000:]
    cuts, want = sorted(rnd.sample(range(60, len(rows) - 1), 4)) + [len(rows) - 1], []
    for n in cuts:                                             # последняя свеча ряда для экрана ещё не закрыта
        e = Fixed()
        for r in rows[:n]:
            e.add(r)
        marks = sorted(((x[1], KINDS[k['kind'], k['side']]) for k in e.log if (k['kind'], k['side']) in KINDS and (x := (0, None if k['point'] is None else k['point'])) and x[1] is not None))
        equal = [k for k in e.log if k['kind'] in ('точка хода', 'продолжение') and k['point'] is None]
        want.append(dict(n=n, marks=[f'{t}:{raw[i][0]}' for i, t in marks], equal=len(equal), direction=e.direction() if e.sure else 0))
    jobs.append(dict(coin=coin, tf=tf, raw=[[int(r[0]), *r[1:6], int(r[6]), *r[7:]] for r in raw], want=want))
out = subprocess.run(['node', str(HERE / 'screen.cjs')], input=json.dumps(jobs), capture_output=True, text=True, cwd=HERE)
print(out.stdout + out.stderr[-2000:])
sys.exit(out.returncode)
