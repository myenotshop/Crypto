"""Frozen synthetic observation only. No outcomes, credentials or external calls."""
from dataclasses import replace, asdict
import hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'original'),str(ROOT.parent/'ui02'/'source'/'tools'/'scout-ui')]
import training_start
training_start.engine()
import capital, listing_radar as lr
from test_listing_radar import PLAN, FIRST, mark, fx
from costs import require
from hyp01 import load_core
from radar import read_radar
K=load_core(ROOT/'original'/'path6h.py')
T=FIRST.rule.end_ms
M=K.MIN
U=K.UNIT
CASES=('initial','adjacent','rise','fall','flat','quiet','short','late')
A='TEST-A#1'
def dump(o):
    return json.dumps(o,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def digest(o):
    return hashlib.sha256(dump(o).encode()).hexdigest()

def roster():
    moment=replace(FIRST,at_ms=T,deadline_ms=T+1,decision_ms=T+1)
    plan=replace(PLAN,initial=(A,),moments=(moment,))
    message=mark(moment,0)
    message['got_ms']=T
    names,prefix=lr.before(plan,lr.pin(plan),moment.snapshot,[message])
    require(tuple(names)==(A,) and message['through_ms']==T,'roster')
    return dict(names=names,prefix=prefix,as_of=T,mark=message)

def stream(case,group=0):
    require(case in CASES and group in (0,1),'not registered')
    pulse=-5 if case=='adjacent' else (-30,-85)[group]
    side={'rise':1,'fall':-1,'late':1,'short':1}.get(case,0)
    base=100*U-side*U//10
    rows=[]
    for i in range(-1795,0):
        burst=case not in ('initial','quiet') and pulse-5<=i<pulse
        qty=20000 if burst or (i>=-5 and case!='quiet') else 10000
        o=base-side*U if i<pulse else base
        c=base if i==pulse-1 else o
        if i==-1:c=100*U
        delay=int(case=='late' and i==pulse-1)
        rows.append((T+i*M,T+(i+1)*M+delay,(o,max(o,c)+U//100,min(o,c)-U//100,c,qty*U)))
    return rows[1:] if case=='short' else rows

def snapshot(rows,wait=0):
    # A separate grace-period experiment. The clock at each close is delayed equally.
    require(type(wait) is int and wait in (0,1,500),'deadline')
    prefix=[]
    for t,a,bar in rows:
        require(type(a) is int,'untrusted receipt')
        if a>T+wait:continue
        require(type(t) is int and a>=t+M,'bad clock')
        if T-1795*M<=t<T:prefix.append((t,a,bar))
    # Shift availability only in this copy, never move a minute before its end.
    seen=[(t,max(t+M,a-wait),bar) for t,a,bar in prefix]
    r=read_radar(K,seen,T)
    current=[(t,bar) for t,_,bar in seen if t>=T-K.DAY]
    bars=dict(current)
    raw=K.status_at(K.Bars(bars),T)[0] if len(current)==len(bars) else 'conflict'
    if r.reason in ('invalid_price_or_turnover','clock_or_duplicate','invalid_minute'):
        raw='conflict'
    return dict(roster=roster(),at=T+wait,wait=wait,input=digest(sorted(prefix)),size=len(prefix),
                status=raw,radar=asdict(r),price=bars.get(T-M,[None]*4)[3])

def matrix():
    return {str(g)+'-'+c:snapshot(stream(c,g)) for g in range(2) for c in CASES}

def delays():
    report=[]
    for lag in [0,1,2,499,500,501]:
        rows=stream('rise')
        t,a,bar=rows[-31]
        rows[-31]=t,a+lag,bar
        for wait in (0,1,500):
            r=snapshot(rows,wait)
            verdict=r['radar']['verdict']
            require(verdict==('REPEAT' if lag<=wait else 'UNKNOWN'),'late bar')
            report.append(dict(lag=lag,wait=wait,verdict=verdict,at=r['at']))
    return report

def verify():
    expected=['FIRST','CLUSTER','REPEAT','REPEAT','REPEAT','NONE','UNKNOWN','UNKNOWN']
    data=matrix()
    for g in (0,1):
        require([data[str(g)+'-'+c]['radar']['verdict'] for c in CASES]==expected,'classification')
        for c in CASES:
            rows=stream(c,g)
            require(snapshot(rows[::-1])==data[str(g)+'-'+c],'reordered')
            t,a,bar=rows[-1]
            require(snapshot(rows+[(t,T+1,bar[:-1]+(0,))])==snapshot(rows),'future leak')
            require(snapshot(rows+[(t,T,bar[:-1]+(0,))])['radar']['verdict']=='UNKNOWN','conflict')
    require(data['0-rise']['radar']['reason']=='up_after_break','direction')
    require(data['0-fall']['radar']['reason']=='down_after_break','direction')
    return dict(inputs=data,latency=delays())

if __name__=='__main__':
    print(dump(verify()))
