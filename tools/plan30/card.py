"""Offline teaching contract. No execution adapter."""
from decimal import Decimal as D
from math import isfinite
from dataclasses import dataclass

IDENTITY = dict(market='SYNTH', product='perpetual', symbol='AAA', tick='0.1',
                qty_step='0.01', unit='contract', currency='USD', multiplier='1')
ROLES = ('chart', 'tiger_mock', 'feed')
EXAMPLE = dict(schema=2, episode_id='cold', idea_id='r1', idea_revision=2,
               author='enot', account='B', source='fixture', snapshot_id='s', anchor='anchor', trigger='trigger',
               strategy_version='demo1', rule_source='synthetic', side=1,
               entry_type='limit', entry='100', worst='100.1', stop='97',
               targets=[['104','0.5'],['106','0.5']], qty='1', risk='3.3',
               gross='3.1', costs='0.2', risk_version='demo1', limit='4', reserved='0.7',
               occurred_ms=60000, received_ms=60100, decided_ms=60200, expires_ms=120000,
               cancel='lost_level', **IDENTITY)


def mapping(now=60100):
    return {r: dict(**IDENTITY, source=r, valid_until=120000, received=now) for r in ROLES}


@dataclass(frozen=True)
class Snapshot:
    # Separate trusted input in this toy model. Never construct from the proposal.
    sid: str = 's'
    received: int = 60100
    occurred: int = 60000
    symbol: str = 'AAA'
    source: str = 'fixture'
    price: str = '100'
    side: int = 1
    anchor: str = 'anchor'
    trigger: str = 'trigger'

    def matches(self,p):
        return (type(self.received)==int and type(self.occurred)==int
                and self.received==p['received_ms'] and self.occurred==p['occurred_ms']
                and self.sid==p['snapshot_id'] and type(self.price)==str and D(self.price)==D(p['entry'])
                and self.symbol==p['symbol'] and self.source==p['source']
                and self.side==p['side'] and self.anchor==p['anchor']
                and self.trigger==p['trigger'])


def valid(p, refs, now, snapshot=Snapshot()):
    try:
        if type(now)!=int or set(p) != set(EXAMPLE) or set(refs) != set(ROLES):
            return False
        if not isinstance(snapshot,Snapshot) or not snapshot.matches(p):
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
        if not all(v.is_finite() for v in (e,w,s,q,tick,step,fee,gross,risk,limit,used)):
            return False
        if not (side in (1,-1) and min(e,w,s,q)>0 and fee>=0 and used>=0 and
                q%step==0 and side*(e-s)>0 and side*(w-e)>=0 and
                abs(w-s)*q==gross and gross+fee==risk and used+risk<=limit):
            return False
        targets = [(D(a),D(b)) for a,b in p['targets']]
        return (all(a.is_finite() and b.is_finite() for a,b in targets) and all(x%tick==0 for x in (e,w,s)) and sum(b for _,b in targets)==1
                and all(a>0 and (a-w)*side>0 and a%tick==0 and b>0 and q*b%step==0
                        for a,b in targets))
    except (KeyError,TypeError,ArithmeticError,ValueError):
        return False


def screen(rows, p=None, *, now=60200, refs=None, mode='manual', cancelled=False,
           remaining='0', loading=False, expected=('AAA','BBB'), snapshot=Snapshot()):
    def show(state, leader=None, reason=None):
        return dict(state=state, leader=leader, reason=reason or state,
                    missing=sorted(set(expected)-known.keys()) if state=='unknown' else [], checked=len(known), total=len(expected),
                    mock_only=state=='entry' and mode=='auto_paper')
    known = {}
    try:
        remaining=D(remaining)
    except (ArithmeticError,TypeError,ValueError):
        return show('unknown')
    if not remaining.is_finite() or remaining<0:
        return show('unknown')
    if remaining>0:
        return show('manage')
    if cancelled:
        return show('cancelled')
    if loading:
        return show('loading')
    if rows is None:
        return show('unknown',reason='no_snapshot')
    rows=list(rows)
    if len(expected)!=len(set(expected)) or type(now)!=int:
        return show('unknown')
    for sym,score,received in rows:
        if type(received)!=int:
            return show('unknown')
        if received > now:
            continue
        if sym in known or sym not in expected:
            return show('unknown',reason='duplicate_or_foreign')
        if not 0 <= now-received <= 5000:
            return show('unknown',reason='stale')
        if score is not None and (type(score) not in (int,float) or not isfinite(score)):
            return show('unknown')
        known[sym]=score
    if set(known)!=set(expected):
        return show('unknown',reason='incomplete')
    pool=sorted((-score,sym) for sym,score in known.items() if score is not None)
    if not pool:
        return show('none')
    lead=pool[0][1]
    if p is None:
        return show('wait',lead)
    if not isinstance(p,dict):
        return show('unknown')
    if isinstance(p.get('expires_ms'),int) and now>=p['expires_ms']:
        return show('expired')
    if (mode not in ('manual','auto_paper') or not valid(p,refs,now,snapshot) or
            lead!=p['symbol'] or max(r for _,_,r in rows if r<=now)>p['decided_ms']):
        return show('unknown',lead,'invalid_plan_or_source')
    return show('entry',lead)
