"""RISK01. One virtual account: cash, reserves, partial fills, costs, drawdown, halt.

Offline model on synthetic events. It sends nothing anywhere and holds no limit
values: limits arrive in the `open` event, and a missing one blocks new entries.
Decisions (orders) can be refused. Facts (fills, costs, credits) never are: a fact
that contradicts the plan is kept and stops new entries. See README.md.
"""
from copy import deepcopy
from decimal import Context, Decimal, Inexact, InvalidOperation, localcontext
import hashlib
import json
import os
from pathlib import Path
import re

D = Decimal
ZERO = D(0)
EXACT = Context(prec=200, traps=[Inexact, InvalidOperation])
NUMBER = re.compile(r'-?\d{1,15}(\.\d{1,12})?')
AMOUNTS = ('order_risk', 'total_risk', 'drawdown', 'day_loss', 'exposure')
LIMITS = (*AMOUNTS, 'mark_age_ms', 'day_offset_min')
DAY_MS = 86_400_000
FIELDS = {
    'open': 'account currency cash limits',
    'instrument': 'symbol multiplier tick qty_step',
    'order': 'command_id symbol side qty price stop stop_slip fee_rate margin other_cost expires_ms',
    'cancel': 'command_id',
    'cancelled': 'command_id',
    'close': 'command_id position_id qty',
    'fill': 'execution_id command_id qty price fee',
    'cost': 'ref amount',
    'charge': 'charge_id position_id amount',
    'credit': 'execution_id amount',
    'mark': 'symbol price',
}
COMMON = {'type', 'event_id', 'occurred_ms', 'received_ms'}


class TornTail(ValueError):
    """The last line has no end. Nothing new until recover()."""


def need(ok, why):
    if not ok:
        raise ValueError(why)


def ident(x):
    need(type(x) is str and 0 < len(x) <= 100 and x == x.strip(), 'identifier')
    return x


def ms(x):
    need(type(x) is int and x > 0, 'time')
    return x


def num(x, low=None, strict=False, null=False):
    """Decimal text only. A float has already lost the exact amount."""
    if x is None and null:
        return None
    need(type(x) is str and NUMBER.fullmatch(x), 'amount must be decimal text')
    x = D(x)
    need(low is None or x > low or (x == low and not strict), 'amount out of range')
    return x


def text(x):
    if x is None:
        return None
    s = format(x, 'f')
    s = s.rstrip('0').rstrip('.') if '.' in s else s
    return '0' if s in ('-0', '') else s


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


class Entry:
    """An entry order and the position it opens share one id."""
    def __init__(self, e, spec):
        self.id, self.symbol, self.side = e['command_id'], e['symbol'], e['side']
        self.mult = spec['multiplier']
        self.qty = self.left = num(e['qty'], 0, True)
        self.price = num(e['price'], 0, True)
        self.stop_exec = num(e['stop'], 0, True) - self.side * num(e['stop_slip'], 0)
        self.rate = num(e['fee_rate'], 0)
        self.margin = num(e['margin'], 0, True)     # 1 is fully paid
        self.other = num(e['other_cost'], 0)
        self.expires = ms(e['expires_ms'])
        self.status = 'open'
        self.lots = []          # [quantity, price], first in first out
        self.unpriced = {}      # execution -> fee still reserved

    @property
    def held_qty(self):
        return sum((q for q, _ in self.lots), ZERO)

    @property
    def held(self):
        return sum((q * p for q, p in self.lots), ZERO) * self.mult * self.margin

    @property
    def working(self):
        return self.left if self.status in ('open', 'cancelling') else ZERO

    @property
    def done(self):
        return not self.working and not self.lots

    def expected_fee(self, qty):
        # A short filled at a better price is larger, so bound it by the stop.
        bound = self.price if self.side == 1 else self.stop_exec
        return qty * self.mult * bound * self.rate

    @property
    def reserve(self):
        bound = self.price if self.side == 1 else self.stop_exec
        cash = self.working * self.mult * bound * self.margin + self.expected_fee(self.working)
        return cash + sum(self.unpriced.values(), ZERO) + (ZERO if self.done else self.other)

    def size(self, mark):
        """Full value, not the margin: a jump over the stop is paid on all of it."""
        bound = self.price if self.side == 1 else self.stop_exec
        return self.mult * (self.working * bound + (self.held_qty * mark if self.lots else ZERO))

    def loss_from(self, qty, price):
        """Loss from an entry price to the stop, both fees included."""
        move = self.side * (price - self.stop_exec)
        return qty * self.mult * (max(move, ZERO) + self.rate * (price + self.stop_exec))

    @property
    def risk(self):
        """Counted from entry. An open loss does not free room for another order."""
        if self.done:
            return ZERO
        return (self.loss_from(self.working, self.price) + self.other
                + sum((self.loss_from(q, p) for q, p in self.lots), ZERO))

    def to_stop(self, mark):
        """What the current equity still loses if this stop is hit."""
        if self.done:
            return ZERO
        rest = self.loss_from(self.working, self.price) + self.other
        if self.lots:
            move = max(self.side * (mark - self.stop_exec), ZERO)
            rest += self.held_qty * self.mult * (move + self.rate * self.stop_exec)
        return rest


class State:
    def __init__(self):
        self.name = self.currency = self.limits = None
        self.initial = self.cash = self.realized = self.costs = ZERO
        self.specs, self.marks, self.entries, self.closes = {}, {}, {}, {}
        self.commands, self.fills, self.charges = set(), {}, {}
        self.charge_positions = {}  # keep the owner even while the amount is unknown
        self.due = {}           # exit execution -> amount not yet credited
        self.credited = {}
        self.unknown_fee = set()
        self.unresolved = []    # facts that could not be booked
        self.halted = []
        self.peak = self.max_dd = ZERO
        self.dd_complete = True
        self.clock = 0
        self.last_equity = None     # last known one, survives a gap in prices
        self.day = self.day_start = None
        self.day_halted = False

    @property
    def reserved(self):
        return sum((e.reserve for e in self.entries.values()), ZERO)

    @property
    def held(self):
        return sum((e.held for e in self.entries.values()), ZERO)

    @property
    def free(self):
        return self.cash - self.reserved - self.held

    @property
    def owed(self):
        return sum(self.due.values(), ZERO)

    def ceiling(self):
        """Equity if every unknown fee were zero. None when even that is unknown."""
        if self.unresolved or any(v is None for v in self.charges.values()):
            return None
        total = self.cash + self.owed
        for e in self.entries.values():
            if e.lots:
                mark = self.marks[e.symbol][1]
                if mark is None:
                    return None
                total += sum((e.side * (mark - p) * q for q, p in e.lots), ZERO) * e.mult
        return total

    def available(self):
        """Cash for a new order. An open loss on a margin position is not free."""
        lost = ZERO
        for e in self.entries.values():
            if e.lots and e.margin < 1:
                mark = self.marks[e.symbol][1]
                lost += sum((e.side * (mark - p) * q for q, p in e.lots), ZERO) * e.mult
        # Positive proceeds cannot fund a debit until credited. Reserve each
        # unsettled loss separately, even when the net amount due is positive.
        debits = sum((v for v in self.due.values() if v < 0), ZERO)
        return self.free + min(lost, ZERO) + debits

    def equity(self):
        return None if self.unknown_fee else self.ceiling()

    def roll_day(self):
        """A new day lifts only the day ban. Offset is local time minus UTC."""
        offset = self.limits['day_offset_min']
        day = None if offset is None else (self.clock + offset * 60_000) // DAY_MS
        if day != self.day:
            self.day, self.day_start, self.day_halted = day, None, False

    def day_base(self):
        return self.last_equity if self.day_start is None else self.day_start


class Account:
    """apply(event) -> outcome. The state changes completely or not at all."""
    def __init__(self):
        self.s = State()
        self.seen = {}

    def apply(self, event):
        with localcontext(EXACT):
            event = self._shape(event)
            body = canon(event)
            old = self.seen.get(event['event_id'])
            if old and old[0] == body:
                return dict(old[1], repeated=True)
            s = deepcopy(self.s)
            if old:
                s.unresolved.append(event['event_id'])
                outcome = self._halt(s, 'event_changed', dict(outcome='conflict'))
            else:
                need(event['received_ms'] >= s.clock, 'received time went back')
                need(event['occurred_ms'] <= event['received_ms'], 'fact from the future')
                need((event['type'] == 'open') == (s.limits is None), 'open must come first and once')
                s.clock = event['received_ms']
                if s.limits is not None:
                    s.roll_day()
                outcome = getattr(self, '_' + event['type'])(s, event)
                s.roll_day()
            self._settle(s, outcome)
            self.s = s
            if not old:
                self.seen[event['event_id']] = body, outcome
            return dict(outcome)

    @staticmethod
    def _shape(event):
        need(type(event) is dict and event.get('type') in FIELDS, 'event type')
        need(set(event) == COMMON | set(FIELDS[event['type']].split()), 'event fields')
        ident(event['event_id'])
        ms(event['occurred_ms'])
        ms(event['received_ms'])
        return deepcopy(event)

    @staticmethod
    def _halt(s, why, outcome):
        if why not in s.halted:
            s.halted.append(why)
        Account._stop_entries(s)
        outcome['halt'] = list(s.halted)
        return outcome

    @staticmethod
    def _stop_entries(s):
        for e in s.entries.values():
            if e.status == 'open' and e.left:
                e.status = 'cancelling'

    def _settle(self, s, outcome):
        """After every event: identity, negative cash, drawdown."""
        if s.cash + s.owed != s.initial + s.realized - s.costs:
            raise ArithmeticError('unbalanced account')
        if s.free < 0:
            self._halt(s, 'negative_cash', outcome)
        top, equity = s.ceiling(), s.equity()
        if equity is None:
            s.dd_complete = False
        else:
            s.peak = max(s.peak, equity)
            if s.day_start is None:
                # A gap over midnight belongs to the new day.
                s.day_start = equity if s.last_equity is None else max(s.last_equity, equity)
            s.last_equity = equity
        if top is not None:
            # With an unknown fee this is a lower bound, enough to prove a breach.
            fall = s.peak - top
            s.max_dd = max(s.max_dd, fall)
            limit = s.limits['drawdown']
            if limit is not None and fall >= limit:
                self._halt(s, 'drawdown', outcome)
            limit = s.limits['day_loss']
            if limit is not None and s.day is not None and s.day_base() - top >= limit:
                s.day_halted = True
                self._stop_entries(s)
                outcome['halt_day'] = True

    # Setup and prices

    def _open(self, s, e):
        need(type(e['limits']) is dict and set(e['limits']) == set(LIMITS), 'limits')
        s.name, s.currency = ident(e['account']), ident(e['currency'])
        s.initial = s.cash = s.peak = num(e['cash'], 0, True)
        age, offset = e['limits']['mark_age_ms'], e['limits']['day_offset_min']
        need(offset is None or (type(offset) is int and -720 <= offset <= 840), 'day offset')
        s.limits = {k: num(e['limits'][k], 0, True, null=True) for k in AMOUNTS}
        s.limits['mark_age_ms'] = None if age is None else ms(age)
        s.limits['day_offset_min'] = offset
        return dict(outcome='opened')

    def _instrument(self, s, e):
        need(ident(e['symbol']) not in s.specs, 'instrument already set')
        s.specs[e['symbol']] = {k: num(e[k], 0, True) for k in ('multiplier', 'tick', 'qty_step')}
        s.marks[e['symbol']] = 0, None
        return dict(outcome='added')

    def _mark(self, s, e):
        need(ident(e['symbol']) in s.specs, 'unknown instrument')
        price = num(e['price'], 0, True, null=True)
        if e['occurred_ms'] < s.marks[e['symbol']][0]:
            return dict(outcome='late')
        s.marks[e['symbol']] = e['occurred_ms'], price
        return dict(outcome='marked')

    # Decisions

    def _order(self, s, e):
        why, entry = self._refusal(s, e)
        if why != 'duplicate_command':
            s.commands.add(e['command_id'])
        if why:
            return dict(outcome='refused', reason=why)
        s.entries[entry.id] = entry
        return dict(outcome='accepted', risk=text(entry.risk), reserved=text(entry.reserve))

    @staticmethod
    def _refusal(s, e):
        need(not ident(e['command_id']).startswith('stop:'), 'reserved identifier')
        need(type(e['side']) is int and e['side'] in (1, -1), 'side')
        if e['command_id'] in s.commands:
            return 'duplicate_command', None
        for k in ('qty', 'price', 'stop', 'stop_slip', 'fee_rate', 'margin', 'other_cost', 'expires_ms'):
            if e[k] is None:
                return 'unknown_' + k, None
        spec = s.specs.get(ident(e['symbol']))
        if spec is None:
            return 'unknown_instrument', None
        new, stop = Entry(e, spec), num(e['stop'])
        if new.price % spec['tick'] or stop % spec['tick'] or new.qty % spec['qty_step']:
            return 'step', None
        if new.side * (new.price - stop) <= 0 or new.stop_exec <= 0 or new.rate >= 1 or new.margin > 1:
            return 'terms', None
        if s.halted:
            return 'halted', None
        if s.day_halted:
            return 'day_halted', None
        if e['received_ms'] >= new.expires:
            return 'expired', None
        for k in LIMITS:
            if s.limits[k] is None:
                return 'unknown_limit_' + k, None
        equity = s.equity()
        if equity is None:
            return 'unknown_equity', None
        active = [x for x in s.entries.values() if not x.done]
        for x in active:
            if x.lots and e['received_ms'] - s.marks[x.symbol][0] > s.limits['mark_age_ms']:
                return 'stale_mark', None
        if new.risk > s.limits['order_risk']:
            return 'order_risk', None
        if sum((x.risk for x in active), new.risk) > s.limits['total_risk']:
            return 'total_risk', None
        if sum((x.size(s.marks[x.symbol][1]) for x in active), new.size(None)) > s.limits['exposure']:
            return 'exposure', None
        worst = equity - new.risk - sum((x.to_stop(s.marks[x.symbol][1]) for x in active), ZERO)
        if s.peak - worst >= s.limits['drawdown']:
            return 'drawdown_room', None
        if s.day_base() - worst >= s.limits['day_loss']:
            return 'day_room', None
        if new.reserve > s.available():
            return 'cash', None
        return None, new

    def _close(self, s, e):
        """Always open for an existing position, also after a halt."""
        need(not ident(e['command_id']).startswith('stop:'), 'reserved identifier')
        qty, entry = num(e['qty'], 0, True), s.entries.get(ident(e['position_id']))
        if e['command_id'] in s.commands:
            return dict(outcome='refused', reason='duplicate_command')
        s.commands.add(e['command_id'])
        if entry is None or not entry.lots:
            return dict(outcome='refused', reason='no_position')
        pending = sum((c['left'] for c in s.closes.values()
                       if c['position'] == entry.id and c['status'] != 'cancelled'), ZERO)
        if qty % s.specs[entry.symbol]['qty_step'] or qty + pending > entry.held_qty:
            return dict(outcome='refused', reason='quantity')
        if entry.status == 'open' and entry.left:
            entry.status = 'cancelling'
        s.closes[e['command_id']] = dict(position=entry.id, left=qty, status='open')
        return dict(outcome='accepted')

    def _cancel(self, s, e, status='cancelling'):
        """A request keeps the reserve. Only a confirmation releases it."""
        x = s.entries.get(ident(e['command_id']))
        c = s.closes.get(e['command_id'])
        if x is None and c is None:
            return dict(outcome='refused', reason='unknown_command')
        now, left = (x.status, x.left) if x else (c['status'], c['left'])
        if not left or now == 'cancelled':
            return dict(outcome='refused', reason='nothing_to_cancel')
        if x:
            x.status = status
        else:
            c['status'] = status
        return dict(outcome=status)

    def _cancelled(self, s, e):
        return self._cancel(s, e, 'cancelled')

    # Facts

    def _conflict(self, s, e, why):
        s.unresolved.append(e['event_id'])
        return self._halt(s, why, dict(outcome='conflict', reason=why))

    def _fill(self, s, e):
        key = ident(e['execution_id'])
        fact = {k: e[k] for k in ('command_id', 'qty', 'price', 'fee', 'occurred_ms')}
        qty, price = num(e['qty'], 0, True), num(e['price'], 0, True)
        fee = num(e['fee'], 0, null=True)
        if key in s.fills:
            if s.fills[key] == fact:
                return dict(outcome='duplicate')
            return self._conflict(s, e, 'execution_changed')
        if key in s.charges:
            return self._conflict(s, e, 'charge_changed')
        s.fills[key] = fact
        cid = ident(e['command_id'])
        x, c = s.entries.get(cid), s.closes.get(cid)
        if cid.startswith('stop:'):
            x, c = None, dict(position=cid[5:], left=None, status='open')
        if x is None and (c is None or c['position'] not in s.entries):
            return self._conflict(s, e, 'unknown_command')
        entry = x or s.entries[c['position']]
        if qty % s.specs[entry.symbol]['qty_step']:
            return self._conflict(s, e, 'step')
        out = dict(outcome='filled')
        if x:
            if qty > x.left:
                return self._conflict(s, e, 'overfill')
            wrong = ('fill_after_cancel' if x.status == 'cancelled' else
                     'fill_after_expiry' if e['occurred_ms'] >= x.expires else
                     'worse_than_limit' if x.side * (price - x.price) > 0 else
                     'fee_above_plan' if fee is not None and fee > qty * price * x.mult * x.rate
                     else None)
            x.left -= qty
            x.lots.append([qty, price])
            if fee is None:
                x.unpriced[key] = x.expected_fee(qty)
                s.unknown_fee.add(key)
            else:
                s.cash -= fee
                s.costs += fee
        else:
            if qty > entry.held_qty or (c['left'] is not None and qty > c['left']):
                return self._conflict(s, e, 'overfill')
            wrong = 'fill_after_cancel' if c['status'] == 'cancelled' else None
            if c['left'] is not None:
                c['left'] -= qty
            back, rest = ZERO, qty
            while rest:
                lot = entry.lots[0]
                part = min(rest, lot[0])
                back += part * lot[1] * entry.mult
                lot[0] -= part
                rest -= part
                if not lot[0]:
                    entry.lots.pop(0)
            result = entry.side * (qty * price * entry.mult - back)
            s.realized += result
            s.cash -= back * entry.margin
            s.due[key] = back * entry.margin + result - (fee or ZERO)
            if fee is None:
                s.unknown_fee.add(key)
            else:
                s.costs += fee
            out['result'] = text(result)
        if e['occurred_ms'] >= s.marks[entry.symbol][0]:
            s.marks[entry.symbol] = e['occurred_ms'], price
        return self._halt(s, wrong, out) if wrong else out

    def _cost(self, s, e):
        """The amount of a cost that was reported as unknown."""
        ref = ident(e['ref'])
        if ref in s.charges and s.charges[ref] is None:
            return self._pay(s, ref, s.charge_positions[ref], num(e['amount']))
        amount = num(e['amount'], 0)
        if ref not in s.unknown_fee:
            return self._conflict(s, e, 'unexpected_cost')
        s.unknown_fee.remove(ref)
        s.costs += amount
        if ref in s.due:
            s.due[ref] -= amount
            return dict(outcome='booked')
        s.cash -= amount
        entry = next(x for x in s.entries.values() if ref in x.unpriced)
        entry.unpriced.pop(ref)
        fact = s.fills[ref]
        if amount > num(fact['qty']) * num(fact['price']) * entry.mult * entry.rate:
            return self._halt(s, 'fee_above_plan', dict(outcome='booked'))
        return dict(outcome='booked')

    def _charge(self, s, e):
        """Funding and other costs. Positive is paid, negative is received."""
        key, amount = ident(e['charge_id']), num(e['amount'], null=True)
        if key in s.fills or key in s.charges:
            if (key in s.charges and s.charges[key] == amount
                    and s.charge_positions[key] == e['position_id']):
                return dict(outcome='duplicate')
            return self._conflict(s, e, 'charge_changed')
        if e['position_id'] is not None and ident(e['position_id']) not in s.entries:
            return self._conflict(s, e, 'unknown_position')
        s.charge_positions[key] = e['position_id']
        if amount is None:
            s.charges[key] = None
            return dict(outcome='unknown_amount')
        return self._pay(s, key, e['position_id'], amount)

    @staticmethod
    def _pay(s, key, position, amount):
        s.charges[key] = amount
        s.cash -= amount
        s.costs += amount
        if position is not None and amount > 0:
            x = s.entries[position]
            x.other = max(x.other - amount, ZERO)
        return dict(outcome='booked')

    def _credit(self, s, e):
        key, amount = ident(e['execution_id']), num(e['amount'])
        if key in s.credited:
            return (dict(outcome='duplicate') if s.credited[key] == amount
                    else self._conflict(s, e, 'credit_changed'))
        if key in s.unknown_fee and key in s.due:
            return dict(outcome='deferred', reason='unknown_fee')
        if key not in s.due or s.due[key] != amount:
            return self._conflict(s, e, 'unexpected_credit')
        s.cash += s.due.pop(key)
        s.credited[key] = amount
        return dict(outcome='credited')

    def view(self):
        with localcontext(EXACT):
            s = self.s
            equity = s.equity()
            base = s.day_base() if s.day is not None else None
            return dict(
                free=text(s.free), reserved=text(s.reserved), held=text(s.held), due=text(s.owed),
                realized=text(s.realized), costs=text(s.costs), equity=text(equity),
                peak=text(s.peak), drawdown=None if equity is None else text(s.peak - equity),
                max_drawdown=text(s.max_dd), drawdown_complete=s.dd_complete,
                risk=text(sum((e.risk for e in s.entries.values()), ZERO)),
                positions={k: text(e.held_qty) for k, e in sorted(s.entries.items()) if e.lots},
                working={k: [text(e.left), e.status] for k, e in sorted(s.entries.items()) if e.working},
                day=s.day, day_start=text(base), day_halted=s.day_halted,
                day_loss=None if equity is None or base is None else text(base - equity),
                halted=list(s.halted), unresolved=list(s.unresolved))


class Book:
    """Account plus an append-only journal file. One writer."""
    def __init__(self, path, journal_id):
        self.path, self.id = Path(path), ident(journal_id)
        self.account, self.seq, self.head, self.size = Account(), 0, '', 0
        self.broken = False

    @classmethod
    def create(cls, path, journal_id, opening):
        book = cls(path, journal_id)
        need(opening.get('type') == 'open', 'open must come first')
        if not (book.path.exists() and book.path.stat().st_size == 0):
            book.path.open('xb').close()
        book.apply(opening)
        return book

    def _line(self, event, outcome, account):
        row = dict(schema=4, journal_id=self.id, seq=self.seq + 1, prev=self.head,
                   event=event, outcome=outcome, state=account.view())
        row['hash'] = hashlib.sha256(canon(row).encode()).hexdigest()
        return row

    def apply(self, event):
        need(not self.broken, 'write failed earlier: load the journal again')
        trial = Account()
        trial.s, trial.seen = self.account.s, dict(self.account.seen)
        outcome = trial.apply(event)
        if outcome.get('repeated'):
            return outcome
        row = self._line(event, outcome, trial)
        data = (canon(row) + '\n').encode()
        need(self.path.stat().st_size == self.size, 'journal changed by someone else')
        self.broken = True      # stays set if anything below fails
        self._write(data)
        self.broken = False
        self.account, self.seq, self.head = trial, row['seq'], row['hash']
        self.size += len(data)
        return outcome

    def _write(self, data):
        with self.path.open('ab', buffering=0) as f:
            need(f.write(data) == len(data), 'short write')
            os.fsync(f.fileno())

    @classmethod
    def load(cls, path, expect_head=None):
        """Replay every event and compare every stored result."""
        data = Path(path).read_bytes()
        if not data.endswith(b'\n'):
            raise TornTail('journal is empty or its last line is torn')
        rows = [json.loads(x) for x in data[:-1].split(b'\n')]
        need(type(rows[0]) is dict, 'line 1: not a record')
        book = cls(path, rows[0].get('journal_id'))
        for n, row in enumerate(rows, 1):
            need(type(row) is dict and 'event' in row, f'line {n}: not a record')
            try:
                outcome = book.account.apply(row['event'])
            except (ValueError, ArithmeticError) as why:
                raise ValueError(f'line {n}: {why}') from why
            need(canon(row) == canon(book._line(row['event'], outcome, book.account)),
                 f'line {n}: does not match replay')
            book.seq, book.head = n, row['hash']
        need(expect_head in (None, book.head), 'journal is older than the known head')
        book.size = len(data)
        return book

    @classmethod
    def recover(cls, path):
        """Set the torn tail aside in a separate file, then load what is whole."""
        path = Path(path)
        data = path.read_bytes()
        whole = data.rfind(b'\n') + 1
        need(whole, 'no complete record: start a new file')
        if whole < len(data):
            # Another tear can occur after recovery at exactly the same offset.
            # Never overwrite earlier evidence or truncate before syncing this copy.
            suffix = 0
            while True:
                name = f'{path.name}.torn-{whole}' + (f'.{suffix}' if suffix else '')
                try:
                    backup = path.with_name(name).open('xb')
                    break
                except FileExistsError:
                    suffix += 1
            with backup as f:
                need(f.write(data[whole:]) == len(data) - whole, 'short backup write')
                f.flush()
                os.fsync(f.fileno())
            with path.open('r+b') as f:
                f.truncate(whole)
                os.fsync(f.fileno())
        return cls.load(path)
