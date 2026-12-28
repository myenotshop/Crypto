"""Common frozen benchmark: no new tuning; compare incomplete and oracle-only scoring."""
import json
import sys
from pathlib import Path
from fractions import Fraction
from quality07 import Card,Outcome,audit

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import common07 as c

F,D=c.load(*sys.argv[2:4])
out={}
for scene,delivery,start,end in [('loss','hidden',80,110),('flip','hidden',80,110),('stable','random',80,160)]:
    rows_by_model={m:[] for m in c.MODELS}
    seen=[]; truth=[]
    last_due=0
    for s in c.SEEDS:
        rows=c.series(scene,delivery,s)
        results=c.run(rows,F,D)
        for e in rows:
            if e.ctx!='A' or not start<=e.j<end: continue
            name=f'{s}/{e.id}'
            last_due=max(last_due,e.due)
            if e.got is not None: seen.append(Outcome(name,e.got,e.y))
            truth.append(Outcome(name,e.due,e.y))
            for m in c.MODELS:
                r=results[m][e.id];a=r['answer'];p=r['p']
                conf=None if a is None else round(1000*(p if a==1 else 1-p))
                rows_by_model[m].append(Card(name,e.ctx,e.at,e.due,a,conf))
    result={}
    for m,cards in rows_by_model.items():
        a=audit(cards,seen,last_due+1,last_due+1+12*c.DAY)['all']
        b=audit(cards,truth,last_due+1,last_due+1+12*c.DAY)['all']
        for key in ('full_accuracy','gap','brier'):
            if a[key] is not None:
                assert a[key][0]<=b[key][0]==b[key][1]<=a[key][1]
        def display(v):
            if isinstance(v,Fraction):return float(v)
            if isinstance(v,tuple):return [display(x) for x in v]
            return v
        result[m]={'incomplete':{k:display(v) for k,v in a.items()},
                   'oracle_only_eval':{k:display(v) for k,v in b.items()}}
    out[scene+'/'+delivery]=result
print(json.dumps(out,indent=2,sort_keys=True))
