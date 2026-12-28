"""Predeclared open simulations. One isolated context per path."""
import json
from random import Random
from statistics import mean, median
from brain06 import CONTINUE, STOP, PASS, vote
from brain07 import Monitor

def run(seq, factory=Monitor):
    m, frozen = factory(), Monitor(reset=False)
    rows = []
    history = []
    for i,y in enumerate(seq,1):
        r, fixed = m.forecast(), frozen.forecast()
        b = vote(history[-6:])[0]
        actual = CONTINUE if y else STOP
        rows.append(dict(i=i,truth=y,actual=actual,old=b,corrected=r['corrected_p'],
                         raw=r['raw_p'],uncut=fixed['raw_p'],answer=r['answer'],
                         over=r['excessive'],warning=r['warning'],anchor=r['anchor'],
                         event=m.resolve(i,y,r)))
        frozen.resolve(i,y,fixed)
        history.append((i,y))
    return rows

def path(seed,scenario):
    rng = Random(seed)
    for i in range(160):
        p = .9
        if scenario=='noise':
            p=.5
        elif i>=80:
            p=dict(stable=.9,flip=.1,loss=.5,softer=.65,gradual=.9-.8*(i-79)/80)[scenario]
        yield int(rng.random()<p)

def summary(paths):
    meta=[]
    for p in paths:
        post=p[80:]
        first=next((r['i'] for r in post if r['event']=='alarm'),None)
        back=next((r['i'] for r in post if first and r['i']>first and r['answer']!=PASS),None)
        meta.append((first-80 if first else None,back-first if back else None))
    rows = [r for p in paths for r in p[80:]]
    def score(data,key):
        decisions=[r for r in data if r[key]!=PASS]
        return [len(decisions),sum(r[key]!=r['actual'] for r in decisions)]
    def delays(k):
        got = [x[k] for x in meta if x[k] is not None]
        return [len(got),median(got) if got else None]
    both=[r for r in rows if PASS not in (r['answer'],r['old'])]
    def calibration(key):
        confident=[r for r in rows if max(r[key],1-r[key])>=.8]
        gap = mean(max(r[key],1-r[key])-int((r[key]>=.5)==r['truth']) for r in confident) if confident else None
        return [len(confident),round(gap,5) if gap is not None else None]
    return dict(alarms=delays(0),returned=delays(1),total_alerts=sum(r['event']=='alarm' for r in rows),
                unarmed_at_change=sum(p[80]['anchor'] is None for p in paths),
                old=score(rows,'old'),new=score(rows,'answer'),same_old=score(both,'old'),
                same_new=score(both,'answer'),over=sum(r['over'] for r in rows),
                excess_paths=sum(any(r['over'] for r in p[80:]) for p in paths),
                brier={key:round(mean((r[key]-r['truth'])**2 for r in rows),6)
                       for key in ('raw','corrected','uncut')},
                strong={key:calibration(key) for key in ('raw','corrected')})

if __name__=='__main__':
    results = {s:summary([run(path(i,s)) for i in range(7100,7228)])
               for s in ('stable','flip','loss','softer','noise','gradual')}
    print(json.dumps(results,sort_keys=True,indent=2))
