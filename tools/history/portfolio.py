"""Post-primary diagnostic. Decimal simulation on fixed H only, excluding funding."""
from decimal import Decimal as Q, getcontext
from scan import *
from price import path
from collections import defaultdict
from datetime import datetime, timezone
getcontext().prec=40
N=Q(1000)
F=Q('0.70')
C=Q(11000)
def utc(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%Y-%m-%d %H:%M')
def dec(p):
    return format(Q(p)/k.UNIT,'f')

def episodes(root,out):
    pins=json.loads((HERE/'outcomes.json').read_text())
    check((HERE/'manifest.json').read_bytes()==(root/'manifest.json').read_bytes(),'source manifest')
    for sym in sorted(SYMBOLS):
        file=out/(sym+'.csv')
        check(sha(file.read_bytes())==pins[sym],'attempts changed')
        bars,issues=minutes(root,sym)
        check(not any(issues.values()),'missing prices')
        with file.open() as f:
            for row in csv.DictReader(f):
                if row['h']!='1' or row['known']!='1':continue
                t=int(row['t'])
                q,z,u,stop,g,adverse=path(bars,t,1)
                check([q,z,u,stop]==[int(row[x]) for x in ['entry1','exit1','exit_at1','stop1']],'replay')
                series=[bars[s] for s in range(t+M,u+M,M)]
                touches=[i+1 for i,b in enumerate(series) if b[2]*1000<=997*q]
                check(not stop or touches,'close outside range')
                yield dict(symbol=sym,t=t,entry=q,exit=z,exit_ms=u+M,stop=stop,gross=g,
                           adverse=adverse,first_touch=touches[0] if touches else 0,bars=series)

def simulate(data,start,end):
    opening=defaultdict(list);timeline=set()
    for r in data:
        opening[r['t']+M].append(r)
        timeline.update(range(r['t']+M,r['exit_ms'],M))
    free=C;held={};realized=fees=Q(0);high=C;peak_time=start
    maxdd=worst=Q(-1);maxload=0;skips=0;fills=0;credit=[];daily={}
    load=Counter();min_cash=C;max_absolute=Q(-1)
    last_end=None;last_credit=Q(0)
    for t in sorted(timeline):
        prior=free
        if last_end==t:prior-=last_credit
        for r in sorted(opening.get(t,[]),key=lambda x:x['symbol']):
            s=r['symbol']
            if s in held or free<N+F:
                skips+=1;continue
            if prior<N+F:credit.append(utc(t))
            prior-=N+F
            free-=N+F;fees+=F;held[s]=r;fills+=1
            min_cash=min(free,min_cash)
        if len(held)>maxload:
            maxload=len(held);busiest=[utc(t),sorted(held)]
        load[len(held)]+=1
        check(free>=0 and abs(free+len(held)*N-(C+realized-fees))<Q('1e-25'),'cash')
        low=free;equity=free;credit_now=Q(0);remaining=Q(0)
        for s,r in list(held.items()):
            j=(t-r['t']-M)//M
            check(0<=j<len(r['bars']),'mark clock')
            bar=r['bars'][j]
            low+=N*Q(bar[2])/r['entry']
            value=N*Q(bar[3])/r['entry']
            equity+=value
            if t+M==r['exit_ms']:
                credit_now+=value-F;free+=value-F;fees+=F;realized+=value-N
                equity-=F
                del held[s]
            else:remaining+=value
        check(abs(equity-free-remaining)<Q('1e-25'),'equity')
        check(abs(free+N*len(held)-(C+realized-fees))<Q('1e-25'),'settlement')
        last_credit,last_end=credit_now,t+M
        if (high-low)/high>worst:
            worst=(high-low)/high;stress_time=utc(t)
        if equity>high:high=equity;peak_time=t+M
        max_absolute=max(max_absolute,high-equity)
        if (high-equity)/high>maxdd:
            maxdd=(high-equity)/high
            trough=dict(peak=utc(peak_time),bottom=utc(t+M),high=float(high),value=float(equity))
        daily[utc(t)[:10]]=equity
    check(not held and fills+skips==len(data) and fees==F*2*fills,'final')
    expected=C+sum((N*(Q(x['exit'])-x['entry'])/x['entry']-2*F for x in data),Q(0))
    check(not skips and abs(expected-free)<Q('1e-24'),'aggregate')
    prev=C;days={}
    for day,val in sorted(daily.items()):days[day]=float(val-prev);prev=val
    loss=min(days,key=days.get)
    touch=[r for r in data if r['first_touch']]
    stops=[r for r in data if r['stop']]
    extreme=max(data,key=lambda x:x['adverse'])
    return dict(start=utc(start),end_exclusive=utc(end),initial=int(C),final=float(free),
        change_pct=float(100*(free/C-1)),gross=float(realized),fees=float(fees),cash_low=float(min_cash),
        max_drawdown_pct=float(100*maxdd),max_drawdown_abs=float(max_absolute),drawdown=trough,
        intrabar_stress_pct=float(100*worst),stress_minute=stress_time,entries=fills,
        skips=skips,peak_concurrent=maxload,first_peak=busiest,active_minutes=dict(load),needs_credit=len(credit),
        worst_day=[loss,days[loss]],worst_touch=dict(symbol=extreme['symbol'],signal=utc(extreme['t']),
        adverse_bp=extreme['adverse'],gross_bp=extreme['gross']),touches=len(touch),stop_exits=len(stops),
        touch_without_stop=sum(not r['stop'] for r in touch),
        stops_after_earlier_touch=sum(r['first_touch']<len(r['bars']) for r in stops),
        worst_close_stop_bp=min(x['gross'] for x in stops),days=days)

if __name__=='__main__':
    source=list(episodes(*map(Path,sys.argv[1:])))
    results=[simulate([x for x in source if lo<=x['t']<hi],lo,hi) for lo,hi in ((START,MID),(MID,END))]
    print(json.dumps(results,allow_nan=False,sort_keys=True,indent=1))
