"""Offline teaching contract. No execution adapter."""
from decimal import Decimal as D, InvalidOperation
from math import isfinite

IDENTITY = dict(market='SYNTH', product='perpetual', symbol='AAA', tick='0.1',
                qty_step='0.01', unit='contract', currency='USD', multiplier='1')
ROLES = ('chart', 'tiger_mock', 'feed')
EXAMPLE = dict(schema=2, episode_id='cold', idea_id='r1', idea_revision=2,
               author='enot', account='paper', source='fixture', snapshot_id='s',
               strategy_version='demo1', rule_source='synthetic', side=1,
               entry_type='limit', entry='100', worst='100.1', stop='97',
               targets=[['104','0.5'],['106','0.5']], qty='1', risk='3.3',
               gross='3.1', costs='0.2', risk_version='demo1', limit='4', reserved='0.7',
               occurred_ms=60000, received_ms=60100, decided_ms=60200, expires_ms=120000,
               cancel='lost_level', **IDENTITY)


def mapping(now=60100):
    return {r: dict(**IDENTITY, source=r, valid_until=120000, received=now) for r in ROLES}


def valid(p, refs, now):
    try:
        if set(p) != set(EXAMPLE) or set(refs) != set(ROLES):
            return False
        for k, v in EXAMPLE.items():
            if type(p[k]) is not type(v) or (isinstance(v,str) and not p[k].strip()):
                return False
        if any(p[k] != EXAMPLE[k] for k in (*IDENTITY, 'schema', 'source', 'author',
                'account', 'entry_type', 'strategy_version', 'risk_version', 'rule_source')):
            return False
        if not 0 <= p['occurred_ms'] <= p['received_ms'] <= p['decided_ms'] <= now < p['expires_ms']:
            return False
        for role, info in refs.items():
            if not (info['source']==role and 0 <= info['received'] <= p['decided_ms']
                    and now < info['valid_until'] and all(info[k]==v for k,v in IDENTITY.items())):
                return False
        side = p['side']
        e,w,s,q,tick,step,fee,gross,risk,limit,used = (D(p[k]) for k in
            'entry worst stop qty tick qty_step costs gross risk limit reserved'.split())
        if not (side in (1,-1) and min(e,w,s,q)>0 and fee>=0 and used>=0 and
                q%step==0 and side*(e-s)>0 and side*(w-e)>=0 and
                abs(w-s)*q==gross and gross+fee==risk and used+risk<=limit):
            return False
        targets = [(D(a),D(b)) for a,b in p['targets']]
        return (all(x%tick==0 for x in (e,w,s)) and sum(b for _,b in targets)==1
                and all(a>0 and (a-w)*side>0 and a%tick==0 and b>0 and q*b%step==0
                        for a,b in targets))
    except (KeyError,TypeError,InvalidOperation,ValueError,OverflowError):
        return False


def screen(rows, p=None, *, now=60200, refs=None, mode='manual', cancelled=False,
           remaining='0', loading=False, expected=('AAA','BBB')):
    def show(state, leader=None):
        return dict(state=state, leader=leader, checked=len(known), total=len(expected),
                    mock_only=state=='entry' and mode=='auto_paper')
    known = {}
    if remaining is None:
        return show('unknown')
    if D(remaining)>0:
        return show('manage')
    if cancelled:
        return show('cancelled')
    if loading:
        return show('loading')
    if rows is None:
        return show('unknown')
    for sym,score,received in rows:
        if received > now:
            continue
        if sym in known or sym not in expected or not 0 <= now-received <= 5000:
            return show('unknown')
        if score is not None and not isfinite(score):
            return show('unknown')
        known[sym]=score
    if set(known)!=set(expected):
        return show('unknown')
    pool=sorted((-score,sym) for sym,score in known.items() if score is not None)
    if not pool:
        return show('none')
    lead=pool[0][1]
    if p is None:
        return show('wait',lead)
    if isinstance(p.get('expires_ms'),int) and now>=p['expires_ms']:
        return show('expired')
    if (mode not in ('manual','auto_paper') or not valid(p,refs,now) or
            lead!=p['symbol'] or max(r for _,_,r in rows if r<=now)>p['decided_ms']):
        return show('unknown',lead)
    return show('entry',lead)
