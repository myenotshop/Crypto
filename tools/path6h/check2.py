"""SCR-005: второй независимый расчёт. Из path6h.py ничего не берёт, пишет по PROTOCOL.md заново.

Вход: по каждой монете {время открытия мс: (open, high, low, close, оборот) строками}.
Другой способ счёта: Decimal, скользящая сумма суток, полный перебор пути, две очереди с приоритетом для движений.
"""
from decimal import Context, Decimal, Inexact, InvalidOperation, localcontext
from fractions import Fraction as F
from statistics import median
from heapq import heappush, heappop, heapify

M = 60000
EXACT = Context(prec=80, traps=[Inexact, InvalidOperation])


def parse(row):
    try:
        o, h, l, c, q = (Decimal(x) for x in row)
    except InvalidOperation:
        return 'bad'
    ok = (all(x.is_finite() for x in (o, h, l, c, q)) and min(o, h, l, c) > 0
          and h == max(o, h, l, c) and l == min(o, h, l, c) and q >= 0)
    return (o, h, l, c, q) if ok else 'bad'


def label(rows, T, day_sum, day_ok):
    hour = [rows.get(T - k * M) for k in range(65, 0, -1)]
    if None in hour:
        return 'gap', None
    if 'bad' in hour:
        return 'invalid', None
    volumes = [sum(r[4] for r in hour[i:i + 5]) for i in range(0, 65, 5)]
    usual = median(volumes[:12])
    if usual == 0:
        return 'invalid', None
    last = hour[60:]
    size = F(max(r[1] for r in last) - min(r[2] for r in last)) / F(last[0][0]) * 100
    if not day_ok:
        return 'unknown_24h', size
    for failed, name in ((day_sum < 10_000_000, 'low_24h'), (volumes[12] < 100_000, 'low_5m'),
                         (volumes[12] < 2 * usual, 'normal_volume'), (size < 1, 'narrow_range')):
        if failed:
            return name, size
    return 'active', size


def labels(rows, start, end):
    """Статусы всех границ; сумма суток ведётся добавлением и вычитанием минут."""
    out, total, usable = {}, Decimal(0), 0

    def step(t, sign):
        nonlocal total, usable
        r = rows.get(t)
        if r not in (None, 'bad'):
            total += sign * r[4]
            usable += sign

    for k in range(1440, 0, -1):
        step(start - k * M, 1)
    for t in range(start, end, M):
        if t % (5 * M) == 0:
            out[t] = label(rows, t, total, usable == 1440)
        step(t, 1)
        step(t - 1440 * M, -1)
    return out


def trade(path, long, stop, fee):
    entry = F(path[0][0])
    goal, exit_ = (entry * F(103, 100), entry * (1 - F(stop) / 100)) if long else \
                  (entry * F(97, 100), entry * (1 + F(stop) / 100))
    goals = [i for i, r in enumerate(path) if (r[1] >= goal if long else r[2] <= goal)]
    stops = [i for i, r in enumerate(path) if (r[2] <= exit_ if long else r[1] >= exit_)]

    def money(price):
        gross = price - entry if long else entry - price
        return (gross - F(fee) / 100 * (price + entry)) / entry * 100

    never = len(path)
    g, s = min(goals, default=never), min(stops, default=never)
    if g == s == never:
        r = money(F(path[-1][3]))
        return 'none', None, r, r
    if g < s:
        return 'target', g + 1, money(goal), money(goal)
    opened = F(path[s][0])
    fill = (opened if opened < exit_ else exit_) if long else (opened if opened > exit_ else exit_)
    if g == s:
        return 'unclear', s + 1, None, money(fill)
    return 'stop', s + 1, money(fill), money(fill)


def path_of(rows, T, stop, fee):
    path = [rows.get(T + k * M) for k in range(1, 361)]
    if None in path or 'bad' in path:
        return None
    entry = F(path[0][0])
    ups = [(F(r[1]) / entry - 1) * 100 for r in path]
    downs = [(1 - F(r[2]) / entry) * 100 for r in path]
    return dict(up=max(ups), up_minute=ups.index(max(ups)) + 1,
                down=max(downs), down_minute=downs.index(max(downs)) + 1,
                up3=next((i for i, x in enumerate(ups, 1) if x >= 3), None),
                down3=next((i for i, x in enumerate(downs, 1) if x >= 3), None),
                touched=max(ups + downs) >= 3,
                long=trade(path, True, stop, fee), short=trade(path, False, stop, fee))


def moves_of(rows, start, end):
    """Полный перебор: для каждой минуты заново просматриваются до 360 предыдущих."""
    out, floor = [], start
    for m in range(start, end, M):
        r = rows.get(m)
        if r in (None, 'bad'):
            floor = m + M
            continue
        prev = [(t, rows[t]) for t in range(max(floor, m - 360 * M), m, M)]
        if not prev:
            continue
        low, high = min(p[2] for _, p in prev), max(p[1] for _, p in prev)
        s_low = max(t for t, p in prev if p[2] == low)
        s_high = max(t for t, p in prev if p[1] == high)
        up, down = F(r[1]) / F(low) >= F(103, 100), F(r[2]) / F(high) <= F(97, 100)
        if up or down:
            out.append((min(s_low, s_high), m, 'unclear') if up and down else
                       (s_low, m, 'up') if up else (s_high, m, 'down'))
            floor = m + M
    return out


def moves_heap(rows, start, end):
    """Independent second implementation. Heaps favour latest extreme on ties."""
    low, high, moves = [], [], []
    for t in range(start, end, M):
        candle = rows.get(t)
        if candle in (None, 'bad'):
            low.clear()
            high.clear()
            continue
        cutoff = t - 360*M
        for pool in (low,high):
            while pool and -pool[0][1] < cutoff:
                heappop(pool)
            if len(pool) >= 720:
                pool[:] = [x for x in pool if -x[1] >= cutoff]
                heapify(pool)
        up = bool(low) and candle[1]*100 >= low[0][0]*103
        down = bool(high) and candle[2]*100 <= -high[0][0]*97
        if up or down:
            if up and down:
                moves.append((min(-low[0][1],-high[0][1]),t,'unclear'))
            elif up:
                moves.append((-low[0][1],t,'up'))
            else:
                moves.append((-high[0][1],t,'down'))
            low.clear()
            high.clear()
        else:
            heappush(low,(candle[2],-t))
            heappush(high,(-candle[1],-t))
    return moves


def classify(labels_at, start, s, m):
    """Use categorical day-volume evidence, independently of first implementation."""
    step = 5*M
    label = labels_at[s-s%step][0]
    if label == 'low_24h':
        return 'low_24h',None
    # An invalid zero median does not imply low or missing day volume.
    if label in ('gap','unknown_24h'):
        return 'unknown_24h',None

    def signal(a,b):
        values = [labels_at.get(t,(None,))[0] for t in range(a+(-a)%step,b+1,step)]
        if set(values).intersection(('active','narrow_range')):
            return True
        if set(values).intersection((None,'gap','invalid','unknown_24h')):
            return None
        return False

    earlier = signal(s-60*M,s)
    prior = signal(s-1500*M,s-1440*M) if s-1500*M>=start else None
    if earlier is None:
        return 'unknown',prior
    if earlier:
        return 'before',prior
    now = signal(s+1,m-M)
    return ('unknown' if now is None else ('during' if now else 'none')),prior


def classify_checked(rows,labels_at,start,s,m):
    step = 5*M
    bound = s - s%step
    if labels_at[bound][0]=='invalid':
        previous = [rows.get(t) for t in range(bound-1440*M,bound,M)]
        if 'bad' in previous or None in previous:
            return 'unknown_24h',None
        if sum(v[4] for v in previous)<10000000:
            return 'low_24h',None
    return classify(labels_at,start,s,m)


def recompute(symbols, rows_of, start, end, stop, fee, with_moves=True):
    """rows_of(монета) -> {время: строки}. В памяти одновременно свечи только одной монеты."""
    def load(s):
        return {t: parse(r) for t, r in rows_of(s).items()}

    with localcontext(EXACT):
        tally, rivals_at, events, moves = {}, {}, [], {}
        classes = {}
        for s in sorted(symbols):
            rows = load(s)
            free = start
            labels_at = labels(rows, start, end)
            for T, (name, size) in labels_at.items():
                tally[name] = tally.get(name, 0) + 1
                if name == 'normal_volume':
                    rivals_at.setdefault(T, []).append((s, size))
                elif name in ('active', 'narrow_range') and T >= free:
                    free = T + 6 * 60 * M
                    events.append((T, s, name, size))
            if with_moves:
                moves[s] = moves_heap(rows, start, end)
                for a, b, direction in moves[s]:
                    classes[s,a,b,direction] = classify_checked(rows, labels_at, start, a, b)
        chosen, jobs = {}, {}
        for T, s, name, size in events:
            rank = sorted((abs(z - size), other) for other, z in rivals_at.get(T, ())
                          if name == 'active' or abs(z - size) <= F(1, 10))
            chosen[T, s] = [other for _, other in rank[:5]]
            for x in (s, *chosen[T, s]):
                jobs.setdefault(x, set()).add(T)
        paths = {}
        for s, times in jobs.items():
            rows = load(s)
            paths.update({(T, s): path_of(rows, T, stop, fee) for T in times})
        out = {}
        for T, s, name, _ in events:
            own = paths[T, s]
            known = [p for p in (paths[T, o] for o in chosen[T, s]) if p]
            diff = None
            if own and known:
                diff = F(int(own['touched'])) - F(len([p for p in known if p['touched']]), len(known))
            hits = [None if paths[T, o] is None else paths[T, o]['touched'] for o in chosen[T, s]]
            out[T, s] = dict(status=name, controls=chosen[T, s], path=own, diff=diff,
                             control_hits=hits,controls_known=len(known))
        diffs = [e['diff'] for e in out.values() if e['status'] == 'narrow_range' and e['diff'] is not None]
        return dict(events=out, tally=tally, moves=moves if with_moves else None, classes=classes,
                    mean=sum(diffs) / len(diffs) if diffs else None)


def compare(result, second):
    """Список расхождений двух расчётов; пустой, если совпало всё."""
    bad = []
    first = {(e['T'], e['symbol']): e for e in result['events']}
    if set(first) != set(second['events']):
        bad.append(('набор событий', sorted(set(first) ^ set(second['events']))))
    for key in sorted(set(first) & set(second['events'])):
        a, b = first[key], second['events'][key]
        for f in ('status', 'controls', 'diff', 'control_hits', 'controls_known'):
            if a[f] != b[f]:
                bad.append((key, f, a[f], b[f]))
        if (a['path'] is None) != (b['path'] is None):
            bad.append((key, 'path'))
        elif a['path']:
            for f, y in b['path'].items():
                x = a['path'][f]
                if f in ('long', 'short'):
                    x = tuple(x[k] for k in ('first', 'minute', 'net', 'worst'))
                if x != y:
                    bad.append((key, f, x, y))
    if second['tally'] != result['counts']:
        bad.append(('статусы', result['counts'], second['tally']))
    mean = result['groups']['narrow_range'].get('diff')
    if (mean is None) != (second['mean'] is None) or mean is not None and mean != float(second['mean']):
        bad.append(('главная метрика', mean, second['mean']))
    if second['moves'] is not None:
        a = sorted((m['symbol'], m['start'], m['done'], m['way']) for m in result['moves'])
        b = sorted((s, *x) for s, v in second['moves'].items() for x in v)
        if a != b:
            bad.append(('движения', len(a), len(b), sorted(set(a)^set(b))[:3]))
        else:
            for x in result['moves']:
                key = tuple(x[k] for k in ('symbol','start','done','way'))
                if (x['group'],x['background']) != second['classes'][key]:
                    bad.append(('группа движения', key))
    return bad
