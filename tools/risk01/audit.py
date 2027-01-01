"""Independent recount of a RISK01 journal. Does not import account.py.

Money comes only from raw facts, in fractions, by another route: equity is cash
flow plus the open quantity at the last price, without lots or reserves.
Decisions are re-tested against the limits. Usage: python3 audit.py journal.jsonl
"""
from datetime import datetime, timedelta, timezone
from fractions import Fraction as F
import json
import sys

FACTS = ('filled',)


def recount(rows):
    """Problems found, as (line, what, stored, recounted)."""
    bad = []
    start = rows[0]['event']
    initial = F(start['cash'])
    limits = {k: None if v is None else F(v) for k, v in start['limits'].items()}
    shift = start['limits']['day_offset_min']
    zone = None if shift is None else timezone(timedelta(minutes=shift))
    known_equity, today, base, banned = [], None, None, False   # known_equity: (date, amount)
    spec, price, orders, fills, fee, charge, credited, owner = ({} for _ in range(8))
    cancelled, unbooked, halted = set(), False, False
    peak = low = F(0)
    peak = initial

    def buys(pid):
        return [(F(f['qty']), F(f['price'])) for f in fills.values() if f['command_id'] == pid]

    def sales(pid):
        return [(k, F(f['qty']), F(f['price'])) for k, f in fills.items() if f['position'] == pid]

    def stop_price(o):
        return F(o['stop']) - o['side'] * F(o['stop_slip'])

    def open_cost(pid, size):
        """Cost of the newest units: the oldest are sold first."""
        total = F(0)
        for q, p in reversed(buys(pid)):
            take = min(q, size)
            total += take * p
            size -= take
        return total

    closing = {}
    for n, row in enumerate(rows, 1):
        e, out, kind = row['event'], row['outcome'], row['event']['type']
        result = out['outcome']
        if zone and result != 'conflict':
            moment = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=e['received_ms'])
            date = moment.astimezone(zone).date()
            if date != today:
                today, banned = date, False
        before = dict(state) if n > 1 else None
        if result == 'conflict':
            unbooked = True
        elif kind == 'instrument':
            spec[e['symbol']] = F(e['multiplier'])
            price[e['symbol']] = (0, None)
        elif kind == 'order' and result == 'accepted':
            orders[e['command_id']] = e
        elif kind == 'close' and result == 'accepted':
            closing[e['command_id']] = e['position_id']
        elif kind == 'cancelled' and result == 'cancelled':
            cancelled.add(e['command_id'])
        elif kind == 'fill' and result in FACTS:
            cid = e['command_id']
            entry = cid in orders
            pid = None if entry else cid[5:] if cid.startswith('stop:') else closing[cid]
            fills[e['execution_id']] = dict(e, position=pid)
            if e['fee'] is not None:
                fee[e['execution_id']] = F(e['fee'])
            symbol = orders[cid if entry else pid]['symbol']
            if e['occurred_ms'] >= price[symbol][0]:
                price[symbol] = e['occurred_ms'], F(e['price'])
        elif kind == 'cost' and result == 'booked':
            (charge if e['ref'] in charge else fee)[e['ref']] = F(e['amount'])
        elif kind == 'charge' and result in ('booked', 'unknown_amount'):
            owner[e['charge_id']] = e['position_id']
            charge[e['charge_id']] = None if e['amount'] is None else F(e['amount'])
        elif kind == 'credit' and result == 'credited':
            credited[e['execution_id']] = F(e['amount'])
        elif kind == 'mark' and result == 'marked':
            price[e['symbol']] = e['occurred_ms'], None if e['price'] is None else F(e['price'])

        costs = sum(fee.values()) + sum(v for v in charge.values() if v is not None)
        known = not unbooked and None not in charge.values()
        debits = margin_pnl = flow = held = realized = due = risk = to_stop = reserved = size_all = F(0)
        for pid, o in orders.items():
            m, side = spec[o['symbol']], o['side']
            bought, sold = buys(pid), sales(pid)
            size = sum(q for q, _ in bought) - sum(q for _, q, _ in sold)
            cost = open_cost(pid, size)
            pledge = F(o['margin'])
            held += cost * m * pledge
            spent = sum(q * p for q, p in bought) - cost
            got = sum(q * p for _, q, p in sold)
            realized += side * (got - spent) * m
            flow += side * (got - sum(q * p for q, p in bought)) * m
            now = price[o['symbol']][1]
            if size and now is None:
                known = False
            elif size:
                flow += side * size * now * m
                if pledge < 1:
                    margin_pnl += side * (size * now - cost) * m
            # What is out and not credited: released cost plus result minus fee.
            done = F(0)
            for k, q, p in sold:
                first = sum(x for x, _ in bought) - done
                back = open_cost(pid, first) - open_cost(pid, first - q)
                done += q
                if k not in credited:
                    pending = m * (back * pledge + side * (q * p - back)) - fee.get(k, 0)
                    due += pending
                    debits += max(-pending, 0)
            left = F(0) if pid in cancelled else F(o['qty']) - sum(q for q, _ in bought)
            end, rate = stop_price(o), F(o['fee_rate'])
            bound = F(o['price']) if side == 1 else end
            # An unpaid entry fee outlives the position.
            waiting = sum(F(f['qty']) for k, f in fills.items()
                          if f['command_id'] == pid and k not in fee)
            reserved += m * bound * waiting * rate
            size_all += m * (left * bound + (size * now if size and now is not None else 0))
            if left or size:
                paid = sum(max(charge[k], 0) for k, x in owner.items() if x == pid and charge[k] is not None)
                other = max(F(o['other_cost']) - paid, 0)

                def loss(q, p):
                    return m * q * (max(side * (p - end), 0) + rate * (p + end))
                part, rest = size, F(0)
                for q, p in reversed(bought):
                    rest += loss(min(q, part), p)
                    part -= min(q, part)
                reserved += m * bound * left * (pledge + rate) + other
                risk += loss(left, F(o['price'])) + rest + other
                if now is not None or not size:
                    to_stop += loss(left, F(o['price'])) + other
                    if size:
                        to_stop += m * size * (max(side * (now - end), 0) + rate * end)
        top = initial + flow - costs if known else None
        equity = top if len(fee) == len(fills) else None
        if equity is not None:
            peak = max(peak, equity)
            known_equity.append((today, equity))
        # Larger of the last amount before today and the first one today.
        here = [i for i, (d, _) in enumerate(known_equity) if d == today]
        base = None
        if zone and known_equity:
            i = here[0] if here else len(known_equity)
            base = max(x for _, x in known_equity[max(i - 1, 0):i + 1])
        ban_before = banned
        if base is not None and top is not None and limits['day_loss'] is not None:
            banned = banned or base - top >= limits['day_loss']
        if banned != row['state']['day_halted']:
            bad.append((n, 'day ban', str(row['state']['day_halted']), str(banned)))
        if top is not None:
            low = max(low, peak - top)
        state = dict(realized=realized, held=held, reserved=reserved, costs=costs, due=due, risk=risk,
                     equity=equity, peak=peak, day_start=base,
                     day_loss=None if equity is None or base is None else base - equity, max_drawdown=low)
        stored = row['state']
        for k, v in state.items():
            if (None if stored[k] is None else F(stored[k])) != v:
                bad.append((n, k, stored[k], None if v is None else str(v)))
        total = sum(F(stored[k]) for k in ('free', 'reserved', 'held', 'due'))
        if total != initial + realized - costs:
            bad.append((n, 'identity', str(total), str(initial + realized - costs)))
        if F(stored['free']) < 0 and not stored['halted']:
            bad.append((n, 'negative cash without halt', stored['free'], None))
        limit = limits['drawdown']
        if limit is not None and low >= limit and 'drawdown' not in stored['halted']:
            bad.append((n, 'limit passed without halt', str(limit), str(low)))
        if halted and not stored['halted']:
            bad.append((n, 'halt disappeared', None, None))
        if kind == 'order' and result == 'accepted':
            if halted or ban_before:
                bad.append((n, 'entry after halt', None, None))
            if None in limits.values() or before['equity'] is None:
                bad.append((n, 'entry with an unknown limit or equity', None, None))
            else:
                end, m = stop_price(e), spec[e['symbol']]
                own = (m * F(e['qty']) * (abs(F(e['price']) - end)
                       + F(e['fee_rate']) * (F(e['price']) + end)) + F(e['other_cost']))
                cash_left = initial + realized - costs - due - held - reserved
                if cash_left + min(margin_pnl, 0) < debits:
                    bad.append((n, 'unfunded reservation', str(cash_left), str(debits)))
                if own > limits['order_risk'] or risk > limits['total_risk']:
                    bad.append((n, 'risk above limit', str(own), str(risk)))
                if size_all > limits['exposure']:
                    bad.append((n, 'size above limit', str(size_all), None))
                if peak - equity + to_stop >= limits['drawdown']:
                    bad.append((n, 'no room before drawdown limit', None, None))
                if base - equity + to_stop >= limits['day_loss']:
                    bad.append((n, 'no room before day limit', None, None))
        halted = bool(stored['halted'])
    return bad


if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8') as f:
        found = recount([json.loads(x) for x in f])
    print('\n'.join(map(str, found)) or 'OK: every line matches the recount')
    sys.exit(bool(found))
