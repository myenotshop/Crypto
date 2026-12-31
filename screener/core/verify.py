"""Независимая сверка журнала пробной сделки. Код Енота не используется, правила взяты из PROTOCOL.md.

python verify.py ЖУРНАЛ.json          журнал из кнопки «Журнал JSON» против свечей Binance
python verify.py --selftest           контрольные суммы для сравнения с trade.js на искусственных рынках

Это проверка арифметики и своевременности записей. Правила по этим данным не подбираются.
Нужен только Python 3, без пакетов и ключей.
"""
import datetime as dt
import hashlib
import json
import math
import sys
import urllib.parse
import urllib.request

API = 'https://fapi.binance.com/fapi/v1/'
MS = {'5m': 300000, '15m': 900000, '1h': 3600000, '4h': 14400000}
FEE, SLIP, RISK, TARGET, BUFFER, MAX_COST = .0005, .0002, .01, 2, .1, .25
SIDE = FEE + SLIP
BACK = 250
LATE = 120000                              # GUARD.md: позже этого после закрытия свечи не входим


class Points:
    """Точки по теням одной стороны. Свечи подаются по одной, метка выходит вместе с подтверждающей свечой."""

    def __init__(self, sign, width):
        self.sign, self.w, self.shelves, self.values, self.last = sign, width, [], [], None

    def feed(self, i, price):
        v = self.sign * price                     # для минимумов sign=1, для максимумов −1: ищем всегда низ
        if self.shelves and self.shelves[-1][2] == v:
            self.shelves[-1][1] = i
        else:
            self.shelves.append([i, i, v])
        self.values.append(v)
        for a, b, p in self.shelves[-(self.w + 1):]:
            if b + self.w != i or a < self.w:
                continue
            around = self.values[a - self.w:a] + self.values[b + 1:b + 1 + self.w]
            if min(around) <= p:
                continue
            old, self.last = self.last, p
            kind = 'first' if old is None else 'same' if p == old else 'inside' if p > old else 'beyond'
            return b, self.sign * p, kind
        return None


def replay(rows, tf, cursor, funding=(), equity=1000., width=1, risk=RISK, start=1000., least=5., seen=None):
    size, out, deposited = MS[tf], [], equity
    lows, highs = Points(1, width), Points(-1, width)
    # inside: HL или LH, beyond: LL или HH.
    trend = {1: None, -1: None}
    plan = pos = None
    ranges = []

    def leave(i, price, why):
        nonlocal pos, equity
        t = rows[i][0]
        gross = pos['d'] * (price - pos['entry']) * pos['qty']
        costs = SIDE * (pos['entry'] + price) * pos['qty']
        paid = 0.
        for when, rate in funding:
            if pos['t'] + 30000 < when <= t + 30000:
                bar = max((r for r in rows if r[0] <= when + 30000 and r[0] <= t), key=lambda r: r[0])
                paid += pos['d'] * pos['qty'] * bar[1] * rate
        net = gross - costs - paid
        equity += net
        out.append(dict(type='exit', t=t + size, d=pos['d'], entry=pos['entry'], stop=pos['stop'], target=pos['target'],
                        price=price, why=why, qty=pos['qty'], funding=paid, net=net, equity=equity))
        pos = None

    for i, row in enumerate(rows):
        t, o, h, l, c = row[:5]
        live = t > cursor
        before = rows[i - 1][4] if i else o
        ranges.append(max(h, before) - min(l, before))
        if live and plan:
            d, stop = plan
            plan = None
            room = d * (o - stop)
            if room <= 0:
                out.append(dict(type='skip', t=t, d=d, why='gap'))
            elif o * min(equity * risk / (room + SIDE * (o + stop)), equity / o) < least * (1 - 1e-9):
                out.append(dict(type='skip', t=t, d=d, why='money'))
            else:
                qty = min(equity * risk / (room + SIDE * (o + stop)), equity / o)
                pos = dict(d=d, t=t, entry=o, stop=stop, target=o + d * TARGET * room, qty=qty)
                out.append(dict(type='enter', **pos))
        if live and pos:
            d, stop, target = pos['d'], pos['stop'], pos['target']
            touch = l <= stop if d > 0 else h >= stop
            goal = h >= target if d > 0 else l <= target
            if t > pos['t'] and d * (o - stop) <= 0:
                leave(i, o, 'gap')
            elif t > pos['t'] and d * (o - target) >= 0:
                leave(i, target, 'target')
            elif touch:
                leave(i, stop, 'both' if goal else 'stop')
            elif goal:
                leave(i, target, 'target')
        found = [(p[0], d, p[1], p[2]) for d, p in ((1, lows.feed(i, l)), (-1, highs.feed(i, h))) if p]
        for _, d, _, kind in found:
            trend[d] = kind
        for _, d, price, kind in sorted(found, key=lambda x: x[0]):
            if not live or kind != 'inside':
                continue
            skip = lambda why: out.append(dict(type='skip', t=t + size, d=d, why=why))
            if trend[-d] != 'beyond':
                skip('trend')
            elif i < 14:
                skip('short')
            elif pos or plan:
                skip('busy')
            else:
                stop = price - d * BUFFER * sum(ranges[-14:]) / 14
                room = abs(c - stop)
                if room == 0 or SIDE * 2 * c / room > MAX_COST:
                    skip('cost')
                    continue
                if (seen or {}).get(t + size, 0) - (t + size) > LATE:
                    skip('late')
                    continue
                # VIRTUAL.md: заявка меньше least USDT значит, что деньги кончились.
                value = lambda money: c * min(money * risk / (room + SIDE * (c + stop)), money / c)
                times = next((k for k in range(11) if value(equity + k * start) >= least * (1 - 1e-9)), None)
                if times is None:
                    skip('money')
                else:
                    for _ in range(times):
                        equity += start
                        deposited += start
                        out.append(dict(type='refill', t=t + size, amount=start, equity=equity, deposited=deposited))
                    plan = d, stop
                    out.append(dict(type='plan', t=t + size, d=d, stop=stop, price=c))
    return out, equity, pos, plan


FIELDS = ('stop', 'entry', 'target', 'price', 'qty', 'net', 'equity')


def line(e):
    if e['type'] == 'refill':
        return f"refill {e['t']} {e['amount']:.5f} {e['equity']:.5f} {e['deposited']:.5f}"
    return ' '.join([e['type'], str(e['t']), str(e['d']), e.get('why') or '-']
                    + [f'{e[k]:.5f}' if e.get(k) is not None else '-' for k in FIELDS])


def market(seed, n, tf, wild=False):
    """Искусственный рынок на целых числах: одинаков в Python и в браузере. wild добавляет скачки и длинные тени."""
    jump, body, wick = (3000, 300, 1500) if wild else (120, 200, 90)
    x, price, rows, start = seed, 50000, [], 1700006400000
    def rnd(k):
        nonlocal x
        x = x * 48271 % 2147483647
        return x % k
    for i in range(n):
        o = price + (rnd(2 * jump + 1) - jump if rnd(20) == 0 else 0)
        c = o + rnd(2 * body + 1) - body
        h, l = max(o, c) + rnd(wick), min(o, c) - rnd(wick)
        rows.append([start + i * MS[tf], o, h, l, c])
        price = c if 20000 < c < 90000 else 50000
    return rows


def selftest():
    total = 0
    for tf in ('15m', '1h', '4h'):
        for width in (1, 2, 3):
            for seed, wild in ((7, False), (77, False), (777, False), (7, True), (77, True)):
                rows = market(seed, 3000, tf, wild)
                fund = [[t, ((t // 28800000) % 7 - 3) / 10000] for t in range(rows[0][0], rows[-1][0], 28800000)]
                events, *_ = replay(rows, tf, rows[249][0], fund, width=width)
                total += len(events)
                print(tf, width, seed, 'скачки' if wild else 'обычный', len(events), hashlib.sha256('\n'.join(map(line, events)).encode()).hexdigest()[:16])
    # Почти пустой счёт: здесь работает пополнение.
    for risk in (.01, .02):
        for seed in (7, 77):
            rows = market(seed, 3000, '15m', True)
            events, *_ = replay(rows, '15m', rows[249][0], (), 6., risk=risk)
            total += len(events)
            print('пополнение', risk, seed, sum(e['type'] == 'refill' for e in events), len(events),
                  hashlib.sha256('\n'.join(map(line, events)).encode()).hexdigest()[:16])
    # Каждое третье решение увидено поздно: входа нет, открытая сделка идёт дальше.
    for seed in (7, 77):
        rows = market(seed, 3000, '1h')
        size = MS['1h']
        seen = {r[0] + size: r[0] + size + (LATE + 1 if r[0] // size % 3 == 0 else LATE) for r in rows}
        events, *_ = replay(rows, '1h', rows[249][0], seen=seen)
        total += len(events)
        print('поздно', seed, sum(e.get('why') == 'late' for e in events), len(events),
              hashlib.sha256('\n'.join(map(line, events)).encode()).hexdigest()[:16])
    print('событий', total)


def get(path, **query):
    with urllib.request.urlopen(API + path + '?' + urllib.parse.urlencode(query), timeout=30) as r:
        return json.load(r)


def checked_history(symbol, tf, cursor, end):
    """Use a complete, bounded interval. Missing data cannot certify a journal."""
    size = MS[tf]
    start = cursor - BACK * size
    if end < cursor or end % size:
        raise SystemExit('Неверная граница журнала.')
    rows, at = [], start
    while at <= end:
        batch = get('klines', symbol=symbol, interval=tf, startTime=at,
                    endTime=end + size - 1, limit=1000)
        if not isinstance(batch, list) or not batch or len(batch) > 1000:
            raise SystemExit('Нет полной страницы свечей.')
        # A new instrument can have fewer than BACK candles. Confirm its birth
        # independently and require the same minimum as Start in trader.js.
        if not rows and isinstance(batch[0], list) and batch[0] and batch[0][0] != start:
            first = batch[0][0]
            if (type(first) is not int or first % size or first <= start
                    or first > cursor - 99 * size):
                raise SystemExit('Недостаточно истории до начала наблюдения.')
            birth = get('klines', symbol=symbol, interval=tf, startTime=0, limit=1)
            if (not isinstance(birth, list) or len(birth) != 1 or not isinstance(birth[0], list)
                    or len(birth[0]) < 7 or birth[0][0] != first or birth[0][6] != first + size - 1):
                raise SystemExit('Первая свеча пары не подтверждена.')
            at = first
        for bar in batch:
            if (not isinstance(bar, list) or len(bar) < 7 or bar[0] != at
                    or bar[6] != at + size - 1 or at > end):
                raise SystemExit('Нет непрерывной истории от начала прогрева. Сверка не состоялась.')
            try:
                o, h, l, c = map(float, bar[1:5])
            except (TypeError, ValueError, OverflowError):
                raise SystemExit('Нечитаемые цены.')
            if not (all(math.isfinite(x) for x in (o,h,l,c))
                    and 0 < l <= min(o,c) <= max(o,c) <= h):
                raise SystemExit('Ошибка цен свечи.')
            rows.append([at, o, h, l, c])
            at += size
    return rows


def checked_rates(symbol, cursor, end):
    """Reject unverified coverage, including a missing tail after a full page."""
    hour = 3600000
    gap = 8 * hour
    rates = []
    at, until = cursor - gap - 60000, end + 30000
    while at <= until:
        part = get('fundingRate', symbol=symbol, startTime=at, endTime=until, limit=1000)
        if not isinstance(part, list) or len(part) > 1000:
            raise SystemExit('Ошибка страницы финансирования.')
        for item in part:
            try:
                t, rate = item['fundingTime'], float(item['fundingRate'])
            except (KeyError, TypeError, ValueError, OverflowError):
                raise SystemExit('Нечитаемая ставка финансирования.')
            if (item.get('symbol') != symbol or type(t) is not int or not at <= t <= until
                    or not math.isfinite(rate)):
                raise SystemExit('Ошибка порядка или данных финансирования.')
            rates.append((t, rate))
            at = t + 1
        if len(part) < 1000:
            break
    slots = [(t + hour // 2) // hour * hour for t, _ in rates]
    if (not slots or slots[0] > cursor or end - slots[-1] >= gap
            or any(not 0 < b - a <= gap for a, b in zip(slots, slots[1:]))):
        raise SystemExit('Полнота финансирования не подтверждена.')
    return rates


def main(path):
    with open(path, encoding='utf8') as f:
        log = json.load(f)
    symbol, tf = log['symbol'], log['tf']
    size, end = MS[tf], log['state']['cursor']
    # Свеча, закрытая перед включением: решения считаются только после неё.
    expected = (log['since'] // size - 1) * size
    # Legacy journals only stored the clock before klines arrived.
    cursor = log.get('initialCursor', expected)
    if type(cursor) is not int or cursor not in (expected, expected + size):
        raise SystemExit('Недопустимая первая граница журнала.')
    if 'initialCursor' not in log:
        print('Старый журнал. Первая граница восстановлена по часам и может отличаться на стыке свечей.')
    rows = checked_history(symbol, tf, cursor, end)
    fund = checked_rates(symbol, cursor, end)
    theirs = log['events']
    # Когда Енот увидел решение. Вход той же свечи записан позже, поэтому берём самое раннее время.
    seen = {}
    for e in theirs:
        if e['type'] in ('plan', 'skip', 'refill'):
            seen[e['t']] = min(e['seen'], seen.get(e['t'], e['seen']))
    mine, equity, pos, plan = replay(rows, tf, cursor, fund, risk=log.get('risk', RISK), seen=seen)
    if log.get('forgotten'):
        raise SystemExit('Журнал уже сокращал старые отказы, полная сверка невозможна.')
    kyiv = lambda t: dt.datetime.fromtimestamp(t / 1000).strftime('%d.%m %H:%M')
    print(f'{symbol} {tf}: свечей после включения {sum(r[0] > cursor for r in rows)}, последняя закрыта {kyiv(end + size)} по часам компьютера')
    print(f'Событий: журнал {len(theirs)}, независимый расчёт {len(mine)}')
    bad = 0
    for i in range(max(len(theirs), len(mine))):
        a, b = (line(x[i]) if i < len(x) else 'нет' for x in (theirs, mine))
        if a != b:
            bad += 1
            print('РАСХОЖДЕНИЕ', i + 1, '\n  журнал:', a, '\n  расчёт:', b)
    if abs(log['state']['equity'] - equity) > 1e-6:
        bad += 1
        print('РАСХОЖДЕНИЕ счёт: журнал', log['state']['equity'], 'расчёт', equity)
    paid = 1000 + sum(e['amount'] for e in mine if e['type'] == 'refill')
    if abs(log['state'].get('deposited', 1000) - paid) > 1e-6:
        bad += 1
        print('РАСХОЖДЕНИЕ внесено: журнал', log['state'].get('deposited'), 'расчёт', paid)
    if bool(log['state']['pos']) != bool(pos) or bool(log['state']['plan']) != bool(plan):
        bad += 1
        print('РАСХОЖДЕНИЕ открытая позиция или план')
    # Вход попадает в журнал после закрытия своей свечи, это не опоздание: решение было в плане.
    late = [e for e in theirs if not e['intime'] and e['type'] != 'enter']
    print(f'Счёт {equity:.2f} USDT. Записано вовремя {len(theirs) - len(late)}, досчитано позже {len(late)}.')
    print('ИТОГ:', 'расхождений нет' if not bad else f'расхождений {bad}')
    return bad


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    if sys.argv[1:] == ['--selftest']:
        selftest()
    elif len(sys.argv) == 2:
        sys.exit(bool(main(sys.argv[1])))
    else:
        raise SystemExit(__doc__)
