S=(.005,.01,.02,.05,.1,.2); DAY=86400000; YEAR=365*DAY
class Bettor:
    """side -1: против m; +1: за m. Берёт сделки с opened>start (strict) или >=start"""
    def __init__(s,side,m,start,strict):
        s.side,s.m,s.start,s.strict=side,m,start,strict
        s.W=(2-m) if side<0 else (m+3)
        s.free=[1/6]*6; s.bets={}
    def takes(s,t): return t>s.start if s.strict else t>=s.start
    def open(s,t,ids):
        if not ids or not s.takes(t): return
        n=len(ids); st=[f*min(q,1/(n*s.W)) for f,q in zip(s.free,S)]
        s.free=[max(0,f-n*s.W*x) for f,x in zip(s.free,st)]
        for i in ids: s.bets[i]=st
    def close(s,i,r):
        st=s.bets.pop(i,None)
        if st is None: return
        g=s.side*(r-s.m)
        s.free=[f+x*(s.W+g) for f,x in zip(s.free,st)]
    @property
    def v(s): return sum(s.free)
def watch(mu,low,frm,trades,now,trace=None):
    vis=[(i,o,c,r) for i,o,c,r in trades if frm<=o<=now]
    done={i for i,o,c,r in vis if r is not None and c is not None and c<=now}
    ev={}
    for i,o,c,r in vis:
        ev.setdefault(o,([],[]))[0].append(i)
        if i in done: ev.setdefault(c,([],[]))[1].append((i,r))
    phase='watch'; na=nb=20; turns=[]; broken=False
    ag=Bettor(-1,mu,frm,False); rec=None
    hs=[Bettor(1,mu/2,frm,False)]; origin=frm
    def grow(t):
        while hs and t>=origin+len(hs)*YEAR: hs.append(Bettor(1,mu/2,origin+len(hs)*YEAR,False))
    for t in sorted(ev):
        op,cl=ev[t]; grow(t)
        for b in [ag,rec]+hs:
            if b: b.open(t,op)
        for i,r in cl:
            if r<-3: broken=True
            for b in [ag,rec]+hs:
                if b: b.close(i,r)
        if phase=='watch' and ag.v>=na:
            phase='lost'; turns.append(('lost',t)); na*=2; rec=Bettor(1,mu/2,t,True)
        elif phase=='lost' and not broken and rec.v>=nb:
            phase='watch'; turns.append(('back',t)); nb*=2; rec=None
            ag=Bettor(-1,mu,t,True); origin=t; hs=[Bettor(1,mu/2,t,True)]
    grow(now)
    dec=hs[-2] if len(hs)>1 else hs[-1]
    if low<=0: st='none'
    elif phase=='lost': st='lost'
    elif not broken and dec.v>=20: st='holds'
    else: st='unknown'
    return dict(state=st,seen=len(done),waiting=len(vis)-len(done),turns=turns,ag=ag.v,rec=rec and rec.v,h=dec.v,na=na,nb=nb,broken=broken,phase=phase)
