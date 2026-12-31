"""Limits under stress, by STRESS.md. Virtual money only.

python3 stress.py run OUT HISTORY [paths]   HISTORY is tools/execution/cases at 66920ceb
python3 stress.py check OUT HISTORY         S2, S3 and S5 on a sample
python3 stress.py fair                      S1
python3 stress.py exposure OUT              S6
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from decimal import Decimal as D, ROUND_DOWN
import hashlib
import json
import os
from pathlib import Path
import random
import sys

from account import EXACT, Account, canon, localcontext
from audit import recount

START = 10_000
NONE = 10**12               # "no limit": can never be reached
MARGIN = D('0.1')
TRADE = ('0.5', '1', '2', '5', '10', '25', None)
SETTINGS = [(r, None, day, dd) for r in TRADE for day in ('2', '5', '10', None) for dd in ('10', '25', '50', None)]
SETTINGS += [(r, total, None, None) for r in TRADE for total in ('5', '15', '50')]
SETTINGS += [(r, '5', '2', '10') for r in TRADE]      # trade, total, day, drawdown
MARKETS = ('fair', 'edge', 'streaks', 'gaps', 'costly', 'crowd')
STEPS, STEP_MS = 240, 4_320_000     # 20 steps a day, 12 days
STEP = D('0.001')


class Quick(Account):
    """Same rules without a copy of the state per event. S3 compares it with Account."""
    def apply(self, event):
        with localcontext(EXACT):
            s = self.s
            s.clock = event['received_ms']
            if s.limits is not None:
                s.roll_day()
            outcome = getattr(self, '_' + event['type'])(s, event)
            s.roll_day()
            self._settle(s, outcome)
            for k in [k for k, e in s.entries.items() if e.done and not e.unpriced]:
                del s.entries[k]
            return outcome


def made_path(market, seed):
    """Prices and signals, the same for every setting."""
    r = random.Random(f'{market}/{seed}')
    names = [f'S{i}' for i in range(10 if market == 'crowd' else 3)]
    price = {s: 100.0 for s in names}
    active, steps = {}, []          # active: symbol -> [side, steps left]
    crash = r.randint(60, STEPS - 40)
    for n in range(STEPS):
        shock = r.gauss(0, .004) if market == 'crowd' else 0
        against = market == 'streaks' and n // 40 % 2
        for s in names:
            move = shock + r.gauss(0, .005)
            if s in active:
                side = active[s][0]
                move += side * (.0008 if market == 'edge' else -.003 if against else 0)
                active[s][1] -= 1
                if not active[s][1]:
                    del active[s]
            if market == 'gaps' and r.random() < .03:
                move += r.choice((1, -1)) * r.uniform(.05, .15)
            if market == 'crowd' and n == crash:
                move -= .2
            price[s] = max(1.0, price[s] * (1 + move))
        signals = []
        together = r.choice((1, -1))
        if market == 'crowd' and n == crash - 1:
            together = 1            # everybody is long just before the fall
        for s in names:
            ask = n % 8 == (crash - 1) % 8 if market == 'crowd' else r.random() < .15
            if ask and s not in active and n < STEPS - 10:
                side = together if market == 'crowd' else r.choice((1, -1))
                hold = r.randint(3, 8)
                active[s] = [side, hold]
                signals.append((s, side, r.uniform(.005, .02), hold))
        steps.append((n * STEP_MS + 1, {s: D(round(price[s] * 100)) / 100 for s in names}, signals))
    cost = dict(fee='0.001', slip='0.001', funding='0.0005') if market == 'costly' else dict(
        fee='0.0005', slip='0.0002', funding='0')
    return dict(cost, tick='0.01', steps=steps, target=2)


def history_path(folder, half):
    """H entries: open of the next minute, then closes. Stop 0.3% at a close, else the last one."""
    banned = set()
    for name in ('coins-exam.txt', 'coins-reserve.txt'):
        banned |= set((Path(__file__).parents[1] / 'hq15/practice81' / name).read_text().split())
    pins = json.loads((folder / 'checks.json').read_text())
    split = 1772323200000       # 1 March 2026, as in the earlier protocol
    marks, signals = defaultdict(dict), defaultdict(list)
    for file in sorted(folder.glob('*.csv')):
        data = file.read_bytes()
        if file.stem in banned or hashlib.sha256(data).hexdigest() != pins[file.stem]:
            raise ValueError(f'{file.stem}: exam coin or changed file')
        for row in data.decode().splitlines()[1:]:
            t, cells = row.split(',')
            t, cells = int(t), [int(x) for x in cells.split()]
            if (t >= split) != half:
                continue
            bars = [cells[i:i + 4] for i in range(0, len(cells), 4)][:-1]   # the last bar is a later delay test
            marks[t + 60_000][file.stem] = D(bars[0][0]) / 10**6
            # One ms before the next open: exits of a minute go before entries of the next.
            for k, bar in enumerate(bars):
                marks[t + (k + 2) * 60_000 - 1][file.stem] = D(bar[3]) / 10**6
            signals[t + 60_000].append((file.stem, 1, D('0.003'), len(bars)))
    steps = [(t, marks[t], signals[t]) for t in sorted(marks)]
    return dict(fee='0.0007', slip='0', funding='0', tick='0.000001', steps=steps, target=None)


class Trader:
    """Follows the signals with one setting. A stopped account is replaced by a new one."""
    def __init__(self, path, setting, kind=Quick, record=False):
        self.path, self.kind = path, kind
        self.risk, *rest = [None if x is None else D(x) * START / 100 for x in (*setting, None)[:5]]
        amounts = [NONE if x is None else x for x in (self.risk, *rest)]
        self.limits = dict(zip(('order_risk', 'total_risk', 'day_loss', 'drawdown', 'exposure'), map(str, amounts)))
        self.limits.update(mark_age_ms=10**11, day_offset_min=0)
        self.dd_limit = rest[2]
        self.rows = [] if record else None
        self.sum = dict.fromkeys('net gross trades refused halts frozen day_bans liquidations ruined debt accounts'.split(), 0)
        self.sum.update(max_dd=D(0), over=D(0))
        self.fee, self.slip, self.funding = (D(path[k]) for k in ('fee', 'slip', 'funding'))
        self.tick = D(path['tick'])
        self.n = 0
        self.open_account(path['steps'][0][0])

    def send(self, kind, **x):
        self.n += 1
        event = dict(type=kind, event_id=f'e{self.n}', occurred_ms=self.t, received_ms=self.t, **x)
        out = self.account.apply(event)
        if self.rows is not None:
            self.rows[-1].append(dict(event=event, outcome=out, state=self.account.view()))
        if 'halt_day' in out and not self.banned:
            self.sum['day_bans'] += 1
        self.banned = self.account.s.day_halted
        return out

    def open_account(self, t):
        self.t, self.account, self.held, self.banned = t, self.kind(), {}, False
        self.traded = False
        if self.rows is not None:
            self.rows.append([])
        self.sum['accounts'] += 1
        self.send('open', account='v', currency='U', cash=str(START), limits=self.limits)
        for s in sorted({s for _, prices, _ in self.path['steps'] for s in prices}):
            self.send('instrument', symbol=s, multiplier='1', tick=str(self.tick), qty_step=str(STEP))

    def finish(self):
        s = self.account.s
        end = s.equity()
        add = self.sum
        add['net'] += end - START
        add['gross'] += s.realized
        add['max_dd'] = max(add['max_dd'], s.max_dd)
        if self.dd_limit is not None:
            add['over'] = max(add['over'], s.max_dd - self.dd_limit)
        add['halts'] += 'drawdown' in s.halted
        add['ruined'] += end <= START // 10
        add['debt'] += end < 0

    def exit(self, s, price):
        side, qty = self.held[s]['side'], self.held[s]['qty']
        fill = self.round(price * (1 - side * self.slip), -side)
        name = f"x{self.held[s]['id']}"
        self.send('fill', execution_id=name, command_id='stop:' + self.held[s]['id'], qty=format(qty, 'f'),
                  price=str(fill), fee=self.cost(qty * fill))
        self.send('credit', execution_id=name, amount=format(self.account.s.due[name], 'f'))
        del self.held[s]

    def cost(self, value):
        # The journal keeps 12 decimals. Down, or it would exceed the plan.
        return format((value * self.fee).quantize(D('1e-12'), ROUND_DOWN), 'f')

    def round(self, x, up):
        """To the tick, always to the worse side."""
        n = x / self.tick
        whole = n.to_integral_value(ROUND_DOWN)
        return (whole + (1 if up > 0 and whole != n else 0)) * self.tick

    def enter(self, signal, price):
        s, side, distance, hold = signal
        limit = self.round(price * (1 + side * self.slip), side)
        stop = self.round(price * (1 - side * D(str(round(distance, 6)))), -side)
        slip = self.round(stop * self.slip, 1)
        worst = stop - side * slip
        loss = abs(limit - worst) + self.fee * (limit + worst)
        bound = limit if side == 1 else worst
        with localcontext(EXACT):
            free = self.account.s.available()
        most = free / (bound * (MARGIN + self.fee))
        qty = most if self.risk is None else min(most, self.risk / loss)
        qty = (qty / STEP).to_integral_value(ROUND_DOWN) * STEP
        if qty <= 0:
            self.sum['refused'] += 1
            return
        cid = f'o{self.n}'
        out = self.send('order', command_id=cid, symbol=s, side=side, qty=format(qty, 'f'), price=str(limit), stop=str(stop),
                        stop_slip=str(slip), fee_rate=str(self.fee), margin=str(MARGIN), other_cost='0',
                        expires_ms=self.t + 1)
        if out['outcome'] != 'accepted':
            self.sum['refused'] += 1
            if out['reason'] == 'drawdown_room' and not self.held and self.traded:
                self.sum['frozen'] += 1         # too close to the limit to ever trade again
                self.finish()
                self.open_account(self.t)
            return
        self.traded = True
        self.send('fill', execution_id='f' + cid, command_id=cid, qty=format(qty, 'f'), price=str(limit),
                  fee=self.cost(qty * limit))
        self.sum['trades'] += 1
        target = None if self.path['target'] is None else price + self.path['target'] * (price - stop)
        self.held[s] = dict(id=cid, side=side, qty=qty, stop=stop, target=target, left=hold)

    def run(self):
        steps = self.path['steps']
        last = len(steps) - 1
        for n, (t, prices, signals) in enumerate(steps):
            self.t = t
            new = {x[0] for x in signals} if self.path['target'] is None else ()
            for s in [s for s in self.held if s in prices and s not in new]:
                self.send('mark', symbol=s, price=str(prices[s]))
            if self.funding and n % 10 == 9:
                for s, h in self.held.items():
                    self.send('charge', charge_id=f'c{self.n}', position_id=h['id'],
                              amount=format(h['qty'] * prices[s] * self.funding, 'f'))
            size = sum((h['qty'] * self.account.s.marks[s][1] for s, h in self.held.items()), D(0))
            dead = bool(size) and self.account.s.equity() <= size * D('0.005')
            for s in list(self.held):
                h = self.held[s]
                if dead or n == last:
                    self.exit(s, self.account.s.marks[s][1])
                elif s in prices and s not in new:
                    h['left'] -= 1
                    p, side = prices[s], h['side']
                    if (side * (p - h['stop']) <= 0 or not h['left']
                            or (h['target'] is not None and side * (p - h['target']) >= 0)):
                        self.exit(s, p)
            self.sum['liquidations'] += dead
            if not self.held and n < last and (dead or self.account.s.halted):
                self.finish()
                self.open_account(t)
            for x in signals:
                if x[0] not in self.held and not self.account.s.halted and n < last:
                    self.enter(x, prices[x[0]])
        self.finish()
        return self.sum


def path_of(job, folder):
    market, seed = job
    return history_path(folder, seed) if market == 'history' else made_path(market, seed)


def work(args):
    job, folder, settings = args
    path = path_of(job, folder)
    out = []
    for i in settings:
        x = Trader(path, SETTINGS[i]).run()
        out.append([*job, i, *('none' if v is None else v for v in SETTINGS[i]),
                    *(format(x[k], '.2f') if isinstance(x[k], D) else x[k] for k in COLUMNS)])
    return out


COLUMNS = 'net gross trades refused halts frozen day_bans liquidations ruined debt accounts max_dd over'.split()
HEAD = 'market path setting trade total day drawdown'.split() + COLUMNS


def run(out, folder, paths=10):
    jobs = [(m, s) for m in MARKETS for s in range(paths)] + [('history', 0), ('history', 1)]
    tasks = [(j, folder, range(i, len(SETTINGS), 10)) for j in jobs for i in range(10)]
    tasks.sort(key=lambda x: x[0][0] != 'history')          # the longest first
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        rows = [r for part in pool.map(work, tasks) for r in part]
    order = (*MARKETS, 'history')
    rows.sort(key=lambda r: (order.index(r[0]), r[1], r[2]))
    with open(out, 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(HEAD)
        w.writerows(rows)


def control(args):
    seed, size = args
    path = dict(made_path('fair', seed), slip='0')
    return float(Trader(path, (size, None, None, None)).run()['gross'])


def fair():
    """S1. Before costs a coin toss must earn nothing."""
    bad = False
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        for size in TRADE:
            x = list(pool.map(control, [(s, size) for s in range(1000, 1200)], chunksize=10))
            mean = sum(x) / len(x)
            error = (sum((v - mean) ** 2 for v in x) / (len(x) - 1) / len(x)) ** .5
            bad |= abs(mean) > 3 * error
            print(f'trade {size or "none"}: mean gross {mean:.0f}, standard error {error:.0f}, ratio {mean / error:+.2f}')
    return bad


def sized(args):
    market, seed = args
    path = made_path(market, seed)
    out = []
    for size in ('100', '200', '500', None):
        for trade in ('0.5', '1', '2', '5'):
            x = Trader(path, (trade, None, None, None, size)).run()
            out.append([market, seed, trade, size or 'none',
                        *(format(x[k], '.2f') if isinstance(x[k], D) else x[k] for k in COLUMNS)])
    return out


def exposure(out):
    """S6, on new paths."""
    jobs = [(m, s) for m in ('fair', 'edge', 'gaps', 'crowd') for s in range(10, 30)]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        rows = [r for part in pool.map(sized, jobs) for r in part]
    with open(out, 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['market', 'path', 'trade', 'exposure', *COLUMNS])
        w.writerows(rows)


def compare(args):
    """One run three ways: quick, strict with a recount of every line, and the stored row."""
    job, folder, i, stored = args
    path = path_of(job, folder)
    if job[0] == 'history':
        path['steps'] = path['steps'][:400]
        stored = None
    quick, strict = Trader(path, SETTINGS[i], record=True), Trader(path, SETTINGS[i], Account, True)
    same = quick.run() == strict.run() and canon(quick.rows) == canon(strict.rows)
    bad = sum(len(recount(rows)) for rows in strict.rows)
    again = stored is None or [str(x) for x in work((job, folder, [i]))[0]] == stored
    return job, i, same, bad, again, sum(map(len, strict.rows))


def check(out, folder):
    with open(out, newline='') as f:
        stored = {(r[0], int(r[1]), int(r[2])): r for r in list(csv.reader(f))[1:]}
    r = random.Random(7)
    jobs = [((m, r.randrange(10)), folder, i, None) for m in MARKETS for i in r.sample(range(len(SETTINGS)), 6)]
    jobs += [(('history', h), folder, i, None) for h in (0, 1) for i in r.sample(range(len(SETTINGS)), 3)]
    jobs = [(j, d, i, stored.get((*j, i))) for j, d, i, _ in jobs]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        found = list(pool.map(compare, jobs))
    wrong = [x for x in found if not x[2] or x[3] or not x[4]]
    print(f'{len(found)} runs, {sum(x[5] for x in found)} journal lines, wrong: {len(wrong)}', *wrong[:5], sep='\n')
    return bool(wrong)


if __name__ == '__main__':
    mode, out, folder, *more = (*sys.argv[1:], '', '')[:max(3, len(sys.argv) - 1)]
    if mode == 'fair':
        sys.exit(fair())
    if mode == 'exposure':
        exposure(out)
    elif mode == 'run':
        run(out, Path(folder), *map(int, more))
    else:
        sys.exit(check(out, Path(folder)))
