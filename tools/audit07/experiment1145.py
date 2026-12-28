"""Frozen comparison, seed 100000–100999 inclusive, no market data.
F20 = conservative complete-with-hits path, no weighting, same threshold 20.
Do not combine alarms. Compare maxima at each decision, not at an earlier trigger.
Oracle is diagnostic only, never input to a decision.
"""
import heapq
import json
from multiprocessing import Pool
from statistics import median
import lab07a as L
from audit07 import Audit, LIMIT, draw
from slow07 import passport, path

SEEDS = range(100000,101000)
CELLS = [
    ('stable',800,'errors','clean'),('stable',800,'leak','clean'),
    ('stable',900,'leak','clean'),('stable',800,.30,'liar'),
    ('stable',800,.30,'clean'),('weak',900,'errors','clean'),
    ('weak',800,'errors','clean'),('weak',900,'errors','biased'),
    ('weak',900,'errors','dead'),('fade',900,'late','clean'),
]

def one(job):
    scene,p0,delivery,kind,seed = job
    feed,truth,answers,secret = L.world(scene,p0,'full' if delivery=='leak' else delivery,kind,seed)
    ys = truth['ys']
    if delivery=='leak':
        feed = [(L.TIMES[i][1]+1,i,y) for i,y in enumerate(ys) if y or draw(secret,i)>=.5]
    a=Audit(passport(f'{scene}/{seed}',1,p0,L.TIMES),10,secret,L.LIMITS[str(p0)])
    q=[(t,i,y,False) for t,i,y in feed];heapq.heapify(q)
    f_hit=w_hit=o_hit=None
    violations=0
    for n,(when,_) in enumerate(L.TIMES):
        while q and q[0][0]<=when:
            t,i,y,flag=heapq.heappop(q); a.observe(i,t,y,flag)
        at,batch=a.advance()
        for i in batch:
            if answers[i]:
                delay,y=answers[i];heapq.heappush(q,(at+delay,i,y,True))
        c=a.card(at)
        d=c['due']
        known=a.known
        f=path(p0,tuple(known[i][1] if i in known and known[i][0]<at else 1 for i in range(d)))
        o=path(p0,tuple(ys[:d]))
        if any(x>y+1e-9*max(1,y) for x,y in zip(f,o)): violations+=1
        if f_hit is None and max(f,default=1)>=LIMIT: f_hit=n
        if w_hit is None and c['why']=='weakened': w_hit=n
        if o_hit is None and max(o,default=1)>=LIMIT: o_hit=n
    return f_hit,w_hit,o_hit,violations,len(a.asked),len(a.answered),sum(y==0 for _,y in a.answered.values()),c['due']-c['known']

def aggregate(rows):
    out={}
    for i,m in enumerate(('F20','AUDIT10','ORACLE20')):
        hits=[r[i] for r in rows if r[i] is not None]
        out[m]={'alarms':len(hits),'n':len(rows),'first_alarm_tick_median':median(hits) if hits else None}
    out['F_over_oracle_paths']=sum(r[3]>0 for r in rows)
    out['F_over_oracle_ticks']=sum(r[3] for r in rows)
    out['F_only_vs_weighted']=sum(r[0] is not None and r[1] is None for r in rows)
    out['weighted_only_vs_F']=sum(r[1] is not None and r[0] is None for r in rows)
    for i,k in enumerate(('requests','responses','reported_errors','unknown_due'),4):
        out[k]=sum(r[i] for r in rows)
    return out

if __name__=='__main__':
    result={}
    with Pool(4) as pool:
        for cell in CELLS:
            rows=pool.map(one,[(*cell,s) for s in SEEDS],25)
            key='/'.join(map(str,cell))
            result[key]=aggregate(rows)
            if cell[-1]!='liar':
                assert result[key]['F_over_oracle_paths']==0, result[key]
            print(key, result[key],file=__import__('sys').stderr,flush=True)
    print(json.dumps({'seeds':[min(SEEDS),max(SEEDS)],'budget':10,'threshold':LIMIT,'rows':result},indent=2,sort_keys=True))
