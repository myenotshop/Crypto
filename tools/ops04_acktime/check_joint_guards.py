"""Local regression comparison of pinned joint and strengthened receipt, no I/O apart from printing."""
import copy
import json
from combined import candidate,resolve
from handoff import Plan
from prepare import git_blob
EXAMPLE=('1\n00:00:00,100 --> 00:00:00,900\nA\n\n'
         '2\n00:00:01,200 --> 00:00:02,000\nB\n\n'
         '3\n00:00:02,100 --> 00:00:03,000\nC\n').encode()
PIN='a'*40
PATH='курс-транскрипции/fixture.srt'
p=Plan('HM-V1-1',1,'HM-V1-2',PIN,PATH,git_blob(EXAMPLE),3,((2,2),(3,3)))
f=dict(paused=False,existing=False,another_owner=False,prior_disclosed=False,
       source_checked=True,current_final_read_back=True,timing_permitted=True,fresh_refs=True)
c=candidate(p,11,PIN,EXAMPLE,'rules-1')
base=dict(user='myenotshop',same_repo=True,base='main',draft=False)
s=dict(all_states_complete=True,observed_externally=True,observed={c['digest']:15},
       first_pr=11,last_pr=12,prs=[
           dict(base,n=11,title='ENOT-HM-ASK HM-V1-1',head=PIN,ref='enot-hm-ask-HM-V1-1',created=10),
           dict(base,n=12,title='ENOT-HM-ACK HM-V1-1',head='f'*40,ref='claude/a',created=20)],
       results={p.current:dict(status='accepted',ask_head=PIN,ack_head='f'*40)},
       branches=[],rules='rules-1',sources={PATH:EXAMPLE},prev_to=1,paused=False,
       now=30,quota=dict(at=23,used=.7,included_only=True,live_policy_checked=True))
def extend(t,title,ref,created=25):
    t["prs"].append(dict(base,n=13,title=title,head='b'*40,ref=ref,created=created));t["last_pr"]=13
cases={}
cases["witness_at_ask"]=copy.deepcopy(s);cases["witness_at_ask"]["observed"][c["digest"]]=10
cases["branch_full_ref"]=copy.deepcopy(s);cases["branch_full_ref"]["branches"]=["refs/heads/enot-hm-ask-HM-V1-2"]
cases["other_accepted_without_ack"]=copy.deepcopy(s)
t=cases["other_accepted_without_ack"];extend(t,"ENOT-HM-ASK HM-V2-1","enot-hm-ask-HM-V2-1");t["results"]["HM-V2-1"]=dict(status="accepted",ask_head="b"*40,ack_head="c"*40)
cases["future_unrelated_pr"]=copy.deepcopy(s);extend(cases["future_unrelated_pr"],"ENOT-VIDEO-ASK V0","v",31)
result={"control":resolve(c,p,p,f,s)}
result.update({k:resolve(c,p,p,f,t) for k,t in cases.items()})
print(json.dumps(result,sort_keys=True))
