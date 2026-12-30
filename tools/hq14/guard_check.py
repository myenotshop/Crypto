"""Compare synthetic marks on copies only. Usage: python -I -B guard_check.py PATH-TO-ENOT-EVAL"""
import sys
from itertools import permutations,product
from pathlib import Path
import json
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import entry_eligibility as entry
from test_listing_radar import D,FIRST,LAST,mark
from tempfile import TemporaryDirectory
from dataclasses import replace
import test_listing_radar as fixture
import listing_radar as lr

def audit():
    plan=replace(fixture.PLAN,initial=(D,),moments=(FIRST,LAST))
    key=lr.pin(plan)
    anchor=FIRST.at_ms
    d=FIRST.deadline_ms
    def capture(m):
        with TemporaryDirectory() as tmp:
            src=fixture.capture(Path(tmp),plan,key,sorted(m+[mark(LAST,0)],key=lambda x:x['got_ms']))
            return lr.resolve(plan,key,src)[0]['status']
    counts={}
    for case in ('same','earlier','later','reverse','late','repeat'):
        y=anchor+1 if case=='later' else anchor-1 if case=='earlier' else anchor
        pair=[dict(mark(FIRST,0),got_ms=d-1),dict(mark(FIRST,2 if case!='repeat' else 0),through_ms=y,got_ms=d+(case=='late'))]
        if case=='reverse': pair=[dict(pair[1],got_ms=d-1),dict(pair[0],got_ms=d)]
        marks=[(x['through_ms'],x['last']) for x in pair if x['got_ms']<=d]
        counts[case]=[capture(pair)]+[entry.verdict((D,),{},marks,D,anchor,closing=c)[0] for c in [False,True]]
    denied=false_open=changed=0
    for before,current,after,seen in product(range(4),repeat=4):
        m=[(anchor-1,before),(anchor,current),(anchor+1,after)]
        # Future events cannot affect present membership, but their IDs fill the sequence.
        events={i:(anchor+100+i,i,'list','FAKE'+str(i)+'#1') for i in range(1,seen+1)}
        for p in permutations(m):
            for c in [False,True]:
                status=entry.verdict((D,),events,p,D,anchor,closing=c)[0]
                expected=seen>=max(before,current)
                changed+=int(status!='allowed' and expected)
                false_open+=int(status=='allowed' and not expected)
                denied+=int(status=='unproven')
    # A mark can arrive before the event itself. These three records are valid
    # upper bounds. The later listing has not yet become effective at t=100.
    rows=[dict(kind="mark",through_ms=100,last=k,got_ms=101+k) for k in (0,1)]
    rows.append(dict(kind="list",uid="B#1",effective_ms=110,seq=1,got_ms=103))
    proof=entry._proof(rows,100,D)
    try:
        incomplete=entry._proof(rows[:2],100,D)
    except ValueError:
        incomplete=None
    return dict(examples=counts,proof_after_recovery=proof,proof_while_missing=incomplete,policy_cases=3072,unproven=denied,unexpected_allow=false_open,unexpected_block=changed,
                benchmark='conservative policy on synthetic records',approved=False)
if __name__=='__main__':print(json.dumps(audit(),indent=2))
