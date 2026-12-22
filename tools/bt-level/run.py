"""BT-LEVEL-01. Прогон пилота: python -B run.py <папка со zip Binance> <папка результатов>.

Сети нет. Файл M5 обязателен, M1 нужен только для порядка касаний. Период и правила заданы протоколом, параметров подбора здесь нет.
"""
import csv, hashlib, io, json, platform, sys, zipfile
from datetime import datetime, timezone
from math import sqrt
from statistics import median
from pathlib import Path

import level as L

PAIRS, MONTH = ('BTCUSDT', 'ETHUSDT'), '2025-01'
FROM = int(datetime(2025, 1, 17, tzinfo=timezone.utc).timestamp() * 1000)
TO = int(datetime(2025, 1, 31, tzinfo=timezone.utc).timestamp() * 1000)
VARIANTS = [(e, x) for e in 'AB' for x in ('3pct', '2R')]


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if ms else ''


def num(x):
    return '' if x is None else format(x, '.14g')


def load(path, step):
    """Zip Binance -> свечи. Проверяет close_time и сам ряд."""
    raw = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        text = z.read(z.namelist()[0]).decode()
    bars = []
    for row in csv.reader(io.StringIO(text)):
        if row[0] == 'open_time':
            continue
        if int(row[6]) != int(row[0]) + step - 1:
            raise L.DataError('close_time не соответствует шагу ' + row[0])
        bars.append(L.Bar(int(row[0]), *(float(x) for x in row[1:6])))
    L.check(bars, step)
    return bars, dict(file=path.name, sha256=hashlib.sha256(raw).hexdigest(), rows=len(bars),
                      first=iso(bars[0].t), last=iso(bars[-1].t))


def compare_m1(m5, m1):
    """Времена M5, где OHLC не совпал с агрегатом пяти M1."""
    by, bad = {b.t: b for b in m1}, []
    for b in m5:
        g = [by.get(b.t + i * L.M1) for i in range(5)]
        if None in g or (g[0].o, max(x.h for x in g), min(x.l for x in g), g[4].c) != (b.o, b.h, b.l, b.c):
            bad.append(iso(b.t))
    return bad


def study(symbol, m5, m1, start=FROM, stop=TO):
    """Оба направления одной монеты. Возвращает (сигналы, исходы, счётчики, все пробои месяца)."""
    signals, results, counts, breaks = [], [], {}, []
    sides = {}
    for side, d in (('long', 1), ('short', -1)):
        bars = m5 if d > 0 else L.mirror(m5)
        minutes = {b.t: b for b in (m1 if d > 0 else L.mirror(m1))}
        sides[side] = (d, bars, minutes, L.scan(bars))
    any_break = {s.t for *_, sc in sides.values() for s in sc.signals}
    for side, (d, bars, minutes, sc) in sides.items():
        def minutes_of(t, minutes=minutes):
            g = [minutes.get(t + i * L.M1) for i in range(5)]
            return None if None in g else g
        feat = L.features(bars)
        events = [s.t for s in sc.signals if s.independent]
        breaks += [dict(symbol=symbol, side=side, t=iso(s.t), independent=int(s.independent)) for s in sc.signals]
        inside = [s for s in sc.signals if start <= s.t < stop]
        counts[side] = dict(sc.counts, signals_all=len(sc.signals), signals_pilot=len(inside),
                            independent_pilot=sum(s.independent for s in inside))
        for n, s in enumerate(inside):
            z, sid = s.zone, f'{symbol}-{side}-{iso(s.t)[:16]}-{n}'
            row = dict(id=sid, symbol=symbol, side=side, signal_t=iso(s.t), independent=int(s.independent),
                       parent_t='' if s.independent else iso(s.parent),
                       pivot1_open=iso(z.p_open), pivot1_known=iso(z.p_known), pivot2_open=iso(z.q_open),
                       zone_active=iso(z.active_at), touches=z.touches, level=num(d * z.price), atr=num(z.a),
                       zone_low=num(min(d * z.lo, d * z.hi)), zone_high=num(max(d * z.lo, d * z.hi)),
                       signal_close=num(d * bars[s.k].c), volume_ratio=num(L.volume_ratio(bars, s.k)),
                       control_t='', control_distance='')
            signals.append(row)
            if not s.independent:
                continue
            cases = [('signal', s.k, z.lo, z.hi, z.a)]
            ctl = L.pick_control(bars, feat, s, any_break, events)
            if ctl:
                q = bars[ctl[1]].c / bars[s.k].c
                row.update(control_t=iso(ctl[2]), control_distance=num(ctl[0]))
                # для шорта цены отрицательны, отношение положительно — порядок границ сохраняется
                cases.append(('control', ctl[1], z.lo * q, z.hi * q, z.a * q))
            for role, k, lo, hi, a in cases:
                for (e, x), (tr, status) in L.outcomes(bars, k, lo, hi, a, minutes_of).items():
                    r = dict(id=sid, symbol=symbol, side=side, day=iso(s.t)[:10], role=role, entry=e, exit=x,
                             paired=int(bool(ctl)), status=status, traded=int(bool(tr)))
                    if tr:
                        r.update(entry_t=iso(tr.entry_t), entry_price=num(d * tr.entry), stop=num(d * tr.stop),
                                 target=num(d * tr.target), exit_t=iso(tr.exit_t), exit_price=num(d * tr.exit),
                                 reason=tr.reason, flag=tr.flag, cost=num(tr.cost), cost_r=num(tr.cost_r),
                                 risk_pct=num(100 * (tr.entry - tr.stop) / abs(tr.entry)))
                    r.update(pct=num(tr.pct if tr else 0.0), r=num(tr.r if tr else 0.0))
                    results.append(r)
    return signals, results, counts, breaks


def mean_day(values):
    """Среднее и его ошибка с группировкой по дням: [(день, значение)]. Ошибка None при одном дне."""
    n = len(values)
    if not n:
        return None, None, 0
    m, days = sum(v for _, v in values) / n, {}
    for d, v in values:
        days[d] = days.get(d, 0.0) + v - m
    g = len(days)
    return m, (sqrt(g / (g - 1) * sum(x * x for x in days.values())) / n if g > 1 else None), g


def summarise(results):
    """Сводка по вариантам: на сигнал, на сделку, разница с контролем и А минус Б."""
    out = []
    key = lambda r: (r['id'], r['role'], r['entry'], r['exit'])
    at = {key(r): r for r in results}
    scopes = [('all', 'all')] + [(s, d) for s in PAIRS for d in ('long', 'short')]
    for sym, side in scopes:
        for e, x in VARIANTS:
            rows = [r for r in results if r['role'] == 'signal' and r['entry'] == e and r['exit'] == x
                    and sym in ('all', r['symbol']) and side in ('all', r['side'])]
            traded = [r for r in rows if r['traded']]
            pair = [(r, at[r['id'], 'control', e, x]) for r in rows if r['paired']]
            line = dict(symbol=sym, side=side, entry=e, exit=x, signals=len(rows), trades=len(traded),
                        entry_share=num(len(traded) / len(rows) if rows else None), paired=len(pair),
                        control_trades=sum(c['traded'] for _, c in pair))
            for unit in ('pct', 'r'):
                f = lambda r: float(r[unit])
                a = mean_day([(r['day'], f(r)) for r in rows])
                b = mean_day([(r['day'], f(r)) for r in traded])
                c = mean_day([(r['day'], f(q)) for r, q in pair])
                g = mean_day([(r['day'], f(r) - f(q)) for r, q in pair])
                line.update({f'{unit}_per_signal': num(a[0]), f'{unit}_per_signal_se': num(a[1]),
                             f'{unit}_per_trade': num(b[0]), f'{unit}_per_trade_se': num(b[1]),
                             f'{unit}_control_per_signal': num(c[0]),
                             f'{unit}_minus_control': num(g[0]), f'{unit}_minus_control_se': num(g[1])})
                if e == 'A':
                    h = mean_day([(r['day'], f(r) - f(at[r['id'], 'signal', 'B', x])) for r in rows])
                    line.update({f'{unit}_a_minus_b': num(h[0]), f'{unit}_a_minus_b_se': num(h[1])})
            cost = [float(r['cost_r']) for r in traded]
            risk = [float(r['risk_pct']) for r in traded]
            line.update(days=len({r['day'] for r in rows}), cost_r_mean=num(sum(cost) / len(cost) if cost else None),
                        risk_pct_median=num(median(risk) if risk else None),
                        m1_used=sum(r['flag'] == 'm1' for r in traded),
                        m1_unclear=sum(r['flag'] in ('m1_нет', 'm1_неясно') for r in traded),
                        **{f'exit_{k}': sum(r['reason'] == v for r in traded)
                           for k, v in (('stop', 'стоп'), ('target', 'цель'), ('time', 'срок'))})
            out.append(line)
    return out


def daily(results):
    acc = {}
    for r in results:
        a = acc.setdefault((r['day'], r['symbol'], r['side'], r['role'], r['entry'], r['exit']), [0, 0, 0.0, 0.0])
        a[0] += 1
        a[1] += r['traded']
        a[2] += float(r['pct'])
        a[3] += float(r['r'])
    names = ('day', 'symbol', 'side', 'role', 'entry', 'exit')
    return [dict(zip(names, k), signals=v[0], trades=v[1], pct_sum=num(v[2]), r_sum=num(v[3]))
            for k, v in sorted(acc.items())]


def save(path, rows):
    names = list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, names, delimiter=';', lineterminator='\n', restval='')
        w.writeheader()
        w.writerows(rows)


def main(src, dst):
    src, dst = Path(src), Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    signals, results, breaks = [], [], []
    info = dict(protocol='BT-LEVEL-01 v1', python=platform.python_version(), signals_from=iso(FROM),
                signals_to_exclusive=iso(TO), source='https://data.binance.vision/data/futures/um/monthly/klines/',
                code={p: hashlib.sha256(Path(__file__).with_name(p).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
                      for p in ('level.py', 'run.py')}, files=[], pairs={})
    for sym in PAIRS:
        if not (src / f'{sym}-5m-{MONTH}.zip').exists():
            info['pairs'][sym] = 'нет файлов, пропущена'
            continue
        try:
            m5, a = load(src / f'{sym}-5m-{MONTH}.zip', L.M5)
            minute = src / f'{sym}-1m-{MONTH}.zip'
            m1, f1 = load(minute, L.M1) if minute.exists() else ([], None)     # без M1 — стоп первым и флаг
            info['files'] += [a] + ([f1] if f1 else [])
            s, r, c, b = study(sym, m5, m1)
        except L.DataError as err:
            info['pairs'][sym] = f'остановлена: {err}'
            print(sym, info['pairs'][sym])
            continue
        signals += s
        results += r
        breaks += b
        info['pairs'][sym] = dict(c, m5_not_equal_m1=compare_m1(m5, m1) if m1 else 'M1 нет')
    for name, rows in (('signals.csv', signals), ('outcomes.csv', results), ('daily.csv', daily(results)),
                       ('summary.csv', summarise(results)), ('all_breaks.csv', breaks)):
        save(dst / name, rows)
    (dst / 'manifest.json').write_text(json.dumps(info, ensure_ascii=False, indent=1) + '\n', encoding='utf-8',
                                       newline='\n')
    print(json.dumps(info['pairs'], ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
