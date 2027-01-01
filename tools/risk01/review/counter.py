"""Counter-check of the four RISK01 fixes (0d4140ab). Judges by consequences:
an accepted order must survive every pending debit arriving before any pending credit.

python3 -B review/counter.py [cases] [folder with account.py]
"""
from copy import deepcopy
from decimal import Decimal as D
from pathlib import Path
import random
import sys
import tempfile

N = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
sys.path.insert(0, sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).resolve().parents[1]))
from account import Account, Book

WIDE = dict(order_risk='100000', total_risk='100000', day_loss='100000', drawdown='100000',
            exposure='1000000', day_offset_min=0, mark_age_ms=10**9)


class Run:
    def __init__(self):
        self.a, self.t = Account(), 1
        self.send('open', cash='1000', currency='T', account='c', limits=WIDE)
        for s in 'XY':
            self.send('instrument', symbol=s, multiplier='1', tick='1', qty_step='1')
            self.send('mark', symbol=s, price='100')

    def send(self, kind, **k):
        self.t += 1
        return self.a.apply(dict(type=kind, event_id=f'e{self.t}', occurred_ms=self.t, received_ms=self.t, **k))

    def order(self, cid, **k):
        return self.send('order', **dict(dict(command_id=cid, symbol='X', side=1, qty='1', price='100', stop='90',
                         stop_slip='0', fee_rate='0', margin='0.1', other_cost='0', expires_ms=10**9), **k))

    def fill(self, cid, key, q, p, fee='0'):
        return self.send('fill', command_id=cid, execution_id=key, qty=str(q), price=str(p), fee=fee)


def worst(run):
    """Free cash after every debit came and no credit did. Uses only public events."""
    r = deepcopy(run)
    for key, v in list(r.a.s.due.items()):
        if v < 0:
            assert r.send('credit', execution_id=key, amount=format(v, 'f'))['outcome'] == 'credited'
    return D(r.a.view()['free'])


def money(rnd):
    """Returns (accepted, refused for cash, with pending debit, broken promises)."""
    r, seen = Run(), [0, 0, 0, 0]
    pos, mark = {}, dict(X=100, Y=100)
    for i in range(40):
        what = rnd.random()
        if what < .45:
            sym, side = rnd.choice('XY'), rnd.choice((1, -1))
            m = rnd.choice(('0.1', '0.25', '1'))
            p, q = mark[sym], rnd.randint(1, 40)
            stop = p - side * rnd.randint(1, 9)
            if stop <= 0:
                continue
            before, cid = deepcopy(r), f'o{i}'
            out = r.order(cid, symbol=sym, side=side, qty=str(q), price=str(p), stop=str(stop), margin=m)
            lost = sum(x['side'] * (mark[x['sym']] - x['p']) * x['q'] for x in pos.values() if x['m'] != '1')
            room = worst(before) + min(D(lost), D(0))
            need = D(q) * (p if side == 1 else stop) * D(m)
            debit = any(v < 0 for v in before.a.s.due.values())
            seen[2] += debit
            if out['outcome'] == 'accepted':
                seen[0] += 1
                seen[3] += need > room or worst(r) < 0
                r.fill(cid, f'f{i}', q, p)
                pos[cid] = dict(sym=sym, side=side, p=p, q=q, m=m)
            elif out['reason'] == 'cash':
                seen[1] += 1
                seen[3] += need <= room       # refused although it was affordable
        elif what < .7 and pos:
            cid = rnd.choice(list(pos))
            x = pos.pop(cid)
            p = max(1, mark[x['sym']] + rnd.randint(-60, 60))
            r.fill('stop:' + cid, f'x{i}', x['q'], p)
            mark[x['sym']] = p
        elif what < .85 and r.a.s.due:
            key = rnd.choice(list(r.a.s.due))
            r.send('credit', execution_id=key, amount=format(r.a.s.due[key], 'f'))
        else:
            s = rnd.choice('XY')
            mark[s] = max(1, mark[s] + rnd.randint(-15, 15))
            r.send('mark', symbol=s, price=str(mark[s]))
    return seen


def costs(rnd):
    """A cost known at once and the same cost known later must end in the same account."""
    plan = [(f'c{i}', rnd.choice(('a', 'b', None)), str(rnd.randint(-3, 6))) for i in range(4)]
    late = {c for c, _, _ in plan if rnd.random() < .6}
    views = []
    for split in (False, True):
        r = Run()
        for cid in 'ab':
            r.order(cid, other_cost='7')
            r.fill(cid, 'f' + cid, 1, 100)
        for c, p, v in plan:
            r.send('charge', charge_id=c, position_id=p, amount=None if split and c in late else v)
        if split:
            for c in rnd.sample(sorted(late), len(late)):
                assert r.send('cost', ref=c, amount=plan[int(c[1])][2])['outcome'] == 'booked'
        v = r.a.view()
        views.append({k: v[k] for k in ('free', 'reserved', 'risk', 'costs', 'equity', 'halted')})
        c, p, amount = plan[0]
        same = deepcopy(r).send('charge', charge_id=c, position_id=p, amount=amount)
        other = deepcopy(r).send('charge', charge_id=c, position_id='b' if p != 'b' else 'a', amount=amount)
        if (same['outcome'], other['outcome']) != ('duplicate', 'conflict'):
            return 1
    return int(views[0] != views[1])


def tears(rnd):
    """Several tears in one folder, never cleaned; also a stop between the copy and the cut."""
    with tempfile.TemporaryDirectory() as d:
        p, t, kept = Path(d) / 'j', 1, []
        b = Book.create(p, 'j', dict(type='open', event_id='e1', occurred_ms=1, received_ms=1, cash='1000',
                                     currency='T', account='c', limits=WIDE))
        b.apply(dict(type='instrument', event_id='e2', occurred_ms=2, received_ms=2, symbol='X', multiplier='1',
                     tick='1', qty_step='1'))
        t = 2
        for _ in range(4):
            if rnd.random() < .4:
                t += 1
                b.apply(dict(type='mark', event_id=f'e{t}', occurred_ms=t, received_ms=t, symbol='X', price='5'))
            good, head = p.read_bytes(), b.head
            tail = bytes(rnd.choice(b'{"ab1') for _ in range(rnd.randint(1, 30)))
            p.write_bytes(good + tail)
            kept.append(tail)
            try:
                b = Book.recover(p)
                if rnd.random() < .3:           # the machine stopped after the copy, before the cut
                    p.write_bytes(good + tail)
                    b = Book.recover(p)
            except OSError:
                return 1
            if p.read_bytes() != good or b.head != head:
                return 1
        saved = [f.read_bytes() for f in Path(d).glob('j.torn-*')]
        return int(any(saved.count(x) < kept.count(x) for x in kept))


total = [0] * 4
for seed in range(N):
    total = [x + y for x, y in zip(total, money(random.Random(seed)))]
bad = [total[3], sum(costs(random.Random(s)) for s in range(N)), sum(tears(random.Random(s)) for s in range(N // 5))]
print(f'money: accepted {total[0]}, refused for cash {total[1]}, orders with a pending debit {total[2]}, wrong {bad[0]}')
print(f'late costs: {N} pairs, wrong {bad[1]}; tears: {N // 5} folders, wrong {bad[2]}')
sys.exit(any(bad))
