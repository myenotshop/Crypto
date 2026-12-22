"""BT-LEVEL-01. Уровни, пробои, входы А и Б, выходы и контроль по PROTOCOL.md.

Только стандартная библиотека. Сети нет, входные файлы не меняются.
Шорт считается той же логикой, что и лонг, на зеркальных ценах (цена со знаком минус).
Все времена — UTC в миллисекундах. T — момент закрытия свечи, он же момент решения.
"""
from bisect import bisect_left
from dataclasses import dataclass, field
from math import isfinite

M1, M5, M15, H1 = 60_000, 300_000, 900_000, 3_600_000
DAY = 24 * H1
ZONE_ATR, STOP_ATR = 0.2, 0.1
PAIR_MIN, PAIR_MAX, ZONE_LIFE = H1, DAY, DAY
EVENT_WINDOW = 6 * H1
RETEST_BARS, HOLD_BARS, VOL_BARS, RET_BARS = 12, 72, 20, 12
TARGET_PCT, TARGET_R = 0.03, 2.0
SIDE_COST = 0.0005 + 0.0002
CONTROL_DAYS = 14


class DataError(ValueError):
    """Ряд нельзя использовать: разрыв, дубль, конфликт или неверная свеча."""


@dataclass(frozen=True)
class Bar:
    t: int      # открытие
    o: float
    h: float
    l: float
    c: float
    v: float = 0.0


def check(bars, step):
    """Порядок, шаг, уникальность, положительные OHLC, диапазон, конечность, объём."""
    if not bars:
        raise DataError('пустой ряд')
    prev = None
    for b in bars:
        if b.t % step:
            raise DataError(f'время {b.t} не на границе шага')
        if prev is not None and b.t != prev + step:
            kind = 'дубль или нарушен порядок' if b.t <= prev else 'разрыв'
            raise DataError(f'{kind}: {prev} -> {b.t}')
        if not all(isfinite(x) for x in (b.o, b.h, b.l, b.c, b.v)):
            raise DataError(f'не число в свече {b.t}')
        if min(b.o, b.h, b.l, b.c) <= 0 or b.v < 0:
            raise DataError(f'неположительная цена или отрицательный объём {b.t}')
        if b.h < max(b.o, b.c, b.l) or b.l > min(b.o, b.c):
            raise DataError(f'OHLC вне диапазона {b.t}')
        prev = b.t


def mirror(bars):
    return [Bar(b.t, -b.o, -b.l, -b.h, -b.c, b.v) for b in bars]


def to_m15(m5):
    """M15 только из трёх полных M5 по границам UTC. Неполные края отбрасываются."""
    start = next((i for i, b in enumerate(m5) if b.t % M15 == 0), len(m5))
    out = []
    for i in range(start, len(m5) - 2, 3):
        a = m5[i:i + 3]
        out.append(Bar(a[0].t, a[0].o, max(x.h for x in a), min(x.l for x in a), a[2].c, sum(x.v for x in a)))
    return out


def atr14(m15, n=14):
    """ATR по Уайлдеру, старт со среднего первых n TR. None, пока данных мало."""
    out, tr, val = [], [], None
    for i, b in enumerate(m15):
        x = b.h - b.l
        if i:
            p = m15[i - 1].c
            x = max(x, abs(b.h - p), abs(b.l - p))
        if val is None:
            tr.append(x)
            if len(tr) == n:
                val = sum(tr) / n
        else:
            val = (val * (n - 1) + x) / n
        out.append(val)
    return out


@dataclass
class Zone:
    p_open: int             # открытие M15 первой вершины
    p_known: int            # когда первая вершина подтверждена
    price: float
    a: float
    lo: float
    hi: float
    q_open: int = 0         # вторая вершина
    active_at: int = 0
    touches: int = 0


@dataclass
class Signal:
    t: int                  # закрытие сигнальной M5
    k: int                  # её номер в ряду M5
    zone: Zone
    independent: bool = True
    parent: int = 0         # время независимого события, к которому привязан


@dataclass
class Scan:
    signals: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)


def scan(m5):
    """Один последовательный проход (направление лонг). Решение в T видит только закрытое к T."""
    m15 = to_m15(m5)
    atr = atr14(m15)
    index15 = {b.t + M15: j for j, b in enumerate(m15)}
    pending, active, out = [], [], Scan()
    n = dict(pivots=0, zones=0, overlap_rejected=0, touches=0, expired=0)
    event = None
    for k, b in enumerate(m5):
        T = b.t + M5
        # 1. закрытие M5 относительно уже известных уровней
        broken = [z for z in active if b.c > z.hi and T <= z.active_at + ZONE_LIFE]
        if broken:
            active = [z for z in active if z not in broken]
            for z in sorted(broken, key=lambda z: z.p_open):
                free = event is None or T >= event + EVENT_WINDOW
                if free:
                    event = T
                out.signals.append(Signal(T, k, z, free, event))
        pending = [z for z in pending if b.c <= z.hi]
        alive = [z for z in active if T < z.active_at + ZONE_LIFE]
        n['expired'] += len(active) - len(alive)
        active = alive
        # 2. новые вершины на закрытии M15
        j = index15.get(T)
        if j is None or j < 4:
            continue
        q = m15[j - 2]
        if not all(q.h > m15[x].h for x in (j - 4, j - 3, j - 1, j)):
            continue
        n['pivots'] += 1
        inside = [z for z in active if z.lo <= q.h <= z.hi]
        if inside:
            for z in inside:
                z.touches += 1
            n['touches'] += 1
            continue
        pending = [z for z in pending if q.t - z.p_open <= PAIR_MAX]
        pairs = [z for z in pending if z.lo <= q.h <= z.hi and q.t - z.p_open >= PAIR_MIN]
        taken = False
        for z in sorted(pairs, key=lambda z: z.p_open):
            pending.remove(z)
            if any(z.lo <= y.hi and y.lo <= z.hi for y in active):
                n['overlap_rejected'] += 1
                continue
            z.q_open, z.active_at, z.touches = q.t, T, 2
            active.append(z)
            n['zones'] += 1
            taken = True
        a = atr[j]
        if not taken and a:
            pending.append(Zone(q.t, T, q.h, a, q.h - ZONE_ATR * a, q.h + ZONE_ATR * a))
    out.counts = n
    return out


# ---------- входы ----------

def entry_a(m5, k):
    """Номер свечи входа или None, если ряда не хватает."""
    return (k + 1, 'вход') if k + 1 < len(m5) else (None, 'нет данных')


def entry_b(m5, k, lo, hi):
    """Ретест: одна из 12 свечей касается зоны и закрывается выше hi. Закрытие ниже lo отменяет."""
    if k + RETEST_BARS + 1 >= len(m5):
        return None, 'нет данных'
    for i in range(k + 1, k + RETEST_BARS + 1):
        b = m5[i]
        if b.c < lo:
            return None, 'отмена: закрытие за зоной'
        if b.l <= hi and b.h >= lo and b.c > hi:
            return i + 1, 'вход'
    return None, 'нет ретеста'


# ---------- выход ----------

@dataclass
class Trade:
    entry_t: int
    entry: float
    stop: float
    target: float
    exit_t: int = 0         # открытие M5 (или M1), где случился выход; для срока — закрытие
    exit: float = 0.0
    reason: str = ''
    flag: str = ''          # m1 / m1_нет / m1_неясно
    cost: float = 0.0
    pct: float = 0.0
    r: float = 0.0
    cost_r: float = 0.0


def touch(b, stop, target):
    """Цена открытия раньше внутрисвечных касаний. Возвращает (причина, цена) или 'обе' или None."""
    if b.o <= stop:
        return 'стоп', b.o
    if b.o >= target:
        return 'цель', target
    s, g = b.l <= stop, b.h >= target
    if s and g:
        return 'обе', None
    if s:
        return 'стоп', stop
    if g:
        return 'цель', target
    return None


def resolve(minutes, stop, target):
    """Порядок касаний внутри M5 по пяти M1. Любая неясность — стоп первым и флаг."""
    if minutes is None or len(minutes) != 5:
        return None, 'стоп', stop, 'm1_нет'
    for m in minutes:
        x = touch(m, stop, target)
        if x is None:
            continue
        if x[0] == 'обе':
            return m.t, 'стоп', stop, 'm1_неясно'
        return m.t, x[0], x[1], 'm1'
    return None, 'стоп', stop, 'm1_нет'     # M1 не подтверждает касаний M5


def simulate(m5, i, stop, kind, minutes_of):
    """Одна сделка (лонг в зеркальных или обычных ценах) от открытия свечи i. None — вход недействителен."""
    e = m5[i].o
    if e <= stop:
        return None
    risk = e - stop
    target = e + (TARGET_PCT * abs(e) if kind == '3pct' else TARGET_R * risk)
    if i + HOLD_BARS > len(m5):
        raise DataError('ряд кончился раньше срока сделки')
    tr = Trade(m5[i].t, e, stop, target)
    for b in m5[i:i + HOLD_BARS]:
        x = touch(b, stop, target)
        if x is None:
            continue
        if x[0] == 'обе':
            t, tr.reason, tr.exit, tr.flag = resolve(minutes_of(b.t), stop, target)
            tr.exit_t = b.t if t is None else t
        else:
            tr.reason, tr.exit = x
            tr.exit_t = b.t
        break
    else:
        last = m5[i + HOLD_BARS - 1]
        tr.reason, tr.exit, tr.exit_t = 'срок', last.c, last.t + M5
    tr.cost = SIDE_COST * (abs(e) + abs(tr.exit))
    net = tr.exit - e - tr.cost
    tr.pct = 100 * net / abs(e)
    tr.r = net / risk
    tr.cost_r = tr.cost / risk
    return tr


# ---------- признаки и контроль ----------

def features(m5):
    """На закрытии каждой M5: ATR M15 / C, доходность за 12 M5, диапазон / C. None при нехватке истории."""
    m15 = to_m15(m5)
    atr = dict(zip((b.t + M15 for b in m15), atr14(m15)))
    out, cur = [], None
    for k, b in enumerate(m5):
        T = b.t + M5
        if T in atr:
            cur = atr[T]
        if cur is None or k < RET_BARS:
            out.append(None)
            continue
        c = abs(b.c)
        out.append((cur / c, b.c / m5[k - RET_BARS].c - 1, (b.h - b.l) / c))
    return out


def pick_control(m5, feat, sig, any_break, events):
    """Ближайшая M5 того же часа UTC за 14 предыдущих дней.

    any_break — моменты закрытия с пробоем любого направления, events — независимые события
    нужного направления по возрастанию. Окно события считается известным на момент самой контрольной
    свечи; более поздние пробои контроль не исключают.
    """
    f = feat[sig.k]
    if f is None:
        return None
    base, hour, day = m5[0].t, sig.t % DAY // H1, sig.t // DAY
    best = None
    for d in range(day - CONTROL_DAYS, day):
        for s in range(12):
            T = d * DAY + hour * H1 + s * M5
            k = (T - M5 - base) // M5
            if k < 0 or feat[k] is None or T in any_break:
                continue
            i = bisect_left(events, T + 1) - 1
            if i >= 0 and T < events[i] + EVENT_WINDOW:
                continue
            dist = sum(abs(x - y) for x, y in zip(f, feat[k]))
            if best is None or dist <= best[0]:     # при равенстве — последняя
                best = (dist, k, T)
    return best


def volume_ratio(m5, k):
    if k < VOL_BARS:
        return None
    base = sum(b.v for b in m5[k - VOL_BARS:k]) / VOL_BARS
    return m5[k].v / base if base else None


def outcomes(m5, k, lo, hi, a, minutes_of):
    """Четыре варианта от одной сигнальной свечи: {(вход, выход): (Trade | None, статус)}."""
    out = {}
    stop = lo - STOP_ATR * a
    for name, (i, status) in (('A', entry_a(m5, k)), ('B', entry_b(m5, k, lo, hi))):
        for kind in ('3pct', '2R'):
            tr = simulate(m5, i, stop, kind, minutes_of) if i is not None else None
            out[name, kind] = (tr, status if tr or i is None else 'вход недействителен')
    return out
