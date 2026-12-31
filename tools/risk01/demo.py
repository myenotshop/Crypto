"""Writes example.jsonl: one invented story, from two orders to a halt."""
from pathlib import Path
import sys

from account import Book

STORY = [
    ('instrument', dict(symbol='X', multiplier='1', tick='0.1', qty_step='0.1')),
    ('order', dict(command_id='A', symbol='X', side=1, qty='2', price='100', stop='90', stop_slip='1',
                   fee_rate='0.001', margin='1', other_cost='0', expires_ms=99)),
    ('order', dict(command_id='B', symbol='X', side=1, qty='2', price='100', stop='90', stop_slip='1',
                   fee_rate='0.001', margin='1', other_cost='0', expires_ms=99)),
    ('fill', dict(execution_id='x1', command_id='A', qty='0.5', price='100', fee='0.05')),
    ('fill', dict(execution_id='x2', command_id='A', qty='1.5', price='100', fee='0.15')),
    ('mark', dict(symbol='X', price='110')),
    ('close', dict(command_id='c1', position_id='A', qty='1')),
    ('fill', dict(execution_id='x3', command_id='c1', qty='1', price='110', fee='0.11')),
    ('credit', dict(execution_id='x3', amount='109.89')),
    ('mark', dict(symbol='X', price='80')),
    ('mark', dict(symbol='X', price='110')),
    ('order', dict(command_id='C', symbol='X', side=1, qty='0.1', price='100', stop='99', stop_slip='0',
                   fee_rate='0.001', margin='1', other_cost='0', expires_ms=99)),
    ('fill', dict(execution_id='x4', command_id='stop:A', qty='1', price='110', fee='0.11')),
    ('credit', dict(execution_id='x4', amount='109.89')),
]

if __name__ == '__main__':
    path = Path(sys.argv[1])
    limits = dict(order_risk='25', total_risk='40', drawdown='30', mark_age_ms=50,
                  day_loss='35', exposure='300', day_offset_min=0)
    book = Book.create(path, 'example', dict(type='open', event_id='e1', occurred_ms=1, received_ms=1,
                       account='paper-demo', currency='USDT', cash='300', limits=limits))
    print('| № | Событие | Итог | Свободно | Резерв | В позиции | Ждём | Капитал | Просадка макс. |')
    print('|---|---|---|---|---|---|---|---|---|')
    for n, (kind, x) in enumerate(STORY, 2):
        out = book.apply(dict(type=kind, event_id=f'e{n}', occurred_ms=n, received_ms=n, **x))
        v = book.account.view()
        what = ' '.join(str(x[k]) for k in ('command_id', 'execution_id', 'qty', 'price') if k in x)
        result = ' '.join([out['outcome'], out.get('reason', ''), 'HALT' if 'halt' in out else '']).strip()
        print(f"| {n} | {kind} {what} | {result} | {v['free']} | {v['reserved']} | {v['held']} "
              f"| {v['due']} | {v['equity']} | {v['max_drawdown']} |")
