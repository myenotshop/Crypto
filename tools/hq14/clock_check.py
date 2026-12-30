"""Synthetic counterexample to guard.diff, not a market or editor client."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from test_credit_clock import PLAN,FIRST,SECOND,Q,D,A,B,fixture,change,lr,mark

from dataclasses import replace
SECOND=replace(SECOND,deadline_ms=D+1000)
PLAN=replace(PLAN,moments=(FIRST,SECOND))

def run(extra):
    # Before D the first position was sold. An optional, later upper bound
    # mentions an event received after D and effective still later.
    feed=[fixture.mark(FIRST.decision_ms,0),mark(Q,0,D-800)]
    if extra:feed.append(mark(Q,1,D+300))
    feed.extend([mark(D,0,D+400),change(1,'stop',B,D+30000,D+600),mark(D+60000,1,D+60100)])
    with TemporaryDirectory() as tmp, patch.object(fixture,'PLAN',PLAN):
        key,src,scans,receipts=fixture.prepare(Path(tmp),feed)
        done=[]
        for moment,uid,price,got in [(FIRST,A,100,D-950),(SECOND,B,80,D+60200)]:
            row=dict(snapshot=moment.snapshot,through_ms=moment.decision_ms+60000,
                     prices={uid:price},received_ms={uid:got})
            done.append(lr.release_next(PLAN,key,src,scans,receipts,done,lambda:row))
        r=lr.compare(PLAN,key,src,scans,receipts,done)
        result=set()
        for path in r['shared']:
            for acc in path['accounts']:
                order,=[x for x in acc['ledger'] if x['key'][1]==B and x['at_ms']==D]
                result.add((order['action'],acc['cash'],acc['fees']))
        return sorted(result)

if __name__=='__main__':
    a,b=run(False),run(True)
    print(json.dumps(dict(without_late_bound=a,with_late_bound=b,same_decision=a==b)))
