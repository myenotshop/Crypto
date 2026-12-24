"""HQ-IMPACT: стоимость рыночного выхода по книге L2. Только моделирование, без сети и заявок.

Цены и количества: целые числа (тики и минимальные единицы), стоимость: тики x единицы.
side='sell' закрывает лонг и расходует bids, side='buy' закрывает шорт и расходует asks.
"""
from fractions import Fraction
import json
from pathlib import Path
import subprocess

EXAMPLE = 'входящие/примеры/2026-12-24-strkusdt-l2.json'
EXAMPLE_COMMIT = '3025f4d'
BOOK = {'sell': 'bids', 'buy': 'asks'}
OTHER = {'sell': 'asks', 'buy': 'bids'}
# Что происходит с объёмом, который мы уже забрали:
#   none      до конца не возвращается;
#   observed  возвращается только прирост, видимый в книге после нашей сделки;
#   full      каждый новый кадр считается полностью восстановленным. Это допущение, а не наблюдение.
REFILL = ('none', 'observed', 'full')


def load_example():
    path = Path(__file__).resolve().parents[2] / EXAMPLE
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    return json.loads(subprocess.run(['git', 'show', f'{EXAMPLE_COMMIT}:{EXAMPLE}'], check=True,
                                     cwd=path.parents[2], capture_output=True).stdout)


def check_book(bids, asks):
    for rows, sign in ((bids, -1), (asks, 1)):
        if not rows or any(type(x) is not int or x <= 0 for r in rows for x in r):
            raise ValueError('пустая сторона, нецелое или неположительное значение')
        if any(sign * (b[0] - a[0]) <= 0 for a, b in zip(rows, rows[1:])):
            raise ValueError('уровни не по порядку или повторяются')
    if bids[0][0] >= asks[0][0]:
        raise ValueError('покупка не ниже продажи')


def walk(rows, qty):
    """[(цена, взято)] от лучшей цены. Если глубины не хватило, сумма меньше qty: книгу не достраиваем."""
    out = []
    for p, q in rows:
        if qty <= 0:
            break
        if q:
            out.append((p, min(q, qty)))
            qty -= out[-1][1]
    return out


def loss(side, ref, fills):
    """Потеря к цене ref в тиках x единицы; положительная, если исполнение хуже ref."""
    return sum((ref - p if side == 'sell' else p - ref) * q for p, q in fills)


def split(qty, n):
    return [qty // n + (i < qty % n) for i in range(n)]


def depth(rows, pct, edge=None):
    """(оборот в пределах pct % от лучшей цены, покрыт ли диапазон). False: это нижняя граница.

    edge: последняя известная цена включительно; None: край совпадает с последней ценой списка.
    """
    best, pct = rows[0][0], Fraction(pct)
    inside = sum(p * q for p, q in rows if abs(p - best) * 100 <= pct * best)
    return inside, abs((rows[-1][0] if edge is None else edge) - best) * 100 >= pct * best


def capacity(rows, max_bps):
    """(наибольшее количество со средним отклонением не хуже max_bps, найден ли предел)."""
    best, taken, cost = rows[0][0], 0, 0
    limit = Fraction(max_bps) * best / 10_000
    for p, q in rows:
        d = abs(p - best)
        if cost + d * q > limit * (taken + q):
            return taken + int((limit * taken - cost) / (d - limit)), True
        taken, cost = taken + q, cost + d * q
    return taken, False


class Ledger:
    """Сколько осталось для нас на каждой цене с учётом уже взятого."""

    def __init__(self, side, refill):
        if refill not in REFILL:
            raise ValueError(refill)
        self.side, self.refill, self.rest, self.seen, self.rows = side, refill, {}, {}, []

    def observe(self, rows, edge=None):
        """Новый кадр одной стороны книги или None при разрыве данных.

        До edge включительно отсутствие цены означает ноль, дальше объём неизвестен.
        """
        if rows is None:
            self.rows, self.seen = [], {}              # прирост через разрыв неизвестен
            return
        self.rows = rows
        if self.refill == 'full':
            self.rest = {}
            return
        now, edge = dict(rows), rows[-1][0] if edge is None else edge
        for p, left in self.rest.items():
            if p < edge if self.side == 'sell' else p > edge:
                self.seen.pop(p, None)                 # цены за краем снимка не видно, это не ноль
                continue
            q = now.get(p, 0)
            before = self.seen.get(p)
            if self.refill == 'observed' and before is not None:
                self.rest[p] = max(0, left + q - before)
            else:
                self.rest[p] = min(left, q)
            self.seen[p] = q

    def available(self):
        return [(p, self.rest.get(p, q)) for p, q in self.rows]

    def take(self, qty):
        fills, shown = walk(self.available(), qty), dict(self.rows)
        for p, q in fills:
            self.rest[p] = self.rest.get(p, shown[p]) - q
            self.seen[p] = shown[p]
        return fills


class Replay:
    """frames: [(мс, bids, asks[, край bids, край asks])] или [(мс, None, None)] при разрыве.

    Будущие кадры не видны.
    """

    def __init__(self, frames, side, refill, max_age):
        times = [f[0] for f in frames]
        if times != sorted(set(times)):
            raise ValueError('кадры не по времени')
        for _, bids, asks, *edges in frames:
            if bids is not None:
                check_book(bids, asks)
                if edges and not (0 < edges[0] <= bids[-1][0] and asks[-1][0] <= edges[1]):
                    raise ValueError('уровень за краем известной глубины')
        self.frames, self.side, self.max_age = frames, side, max_age
        self.ledger, self.i = Ledger(side, refill), -1

    def at(self, t):
        """Кадр на момент t или None: разрыв, начала ещё нет или книга старше max_age."""
        while self.i + 1 < len(self.frames) and self.frames[self.i + 1][0] <= t:
            self.i += 1
            _, bids, asks, *edges = self.frames[self.i]
            self.ledger.observe(bids if self.side == 'sell' else asks,
                                edges[self.side == 'buy'] if edges else None)
        if self.i < 0:
            return None
        frame = self.frames[self.i]
        return frame if frame[1] is not None and t - frame[0] <= self.max_age else None


def simulate(frames, side, qty, plan, *, t0, deadline, latency, max_age, refill='none', parts=5,
             pause=None, band_bps=None, recovered=None, trades=(), taker_pct, maker_pct):
    """Один план выхода. Цена решения у всех планов общая: лучшая своя цена на t0.

    plan: whole, burst, twap (pause), recovery (band_bps, recovered), limit (trades).
    latency: от решения до биржи. deadline: последний момент исполнения, остаток тогда по рынку.
    """
    book = Replay(frames, side, refill, max_age)
    start = book.at(t0)
    if start is None:
        return dict(status='нет свежей книги на момент решения')
    if not t0 + latency <= deadline:
        raise ValueError('срок раньше первого исполнения')
    own = start[1] if side == 'sell' else start[2]
    ref, mid2 = own[0][0], start[1][0][0] + start[2][0][0]
    fills, maker, last = [], [], None
    left = qty

    def market(t, want):
        nonlocal left, last
        if want <= 0 or book.at(t) is None:
            return
        got = book.ledger.take(want)
        fills.extend(got)
        left -= sum(q for _, q in got)
        last = t if got else last

    first = t0 + latency
    if plan == 'whole':
        market(first, qty)
    elif plan == 'burst':
        for q in split(qty, parts):
            market(first, q)
    elif plan == 'twap':
        for i, q in enumerate(split(qty, parts)):
            if first + i * pause < deadline:
                market(first + i * pause, q)
    elif plan == 'recovery':
        def near(rows):                                # от лучшей видимой цены, даже если её объём уже наш
            return sum(q for p, q in rows if abs(p - rows[0][0]) * 10_000 <= band_bps * rows[0][0])
        edge = start[3 if side == 'sell' else 4] if len(start) > 3 else own[-1][0]
        if abs(edge - ref) * 10_000 < band_bps * ref:
            return dict(status='полоса восстановления выходит за край известной глубины')
        need = Fraction(recovered) * near(own)
        chunks = split(qty, parts)
        market(first, chunks.pop(0))
        done = first
        for t, bids, *_ in frames:
            if not chunks:
                break
            if t <= done or t + latency >= deadline or bids is None:
                continue
            book.at(t)
            if near(book.ledger.available()) >= need:
                done = t + latency
                market(done, chunks.pop(0))
    elif plan == 'limit':
        frame = book.at(first)
        if frame is not None:
            price, ahead = frame[2 if side == 'sell' else 1][0]
            for t, p, q, aggressor in sorted(trades):
                through = p > price if side == 'sell' else p < price
                if not first < t < deadline or aggressor == side or not (through or p == price):
                    continue
                # Очередь двигают только сделки. Отмены впереди нас по L2 не отличить, их не засчитываем.
                if through:
                    ahead = 0
                used = min(ahead, q)
                ahead -= used
                got = min(left, q - used)
                if got:
                    maker.append((price, got))
                    left, last = left - got, t
    else:
        raise ValueError(plan)
    market(deadline, left)
    money = sum(p * q for p, q in fills)
    money_maker = sum(p * q for p, q in maker)
    done = qty - left
    impact = loss(side, ref, fills + maker)
    fee = (money * Fraction(taker_pct) + money_maker * Fraction(maker_pct)) / 100
    return dict(status='исполнено' if not left else 'остаток не закрыт', ref=ref, filled=done, open=left,
                loss=impact, loss_mid=impact + Fraction(abs(mid2 - 2 * ref) * done, 2), fee=fee,
                total=impact + fee, vwap=Fraction(money + money_maker, done) if done else None,
                time=None if last is None else last - t0, fills=fills, maker=maker)


def card(bids, asks, long, qty, target, fee_pct):
    """Остаток прибыли до цели. Вход по рынку сейчас, выход по рынку, когда лучшая цена дойдёт до target.

    Книга выхода неизвестна: берём сегодняшнюю форму, сдвинутую к цели. Это допущение.
    """
    enter, leave = (asks, bids) if long else (bids, asks)
    opened = walk(enter, qty)
    shift = target - leave[0][0]
    closed = walk([(p + shift, q) for p, q in leave], qty)
    if sum(q for _, q in opened) < qty or sum(q for _, q in closed) < qty:
        return None
    sign = 1 if long else -1
    paid, got = (sum(p * q for p, q in x) for x in (opened, closed))
    gross = sign * (target - enter[0][0]) * qty
    fee = Fraction(fee_pct) * (paid + got) / 100
    net = sign * (got - paid) - fee
    return dict(gross=gross, entry=loss('buy' if long else 'sell', enter[0][0], opened),
                exit=loss('sell' if long else 'buy', target, closed), fee=fee, net=net)
