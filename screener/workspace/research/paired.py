"""Offline A1 exit arithmetic for fixtures. Inputs are integer price ticks, UTC ms.
No market client, signal detector, sizing, orders or portfolio. Funding events MUST be
complete over the supplied horizon. An empty dict certifies no events, None is unknown.
"""
from dataclasses import dataclass
from fractions import Fraction as F

MINUTE = 60000

@dataclass(frozen=True)
class Bar:
    t: int
    o: int
    h: int
    l: int
    c: int

@dataclass(frozen=True)
class Result:
    status: str
    fills: tuple
    ambiguous: int
    gross_r: F | None = None
    friction_r: F | None = None
    funding_r: F | None = None

    @property
    def net_r(self):
        if self.status == 'closed':
            return self.gross_r - self.friction_r - self.funding_r
        return None

def first_open(reacted, known, *, delayed=False):
    """First full M1 strictly after availability. Caller checks prior invalidation."""
    if reacted % 900000 or known < reacted:
        raise ValueError('reaction/time ordering')
    earliest = max(known, reacted + (100000 if delayed else 40000))
    at = (earliest // MINUTE + 1)*MINUTE
    return at if at-reacted < 900000 else None

def exits(bars, start, stop, side, *, funding, split=False, stress=False, optimistic=False):
    """Input begins at entry. Funding maps minute open to signed cost per long unit
    in ticks (rate times mark), settled BEFORE that minute's open. None = incomplete.
    """
    if side not in (1, -1) or type(stop) is not int or stop<=0 or start%MINUTE:
        raise ValueError('direction, stop or clock')
    if funding is None:
        return Result('missing_funding', (), 0)
    if any(t%MINUTE for t in funding):
        raise ValueError('funding time')
    left = F(1)
    fills = []
    ambiguous = 0
    carry = F(0)
    def close(q, price, why):
        nonlocal left
        fills.append((b.t, q, price, why))
        left -= q
    def targets(extreme):
        if split and left==1 and side*(extreme-tp1)>=0:
            close(F(1,2),tp1,'1R')
        if left and side*(extreme-tp2)>=0:
            close(left,tp2,'2R')
    it=iter(bars)
    for i in range(360):
        b=next(it,None)
        if b is None or b.t!=start+i*MINUTE:
            return Result('gap',tuple(fills),ambiguous)
        if (not all(type(x) is int and x>0 for x in (b.l,b.o,b.c,b.h))
            or not b.l<=min(b.o,b.c)<=max(b.o,b.c)<=b.h):
            raise ValueError('bad candle')
        if i==0:
            entry=b.o
            risk=side*(entry-stop)
            if risk<=0:
                return Result('cancelled',(),0)
            tp1, tp2=entry+side*risk,entry+side*2*risk
            if tp2<=0:
                return Result('invalid_target',(),0)
        else:
            carry+=left*side*F(str(funding.get(b.t,0)))
        if side*(b.o-stop)<=0:
            close(left,b.o,'stop_open')
        else:
            targets(b.o)
        if left:
            good,bad=(b.h,b.l) if side==1 else (b.l,b.h)
            touched=side*(bad-stop)<=0
            next_target=tp1 if split and left==1 else tp2
            ambiguous+=int(touched and side*(good-next_target)>=0)
            if not touched or optimistic:
                targets(good)
            if left and touched:
                close(left,stop,'stop')
        if left and i==359:
            close(left,b.c,'timeout')
        if not left:
            gross=sum(q*side*(p-entry) for _,q,p,_ in fills)
            turnover=entry+sum(q*p for _,q,p,_ in fills)
            cost=turnover*F(14 if stress else 7,10000)
            return Result('closed',tuple(fills),ambiguous,gross/risk,cost/risk,carry/risk)
    raise AssertionError('unreachable')

def paired(bars, *args, **kwargs):
    """Materialize once so both variants see identical candles."""
    from itertools import islice
    path=tuple(islice(bars,360))
    a,b=(exits(path,*args,**kwargs,split=s) for s in (False,True))
    delta=None if a.net_r is None or b.net_r is None else b.net_r-a.net_r
    return a,b,delta
