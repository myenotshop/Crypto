"""Persistent synthetic selection and observed-prefix journal. No exchange connectivity."""
import json
import subprocess
import uuid
from pathlib import Path
import fixture as fx
from journal import need, stamp
from link_m1 import SOURCE, binding_source, inspect

SYMBOLS = ('TEST-A', 'TEST-B')
M = 60000
ROOT = Path(__file__).parent


def snapshot(j, sid):
    row = j._get(sid)
    need(row and row['kind'] == 'snapshot' and row['mode'] == 'fixture'
         and row['source'].startswith(SOURCE + '/v2/fixture/'), 'Нет сохранённого выбора М1')
    return row


def binding(snap):
    src, v, mode, tab, stream, cursor, symbol = snap['source'].split('/')
    b = dict(source=src,mode=mode,tab=tab,stream=int(stream),through=int(cursor),symbol=symbol)
    need(binding_source(b,symbol,'fixture') == snap['source'], 'Неверная привязка')
    return b


def select(j, symbol, at):
    need(symbol in SYMBOLS and stamp(at), 'Выбери тестовую пару')
    session = 'focus-' + uuid.uuid4().hex
    b = dict(source=SOURCE,mode='fixture',tab=str(uuid.uuid4()),stream=1,through=0,symbol=symbol)
    # This roster records only a deliberate selection, never the full screened universe.
    roster = fx.base(session,'roster','roster',at,source='synthetic-manual-selection',symbols=[symbol])
    cand = dict(symbol=symbol,reason='выбрана из тестового радара',
                inputs=dict(price=fx.obs(100.,at-1,delay=0,verified=0)))
    snap = fx.base(session,'snapshot','snap',at,roster=roster['id'],
                   source=binding_source(b,symbol,'fixture'),candidates=[cand],rejected={})
    j.add(roster); j.add(snap)
    return state(j,snap['id'])


def feeds(rows, snap):
    return [r for r in rows if r['kind'] == 'focus_feed' and r['snapshot'] == snap['id']]


def empty(snap):
    b = binding(snap)
    return dict(v=2,source=b['source'],mode=b['mode'],tab=b['tab'],through=b['through'],events=[])


def prefix(rows, snap, card):
    # Both capture and durable write must precede the server's decision receipt.
    return [r for r in feeds(rows,snap) if r['at_ms'] < card['at_ms']
            and r['_recorded_ms'] < card['at_ms'] and r['_seq'] < card['_seq']]


def quotes(j,snap,symbol,at):
    if not snap['source'].startswith(SOURCE+'/v2/fixture/'):
        return None
    good = [r for r in feeds(j.rows(),snap) if
            r['at_ms'] < at and r['_recorded_ms'] < at]
    return [good[-1]['quote']] if good and good[-1]['quote'] is not None else []


def advance(j,sid,at):
    snap = snapshot(j,sid)
    b = binding(snap)
    current = feeds(j.rows(),snap)
    ticks = list(current[-1]['ticks']) if current else []
    need(len(ticks) < 3, 'Тестовый поток окончен')
    need(at > snap['at_ms'] and (not ticks or at > ticks[-1]['local']), 'Нужно следующее время')
    T = snap['at_ms']//M*M
    need(at < T+M, 'Минута завершилась. Выбери новый срез.')
    sign = -1 if b['symbol']=='TEST-B' else 1
    price = 100+sign*(12,-2,13)[len(ticks)]
    ticks.append(dict(bar=T,local=at,exchange=max(T,at-2),price=price))
    try:
        cmd = subprocess.run(['node',str(ROOT/'fixture_focus.cjs')],
            input=json.dumps(dict(binding=b,T=T,ticks=ticks)),encoding='utf-8',
            capture_output=True,timeout=3,check=True)
        data = json.loads(cmd.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        raise ValueError('Имитация потока недоступна') from e
    row = fx.base(snap['session'],'focus_feed','feed-'+str(len(ticks)),at,
                  snapshot=sid,packet=data['packet'],ticks=ticks,quote=data['quote'])
    j.add(row)
    return state(j,sid)


def cards(rows,snap):
    out=[]
    for card in rows:
        if card['kind']!='card' or card['snapshot']!=snap['id']:
            continue
        prior=prefix(rows,snap,card)
        packet=prior[-1]['packet'] if prior else empty(snap)
        T=snap['at_ms']//M*M
        try:
            report=inspect(rows,packet,card['id'],T)
            # A stored packet from the very same millisecond is not safe to include,
            # but it must not look like an absence of ambiguity.
            if any(r['_seq']<card['_seq'] and
                   (r['at_ms']==card['at_ms'] or r['_recorded_ms']==card['at_ms'])
                   for r in feeds(rows,snap)):
                report['order_uncertain']=True
                report['coverage']='partial'
        except ValueError as e:
            report=dict(card=card['id'],coverage='unknown',reason=str(e),timeline=[])
        out.append(dict(id=card['id'],action=card['action'],reason=card['reason'],at_ms=card['at_ms'],
                        confirmation=card.get('confirmation'),prior_feed=prior[-1]['id'] if prior else None,
                        report=report))
    return out


def state(j,sid):
    snap=snapshot(j,sid)
    rows=j.rows()
    f=feeds(rows,snap)
    return dict(id=sid,symbol=binding(snap)['symbol'],binding=binding(snap),at_ms=snap['at_ms'],
                packet=f[-1]['packet'] if f else empty(snap),quote=f[-1]['quote'] if f else None,
                n=len(f),cards=cards(rows,snap))


def sessions(j):
    rows=j.rows()
    return [dict(id=r['id'],symbol=binding(r)['symbol'],at_ms=r['at_ms']) for r in rows
            if r['kind']=='snapshot' and r['source'].startswith(SOURCE+'/v2/fixture/')]
