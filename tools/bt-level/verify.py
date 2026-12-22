"""Сверка результатов по исходным свечам: python -B verify.py <папка zip> <папка результатов>.

Не использует level.py и run.py. Лонг и шорт записаны отдельно, в обычных ценах.
Проверяет вход, стоп, цель, выход, расходы, выбор контрольной свечи и масштаб его зоны.
Уровни здесь берутся из signals.csv; их условия проверяет test_level.py (RealSample).
"""
import csv, io, sys, zipfile
from datetime import datetime, timezone
from pathlib import Path

MIN = 60_000


def ms(s):
    return int(datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()) * 1000


def candles(path):
    with zipfile.ZipFile(path) as z:
        rows = csv.reader(io.StringIO(z.read(z.namelist()[0]).decode()))
        return {int(r[0]): tuple(map(float, r[1:5])) for r in rows if r[0] != 'open_time'}


def table(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def near(a, b, what):
    if abs(a - b) > 1e-7 * max(1, abs(a), abs(b)):
        raise SystemExit(f'РАСХОЖДЕНИЕ {what}: {a} и {b}')


def hits(c, long, stop, goal):
    """(стоп, цель) по диапазону свечи."""
    _, h, l, _ = c
    return (l <= stop, h >= goal) if long else (h >= stop, l <= goal)


def opened(c, long, stop, goal):
    o = c[0]
    if (o <= stop) if long else (o >= stop):
        return 'стоп', o
    if (o >= goal) if long else (o <= goal):
        return 'цель', goal


def leave(m5, m1, t, long, stop, goal):
    for n in range(72):
        c = m5[t + n * 5 * MIN]
        x = opened(c, long, stop, goal) if n else None
        if x:
            return x
        s, g = hits(c, long, stop, goal)
        if s and g:
            for i in range(5):
                q = m1.get(t + (n * 5 + i) * MIN)
                if q is None:
                    break
                x = opened(q, long, stop, goal)
                if x:
                    return x
                s, g = hits(q, long, stop, goal)
                if s:
                    return 'стоп', stop
                if g:
                    return 'цель', goal
            return 'стоп', stop
        if s:
            return 'стоп', stop
        if g:
            return 'цель', goal
    return 'срок', c[3]


def retest(m5, T, long, lo, hi):
    """Время входа Б или None. T — закрытие сигнальной свечи."""
    for n in range(12):
        _, h, l, c = m5[T + n * 5 * MIN]
        if (c < lo) if long else (c > hi):
            return None
        if l <= hi and h >= lo and ((c > hi) if long else (c < lo)):
            return T + (n + 1) * 5 * MIN


def atr_by_time(m5):
    """{закрытие M15: ATR14}, расчёт заново."""
    out, trs, prev, atr = {}, [], None, None
    for t in sorted(x for x in m5 if x % (15 * MIN) == 0):
        g = [m5[t + i * 5 * MIN] for i in range(3)]
        h, l, c = max(x[1] for x in g), min(x[2] for x in g), g[2][3]
        tr = h - l if prev is None else max(h, prev) - min(l, prev)
        trs.append(tr)
        atr = sum(trs) / 14 if len(trs) == 14 else (atr * 13 + tr) / 14 if len(trs) > 14 else None
        out[t + 15 * MIN], prev = atr, c
    return out


def control(m5, atr, T, taken, busy):
    def f(t):
        o, h, l, c = m5[t - 5 * MIN]
        a = atr.get(t - t % (15 * MIN))
        back = m5.get(t - 65 * MIN)
        return None if a is None or back is None else (a / c, c / back[3] - 1, (h - l) / c)
    me, best, hour = f(T), None, T - T % (60 * MIN)
    for d in range(14, 0, -1):
        for i in range(12):
            t = hour - d * 1440 * MIN + i * 5 * MIN
            if t - 5 * MIN not in m5 or t in taken or any(b <= t < b + 360 * MIN for b in busy) or f(t) is None:
                continue
            z = sum(abs(x - y) for x, y in zip(me, f(t)))
            if best is None or z <= best[0]:
                best = z, t
    return best


def main(src, dst):
    src, dst = Path(src), Path(dst)
    signals, rows, done, picks = table(dst / 'signals.csv'), table(dst / 'outcomes.csv'), 0, 0
    everything = table(dst / 'all_breaks.csv')
    for sym in sorted({s['symbol'] for s in signals}):
        m5, m1 = (candles(src / f'{sym}-{i}-2025-01.zip') for i in ('5m', '1m'))
        atr = atr_by_time(m5)
        taken = {ms(b['t']) for b in everything if b['symbol'] == sym}
        for s in signals:
            if s['symbol'] != sym or s['independent'] != '1':
                continue
            long, T = s['side'] == 'long', ms(s['signal_t'])
            busy = [ms(b['t']) for b in everything
                    if b['symbol'] == sym and b['side'] == s['side'] and b['independent'] == '1']
            best = control(m5, atr, T, taken, busy)
            if (best is None) != (s['control_t'] == ''):
                raise SystemExit('РАСХОЖДЕНИЕ в наличии контроля ' + s['id'])
            cases = {'signal': (T, 1.0)}
            if best:
                near(best[1], ms(s['control_t']), 'время контроля ' + s['id'])
                near(best[0], float(s['control_distance']), 'расстояние ' + s['id'])
                cases['control'] = best[1], m5[best[1] - 5 * MIN][3] / m5[T - 5 * MIN][3]
                picks += 1
            mine = [r for r in rows if r['id'] == s['id']]
            if len(mine) != 4 * len(cases):
                raise SystemExit('РАСХОЖДЕНИЕ в числе строк ' + s['id'])
            for r in mine:
                t, q = cases[r['role']]
                lo, hi, a = (float(s[k]) * q for k in ('zone_low', 'zone_high', 'atr'))
                name = f"{r['id']} {r['role']} {r['entry']} {r['exit']}"
                stop = lo - .1 * a if long else hi + .1 * a
                at = t if r['entry'] == 'A' else retest(m5, t, long, lo, hi)
                e = m5[at][0] if at else None
                ok = at is not None and (e > stop if long else e < stop)
                if ok != (r['traded'] == '1'):
                    raise SystemExit('РАСХОЖДЕНИЕ в наличии входа ' + name)
                done += 1
                if not ok:
                    near(float(r['pct']), 0, name)
                    continue
                size = .03 * e if r['exit'] == '3pct' else 2 * abs(e - stop)
                goal = e + size if long else e - size
                why, x = leave(m5, m1, at, long, stop, goal)
                k = .0007 * (e + x)
                net = (x - e if long else e - x) - k
                for a1, b1, w in ((ms(r['entry_t']), at, 'время входа'), (float(r['entry_price']), e, 'вход'),
                                  (float(r['stop']), stop, 'стоп'), (float(r['target']), goal, 'цель'),
                                  (float(r['exit_price']), x, 'выход'), (float(r['pct']), 100 * net / e, 'итог %'),
                                  (float(r['r']), net / abs(e - stop), 'итог R'),
                                  (float(r['cost_r']), k / abs(e - stop), 'расход R')):
                    near(a1, b1, f'{w} {name}')
                if why != r['reason']:
                    raise SystemExit('РАСХОЖДЕНИЕ в причине ' + name)
    print(f'OK · строк исходов {done} · контрольных свечей {picks}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
