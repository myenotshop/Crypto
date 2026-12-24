"""HQ-IMPACT: проверка одного окна экспорта перед simulate. Без сети и заявок.

Контракт JSON (все числа целые, время в мс UTC, цена x 100000, количество x 10):
  symbol, price_scale, quantity_scale
  segment    {id, start, end, reason}: подтверждённо непрерывный участок книги И ленты сделок
  t0, deadline
  frames     [[T, bids, asks], ...], bids по убыванию, asks по возрастанию
  bid_edge   нижняя известная цена bids для каждого кадра, включительно
  ask_edge   верхняя известная цена asks для каждого кадра, включительно
  trades     [[T, price, qty, "buy"|"sell"], ...], сторона инициатора, без qty = 0
  qty_source ["nq"|"q", ...] для каждой сделки
До края отсутствие цены означает ноль, за краем объём неизвестен.

Проверить файл:  python3 window.py ФАЙЛ MAX_AGE_МС
"""
import json
import sys

import impact

FIELDS = ('symbol', 'price_scale', 'quantity_scale', 'segment', 't0', 'deadline', 'frames',
          'bid_edge', 'ask_edge', 'trades', 'qty_source')
FIXED = dict(symbol='STRKUSDT', price_scale=100_000, quantity_scale=10)


class Rejected(ValueError):
    """Окно не допущено к расчёту."""


def need(ok, why):
    if not ok:
        raise Rejected(why)


def whole(x):
    return type(x) is int and x > 0


def stamp(x):
    return type(x) is int and 10 ** 12 <= x < 10 ** 13     # не секунды и не микросекунды


def rows(x, width):
    return isinstance(x, list) and all(isinstance(r, list) and len(r) == width for r in x)


def check(w, max_age):
    """Кадры для simulate или Rejected. Свежесть требуется на всём окне, одинаково для всех планов."""
    need(whole(max_age), 'max_age должен быть целым числом мс больше нуля')
    need(isinstance(w, dict), 'окно должно быть объектом')
    lost = [k for k in FIELDS if k not in w]
    need(not lost, 'нет полей: ' + ', '.join(lost))
    for k, v in FIXED.items():
        need(type(w[k]) is type(v) and w[k] == v, f'{k} должен быть {v}')

    seg = w['segment']
    need(isinstance(seg, dict) and all(k in seg for k in ('id', 'start', 'end', 'reason')), 'неполный segment')
    need(seg['id'] not in (None, '') and isinstance(seg['reason'], str) and seg['reason'], 'пустые id или reason')
    a, b, t0, deadline = seg['start'], seg['end'], w['t0'], w['deadline']
    need(all(map(stamp, (a, b, t0, deadline))), 'время не в мс UTC')
    need(a <= t0 < deadline <= b, 'окно выходит за границы сегмента')

    frames, edges = w['frames'], (w['bid_edge'], w['ask_edge'])
    need(rows(frames, 3) and frames, 'нет кадров или неверная форма кадра')
    need(all(isinstance(e, list) and len(e) == len(frames) for e in edges), 'край не параллелен кадрам')
    out = []
    for i, ((t, bids, asks), low, high) in enumerate(zip(frames, *edges)):
        need(stamp(t) and a <= t <= b, f'кадр {i}: время вне сегмента')
        need(not out or out[-1][0] < t, f'кадр {i}: время не растёт')
        need(bids is not None and asks is not None, f'кадр {i}: разрыв')
        need(rows(bids, 2) and rows(asks, 2), f'кадр {i}: неверная форма книги')
        try:
            impact.check_book(bids, asks)
        except ValueError as e:
            raise Rejected(f'кадр {i}: {e}') from None
        need(whole(low) and whole(high), f'кадр {i}: нет края глубины')
        need(low <= bids[-1][0] and asks[-1][0] <= high, f'кадр {i}: уровень за краем глубины')
        out.append((t, [tuple(r) for r in bids], [tuple(r) for r in asks], low, high))

    need(out[0][0] <= t0, 'нет кадра к моменту решения')
    before = max(t for t, *_ in out if t <= t0)
    times = [before] + [t for t, *_ in out if t0 < t <= deadline]
    need(all(y - x <= max_age for x, y in zip(times, [*times[1:], deadline])),
         'книга старше max_age внутри окна')

    trades, source = w['trades'], w['qty_source']
    need(rows(trades, 4), 'неверная форма сделок')
    need(isinstance(source, list) and len(source) == len(trades) and all(s in ('nq', 'q') for s in source),
         'qty_source не параллелен сделкам или неизвестен')
    prev = a
    for i, (t, p, q, side) in enumerate(trades):
        need(stamp(t) and a <= t <= b, f'сделка {i}: время вне сегмента')
        need(prev <= t, f'сделка {i}: время убывает')
        need(whole(p) and whole(q), f'сделка {i}: цена или количество не целое больше нуля')
        need(side in ('buy', 'sell'), f'сделка {i}: неизвестная сторона')
        prev = t
    return out


def queue_known(w):
    """Лимитку можно моделировать, только если у всех сделок окна известно nq."""
    return all(s == 'nq' for (t, *_), s in zip(w['trades'], w['qty_source']) if w['t0'] <= t <= w['deadline'])


def simulate(w, side, qty, plan, *, latency, max_age, **kw):
    """impact.simulate по одному проверенному окну. Каждый вызов начинается с чистой книги."""
    frames = check(w, max_age)
    need(side in impact.BOOK and whole(qty), 'неверная сторона или количество')
    need(type(latency) is int and 0 <= latency <= w['deadline'] - w['t0'], 'latency вне окна')
    need(not {'t0', 'deadline', 'trades'} & set(kw), 't0, deadline и сделки берутся только из окна')
    need(plan != 'limit' or queue_known(w), 'лимитка: не у всех сделок окна есть nq')
    result = impact.simulate(frames, side, qty, plan, t0=w['t0'], deadline=w['deadline'], latency=latency,
                             max_age=max_age, trades=[tuple(t) for t in w['trades']], **kw)
    return dict(result, segment=w['segment']['id'])


def main(argv):
    if len(argv) != 2 or not argv[1].isdigit():
        print(__doc__)
        return 2
    try:
        with open(argv[0], encoding='utf-8') as f:
            w = json.load(f)
        frames = check(w, int(argv[1]))
    except ValueError as e:                                # Rejected, неверный JSON или кодировка
        print('ОТКЛОНЕНО:', e)
        return 1
    print('ПРИНЯТО: кадров', len(frames), '· сделок', len(w['trades']),
          '· лимитка', 'доступна' if queue_known(w) else 'недоступна: нет nq')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
