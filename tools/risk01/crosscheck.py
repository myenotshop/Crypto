"""Compare the account with exit_compare.py, accepted earlier in another line.

That module was written and reviewed apart from this account (HM-DEV-TWIN-EXIT-01,
commit 49200108). It is read from git and stays in its own branch.
Usage, inside the repository: python3 crosscheck.py
"""
import hashlib
import random
import subprocess
import sys
import types
from decimal import Decimal as D

from account import Account

SOURCE = '49200108a71a232d3b73266e47a4240e36ded474:tools/enot_twins/exit_compare.py'
SHA256 = 'd9d3fd441fe781e05bdbfa05c9d5c794d43e698de99d055217bb324cb2206e84'


def twins():
    code = subprocess.run(['git', 'show', SOURCE], capture_output=True, check=True).stdout
    if hashlib.sha256(code).hexdigest() != SHA256:
        sys.exit('exit_compare.py differs from the reviewed version')
    module = types.ModuleType('exit_compare')
    exec(compile(code, SOURCE, 'exec'), module.__dict__)
    return module.compare


def run(compare, seed, spoil=0):
    """Number of compared points and of differences. `spoil` hides a fee from the twin."""
    r = random.Random(seed)
    side, qty = r.choice((1, -1)), r.randint(1, 50)
    entry, fee = D(r.randint(1000, 2000)) / 10, D(r.randint(0, 50)) / 1000
    a, n = Account(), 0

    def send(kind, **x):
        nonlocal n
        n += 1
        return a.apply(dict(type=kind, event_id=str(n), occurred_ms=n, received_ms=n, **x))
    big = '1000000'
    send('open', account='a', currency='U', cash=big, limits=dict(
        order_risk=big, total_risk=big, drawdown=big, day_loss=big, exposure=big, mark_age_ms=999, day_offset_min=0))
    send('instrument', symbol='X', multiplier='1', tick='0.1', qty_step='0.1')
    assert send('order', command_id='A', symbol='X', side=side, qty=str(D(qty) / 10), price=str(entry),
                stop=str(entry - side * 50), stop_slip='0', fee_rate='0.9', margin=r.choice(['1', '0.1']), other_cost='0',
                expires_ms=999)['outcome'] == 'accepted'
    send('fill', execution_id='in', command_id='A', qty=str(D(qty) / 10), price=str(entry), fee=str(fee))
    left, exits, points, wrong = qty, [], 0, 0
    while True:
        mark = str(D(r.randint(500, 2500)) / 10)
        send('mark', symbol='X', price=mark)
        view = a.view()
        report = compare('long' if side == 1 else 'short', str(D(qty) / 10), str(entry), str(fee + spoil),
                         [], exits, mark)['partial']
        points += 1
        wrong += (view['realized'], view['costs'], D(view['equity']) - D(big)) != (
            report['realized_gross'], report['fees_paid'], D(report['total_net']))
        if not left:
            return points, wrong
        part = r.randint(1, left)
        left -= part
        price, cost = str(D(r.randint(500, 2500)) / 10), str(D(r.randint(0, 50)) / 1000)
        name = f'x{len(exits)}'
        send('fill', execution_id=name, command_id='stop:A', qty=str(D(part) / 10), price=price, fee=cost)
        send('credit', execution_id=name, amount=format(a.s.due[name], 'f'))
        exits.append((name, str(D(part) / 10), price, cost))


if __name__ == '__main__':
    compare = twins()
    good = [run(compare, s) for s in range(2000)]
    spoiled = [run(compare, s, D('0.001')) for s in range(100)]
    points, wrong = map(sum, zip(*good))
    print(f'{len(good)} trades, {points} points, differences: {wrong}')
    print(f'control with a spoiled fee: {sum(w for _, w in spoiled)} of {sum(p for p, _ in spoiled)} found')
    sys.exit(bool(wrong) or any(p != w for p, w in spoiled))
