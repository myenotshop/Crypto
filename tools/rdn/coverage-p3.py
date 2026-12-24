"""EDEN missing-attempt example. Synthetic integer units, no strategy metrics."""
from collections import defaultdict
import json
if not __debug__:raise RuntimeError('assertions required')
# Independent expected fills (episode, attempt, fill id, gross, cost)
truth=[('demo',1,'a',-22,1),('demo',1,'b',-30,2),('demo',2,'c',47,2)]
def check(rows,ref):
    attempts=defaultdict(int)
    for idea,n,fill,pnl,cost in rows:
        attempts[(idea,n)]+=pnl-cost
    complete=(ref is not None and bool(rows) and sorted(rows)==sorted(ref)
              and len({(idea,n,fill) for idea,n,fill,_,_ in rows})==len(rows))
    return dict(fills=len(rows),attempts=len(attempts),complete=complete,
                net=sum(attempts.values()) if complete else None,
                win_fraction=sum(v>0 for v in attempts.values())/len(attempts) if complete else None)
cases={name:check(rows,truth) for name,rows in [
      ('complete',truth[::-1]),('omittedLoss',truth[2:]),('missingPartial',truth[1:]),
      ('duplicate',truth+[truth[1]]),('wrongFee',truth[:2]+[('demo',2,'c',47,0)])]}
cases['noIndependentRecord']=check(truth,None)
assert cases['complete']==dict(fills=3,attempts=2,complete=True,net=-10,win_fraction=.5)
assert all(not r['complete'] and r['win_fraction'] is None and r['net'] is None for k,r in cases.items() if k!='complete')
print(json.dumps(dict(synthetic=True,cases=cases,naiveOmissionWouldShow=dict(net=45,win_fraction=1)),indent=2))
