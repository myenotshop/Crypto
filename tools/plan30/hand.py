"""Single-threaded event model. No broker, persistence or device I/O."""
from dataclasses import dataclass, field
from decimal import Decimal as D
from copy import deepcopy


@dataclass
class Position:
    account: str
    pid: str
    owner: str
    instrument: str = 'SYNTH/perpetual/AAA'
    side: int = 1
    opened_ms: int = 1000
    qty: D = D(1)
    version: int = 1
    protected: bool = True
    state: str = 'open'
    closing: bool = False
    conflict: bool = False
    isolated: bool = True
    pending: set = field(default_factory=set)
    idea: tuple = ('SYNTH/perpetual/AAA',1,'anchor','trigger')


class Book:
    def __init__(self):
        self.pos={'p1':Position('A','p1','stas'), 'p2':Position('B','p2','enot')}
        self.mode='auto_paper'
        self.paused=False
        self.sessions={'pc':('stas','B',5000), 'phone':('stas','B',5000)}
        self.revoked=set()
        self.commands={}
        self.executions={}
        self.log=[]
        self.banned={}

    def record(self,p,kind,key,actor):
        self.log.append(dict(journal_id='demo',seq=len(self.log)+1,event=kind,
                             key=key,account=p.account,pid=p.pid,owner=p.owner,actor=actor,
                             version=p.version,qty=str(p.qty),state=p.state))

    def separated(self,p):
        return p.isolated and not any(
            x.pid!=p.pid and x.account==p.account and x.instrument==p.instrument
            and x.state!='closed' and x.owner!=p.owner for x in self.pos.values())

    def allowed(self,p):
        return self.separated(p) and p.owner=='enot' and not p.conflict

    def view(self,device,pid,now):
        p=self.pos[pid]
        if device in self.revoked or not self.separated(p) or self.sessions.get(device,())[:2]!=('stas',p.account) or now>=self.sessions[device][2]:
            return None
        return (pid,p.instrument,p.side,p.qty,p.state,p.version,p.protected,
                self.allowed(p) and p.state=='open')

    def close(self,device,pid,version,key,now=2000,actor='stas'):
        p=self.pos.get(pid)
        if not p or type(now)!=int or type(version)!=int or not key or actor!='stas' or not self.allowed(p):
            return 'denied'
        if not self.view(device,pid,now) or now<p.opened_ms:
            return 'denied'
        intent=(p.account,pid,version,actor)
        if key in self.commands:
            return p.state if self.commands[key]==intent else 'conflict'
        if p.version!=version:
            return 'stale'
        if p.state!='open' or p.closing:
            return p.state
        self.commands[key]=intent
        p.closing=True
        p.state='closing'
        self.banned[(p.account,p.idea)]=now
        self.record(p,'close',key,actor)
        return p.state

    def hotkey(self,device,pid,key,*,enabled=False,checked=False,typing=False,repeat=False):
        if not enabled or not checked or not pid or typing or repeat or pid not in self.pos:
            return 'disabled'
        return self.close(device,pid,self.pos[pid].version,key)

    def can_enter(self,p,*,new_fact=False,risk=False,permission=False):
        return (self.allowed(p) and self.mode=='auto_paper' and not self.paused and
                p.state=='closed' and not p.pending and risk and permission and
                ((p.account,p.idea) not in self.banned or new_fact))

    def add(self,pid,key,*,expected_version):
        p=self.pos[pid]
        if (type(expected_version)!=int or p.version!=expected_version or not self.allowed(p) or p.state!='open' or p.closing or self.paused or
                self.mode!='auto_paper' or not key or key in self.commands):
            return False
        self.commands[key]=(p.account,pid,p.version,'enot')
        p.pending.add(key)
        self.record(p,'add',key,'enot')
        return True

    def batch(self,pid,key):
        status=self.close('pc',pid,self.pos[pid].version,key)
        return status,self.add(pid,'auto',expected_version=self.pos[pid].version)

    def block(self,p):
        p.conflict=True
        p.state='conflict'
        return p.state

    def fill(self,pid,execution,amount,kind='close',order=None):
        p=self.pos[pid]
        try:
            qty=D(amount)
            if not qty.is_finite() or qty<=0 or qty%D('0.01'):
                return self.block(p)
        except (ArithmeticError, TypeError, ValueError):
            return self.block(p)
        fact=(pid,qty,kind,order)
        identity=(p.account,execution)
        if identity in self.executions:
            return p.state if self.executions[identity]==fact else self.block(p)
        if (not execution or
                kind not in ('close','stop','add') or not self.separated(p)):
            return self.block(p)
        if kind=='add':
            if order not in p.pending:
                return self.block(p)
        elif qty>p.qty or (kind=='close' and (not p.closing or
                self.commands.get(order,())[:2]!=(p.account,pid) or
                self.commands[order][3]!='stas')):
            return self.block(p)
        self.executions[identity]=fact
        p.qty+=qty if kind=='add' else -qty
        p.version+=1
        if not p.conflict:
            if not p.qty:
                p.state='zero_check'
            elif p.state=='unknown' or kind=='add' or kind=='stop':
                p.state='reconcile'
            else:
                p.state='partial'
        self.record(p,kind+'_fill',execution,'mock_feed')
        return p.state

    def restart(self,pid):
        # Simulate a new client reading the same authoritative in-memory record.
        b=deepcopy(self)
        p=b.pos[pid]
        if p.closing and not p.conflict and p.state!='closed':
            p.state='unknown'
        return b

    def reconcile(self,pid,*,account,version,qty,trades,orders,protection):
        p=self.pos[pid]
        try:
            confirmed=D(qty)
        except (ArithmeticError, TypeError, ValueError):
            return False
        if (not confirmed.is_finite() or p.conflict or not self.separated(p) or account!=p.account or version!=p.version
                or confirmed!=p.qty or trades is not True or orders is not True
                or protection is not bool(p.qty)):
            return False
        p.pending.clear()
        p.protected=protection
        p.state=('closing' if p.closing else 'open') if p.qty else 'closed'
        self.record(p,'reconciled',version,'mock_feed')
        return True

    def card(self,rows,proposal,*,refs,snapshot,now=60200,external_confirmed=True,
             new_fact=None,risk=False,permission=False):
        """Combined display. A new ID, device or mode does not clear the ban."""
        from card import screen
        result=screen(rows,proposal,mode=self.mode,refs=refs,now=now,snapshot=snapshot)
        def stop(state,why):
            return dict(result,state=state,reason=why,mock_only=False,leader=None)
        if external_confirmed is not True:
            return stop('unknown','no_external_receipt')
        if not isinstance(proposal,dict):
            return result
        instrument='/'.join(str(proposal.get(k,'')) for k in ('market','product','symbol'))
        idea=(instrument,proposal.get('side'),proposal.get('anchor'),proposal.get('trigger'))
        scope=(proposal.get('account'),idea)
        for p in self.pos.values():
            if p.account!=scope[0] or p.instrument!=instrument:
                continue
            if p.conflict or not self.separated(p) or p.state in ('unknown','zero_check','reconcile'):
                return stop('unknown','reconcile')
            if p.qty>0:
                return stop('manage','existing_position')
        if result['state']!='entry':
            return result
        if self.paused:
            return stop('wait','paused')
        if scope in self.banned and not (
                type(new_fact)==int and self.banned[scope]<new_fact<=proposal['decided_ms']
                and risk is True and permission is True):
            return stop('cancelled','blocked_idea')
        return result
