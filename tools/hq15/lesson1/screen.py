"""Экран на прошлых ценах.  python3 -B screen.py ПАПКА_ЦЕН   40 монет, М15 и Н1: свечи подставлены вместо Binance, метки и направление
на экране сверяются со сданным Енотом (равные края по Б9). Около минуты, нужен Playwright."""
import json, random, subprocess, sys, zipfile
from pathlib import Path
from check import HERE, exam81, load, pupil
folder, rnd = Path(sys.argv[1]), random.Random(20251)
KINDS = {('точка хода', 1): 'HH', ('точка хода', -1): 'LL', ('продолжение', 1): 'HL', ('продолжение', -1): 'LH'}


def extras(rows, log):
    """События, ложные пробои и свинги отдельным счётом, по журналу сданного Енота и shown.md."""
    events, fakes, lines = [], [], []                          # линия: имя, сторона пробоя, цена, с какой свечи, по какую
    lead = guard = None

    def close(x, at):
        if x:
            lines.append((*x, at))
    for e in log:
        k, s, at = e['kind'], e['side'], e['at']
        if k == 'начало':
            guard = ('BOS', -s, e['price'], at)
        elif k == 'точка хода':
            lead = ('CONF', s, e['price'], at)
        else:
            events.append(('BOS' if k == 'слом' else 'CONF', e['origin'], at))
            close(lead, at), close(guard, at)
            guard = ('BOS', -s, e['price'], at) if k == 'продолжение' else ('BOS', s, lead[2], at) if lead else None
            lead = None
    close(lead, len(rows) - 1), close(guard, len(rows) - 1)
    for name, s, price, a, b in lines:
        for i in range(a + 1, b + 1):
            _, o, h, l, c = rows[i]
            if (h > price if s > 0 else l < price) and not (max(o, c) > price if s > 0 else min(o, c) < price):
                fakes.append((i, name))
                break
    swings = [(i, x) for i in range(1, len(rows) - 1) for x, ok in (('H', rows[i][2] > max(rows[i - 1][2], rows[i + 1][2])), ('L', rows[i][3] < min(rows[i - 1][3], rows[i + 1][3]))) if ok]
    return events, sorted(fakes), swings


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
        e = pupil.Pupil()
        for r in rows[:n]:
            e.add(r)
        log = [k for i, k in enumerate(e.log) if not (k['kind'] == 'точка хода' and i + 1 < len(e.log) and e.log[i + 1]['kind'] == 'точка хода')]
        marks = sorted(((x[1], KINDS[k['kind'], k['side']]) for k in log if (k['kind'], k['side']) in KINDS and (x := (0, None if k['point'] is None else k['point'])) and x[1] is not None))
        equal = [k for k in log if k['kind'] in ('точка хода', 'продолжение') and k['point'] is None]
        ev, fk, sw = extras(rows[:n], e.log)
        want.append(dict(n=n, events=[f'{x}:{raw[a][0]}:{raw[b][0]}' for x, a, b in ev], fakes=sorted(f'{x}:{raw[i][0]}' for i, x in fk), swings=sorted(f'{x}:{raw[i][0]}' for i, x in sw), marks=[f'{t}:{raw[i][0]}' for i, t in marks], equal=len(equal), direction=e.direction() if e.sure else 0))
    jobs.append(dict(coin=coin, tf=tf, raw=[[int(r[0]), *r[1:6], int(r[6]), *r[7:]] for r in raw], want=want))
out = subprocess.run(['node', str(HERE / 'screen.cjs')], input=json.dumps(jobs), capture_output=True, text=True, cwd=HERE)
print(out.stdout + out.stderr[-2000:])
sys.exit(out.returncode)
