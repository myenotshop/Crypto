"""Fresh common-generator check of late revision; no threshold tuning.
Predeclared checkpoint ACK #1138. All times use strict receipt visibility.
"""
import json
from multiprocessing import Pool
from collections import defaultdict
from budget07 import Budget
from revision07 import RevisedAudit
from experiment import labels,deliveries,evaluate,SCENES,DELIVERIES,summary

SEEDS=range(83000,85000)

def one(job):
    scene,d,s=job
    ys=labels(scene,s)
    times=deliveries(ys,s,d)
    old=evaluate(ys,times)[0]
    a=RevisedAudit()
    full=Budget()
    for j,y in enumerate(ys):
        full.append(j,y)
    groups=defaultdict(list)
    for i,t in enumerate(times):
        if t is not None and t<=a.cutoff:groups[t].append((i,ys[i]))
    for t in range(a.cutoff+1):
        for i,y in groups[t]:a.receive(i,t,y)
        row=a.advance(t)
        if row.due:
            o=full.hist[row.due-1]
            if row.mixture>o.mixture+1e-10*max(1,o.mixture):
                raise AssertionError("lower exceeds full evidence")
            if row.first_alert_tick is not None and not o.alert:
                raise AssertionError("alert not dominated by whole row")
    if d!="late" and row.first_alert_tick!=old["budget"]:
        raise AssertionError("unchanged delivery differed")
    return old["budget"],row.first_alert_tick,old["oracle_budget"],row.unknown

def main():
    out={"seeds":[SEEDS.start,SEEDS.stop-1],"n":len(SEEDS),"cells":{}}
    with Pool(4) as pool:
        for scene in SCENES:
            for d in DELIVERIES:
                rows=pool.map(one,[(scene,d,s) for s in SEEDS],25)
                a,b,c,u=zip(*rows)
                out["cells"][f"{scene}/{d}"]={"old":summary(a),"revision":summary(b),
                  "oracle":summary(c),"unknown_end":sum(u)}
                print(scene,d,sum(t is not None for t in a),sum(t is not None for t in b),flush=True,file=__import__("sys").stderr)
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=="__main__":main()
