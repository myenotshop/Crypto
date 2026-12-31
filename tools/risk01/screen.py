"""The virtual account on a copy of the UI02 training screen.

UI02 is read from git at the version accepted on 30.12 and built in a temporary
folder. Its files are not changed. Usage: python3 screen.py OUT.html [JOURNALS]
"""
import json
from pathlib import Path
import io
import subprocess
import sys
import tarfile
import tempfile

from account import Book
from audit import recount

UI02 = 'ee772f010ef00e8f8617ea00431ab6d5afc5071b'
# Invented for this one example: wide enough to refuse the second order for cash,
# as UI02 does. The stop of that second order, 50, is invented too.
LIMITS = dict(order_risk='25', total_risk='50', day_loss='50', drawdown='50', exposure='150', mark_age_ms=60_000, day_offset_min=0)


def ui02(folder):
    root = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, check=True, text=True).stdout.strip()
    data = subprocess.run(['git', '-C', root, 'archive', UI02, 'tools/ui02'], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(folder, filter='data')
    home = Path(folder) / 'tools' / 'ui02'
    subprocess.run([sys.executable, '-B', 'build.py', str(Path(folder) / 'profile'), str(Path(folder) / 'x.html')],
                   cwd=home, check=True, capture_output=True)
    return json.loads((Path(folder) / 'profile' / 'result.json').read_bytes()), (home / 'screen.html').read_text()


def episode(plan, result, path, prices=None):
    """Pass one UI02 episode through the account. States follow the steps of the screen."""
    book = steps = None
    t, n = plan['decision'], 0

    def send(kind, **x):
        nonlocal n, book
        n += 1
        event = dict(type=kind, event_id=f'e{n}', occurred_ms=t, received_ms=t, **x)
        if kind == 'open':
            book = Book.create(path, plan['episode'], event)
            return None
        return book.apply(event)

    def state(note):
        v = book.account.view()
        return dict({k: v[k] for k in ('free', 'reserved', 'held', 'due', 'equity', 'max_drawdown', 'day_loss')},
                    note=note, stopped=bool(v['halted']) or v['day_halted'])

    def order(cid, symbol, price, stop):
        # A flat fee of 1 per side: 2% of 60 and of 40 is exactly 2 in the risk.
        return send('order', command_id=cid, symbol=symbol, side=1, qty=str(plan['qty']), price=str(price),
                    stop=str(stop), stop_slip='0', fee_rate='0.02', margin='1', other_cost='0',
                    expires_ms=plan['expires'])
    send('open', account='paper-ui02', currency='UNIT', cash=str(plan['initial']), limits=LIMITS)
    for s in [u['symbol'] for u in plan['universe']]:
        send('instrument', symbol=s, multiplier='1', tick='1', qty_step='1')
    a, b = [next(u['symbol'] for u in plan['universe'] if u['reason'] == r) for r in ('selected', 'capital')]
    first = order('A', a, plan['entry'], plan['stop'])
    if first['outcome'] != 'accepted':
        raise ValueError(f'account refused the plan: {first}')
    steps = [state('Резерв под вход взят до исполнения')]
    send('fill', execution_id='A-in', command_id='A', qty='1', price=str(plan['entry']), fee=str(plan['fee']))
    second = order('B', b, 70, 50)
    if second.get('reason') != 'cash':
        raise ValueError(f'UI02 skips the second pair for cash, the account says {second}')
    marks = [m['price'] for m in result['marks']]
    times = [m['known'] for m in result['marks']]
    for i, (price, at) in enumerate(zip(prices or marks, times)):
        t = at
        send('mark', symbol=a, price=str(price))
        steps.append(state('Второй заявке отказано: не хватает свободных денег' if not i else 'Счёт переоценён по последней цене'))
    t = result['entries'][-1]['at_ms']
    retry = order('C', b, 70, 50) if prices else None
    price = prices[-1] if prices else result['exit']
    send('fill', execution_id='A-out', command_id='stop:A', qty='1', price=str(price), fee=str(plan['fee']))
    send('credit', execution_id='A-out', amount=str(price - plan['fee']))
    steps.append(state('Позиция закрыта, деньги зачислены'))
    rows = [json.loads(x) for x in Path(path).read_bytes().splitlines()]
    if recount(rows) or Book.load(path, book.head).account.view() != book.account.view():
        raise ValueError('journal does not match the recount')
    return dict(steps=steps, lines=len(rows), head=book.head, retry=retry)


def agree(plan, result, got):
    """The account must repeat the money of UI02, computed there by another program."""
    end = got['steps'][-1]
    ours = (end['free'], end['equity'], end['max_drawdown'])
    theirs = (str(result['cash']), str(plan['initial'] + result['net']), str(result['dd']))
    held = [s['equity'] for s in got['steps'][1:-1]]
    shown = [str(result['entries'][0]['after'] + m['price']) for m in result['marks']]
    if ours != theirs or held != shown:
        raise ValueError(f'account {ours} {held}, UI02 {theirs} {shown}')


PANEL = '''<article id="virtual"><div class="line"><h2>Виртуальный счёт</h2><small id="vstate"></small></div>
<div id="vrows"></div><p class="note" id="vnote"></p></article>
<article><h2>Если цена рухнет</h2><div id="crash"></div>
<p class="note">Отдельная копия счёта, цены придуманы. После остановки новый вход закрыт, а закрыть позицию можно.</p></article>
'''
SCRIPT = '''function virtual(){
const v=data.account.steps[pos],n=x=>String(x).replace('.',',').replace('-','−');
$('vstate').textContent=v.stopped?'Входы остановлены':'Входы открыты';$('vstate').className=v.stopped?'red':'green';
$('vrows').innerHTML=item('Свободно',n(v.free))+item('В резерве',n(v.reserved))+item('В позиции',n(v.held))+item('Капитал',n(v.equity))+item('Наибольшая просадка',n(v.max_drawdown)+' из '+data.limits.drawdown);
$('vnote').textContent=v.note+'.';
$('crash').innerHTML=data.crash.steps.slice(1).map((s,i,all)=>item(i===all.length-1?'Закрыта, на счёте '+n(s.free):'Капитал '+n(s.equity)+', просадка '+n(s.max_drawdown),s.stopped?'<span class="red">Остановлен</span>':'<span class="green">Открыт</span>')).join('');
}
'''


def page(template, data):
    def put(text, old, new):
        if text.count(old) != 1:
            raise ValueError(f'UI02 screen changed: {old!r}')
        return text.replace(old, new)
    text = put(template, '<article><div class="line"><h2>Отбор за минуту', PANEL + '<article><div class="line"><h2>Отбор за минуту')
    text = put(text, 'function draw(){\n', SCRIPT + 'function draw(){\nvirtual();\n')
    body = json.dumps(data, ensure_ascii=False, sort_keys=True).replace('<', r'\u003c')
    return put(text, '/*EPISODE*/null', body)


def build(out, folder):
    with tempfile.TemporaryDirectory() as tmp:
        data, template = ui02(tmp)
    plan, result = data['plan'], data['result']
    data['account'] = episode(plan, result, Path(folder) / 'episode.jsonl')
    agree(plan, result, data['account'])
    data['crash'] = episode(plan, result, Path(folder) / 'crash.jsonl', [60, 54, 10, 45, 60, 60])
    data['limits'] = LIMITS
    Path(out).write_text(page(template, data), encoding='utf-8')
    return data


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as spare:
        made = build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else spare)
    print('account matches UI02:', made['account']['steps'][-1])
    print('crash:', made['crash']['steps'][3], made['crash']['retry'])
