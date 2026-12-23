"""SCR-005: отбор, контроль и путь за 6 часов. Правила в PROTOCOL.md.

Цены и обороты хранятся целыми числами (десятичная запись x 10^18), сравнения с порогами точные.
Сети и файлов здесь нет. Все времена: мс UTC, момент открытия минуты.
"""
from collections import Counter, defaultdict, deque
from bisect import bisect_left
from fractions import Fraction
from math import lcm
import random
import re

MIN = 60_000
M5 = 5 * MIN
DAY = 1440 * MIN
HORIZON = 360
REPEAT = HORIZON * MIN
DIGITS = 18
UNIT = 10 ** DIGITS

MIN24 = 10_000_000 * UNIT       # USDT, >=
MIN5 = 100_000 * UNIT           # USDT, >=
RATIO = 2                       # раз к медиане 12 блоков, >=
RANGE_PCT = 1                   # %, >=
MOVE = 3                        # %, >=
MATCH_PP = Fraction(1, 10)      # п.п. размаха, <=
MAX_CONTROLS = 5
LEAD = 60 * MIN
RESAMPLES, SEED = 5000, 5005
MIN_PAIRS, MIN_DAYS, MAX_LOST = 200, 20, Fraction(1, 5)

SIGNALS = ('active', 'narrow_range')
NO_DATA = ('gap', 'invalid', 'unknown_24h')
BAD = None                      # минута есть, но её значения ошибочны

_NUM = re.compile(r'([+-]?)(\d+)(?:\.(\d*))?\Z')


def dec(text):
    """'1.25' -> 1.25 * 10^18. Лишние знаки не округляем, это ошибка."""
    m = _NUM.match(text.strip())
    if not m:
        raise ValueError(f'не число: {text!r}')
    frac = (m[3] or '').rstrip('0')
    if len(frac) > DIGITS:
        raise ValueError(f'больше {DIGITS} знаков: {text!r}')
    v = int(m[2] + frac.ljust(DIGITS, '0'))
    return -v if m[1] == '-' else v


def minute(o, h, l, c, q):
    """Строки одной свечи -> кортеж целых или BAD (правила minuteProblems из SCR-001)."""
    try:
        o, h, l, c, q = map(dec, (o, h, l, c, q))
    except ValueError:
        return BAD
    return (o, h, l, c, q) if 0 < l <= min(o, c) and max(o, c) <= h and q >= 0 else BAD


class Bars:
    """Минуты одной монеты: {время открытия: minute(...)}. Нет ключа значит пропуск."""

    def __init__(self, rows):
        self.rows = rows
        self.t0 = min(rows, default=0)
        self.n = (max(rows) - self.t0) // MIN + 1 if rows else 0
        self.present, self.good, self.quote = [0], [0], [0]
        for i in range(self.n):
            t = self.t0 + i * MIN
            row = rows.get(t)
            self.present.append(self.present[-1] + (t in rows))
            self.good.append(self.good[-1] + (row is not BAD))
            self.quote.append(self.quote[-1] + (row[4] if row else 0))

    def total(self, prefix, a, b):
        """Сумма по минутам [a, b); за краями ряда ничего нет."""
        i, j = (min(max((t - self.t0) // MIN, 0), self.n) for t in (a, b))
        return prefix[j] - prefix[i]

    def complete(self, a, b):
        return self.total(self.present, a, b) == (b - a) // MIN

    def usable(self, a, b):
        return self.total(self.good, a, b) == (b - a) // MIN

    def turnover(self, a, b):
        return self.total(self.quote, a, b)


def status_at(bars, T):
    """(статус, размах как (high-low, open) или None). Читает только минуты до T."""
    if not bars.complete(T - 13 * M5, T):
        return 'gap', None
    if not bars.usable(T - 13 * M5, T):
        return 'invalid', None
    base = sorted(bars.turnover(T - k * M5, T - (k - 1) * M5) for k in range(2, 14))
    twice_median = base[5] + base[6]
    if twice_median == 0:
        return 'invalid', None
    block = [bars.rows[t] for t in range(T - M5, T, MIN)]
    width = max(r[1] for r in block) - min(r[2] for r in block)
    rng = width, block[0][0]
    if not bars.usable(T - DAY, T):
        return 'unknown_24h', rng
    if bars.turnover(T - DAY, T) < MIN24:
        return 'low_24h', rng
    q5 = bars.turnover(T - M5, T)
    if q5 < MIN5:
        return 'low_5m', rng
    if 2 * q5 < RATIO * twice_median:
        return 'normal_volume', rng
    if 100 * width < RANGE_PCT * block[0][0]:
        return 'narrow_range', rng
    return 'active', rng


def without_repeats(signals):
    """[(T, статус)] одной монеты по времени -> события с паузой не меньше 6 часов."""
    out = []
    for T, status in signals:
        if not out or T - out[-1][0] >= REPEAT:
            out.append((T, status))
    return out


def pick_controls(status, rng, pool):
    """До 5 ближайших по размаху из pool = [(монета, размах)]. Исход здесь неизвестен."""
    w, o = rng
    near = []
    for sym, (w2, o2) in pool:
        diff = Fraction(abs(w * o2 - w2 * o) * 100, o * o2)
        if status == 'active' or diff <= MATCH_PP:
            near.append((diff, sym))
    return [sym for _, sym in sorted(near)[:MAX_CONTROLS]]


def side(path, entry, long, stop, fee):
    """Что раньше: цель 3 % или стоп. stop и fee в процентах (Fraction)."""
    sign = 1 if long else -1
    target = entry * (1 + sign * Fraction(MOVE, 100))
    level = entry * (1 - sign * stop / 100)

    def net(price):
        x = price / Fraction(entry)
        return 100 * (sign * (x - 1) - fee / 100 * (1 + x))

    # All prices are scaled integers. Avoid constructing Fractions for every candle.
    gn, gd = target.as_integer_ratio()
    sn, sd = level.as_integer_ratio()
    for i, (o, h, l, _, _) in enumerate(path, 1):
        hit = h * gd >= gn if long else l * gd <= gn
        stopped = l * sd <= sn if long else h * sd >= sn
        if stopped:
            fill = min(o, level) if long else max(o, level)
            if hit:
                return dict(first='unclear', minute=i, net=None, worst=net(fill))
            return dict(first='stop', minute=i, net=net(fill), worst=net(fill))
        if hit:
            return dict(first='target', minute=i, net=net(target), worst=net(target))
    last = net(path[-1][3])
    return dict(first='none', minute=None, net=last, worst=last)


def outcome(bars, T, stop, fee):
    """Путь 360 минут от открытия T+1 мин или None, если хотя бы одной годной минуты нет."""
    a = T + MIN
    b = a + HORIZON * MIN
    if not bars.usable(a, b):
        return None
    path = [bars.rows[t] for t in range(a, b, MIN)]
    entry = path[0][0]
    high, low = max(r[1] for r in path), min(r[2] for r in path)

    def first(test):
        return next((i for i, r in enumerate(path, 1) if test(r)), None)

    up3 = first(lambda r: 100 * r[1] >= (100 + MOVE) * entry)
    down3 = first(lambda r: 100 * r[2] <= (100 - MOVE) * entry)
    return dict(
        up=Fraction(100 * (high - entry), entry), up_minute=first(lambda r: r[1] == high),
        down=Fraction(100 * (entry - low), entry), down_minute=first(lambda r: r[2] == low),
        up3=up3, down3=down3, touched=up3 is not None or down3 is not None,
        long=side(path, entry, True, stop, fee), short=side(path, entry, False, stop, fee))


def find_moves(bars, start, end):
    """[(s, m, 'up'|'down'|'unclear')]: движения от 3 % с завершением m в [start, end)."""
    out = []
    lows, highs = deque(), deque()
    for m in range(start, end, MIN):
        row = bars.rows.get(m)
        if not row:
            lows.clear(), highs.clear()
            continue
        for q in (lows, highs):
            while q and q[0][0] < m - HORIZON * MIN:
                q.popleft()
        _, h, l, _, _ = row
        up = lows and 100 * h >= (100 + MOVE) * lows[0][1]
        down = highs and 100 * l <= (100 - MOVE) * highs[0][1]
        if up or down:
            if up and down:
                out.append((min(lows[0][0], highs[0][0]), m, 'unclear'))
            else:
                out.append((lows[0][0], m, 'up') if up else (highs[0][0], m, 'down'))
            lows.clear(), highs.clear()
            continue
        while lows and lows[-1][1] >= l:
            lows.pop()
        lows.append((m, l))
        while highs and highs[-1][1] <= h:
            highs.pop()
        highs.append((m, h))
    return out


def signal_in(statuses, a, b):
    """Был ли сигнал на границах M5 в [a, b]; None, если его нет, но часть границ неизвестна."""
    seen = [statuses.get(T) for T in range(-(-a // M5) * M5, b + 1, M5)]
    if any(s in SIGNALS for s in seen):
        return True
    return None if any(s is None or s in NO_DATA for s in seen) else False


def classify_move(bars, statuses, s, m, period_start=None):
    """(группа движения, был ли сигнал в фоновом окне сутками раньше)."""
    T = s // M5 * M5
    if not bars.usable(T - DAY, T):
        return 'unknown_24h', None
    if bars.turnover(T - DAY, T) < MIN24:
        return 'low_24h', None
    before = signal_in(statuses, s - LEAD, s)
    # A clipped background hour must stay unknown even if its visible part has a signal.
    if period_start is None:
        period_start = min(statuses, default=s)
    background = (signal_in(statuses, s - LEAD - DAY, s - DAY)
                  if s - LEAD - DAY >= period_start else None)
    if before is None:
        return 'unknown', background
    if before:
        return 'before', background
    during = signal_in(statuses, s + 1, m - MIN)
    return {True: 'during', False: 'none', None: 'unknown'}[during], background


def bootstrap(rows):
    """[(день, разница)] -> (среднее, нижняя, верхняя, [среднее без каждого дня]) в долях."""
    days = defaultdict(lambda: [0, 0])
    for day, diff in rows:
        days[day][0] += diff
        days[day][1] += 1
    # Integer units (for 1..5 controls the denominator divides 60).
    # An exact zero at the lower bound must never turn into success by float cancellation.
    scale = lcm(*(s.denominator for s, _ in days.values()))
    cells = [(int(s*scale), n) for _, (s, n) in sorted(days.items())]
    exact = sum((d for _, d in rows), Fraction(0))
    rnd = random.Random(SEED)
    means = []
    for _ in range(RESAMPLES):
        take = rnd.choices(cells, k=len(cells))
        means.append(sum(s for s, _ in take) / (scale * sum(n for _, n in take)))
    means.sort()
    cut = RESAMPLES // 40
    drop = {day: float((exact - s) / (len(rows) - n))
            for day, (s, n) in sorted(days.items()) if len(rows) > n}
    return float(exact / len(rows)), means[cut], means[-cut - 1], drop


def verdict(events, pairs, days, mean, low, min_effect_pp):
    if (not events or pairs < MIN_PAIRS or days < MIN_DAYS
            or Fraction(events - pairs, events) > MAX_LOST):
        return 'не решено'
    if low <= 0:
        return 'преимущества не установлено'
    if mean * 100 < min_effect_pp:
        return 'мало для практики'
    return 'успех, нужен второй период'


def run(symbols, source, start, end, stop, fee, min_effect_pp):
    """source(монета) -> Bars; T и завершения движений в [start, end). stop, fee: Fraction, %."""
    counts, pool, events = Counter(), defaultdict(list), []
    moves = []
    signal_times = {}
    suppressed = Counter()
    suppressed_by = Counter()
    for sym in sorted(symbols):
        bars = source(sym)
        statuses, ranges = {}, {}
        for T in range(start, end, M5):
            statuses[T], ranges[T] = status_at(bars, T)
            if statuses[T] == 'normal_volume':
                pool[T].append((sym, ranges[T]))
        counts.update(statuses.values())
        signals = [(T, s) for T, s in statuses.items() if s in SIGNALS]
        signal_times[sym] = [t for t,_ in signals]
        selected = without_repeats(signals)
        events += [dict(T=T, symbol=sym, status=s, quote='unknown', range=ranges[T])
                   for T, s in selected]
        last = None
        for t, kind in signals:
            if last is None or t-last[0]>=REPEAT:
                last=t,kind
            else:
                suppressed[kind]+=1
                suppressed_by[last[1]+'->'+kind]+=1
        for s, m, way in find_moves(bars, start, end):
            group, background = classify_move(bars, statuses, s, m, start)
            moves.append(dict(symbol=sym, start=s, done=m, way=way, group=group,
                              background=background))

    events.sort(key=lambda e: (e['T'], e['symbol']))
    need = defaultdict(set)
    for e in events:
        e['controls'] = pick_controls(e['status'], e['range'], pool[e['T']])
        e['control_recent_signal'] = []
        for c in e['controls']:
            seq = signal_times[c]
            i = bisect_left(seq,e['T'])
            e['control_recent_signal'].append(bool(i and e['T']-seq[i-1]<REPEAT))
        for sym in [e['symbol'], *e['controls']]:
            need[sym].add(e['T'])
    del pool,signal_times
    paths = {}
    for sym in sorted(need):
        bars = source(sym)
        for T in need[sym]:
            paths[T, sym] = outcome(bars, T, stop, fee)
    for e in events:
        e['path'] = paths[e['T'], e['symbol']]
        known = [p for c in e['controls'] if (p := paths[e['T'], c])]
        e['control_hits'] = [p['touched'] if (p := paths[e['T'], c]) else None
                             for c in e['controls']]
        e['controls_known'] = len(known)
        e['diff'] = (e['path']['touched'] - Fraction(sum(p['touched'] for p in known), len(known))
                     if e['path'] and known else None)
    return dict(counts=dict(counts), events=events, moves=moves,
                suppressed=dict(suppressed),suppressed_by=dict(suppressed_by),
                groups={s: summary([e for e in events if e['status'] == s], min_effect_pp,
                                   main=s == 'narrow_range') for s in SIGNALS},
                moves_summary=moves_summary(moves))


def summary(events, min_effect_pp, main):
    rows = [(e['T'] // DAY, e['diff']) for e in events if e['diff'] is not None]
    known = [e['path'] for e in events if e['path']]
    out = dict(events=len(events), path_unknown=len(events) - len(known),
               no_control=sum(not e['controls'] for e in events),
               pairs=len(rows), days=len({d for d, _ in rows}),
               touched=sum(p['touched'] for p in known),
               up3=sum(p['up3'] is not None for p in known),
               down3=sum(p['down3'] is not None for p in known))
    for name in ('long', 'short'):
        res = [p[name] for p in known]
        net = [r['net'] for r in res if r['net'] is not None]
        out[name] = dict(Counter(r['first'] for r in res),
                         mean_net=float(sum(net) / len(net)) if net else None,
                         mean_worst=float(sum(r['worst'] for r in res) / len(res)) if res else None)
    if rows:
        out['diff'], out['low'], out['high'], out['without_day'] = bootstrap(rows)
        paired = [e for e in events if e['diff'] is not None]
        rate = Fraction(sum(e['path']['touched'] for e in paired),len(rows))
        effect = sum((diff for _,diff in rows),Fraction(0)) / len(rows)
        out.update(paired_touch_pct=float(rate*100), control_touch_pct=float((rate-effect)*100),
                   effect_pp=float(effect*100), interval_pp=[100*out['low'],100*out['high']])
    if main:
        out['verdict'] = verdict(len(events), len(rows), out['days'], out.get('diff', 0),
                                 out.get('low', 0), min_effect_pp)
    return out


def moves_summary(moves):
    out = {}
    for way in ('up', 'down', 'unclear'):
        part = [m for m in moves if m['way'] == way]
        matched = [m for m in part if m['group'] in ('before', 'during', 'none')
                   and m['background'] is not None]
        bg = [m['background'] for m in matched]
        lead = sum(m['group']=='before' for m in matched)
        out[way] = dict(Counter(m['group'] for m in part), background_known=len(bg),
                        background_signal=sum(bg), before_matched=lead,
                        matched_diff_pp=100*(lead-sum(bg))/len(bg) if bg else None)
    return out
